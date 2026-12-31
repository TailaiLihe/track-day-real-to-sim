"""Fit the camera clock and turn manually identified static landmarks into XY fixes and optional body bearings."""

import argparse, csv, json
from pathlib import Path
import numpy as np


def clock(rows):
    if len(rows) < 3:
        raise ValueError("Use >=3 event pairs covering the recording")
    if rows.shape[1] != 2 or not np.isfinite(rows).all():
        raise ValueError("clock.csv needs finite t,pts pairs")
    x, y = rows.T
    if len(np.unique(x)) != len(x):
        raise ValueError("Use distinct lap times in clock.csv")
    if np.ptp(x) < 1:
        raise ValueError("Insufficient time span")
    i, j = np.triu_indices(len(x), 1)
    good = np.abs(x[j] - x[i]) > 0.25 * np.ptp(x)
    rate = np.median((y[j] - y[i])[good] / (x[j] - x[i])[good])
    offset = np.median(y - rate * x)
    ok = abs(y - (rate * x + offset)) < 0.080
    if ok.sum() < 3:
        raise ValueError("Conflicting time anchors")
    rate, offset = np.polyfit(x[ok], y[ok], 1)
    if rate <= 0:
        raise ValueError("Bad clock")
    return (
        float(rate),
        float(offset),
        np.round(1000 * (y - rate * x - offset), 2).tolist(),
    )


def checked_pts(pts):
    pts = np.asarray(pts, dtype=float)
    if pts.ndim != 2 or len(pts) < 2 or pts.shape[1] != 2 or not np.isfinite(pts).all():
        raise ValueError("Invalid frame0,pts table")
    if not np.array_equal(pts[:, 0], np.arange(len(pts))) or np.any(
        np.diff(pts[:, 1]) <= 0
    ):
        raise ValueError("Expected contiguous frame index and increasing PTS")
    return pts


def map_frames(folder, pts, rate, bias):
    """Build an auditable output->source mapping. Never pin uncovered times to the last image."""
    folder = Path(folder)
    pts = checked_pts(pts)
    if not np.isfinite([rate, bias]).all() or rate <= 0:
        raise ValueError("Check clock rate and bias")
    t = np.genfromtxt(folder / "lap.csv", delimiter=",", names=True)["t"]
    fps = json.loads((folder / "replay.json").read_text(encoding="utf-8"))["fps"]
    if type(fps) is not int or fps <= 0:
        raise ValueError("Use a positive integer fps")
    if (
        t.ndim != 1
        or len(t) < 2
        or not np.isfinite(t).all()
        or abs(t[0]) > 1e-6
        or np.any(np.diff(t) <= 0)
    ):
        raise ValueError("Check lap.csv clock")
    target = np.arange(int(np.ceil(t[-1] * fps - 1e-7))) / fps
    want = target * rate + bias
    times = pts[:, 1]
    if want[0] < times[0] - 1e-7 or want[-1] > times[-1] + 1e-7:
        raise ValueError(
            f"Source PTS {times[0]:.6f}..{times[-1]:.6f}s do not cover requested frames {want[0]:.6f}..{want[-1]:.6f}s. Supply pre/post-roll or correct the clock."
        )
    right = np.searchsorted(times, want).clip(1, len(times) - 1)
    src = np.where(want - times[right - 1] <= times[right] - want, right - 1, right)
    err = (times[src] - want) * 1000
    with (folder / "frame_map.csv").open("w", newline="") as fd:
        writer = csv.writer(fd)
        writer.writerow(["frame", "t", "wanted_pts", "frame0", "pts", "delta_ms"])
        for k, j in enumerate(src):
            writer.writerow(
                (
                    k + 1,
                    round(target[k], 9),
                    round(want[k], 9),
                    j,
                    times[j],
                    round(err[k], 4),
                )
            )
    return dict(
        count=len(src),
        p95_abs_ms=float(np.percentile(abs(err), 95)),
        max_abs_ms=float(max(abs(err))),
        max_source_gap_s=float(max(np.diff(times))),
        reuse=int(np.count_nonzero(np.diff(src) == 0)),
    )


def clock_id(folder):
    """Bind an optical solution to one ordered yaw time series and one PTS table."""
    import hashlib

    d = hashlib.sha256()
    for key in ("lap.csv", "pts.csv"):
        with (Path(folder) / key).open("rb") as fp:
            for chunk in iter(lambda: fp.read(1048576), b""):
                d.update(chunk)
        d.update(b"\\0")
    return d.hexdigest()


def choose_clock(folder, optical=None):
    folder = Path(folder)
    if optical is None:
        return (
            *clock(
                np.loadtxt(folder / "clock.csv", delimiter=",", skiprows=1, ndmin=2)
            ),
            "clock.csv",
        )
    record = json.loads(Path(optical).read_text(encoding="utf-8"))
    if record.get("input_sha256") != clock_id(folder):
        raise ValueError("Optical report belongs to different lap.csv or pts.csv data")
    if record.get("review") != []:
        raise ValueError(
            "Resolve optical clock warnings first or use independent clock.csv"
        )
    rate, bias = record.get("rate"), record.get("bias_s")
    if (
        not all(type(v) in (int, float) and np.isfinite(v) for v in (rate, bias))
        or not 0.99 <= rate <= 1.01
    ):
        raise ValueError("Invalid optical clock rate or start")
    # Independent clock events are useful as a check, never manufacture anchors.
    residual = None
    if (folder / "clock.csv").is_file():
        events = np.loadtxt(folder / "clock.csv", delimiter=",", skiprows=1, ndmin=2)
        if events.shape[1] != 2 or not len(events) or not np.isfinite(events).all():
            raise ValueError("Check t,pts validation events")
        residual = np.round(
            (events[:, 1] - events[:, 0] * rate - bias) * 1.0e3, 3
        ).tolist()
    return rate, bias, residual, "optical"


def timing_only(folder, optical=None):
    """Map output frames without requiring a camera model or spatial annotations."""
    folder = Path(folder)
    dest = folder / "timing.json"
    if dest.exists() or (folder / "frame_map.csv").exists():
        raise FileExistsError(
            "Choose a new work folder without timing.json or frame_map.csv"
        )
    rate, bias, res, source = choose_clock(folder, optical)
    pts = np.loadtxt(folder / "pts.csv", delimiter=",", skiprows=1, ndmin=2)
    info = map_frames(folder, pts, rate, bias)
    result = dict(
        rate=rate, bias=bias, residual_ms=res, clock_source=source, frame_map=info
    )
    dest.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return result


def anchors(folder, video=None, optical=None):
    import cv2

    folder = Path(folder)
    cam = json.loads((folder / "camera.json").read_text())
    K = np.array(cam["K"], float)
    dist = np.array(cam["dist"], float)
    rate, bias, res, source = choose_clock(folder, optical)
    size = cam["size_wh"]
    if (
        len(size) != 2
        or any(type(n) is not int or n <= 0 for n in size)
        or K.shape != (3, 3)
        or not np.isfinite(K).all()
        or min(K[0, 0], K[1, 1]) <= 0
        or not np.allclose(K[2], [0, 0, 1])
        or abs(K[0, 1]) > 1e-8
        or abs(K[1, 0]) > 1e-8
        or dist.ndim != 1
        or len(dist) not in (0, 4, 5, 8, 12, 14)
        or not np.isfinite(dist).all()
        or np.shape(cam["camera_in_cv_m"]) != (3,)
        or not np.isfinite(cam["camera_in_cv_m"]).all()
        or not np.isfinite(cam["sigma_m"])
        or not cam["sigma_m"] > 0
    ):
        raise ValueError("Check camera.json intrinsics, offset and sigma_m")
    bearings = []
    sigma_angle = cam.get("sigma_heading_deg")
    if sigma_angle is not None:
        from guidance import camera_axes, body_bearing

        if (
            type(sigma_angle) not in (float, int)
            or not np.isfinite(sigma_angle)
            or not 0 < sigma_angle <= 90
        ):
            raise ValueError("Expected 0 < sigma_heading_deg <= 90")
        axes = camera_axes(cam.get("forward_body"), cam.get("up_body"))
    groups = {}
    with (folder / "marks.csv").open() as f:
        for row in csv.DictReader(f):
            groups.setdefault(int(row["frame0"]), []).append(row)
    pts = np.loadtxt(folder / "pts.csv", delimiter=",", skiprows=1, ndmin=2)
    pts = checked_pts(pts)
    mapping = (
        map_frames(folder, pts, rate, bias)
        if (folder / "lap.csv").exists() and (folder / "replay.json").exists()
        else None
    )
    cap = cv2.VideoCapture(str(video)) if video else None
    if cap is not None and not cap.isOpened():
        raise ValueError("Could not open video")
    result = []
    audit = []
    decoded = -1
    try:
        for i, group in sorted(groups.items()):
            if i < 0 or i >= len(pts):
                raise ValueError("Frame outside PTS index")
            pix = np.array([[float(q[k]) for k in ("u", "v")] for q in group])
            xyz = np.array([[float(q[k]) for k in ("X", "Y", "Z")] for q in group])
            if not np.isfinite(xyz).all() or not np.isfinite(pix).all():
                raise ValueError(f"Nonfinite landmark at frame {i}")
            if (pix < 0).any() or (pix >= np.asarray(cam["size_wh"])).any():
                raise ValueError(f"Pixel outside camera.json image at frame {i}")
            split = group[0]["split"]
            if any(q["split"] != split for q in group) or split not in ["fit", "test"]:
                raise ValueError("Split by frame")
            if len(group) < 6 or np.linalg.matrix_rank(xyz - xyz.mean(0)) < 3:
                raise ValueError("Use >=6 well-spread noncoplanar landmarks")
            ok, r, t, ids = cv2.solvePnPRansac(
                xyz,
                pix,
                K,
                dist,
                iterationsCount=300,
                reprojectionError=4.0,
                flags=cv2.SOLVEPNP_EPNP,
            )
            if not ok or ids is None or len(ids) < 6:
                audit.append(dict(frame=i, rejected="PnP"))
                continue
            ids = ids.ravel()
            r, t = cv2.solvePnPRefineLM(xyz[ids], pix[ids], K, dist, r, t)
            R = cv2.Rodrigues(r)[0]
            if np.any((xyz[ids] @ R.T + t.ravel())[:, 2] <= 0):
                audit.append(dict(frame=i, rejected="negative depth"))
                continue
            uv = cv2.projectPoints(xyz, r, t, K, dist)[0].reshape(-1, 2)
            err = np.linalg.norm(uv - pix, axis=1)
            car = -R.T @ (t.ravel() + np.array(cam["camera_in_cv_m"]))
            ts = (pts[i, 1] - bias) / rate
            if sigma_angle is not None:
                bearings.append(
                    [ts, body_bearing(R, axes), sigma_angle, int(split == "test")]
                )
            result.append([ts, *car[:2], cam["sigma_m"], int(split == "test")])
            audit.append(
                dict(
                    frame=i,
                    n=len(group),
                    inliers=len(ids),
                    p95_all_px=float(np.percentile(err, 95)),
                    center_z=float(car[2]),
                )
            )
            if cap is not None:
                # Decode in display order. Random frame seeking can land on a different
                # image for variable frame rates or long GOPs.
                while decoded < i:
                    decoded += 1
                    if not cap.grab():
                        raise ValueError(f"Video truncated at frame {decoded}")
                valid, img = cap.retrieve()
                if not valid or img is None or list(img.shape[1::-1]) != size:
                    raise ValueError(f"Check resolution or decoding at frame {i}")
                for p, q in zip(pix, uv):
                    cv2.circle(img, tuple(np.rint(p).astype(int)), 5, (0, 220, 255), 1)
                    cv2.circle(img, tuple(np.rint(q).astype(int)), 2, (0, 255, 0), -1)
                if not cv2.imwrite(str(folder / f"check_{i:07d}.jpg"), img):
                    raise OSError(f"Could not write landmark overlay for frame {i}")
    finally:
        if cap is not None:
            cap.release()
    if not result:
        raise ValueError("No reliable poses")
    np.savetxt(
        folder / "anchors.csv",
        result,
        delimiter=",",
        header="t,x,y,sigma,test",
        comments="",
    )
    if bearings:
        np.savetxt(
            folder / "bearings.csv",
            bearings,
            delimiter=",",
            header="t,heading_deg,sigma_deg,test",
            comments="",
        )
    (folder / "vision.json").write_text(
        json.dumps(
            dict(
                rate=rate,
                bias=bias,
                residual_ms=res,
                clock_source=source,
                frame_map=mapping,
                frames=audit,
                bearing_count=len(bearings),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--video")
    p.add_argument(
        "--optical",
        type=Path,
        help="Use an inspected optical.json as the clock. Any clock.csv becomes diagnostic.",
    )
    p.add_argument(
        "--map-only",
        action="store_true",
        help="Only write frame_map.csv and timing.json, without PnP",
    )
    a = p.parse_args()
    if a.map_only:
        if a.video:
            p.error("Drop --video for a mapping-only run")
        print(json.dumps(timing_only(a.folder, a.optical), indent=2))
    else:
        anchors(a.folder, a.video, a.optical)
