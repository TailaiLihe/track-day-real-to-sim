"""Estimate the onboard presentation clock from central flow and integrated yaw.
Read-only diagnostic, with a protected set of windows. Never writes clock.csv.
Run: python scripts/optical_clock.py work onboard.mp4 --start 15.2 --radius .6 --out work/sync
"""

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import least_squares

from vision import checked_pts, clock_id

WIDTH = 960
HEADER = "first_frame0,last_frame0,start_pts,end_pts,tracks,dx_px_960"


def flow(previous, current, cx, cy):
    """Measure central displacement in pixels on a 960-wide image."""
    import cv2

    points = cv2.goodFeaturesToTrack(previous, 700, 0.004, 5, blockSize=5)
    if points is None or len(points) < 6:
        return 0, 0.0
    kw = dict(
        winSize=(17, 17), maxLevel=2, criteria=(3, 20, 0.02), minEigThreshold=0.00025
    )
    end, ok, err = cv2.calcOpticalFlowPyrLK(previous, current, points, None, **kw)
    first, back, _ = cv2.calcOpticalFlowPyrLK(current, previous, end, None, **kw)
    valid = (
        (ok * back)[:, 0].astype(bool)
        & (err[:, 0] < 13)
        & (np.linalg.norm(first - points, axis=2).ravel() < 0.45)
    )
    a, b = points[valid, 0], end[valid, 0]
    x, y = ((a + b) * 0.5 - [cx, cy]).T
    near = (abs(x) < 55) & (y < 14) & (y > -80)
    return int(near.sum()), float(np.median((b - a)[near, 0])) if np.any(near) else 0.0


def extract(path, stream, times, begin, end, step, principal=None):
    """Sequential PyAV decode with clock verification. Keep no source pictures."""
    import cv2, av

    if type(step) is not int or step < 1 or type(stream) is not int or stream < 0:
        raise ValueError("Use positive step and nonnegative video stream")
    with av.open(str(path)) as src:
        if stream >= len(src.streams.video):
            raise ValueError("Check video stream number")
        v = src.streams.video[stream]
        v.thread_type = "AUTO"
        height = round(WIDTH * v.height / v.width)
        cx, cy = (WIDTH * 0.5, height * 0.5) if principal is None else principal
        if not (55 <= cx < WIDTH - 55 and 80 <= cy < height - 20):
            raise ValueError("Check principal point on the 960-wide image")
        last = prior = None
        i0 = np.searchsorted(times, begin)
        i1 = np.searchsorted(times, end, side="right") - 1
        if i0 < 0 or i1 >= len(times) or i1 - i0 < step:
            raise ValueError("No overlap with source times")
        rows = []
        # Deliberately decode from the first displayed frame. No keyframe seek assumptions.
        for j, frame in enumerate(src.decode(v)):
            if (
                frame.pts is None
                or abs(float(frame.time) - times[j]) > 1.0e-6
                or (frame.width, frame.height) != (v.width, v.height)
            ):
                raise ValueError(f"Wrong video timestamp or frame size at {j}")
            if j >= i0 and (j - i0) % step == 0:
                pic = frame.reformat(
                    width=WIDTH, height=height, format="gray"
                ).to_ndarray()
                img = np.ascontiguousarray(pic[: int(cy + 67)])
                if last is not None:
                    n, dx = flow(prior, img, cx, cy)
                    rows.append((last, j, times[last], times[j], n, dx))
                prior, last = img, j
            if j == i1:
                break
        else:
            raise ValueError("Video ended inside selected interval")
    return np.array(rows, float)


def estimate(t, yaw, rows, start, radius=0.6, win=4.0, max_ppm=1500.0, min_move=7.0):
    """Fit PTS = bias + rate*t. Position, source duration and audio stay untouched."""
    t, yaw, rows = map(lambda x: np.asarray(x, float), (t, yaw, rows))
    if (
        t.ndim != 1
        or len(t) < 10
        or t.shape != yaw.shape
        or abs(t[0]) > 1.0e-5
        or not np.isfinite(t).all()
        or not np.isfinite(yaw).all()
        or min(np.diff(t)) <= 0
    ):
        raise ValueError(
            "Expected yaw in degrees/s on a valid lap clock starting at zero"
        )
    if np.max(np.diff(t)) > max(0.2, 3 * np.median(np.diff(t))):
        raise ValueError("Split at gyro gaps first")
    if (
        rows.ndim != 2
        or rows.shape[1] != 6
        or not np.isfinite(rows).all()
        or len(rows) < 30
    ):
        raise ValueError("Need at least 30 finite start/end displacement observations")
    if (
        np.any(rows[:, 0] >= rows[:, 1])
        or np.any(rows[:, 2] >= rows[:, 3])
        or np.any(rows[1:, 0] < rows[:-1, 1])
        or np.any(rows[1:, 2] < rows[:-1, 3] - 1.0e-9)
        or np.any(rows[:, 4] < 0)
    ):
        raise ValueError("Expected ordered nonoverlapping intervals")
    if not all(map(math.isfinite, [start, radius, win, max_ppm, min_move])) or not (
        0.01 <= radius <= 5 and win >= 1 and 0 < max_ppm <= 10000 and min_move > 0
    ):
        raise ValueError(
            "Check start, radius (0.01..5 s), block size, ppm range and pixel movement"
        )
    a, b, n, dx = rows[:, 2:].T
    u = (a + b) / 2 - start
    bins = np.floor(u / win).astype(int)
    # Every fourth block is reserved. Eliminate boundary-crossing intervals and
    # a half-step guard to avoid sharing an image with the other set.
    in_window = (a - start > bins * win + 0.025) & (
        b - start < (bins + 1) * win - 0.025
    )
    margin = radius + t[-1] * max_ppm * 1.0e-6
    step = b - a
    selected = (
        (n >= 6)
        & (abs(dx) >= min_move)
        & (step < 1.6 * np.median(step))
        & (a >= start + margin)
        & (b <= start + t[-1] - margin)
        & in_window
    )
    test = selected & (bins % 4 == 2)
    train = selected & ~test

    def enough(mask):
        return (
            np.ptp(u[mask]) > 0.5 * t[-1]
            and np.sum(dx[mask] > 0) >= 3
            and np.sum(dx[mask] < 0) >= 3
        )

    if (
        train.sum() < 30
        or test.sum() < 8
        or not enough(train)
        or len(set(bins[test])) < 2
    ):
        raise ValueError(
            "Need distinct turns across the lap, with at least two protected windows"
        )
    angle = cumulative_trapezoid(np.deg2rad(yaw), t, initial=0)

    def view(bias, ppm, mask):
        scale = 1 + ppm * 1.0e-6
        return np.interp((b[mask] - bias) / scale, t, angle) - np.interp(
            (a[mask] - bias) / scale, t, angle
        )

    def err(z, mask):
        return dx[mask] - z[2] * view(z[0], z[1], mask)

    def fit_scale(shift):
        move = view(shift, 0.0, train)
        focal = np.clip(
            np.dot(move, dx[train]) / max(1.0e-10, np.dot(move, move)), 260.0, 1450.0
        )
        return least_squares(
            lambda f: dx[train] - f[0] * move,
            [focal],
            loss="soft_l1",
            f_scale=0.8,
            bounds=([240.0], [1600.0]),
        )

    grid = np.linspace(
        start - radius, start + radius, max(21, 1 + round(2 * radius / 0.02))
    )
    candidates = [fit_scale(g) for g in grid]
    costs = np.array([r.cost for r in candidates])
    best = costs.argmin()
    base = np.array([start, 0.0, fit_scale(start).x[0]])
    bounds = ([start - radius, -max_ppm, 240.0], [start + radius, max_ppm, 1600.0])

    def refine(x, mask):
        sol = least_squares(
            lambda z: err(z, mask),
            x,
            loss="soft_l1",
            f_scale=0.8,
            bounds=bounds,
            x_scale=[0.1, 350.0, 550.0],
            max_nfev=150,
        )
        if not sol.success:
            raise ValueError("Optical clock solve failed")
        return sol.x

    model = refine([grid[best], 0.0, candidates[best].x[0]], train)

    def metrics(z, mask):
        residual = err(z, mask)
        return dict(
            n=len(residual),
            median_px=float(np.median(abs(residual))),
            p95_px=float(np.percentile(abs(residual), 95)),
            bias_px=float(np.median(residual)),
        )

    warning = []
    early, late = map(float, (start - radius, start + radius))
    if (
        not early + 0.005 < model[0] < late - 0.005
        or abs(model[1]) >= max_ppm * 0.98
        or not 245.0 < model[2] < 1595.0
    ):
        warning.append(
            "Bound reached. Check lap, rough start, yaw sign, camera crop and motion."
        )
    if np.std(view(model[0], model[1], train) * model[2]) < min_move / 2:
        raise ValueError("No usable yaw variation")
    alt = costs[np.abs(grid - grid[best]) > max(0.055, radius * 0.20)]
    if len(alt) and alt.min() < 1.08 * costs[best]:
        warning.append("A competing offset fits nearly as well.")
    by_window = []
    for k in np.unique(bins[test]):
        sel = test & (bins == k)
        by_window.append(
            dict(window=int(k), start_s=float(k * win), **metrics(model, sel))
        )
    reference = metrics(base, test)
    after = metrics(model, test)
    if after["median_px"] > reference["median_px"] + 0.01 or after[
        "median_px"
    ] > 0.35 * np.median(abs(dx[train])):
        warning.append(
            "Recheck reserved windows. Flow may be contaminated by parallax, rolling shutter, traffic or gyro latency."
        )
    # Robustness probe. Omit large contiguous training blocks and refit without the test set.
    deviations = []
    for k in range(5):
        keep = train & (np.floor(5 * u / t[-1]) != k)
        if keep.sum() < 20 or not enough(keep):
            continue
        change = refine(model, keep) - model
        deviations.append(
            [
                float(change[0] * 1e3),
                float((change[0] + t[-1] * change[1] * 1e-6) * 1e3),
            ]
        )
    if len(deviations) < 3 or np.max(np.abs(deviations)) > 40:
        warning.append(
            "Start or end is unstable when omitting 20% of the time axis. Inspect offsets by section."
        )
    report = dict(
        start_guess_s=float(start),
        bias_s=float(model[0]),
        rate=float(1.0 + model[1] * 1.0e-6),
        drift_ppm=float(model[1]),
        effective_px_at_960=float(model[2]),
        end_pts_s=float(model[0] + t[-1] * (1 + model[1] * 1.0e-6)),
        train=metrics(model, train),
        holdout_before=reference,
        holdout_after=after,
        holdout_blocks=by_window,
        omitted_segment_start_end_change_ms=deviations,
        review=warning,
    )
    pred = model[2] * view(model[0], model[1], selected)
    table = np.column_stack([rows[selected], test[selected], pred, dx[selected] - pred])
    return report, table


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("video", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--start",
        type=float,
        required=True,
        help="Rough lap start in source video PTS seconds",
    )
    p.add_argument("--radius", type=float, default=0.6)
    p.add_argument("--stream", type=int, default=0)
    p.add_argument(
        "--step",
        type=int,
        default=5,
        help="Display frames per measurement, typically around 0.16 s",
    )
    p.add_argument(
        "--principal",
        type=float,
        nargs=2,
        help="Principal point x y on an image scaled to 960 px wide",
    )
    p.add_argument("--block", type=float, default=4)
    p.add_argument("--max-ppm", type=float, default=1500)
    p.add_argument("--min-move", type=float, default=7.0)
    opt = p.parse_args()
    if opt.out.exists():
        raise FileExistsError(opt.out)
    lap = np.genfromtxt(opt.folder / "lap.csv", names=True, delimiter=",")
    times = checked_pts(np.loadtxt(opt.folder / "pts.csv", skiprows=1, delimiter=","))[
        :, 1
    ]
    if not np.isfinite([opt.start, opt.radius, lap["t"][-1]]).all():
        raise ValueError("Invalid clock")
    pts = extract(
        opt.video,
        opt.stream,
        times,
        opt.start - opt.radius,
        opt.start + lap["t"][-1] + opt.radius,
        opt.step,
        opt.principal,
    )
    opt.out.mkdir(parents=True, exist_ok=False)
    np.savetxt(
        opt.out / "all_flow.csv",
        pts,
        delimiter=",",
        header=HEADER,
        comments="",
        fmt="%.12g",
    )
    report, result = estimate(
        lap["t"],
        lap["yaw"],
        pts,
        opt.start,
        opt.radius,
        opt.block,
        opt.max_ppm,
        opt.min_move,
    )
    np.savetxt(
        opt.out / "matched.csv",
        result,
        delimiter=",",
        header=HEADER + ",test,predicted_px_960,residual_px_960",
        comments="",
        fmt="%.12g",
    )
    report.update(
        input_sha256=clock_id(opt.folder),
        settings={
            "step": opt.step,
            "radius": opt.radius,
            "stream": opt.stream,
            "principal": opt.principal,
            "block_s": opt.block,
            "max_ppm": opt.max_ppm,
            "min_move_px": opt.min_move,
        },
    )
    text = json.dumps(report, indent=2, allow_nan=False)
    (opt.out / "optical.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
