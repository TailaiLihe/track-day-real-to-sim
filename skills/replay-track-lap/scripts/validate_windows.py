"""Block cross-validation of the calibration pool. Permanent test poses are never reused.

Run after vision, before the final replay. Only a new report file is written.
"""

import argparse
import io
import json
import shutil
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from corridor import distribution, dot, left
from guidance import read, wrap
from replay import solve


def validate(folder, seconds=10.0, gap=1.5):
    root = Path(folder)
    if not np.isfinite([seconds, gap]).all() or seconds <= 0 or gap < 0:
        raise ValueError("Need positive window seconds and a nonnegative guard gap")
    cfg = json.loads((root / "replay.json").read_text(encoding="utf-8"))
    anchors = np.loadtxt(
        root / "anchors.csv", delimiter=",", skiprows=1, ndmin=2, encoding="utf-8-sig"
    )
    if (
        anchors.shape[1] != 5
        or not np.isfinite(anchors).all()
        or not np.isin(anchors[:, 4], [0, 1]).all()
        or np.any(np.diff(anchors[:, 0]) <= 0)
        or np.any(anchors[:, 3] <= 0)
    ):
        raise ValueError("Invalid anchor rows. Sort unique times and check split")
    visual = cfg.get("heading_source", "gps") == "visual"
    bearing = read(root, anchors) if visual else None
    lap_t = np.loadtxt(root / "lap.csv", usecols=0, delimiter=",", skiprows=1, ndmin=1)
    if len(lap_t) < 60 or not np.isfinite(lap_t).all() or np.any(np.diff(lap_t) <= 0):
        raise ValueError("Bad lap clock")
    end = float(lap_t[-1])
    if anchors[0, 0] < 0 or anchors[-1, 0] > end:
        raise ValueError("Observation outside time range")
    permanent = anchors[:, 4] == 1
    pool = ~permanent
    if not np.any(pool):
        raise ValueError("All observations are locked for final testing")
    times = anchors[:, 0]
    # Include the timing endpoint in the last interval, never a new empty fold.
    bins = np.minimum(np.floor(times / seconds), np.ceil(end / seconds) - 1)
    errors = np.full((len(times), 2), np.nan)
    angles = np.full(len(times), np.nan)
    detail = []
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        for name in ["lap.csv", "replay.json"] + (
            ["road.csv"] if cfg.get("road_fit") is not None else []
        ):
            shutil.copyfile(root / name, tmp / name)
        for j in np.unique(bins[pool]):
            start = float(j * seconds)
            finish = min(end, float((j + 1) * seconds))
            test = pool & (bins == j)
            fit = pool & ~test & ((times < start - gap) | (times >= finish + gap))
            use = fit | test
            rec = dict(
                start_s=start,
                end_s=finish,
                n_fit=int(fit.sum()),
                n_score=int(test.sum()),
                n_guarded=int((pool & ~use).sum()),
            )
            detail.append(rec)

            def write(name, data, header):
                sample = data[use].copy()
                sample[:, -1] = test[use]
                np.savetxt(
                    tmp / name, sample, header=header, delimiter=",", comments=""
                )

            write("anchors.csv", anchors, "t,x,y,sigma,test")
            if visual:
                write("bearings.csv", bearing, "t,heading_deg,sigma_deg,test")
            try:
                with redirect_stdout(io.StringIO()):
                    report = solve(tmp)
            except ValueError as exc:
                rec.update(error=str(exc))
                continue
            pred = np.genfromtxt(tmp / "motion.csv", delimiter=",", names=True)
            xy = np.column_stack(
                [np.interp(times[test], pred["t"], pred[k]) for k in ("x", "y")]
            )
            errors[test] = xy - anchors[test, 1:3]
            rec.update(
                position=report["holdout_fit"],
                max_path_to_expected_ratio=report["max_path_to_expected_ratio"],
            )
            if visual:
                angles[test] = wrap(
                    np.interp(times[test], pred["t"], pred["heading"])
                    - bearing[test, 1]
                )
                rec["heading"] = report["orientation"]["holdout"]
            if "road" in report:
                r = report["road"]
                rec.update(
                    min_margin_m=r["min_margin_m"],
                    converged=r["converged"],
                    last_change_m=r["last_change_m"],
                    iterations=r["iterations"],
                )
    ok = pool & np.isfinite(errors).all(axis=1)
    out = dict(
        window_s=seconds,
        gap_s=gap,
        permanent_test_excluded=int(permanent.sum()),
        eligible=int(pool.sum()),
        scored=int(ok.sum()),
        failed_windows=sum("error" in x for x in detail),
        windows=detail,
    )
    if ok.any():
        delta = errors[ok]
        distances = np.linalg.norm(delta, axis=1)
        out["position"] = distribution(distances)
        out["worst_s"] = float(times[ok][distances.argmax()])
        if visual:
            h = np.deg2rad(bearing[ok, 1])
            along = np.c_[np.cos(h), np.sin(h)]
            out["along_reference_body"] = distribution(dot(delta, along))
            out["across_reference_body"] = distribution(dot(delta, left(along)))
            out["heading_p95_deg"] = float(np.percentile(np.abs(angles[ok]), 95))
    out["passed_computation"] = bool(
        np.array_equal(pool, ok) and all(w.get("converged", True) for w in detail)
    )
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--seconds", type=float, default=10.0)
    cli.add_argument("--gap", type=float, default=1.5)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    data = validate(args.folder, args.seconds, args.gap)
    dest = args.out or args.folder / "windows.json"
    with dest.open("x", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2, allow_nan=False)
        fp.write("\n")
    print(json.dumps({k: v for k, v in data.items() if k != "windows"}, indent=2))
    if not data["passed_computation"]:
        raise SystemExit("Check skipped or unconverged folds in " + str(dest))
