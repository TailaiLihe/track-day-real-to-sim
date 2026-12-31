#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Solve one calibrated camera from marked pixels and local 3D points in metres.

Use an undistorted, square-pixel frame. The top left pixel centre is (0, 0).
Only fit rows enter PnP. Check rows are held out even during refinement.
"""

import argparse
import csv
import json
import math
from pathlib import Path
import sys

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None


FIELDS = ("id", "role", "x_m", "y_m", "z_m", "u_px", "v_px")
RESIDUALS = FIELDS + ("use", "pred_u_px", "pred_v_px", "du_px", "dv_px", "error_px", "depth_m")
DEMO_SIZE = (1920, 1080)
DEMO_K = (1280.0, 1280.0, 943.5, 527.5)


def synthetic():
    """Independent pinhole construction, camera at (2, -3, 1.6) facing north."""
    points = [
        ("A", -3, 5, 0), ("B", 7, 6, 0.1), ("C", -4, 8, 4.6),
        ("D", 8, 10, 5.8), ("E", -6, 15, 0.2), ("F", 10, 19, 2.1),
        ("G", -5, 23, 6.2), ("H", 11, 29, 0.4), ("I", -9, 38, 1.2),
        ("J", 13, 42, 7.5), ("K", -1, 55, 0.6), ("L", 7, 62, 3.2),
        ("M", 4, 15, 1), ("P1", 6, 4, 0), ("P2", -7, 16, 5), ("P3", 9, 47, 2),
    ]
    # M is a deliberate bad match. Independent checks miss by 0.5, 1.25, 2.5 px.
    offsets = {"M": (80, 60), "P1": (0.3, -0.4), "P2": (-0.75, 1), "P3": (2, 1.5)}
    rows = []
    for key, x, y, z in points:
        du, dv = offsets.get(key, (0, 0))
        u = 943.5 + 1280 * (x - 2) / (y + 3) + du
        v = 527.5 + 1280 * (1.6 - z) / (y + 3) + dv
        role = "check" if key.startswith("P") else "fit"
        rows.append(dict(zip(FIELDS, (key, role, x, y, z, u, v))))
    return rows


def read_controls(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = [s.strip() for s in next(reader, [])]
        if sorted(header) != sorted(FIELDS):
            raise ValueError("Expected CSV columns " + ",".join(FIELDS))
        rows = []
        for cells in reader:
            if not cells:
                continue
            if len(cells) != len(header):
                raise ValueError(f"Wrong field count on line {reader.line_num}")
            row = dict(zip(header, (v.strip() for v in cells)))
            for k in FIELDS[2:]:
                row[k] = float(row[k])
            rows.append(row)
        return rows


def observations(rows, size):
    ids, positions, pixels = set(), set(), set()
    for row in rows:
        key = row["id"]
        xyz = tuple(row[k] for k in FIELDS[2:5])
        uv = (row["u_px"], row["v_px"])
        if not key or key in ids or xyz in positions or uv in pixels:
            raise ValueError(f"Missing id or repeated id, position or pixel at {key!r}")
        if row["role"] not in ("fit", "check"):
            raise ValueError(f"Expected fit or check for {key}")
        if not all(map(math.isfinite, xyz + uv)):
            raise ValueError(f"Non-finite coordinate for {key}")
        if not all(0 <= q <= dim - 1 for q, dim in zip(uv, size)):
            raise ValueError(f"Pixel outside the undistorted frame for {key}")
        ids.add(key)
        positions.add(xyz)
        pixels.add(uv)
    fit = np.array([r["role"] == "fit" for r in rows], dtype=bool)
    if fit.sum() < 6 or fit.all():
        raise ValueError("Need at least six fit points and one independent check point")
    xyz = np.array([[r[k] for k in FIELDS[2:5]] for r in rows], dtype=float)
    uv = np.array([[r[k] for k in FIELDS[5:]] for r in rows], dtype=float)
    return xyz, uv, np.flatnonzero(fit), np.flatnonzero(~fit)


def check_spread(xyz, uv, size):
    """Conservative workshop cutoffs applied before RANSAC and to its survivors."""
    if len(xyz) < 6:
        raise ValueError("Fewer than six fit inliers. Recheck intrinsics and correspondences")
    spatial = np.linalg.svd(xyz - xyz.mean(axis=0), compute_uv=False)
    image = np.linalg.svd((uv - uv.mean(axis=0)) / size, compute_uv=False)
    if spatial[0] <= 0 or spatial[-1] < 0.001 * spatial[0]:
        raise ValueError("Coplanar or nearly coplanar fit points. Include elevated landmarks")
    if image[-1] / math.sqrt(len(uv)) < 0.02:
        raise ValueError("Insufficient image spread. Include points away from the line or cluster")


def camera_parameters(size, intrinsics, sensor):
    w, h = size
    fx, fy, cx, cy = intrinsics
    if not all(4 <= dim <= 65536 for dim in size):
        raise ValueError("Expected image dimensions between 4 and 65536 pixels")
    if not all(map(math.isfinite, (*intrinsics, sensor))) or fx <= 0 or fx != fy:
        raise ValueError("Use a finite calibration for square pixels with fx = fy > 0")
    lens = fx * sensor / w
    if not all(1 <= value <= np.finfo(np.float32).max for value in (lens, sensor)):
        raise ValueError("Blender needs a lens and sensor width of at least 1 mm within float range")
    # Blender uses the frame boundary. Convert from pixel centres, including
    # the half-pixel offset. Horizontal sensor fit uses W for BOTH shifts.
    camera = dict(sensor_fit="HORIZONTAL", sensor_width=sensor, lens=lens,
                  shift_x=((w - 1) / 2 - cx) / w, shift_y=(cy - (h - 1) / 2) / w)
    return np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=float), camera


def metrics(rows, indices, errors):
    values = np.sort(errors[indices])
    n = len(indices)
    worst = indices[errors[indices].argmax()]
    return dict(n=n, rmse_px=float(np.sqrt(np.mean(values ** 2))),
                median_px=float(np.median(values)), p95_px=float(values[math.ceil(.95 * n) - 1]),
                max_px=float(values[-1]), worst_id=rows[worst]["id"])


def solve(rows, args):
    for value in (args.ransac_px, args.max_check_px):
        if value is not None and not (math.isfinite(value) and value > 0):
            raise ValueError("Error limits must be finite and positive")
    k, camera = camera_parameters(args.size, args.intrinsics, args.sensor_width_mm)
    xyz, uv, fit, check = observations(rows, args.size)
    check_spread(xyz[fit], uv[fit], args.size)
    # Centre using fit only. OpenCV RANSAC may use single precision internally.
    origin = xyz[fit].mean(axis=0)
    local = xyz - origin
    cv2.setRNGSeed(42)
    ok, r, t, indices = cv2.solvePnPRansac(
        local[fit], uv[fit], k, None, iterationsCount=2000, confidence=0.999,
        reprojectionError=args.ransac_px, flags=cv2.SOLVEPNP_EPNP)
    if not ok or indices is None:
        raise ValueError("PnP failed. Check camera calibration, axes and point pairs")
    inliers = fit[indices.ravel()]
    while True:
        check_spread(xyz[inliers], uv[inliers], args.size)
        r, t = cv2.solvePnPRefineLM(local[inliers], uv[inliers], k, None, r, t)
        rot = cv2.Rodrigues(r)[0]
        view = local @ rot.T + t.ravel()
        if not np.isfinite(view).all() or np.any(view[:, 2] <= 0):
            raise ValueError("Invalid depth. All marked points must be in front of the camera")
        pred = view[:, :2] / view[:, 2:3] * k[0, 0] + k[:2, 2]
        delta = pred - uv
        errors = np.hypot(delta[:, 0], delta[:, 1])
        keep = errors[inliers] <= args.ransac_px
        if keep.all():
            break
        inliers = inliers[keep]

    # Invert the world-to-camera transform. OpenCV looks down +Z with +Y down.
    matrix = np.eye(4)
    matrix[:3, :3] = rot.T @ np.diag([1, -1, -1])
    matrix[:3, 3] = origin - rot.T @ t.ravel()
    labels = ["rejected"] * len(rows)
    for i in inliers:
        labels[i] = "inlier"
    for i in check:
        labels[i] = "held_out"
    residuals = [dict(row, use=labels[i], pred_u_px=pred[i, 0], pred_v_px=pred[i, 1],
                      du_px=delta[i, 0], dv_px=delta[i, 1], error_px=errors[i], depth_m=view[i, 2])
                 for i, row in enumerate(rows)]
    warnings = []
    if len(check) < 3:
        warnings.append("Fewer than three holdouts. Check near and far landmarks on both sides")
    if len(inliers) < 10:
        warnings.append("Few inliers. Confirm this pose with additional landmarks")
    if len(inliers) < len(fit):
        warnings.append("Rejected fit points. Inspect their IDs and residuals before using the pose")
    limit = args.max_check_px
    status = "unrated" if limit is None else ("pass" if errors[check].max() <= limit else "fail")
    report = dict(
        format="blender-camera-pnp/v1", source="synthetic_demo" if args.mode == "demo" else "csv",
        size_px=args.size, K_px=k.tolist(), camera=camera, matrix_world=matrix.tolist(),
        ransac_px=args.ransac_px, max_check_px=limit, status=status,
        fit=metrics(rows, fit, errors), inliers=metrics(rows, inliers, errors),
        check=metrics(rows, check, errors), warnings=warnings,
        rejected_fit_ids=[rows[i]["id"] for i in fit if labels[i] == "rejected"])
    return report, residuals


def write_csv(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    demo = modes.add_parser("demo", help="Create and solve a synthetic example")
    demo.set_defaults(size=DEMO_SIZE, intrinsics=DEMO_K, sensor_width_mm=36.0,
                      ransac_px=3.0, max_check_px=3.0)
    fit = modes.add_parser("fit", help="Solve one undistorted frame")
    for mode in (demo, fit):
        mode.add_argument("--out-dir", type=Path, required=True, help="New directory only")
    fit.add_argument("controls", type=Path, help="CSV " + ",".join(FIELDS))
    fit.add_argument("--size", nargs=2, type=int, required=True, metavar=("W", "H"))
    fit.add_argument("--intrinsics", nargs=4, type=float, required=True, metavar=("FX", "FY", "CX", "CY"))
    fit.add_argument("--sensor-width-mm", type=float, default=36.0, help="Virtual sensor width (default 36)")
    fit.add_argument("--ransac-px", type=float, default=3.0, help="Fit inlier cutoff (default 3)")
    fit.add_argument("--max-check-px", type=float, help="Exit 3 if any held-out error exceeds this")
    args = parser.parse_args()
    if not hasattr(cv2, "solvePnPRefineLM"):
        parser.error("Requires NumPy and OpenCV with solvePnPRefineLM (opencv-python-headless)")
    try:
        rows = synthetic() if args.mode == "demo" else read_controls(args.controls)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            report, residuals = solve(rows, args)
        payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
        args.out_dir.mkdir(parents=True)
        if args.mode == "demo":
            write_csv(args.out_dir / "controls.csv", FIELDS, rows)
        write_csv(args.out_dir / "residuals.csv", RESIDUALS, residuals)
        with (args.out_dir / "pose.json").open("x", encoding="utf-8") as stream:
            stream.write(payload + "\n")
        print(payload)
        if report["status"] == "fail":
            print("Holdout limit exceeded. Inspect residuals.csv", file=sys.stderr)
            return 3
    except (ArithmeticError, ValueError, OSError, csv.Error, cv2.error, np.linalg.LinAlgError) as err:
        parser.error(str(err))
    return 0


if __name__ == "__main__":
    sys.exit(main())
