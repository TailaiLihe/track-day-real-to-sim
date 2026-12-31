#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Fit a centered pinhole camera to manually paired landmarks. No scene or image I/O."""

import argparse
import csv
import json
import math
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise SystemExit("This optional tool needs NumPy and OpenCV (opencv-python-headless).") from exc


UNITS = {"mm": 0.001, "cm": 0.01, "m": 1.0}
FIELDS = ["id", "role", "visible", "x", "y", "z", "u", "v"]


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError("Expected a finite, positive number")
    return number


def read_table(args):
    groups = {"fit": [], "holdout": []}
    ids, points, hidden = set(), set(), []
    with args.csv.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError("Expected CSV header " + ",".join(FIELDS))
        for row in reader:
            if not row:
                continue
            prefix = f"CSV line {reader.line_num} "
            if len(row) != len(FIELDS):
                raise ValueError(prefix + "needs eight fields")
            label, role, visible, *coords = (field.strip() for field in row)
            if not label or label in ids or role not in groups or visible not in ("0", "1"):
                raise ValueError(prefix + "check unique id, role (fit/holdout), visibility (0/1)")
            ids.add(label)
            if visible == "0":
                hidden.append(label)
                continue
            values = tuple(float(s) for s in coords)
            if not all(map(math.isfinite, values)):
                raise ValueError(prefix + "nonfinite coordinates")
            xyz, uv = values[:3], values[3:]
            if xyz in points:
                raise ValueError(prefix + "a 3D landmark cannot be reused")
            points.add(xyz)
            if not (0 <= uv[0] < args.width and 0 <= uv[1] < args.height):
                raise ValueError(prefix + "visible pixel outside image")
            groups[role].append((label, xyz, uv))
    if len(groups["fit"]) < 6 or not groups["holdout"]:
        raise ValueError("Need six or more visible fit points and a separate visible holdout")
    data = {}
    for role, rows in groups.items():
        labels, xyz, uv = zip(*rows)
        data[role] = (labels, np.array(xyz) * UNITS[args.unit], np.array(uv))
    return data, hidden


def check_scale(fit, check):
    if not check:
        return None
    a, b, target, tolerance = check
    labels, xyz, _ = fit
    if a not in labels or b not in labels or a == b:
        raise ValueError("Scale check requires two different visible fit IDs")
    target, tolerance = positive(target), positive(tolerance)
    actual = float(np.linalg.norm(xyz[labels.index(a)] - xyz[labels.index(b)])) * 1000
    if abs(actual - target) > tolerance:
        raise ValueError(f"Scale check failed. Got {actual:.6g} mm. Check --unit and landmarks")
    return dict(ids=[a, b], known_mm=target, tolerance_mm=tolerance, modeled_mm=actual)


def camera_pose(xyz, uv, K):
    # Normalize around the fit centroid, then undo the similarity for Blender.
    origin = xyz.mean(axis=0)
    centered = xyz - origin
    scale = float(np.max(np.linalg.norm(centered, axis=1)))
    obj = centered / scale
    ok, r, t = cv2.solvePnP(obj, uv, K, None, flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        raise ValueError("PnP failed")
    R = cv2.Rodrigues(r)[0]    # World to OpenCV
    center = origin - scale * (R.T @ t).ravel()
    matrix = np.eye(4)
    matrix[:3, :3] = R.T @ np.diag([1., -1., -1.])
    matrix[:3, 3] = center
    if not np.isfinite(matrix).all() or abs(np.linalg.det(matrix[:3, :3]) - 1) > 1e-6:
        raise ValueError("Invalid camera transform")
    return matrix


def errors(group, matrix, K):
    labels, xyz, uv = group
    # Reproject through Blender's local camera convention, X right, Y up, -Z forward.
    local = (xyz - matrix[:3, 3]) @ matrix[:3, :3]
    depth = -local[:, 2]
    if not (depth > 0).all():
        raise ValueError("Point behind camera or on its plane")
    projected = K[:2, 2] + local[:, :2] * [K[0, 0], -K[1, 1]] / depth[:, None]
    residual = np.linalg.norm(projected - uv, axis=1)
    rms = float(np.sqrt(np.mean(residual ** 2)))
    if not math.isfinite(rms):
        raise ValueError("Invalid projection")
    return {
        "n": len(labels), "rmse_px": rms, "median_px": float(np.median(residual)),
        "max_px": float(residual.max()),
        "points": [dict(id=label, uv_px=p.tolist(), predicted_px=q.tolist(), error_px=float(e))
                   for label, p, q, e in zip(labels, uv, projected, residual)],
    }


def fit_report(args):
    if min(args.width, args.height) <= 0:
        raise ValueError("Width and height must be positive")
    if len(args.lens) > 32 or len(set(args.lens)) != len(args.lens):
        raise ValueError("Pass 1 to 32 distinct focal lengths in mm")
    groups, hidden = read_table(args)
    scale_check = check_scale(groups["fit"], args.check_mm)
    _, xyz, uv = groups["fit"]
    for points, dim in [(xyz, 3), (uv, 2)]:
        if np.linalg.matrix_rank(points - points.mean(axis=0)) < dim:
            raise ValueError("Degenerate fit. Need noncoplanar 3D and noncollinear 2D points")
    sv = np.linalg.svd(xyz - xyz.mean(axis=0), compute_uv=False)
    candidates, rejected = [], []
    for lens in args.lens:
        f = args.width * lens / args.sensor
        K = np.array([[f, 0, args.width / 2], [0, f, args.height / 2], [0, 0, 1]])
        try:
            matrix = camera_pose(xyz, uv, K)
            fit = errors(groups["fit"], matrix, K)
        except (cv2.error, ValueError) as exc:
            rejected.append(dict(lens_mm=lens, reason="PnP failed" if isinstance(exc, cv2.error) else str(exc)))
            continue
        candidates.append((lens, K, matrix, fit))
    if not candidates:
        raise ValueError("No valid fit with all fit points in front of the camera")
    candidates.sort(key=lambda candidate: candidate[3]["rmse_px"])
    lens, K, matrix, fit = candidates[0]
    # No holdout score before this point. Never promote the next lens on holdout failure.
    try:
        holdout = errors(groups["holdout"], matrix, K)
    except ValueError as exc:
        raise ValueError(f"Selected {lens:g} mm fit failed holdout check. {exc}") from exc
    return {
        "camera": {
            "matrix_world": matrix.tolist(), "lens_mm": lens, "sensor_width_mm": args.sensor,
            "sensor_fit": "HORIZONTAL", "width": args.width, "height": args.height,
            "pixel_aspect": [1, 1], "shift_xy": [0, 0], "K_px": K.tolist(),
        },
        "convention": "Camera-to-world rows, 1 BU = 1 m. Camera +X right, +Y up, -Z forward. "
                      "Undistorted image, origin at upper-left outer edge, pixel centers offset 0.5.",
        "input_unit": args.unit, "scale_check": scale_check,
        "fit_3d_min_max_singular_ratio": float(sv[-1] / sv[0]),
        "candidate_rule": "Minimum fit RMSE only. A single view cannot establish scale. "
                          "Similar scores may not identify a unique lens or pose.",
        "candidates": [dict(lens_mm=l, fit_rmse_px=s["rmse_px"]) for l, _, _, s in candidates],
        "rejected": rejected, "excluded": hidden, "fit": fit, "holdout": holdout,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--width", type=int, required=True, help="Image width in px")
    parser.add_argument("--height", type=int, required=True, help="Image height in px")
    parser.add_argument("--unit", choices=UNITS, required=True, help="World-space CSV coordinate unit")
    parser.add_argument("--sensor", type=positive, required=True, help="Horizontal sensor width in mm")
    parser.add_argument("--lens", type=positive, nargs="+", required=True, help="Candidate focal lengths in mm")
    parser.add_argument("--check-mm", nargs=4, metavar=("A", "B", "LENGTH", "TOL"),
                        help="Optional known fit-point separation and absolute tolerance, both mm")
    parser.add_argument("--out", type=Path, help="New JSON file. Default prints to stdout")
    args = parser.parse_args()
    try:
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            text = json.dumps(fit_report(args), allow_nan=False, indent=2, ensure_ascii=False)
        if args.out:
            with args.out.open("x", encoding="utf-8") as stream:
                stream.write(text + "\n")
        else:
            print(text)
    except (OSError, ValueError, OverflowError, FloatingPointError, csv.Error, np.linalg.LinAlgError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
