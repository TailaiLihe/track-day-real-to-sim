#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Fit, audit and reuse a 2D direct similarity. Project to metres BEFORE use.

Only the labels and matched points are read. No CRS conversion or height fit.
This script never overwrites a file or reuses an output directory.
"""

import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import sys


FORMAT = "grid-similarity-2d/v1"
CONTROLS = ("id", "role", "x", "y", "e_m", "n_m")
SOURCE = ("id", "x", "y")
LOCAL = ("id", "local_x_m", "local_y_m")
RESULT = SOURCE + LOCAL[1:] + CONTROLS[4:]
RESIDUALS = CONTROLS + ("pred_e_m", "pred_n_m", "de_m", "dn_m", "error_m")


def finite(value, name):
    try:
        if isinstance(value, bool):
            raise ValueError
        value = float(value)
        if math.isfinite(value):
            return value
    except (ValueError, TypeError, OverflowError):
        pass
    raise ValueError(f"Expected a finite number for {name}")


def read_table(path, fields, allow_result=False):
    """Require exact, unique headings. A repeated coordinate is OK on a lap."""
    rows, seen = [], set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        header = [v.strip() for v in next(reader, [])]
        if allow_result and sorted(header) == sorted(RESULT):
            fields = RESULT
        if sorted(header) != sorted(fields):
            raise ValueError("Expected CSV columns " + ",".join(fields))
        for cells in reader:
            line = reader.line_num
            if not cells:
                continue
            if len(cells) != len(fields):
                raise ValueError(f"Wrong field count on line {line}")
            row = dict(zip(header, (v.strip() for v in cells)))
            if not row["id"] or row["id"] in seen:
                raise ValueError(f"Missing or duplicate id on line {line}")
            seen.add(row["id"])
            if "role" in row and row["role"] not in ("fit", "check"):
                raise ValueError(f"Expected fit or check on line {line}")
            for k in fields:
                if k not in ("id", "role"):
                    row[k] = finite(row[k], f"line {line}, {k}")
            rows.append(row)
    if not rows:
        raise ValueError("No data rows")
    return rows


def write_table(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def spread(points):
    """Minor/major RMS spread. Reject effectively collinear correspondences."""
    xx = math.fsum(x * x for x, y in points)
    yy = math.fsum(y * y for x, y in points)
    xy = math.fsum(x * y for x, y in points)
    major = (xx + yy + math.hypot(xx - yy, 2 * xy)) / 2
    det = xx * yy - xy * xy
    if major <= 0 or det <= 0 or not math.isfinite(det):
        raise ValueError("Degenerate fit points or numeric range")
    ratio = math.sqrt(det) / major
    if ratio < 1e-6:
        raise ValueError("Nearly collinear fit points. Include both sides of the track")
    return ratio


def labels(crs, unit):
    if not isinstance(crs, str) or not isinstance(unit, str) or not crs.strip() or not unit.strip():
        raise ValueError("Supply CRS and source-unit labels")
    # A short guardrail only. The standard library cannot validate arbitrary CRSs.
    if crs.upper().replace(" ", "") in {
        "EPSG:4326", "4326", "EPSG:4979", "4979", "CRS84", "OGC:CRS84", "WGS84"
    }:
        raise ValueError("Supply a projected metre grid. This script does not project degrees")


def solve(rows, origin, crs, unit):
    """Least squares over fit only. Local east + i*north = (a+i*b)(x+i*y)+t."""
    labels(crs, unit)
    for pair in (("x", "y"), ("e_m", "n_m")):
        seen = {}
        for r in rows:
            position = tuple(r[k] for k in pair)
            if position in seen:
                raise ValueError(f"Repeated position {seen[position]} and {r['id']}")
            seen[position] = r["id"]
    fit = [r for r in rows if r["role"] == "fit"]
    if len(fit) < 3 or len(fit) == len(rows):
        raise ValueError("Need at least three fit points and one independent check point")
    e0, n0 = (finite(v, "origin") for v in origin)
    src = [complex(r["x"], r["y"]) for r in fit]
    dst = [complex(r["e_m"] - e0, r["n_m"] - n0) for r in fit]

    def total(z):
        return complex(math.fsum(v.real for v in z), math.fsum(v.imag for v in z))

    c, d = total(src) / len(fit), total(dst) / len(fit)
    x, y = [v - c for v in src], [v - d for v in dst]
    ratio = min(spread([(p.real, p.imag) for p in group]) for group in (x, y))
    direct = total([u.conjugate() * v for u, v in zip(x, y)])
    reflected = total([u * v for u, v in zip(x, y)])
    if abs(direct) <= abs(reflected) * (1 + 1e-12):
        raise ValueError("Mirrored or ambiguous fit. Check axis directions and point pairing")
    z = direct / math.fsum(abs(v) ** 2 for v in x)
    t = d - z * c
    if abs(z) <= 0 or not all(map(math.isfinite, (z.real, z.imag, t.real, t.imag))):
        raise ValueError("Invalid transform scale or translation")
    return {
        "format": FORMAT,
        "projected_crs": crs.strip(),
        "source_unit": unit.strip(),
        "origin_e_m": e0, "origin_n_m": n0,
        "a": z.real, "b": z.imag, "tx_m": t.real, "ty_m": t.imag,
        "metres_per_source_unit": abs(z),
        "rotation_deg_ccw_from_east": math.degrees(math.atan2(z.imag, z.real)),
        "fit_spread_ratio": ratio,
    }


def convert(t, row, inverse=False):
    z = complex(t["a"], t["b"])
    offset = complex(t["tx_m"], t["ty_m"])
    if inverse:
        local = complex(row["local_x_m"], row["local_y_m"])
        src = (local - offset) / z
    else:
        src = complex(row["x"], row["y"])
        local = z * src + offset
    coords = (src.real, src.imag, local.real, local.imag,
              local.real + t["origin_e_m"], local.imag + t["origin_n_m"])
    if not all(map(math.isfinite, coords)):
        raise ValueError(f"Numeric overflow on point {row['id']}")
    return dict(zip(RESULT, (row["id"], *coords)))


def audit(t, rows, limit):
    residuals = []
    for r in rows:
        p = convert(t, r)
        de, dn = p["e_m"] - r["e_m"], p["n_m"] - r["n_m"]
        residuals.append(dict(r, pred_e_m=p["e_m"], pred_n_m=p["n_m"],
                              de_m=de, dn_m=dn, error_m=math.hypot(de, dn)))
    warnings = []
    if t["fit_spread_ratio"] < 0.05:
        warnings.append("Narrow fit footprint. Seek points away from this line")
    for role in ("fit", "check"):
        group = [r for r in residuals if r["role"] == role]
        errors = sorted(r["error_m"] for r in group)
        n = len(group)
        t[role] = {
            "n": n,
            "mean_e_m": statistics.fmean(r["de_m"] for r in group),
            "mean_n_m": statistics.fmean(r["dn_m"] for r in group),
            "rmse_m": math.hypot(*errors) / math.sqrt(n),
            "median_m": statistics.median(errors),
            "p95_m": errors[math.ceil(0.95 * n) - 1],
            "max_m": errors[-1],
            "worst_id": max(group, key=lambda r: r["error_m"])["id"],
        }
    if t["check"]["n"] < 3:
        warnings.append("Fewer than three holdouts. Add independent checks across the layout")
    # Eastings can be millions of metres. A mathematically exact threshold
    # must not be rejected because the last binary digit rounded upward.
    eps = 8 * max(math.ulp(r[k]) for r in residuals
                  for k in ("e_m", "n_m", "pred_e_m", "pred_n_m"))
    t["roundoff_m"] = eps
    t["max_error_limit_m"] = limit
    if limit is not None and limit <= eps:
        raise ValueError("Requested limit is below projected coordinate precision")
    t["status"] = "unrated" if limit is None else (
        "pass" if max(t[k]["max_m"] for k in ("fit", "check")) <= limit + eps else "fail")
    t["warnings"] = warnings
    return residuals


def load_transform(path):
    t = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(t, dict) or t.get("format") != FORMAT:
        raise ValueError("Unrecognized transform")
    if t.get("status") not in ("pass", "unrated"):
        raise ValueError("Transform failed its audit or has no status")
    labels(t.get("projected_crs"), t.get("source_unit"))
    for k in ("origin_e_m", "origin_n_m", "a", "b", "tx_m", "ty_m",
              "metres_per_source_unit", "rotation_deg_ccw_from_east"):
        t[k] = finite(t.get(k), k)
    scale = math.hypot(t["a"], t["b"])
    angle = math.degrees(math.atan2(t["b"], t["a"]))
    if (scale <= 0 or not math.isclose(scale, t["metres_per_source_unit"], rel_tol=1e-10)
            or not math.isclose(angle, t["rotation_deg_ccw_from_east"], abs_tol=1e-9)):
        raise ValueError("Inconsistent transform parameters")
    return t


def demo(folder):
    # Synthetic, arbitrary flat exercise with centimetre offsets on holdouts.
    data = [
        ("A", 0, 0, 0, 0), ("B", 180, 10, 0, 0),
        ("C", 160, 110, 0, 0), ("D", 0, 100, 0, 0),
        ("K1", 70, 15, .03, .04), ("K2", 145, 60, -.06, .08),
        ("K3", 30, 85, .04, -.03),
    ]
    rows = []
    for key, x, y, de, dn in data:
        rows.append(dict(id=key, role="check" if key.startswith("K") else "fit",
                         x=x, y=y, e_m=10035 + 1.2*x - .5*y + de,
                         n_m=19988 + .5*x + 1.2*y + dn))
    folder.mkdir()
    write_table(folder / "controls.csv", CONTROLS, rows)
    points = [dict(id=f"P{i}", x=x, y=y) for i, (x, y) in enumerate(
        [(0, 0), (10, 0), (10, 10), (20, 10)])]
    write_table(folder / "points.csv", SOURCE, points)
    print("Synthetic data only. Fit with --origin 10000 20000 --crs FICTIONAL_GRID_M --source-unit unit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    example = modes.add_parser("demo", help="Create a fictitious practice dataset")
    fit = modes.add_parser("fit", help="Fit controls and audit held-out positions")
    apply = modes.add_parser("apply", help="Reuse a transform on ordered points")
    for mode in (example, fit):
        mode.add_argument("--out-dir", type=Path, required=True, help="New directory")
    fit.add_argument("controls", type=Path, help="CSV " + ",".join(CONTROLS))
    fit.add_argument("--origin", nargs=2, metavar=("E", "N"), type=float, required=True)
    fit.add_argument("--crs", required=True, help="Projected metre CRS label, no reprojection")
    fit.add_argument("--source-unit", required=True, help="Label for the input XY unit")
    fit.add_argument("--max-error-m", type=float, help="Reject if any fit or check exceeds this")
    apply.add_argument("transform", type=Path)
    apply.add_argument("points", type=Path, help="CSV id,x,y. Inverse takes id,local_x_m,local_y_m or forward output")
    apply.add_argument("--inverse", action="store_true", help="Local XY metres back to source XY")
    apply.add_argument("--out", type=Path, required=True, help="New CSV")
    args = parser.parse_args()
    try:
        if args.mode == "demo":
            demo(args.out_dir)
        elif args.mode == "fit":
            limit = args.max_error_m
            if limit is not None and finite(limit, "max-error-m") <= 0:
                raise ValueError("max-error-m must be positive")
            rows = read_table(args.controls, CONTROLS)
            transform = solve(rows, args.origin, args.crs, args.source_unit)
            residuals = audit(transform, rows, limit)
            report = json.dumps(transform, ensure_ascii=False, indent=2, allow_nan=False)
            args.out_dir.mkdir()
            write_table(args.out_dir / "residuals.csv", RESIDUALS, residuals)
            with (args.out_dir / "transform.json").open("x", encoding="utf-8") as f:
                f.write(report + "\n")
            print(report)
            if transform["status"] == "fail":
                print("Error limit exceeded. Inspect residuals.csv before refitting", file=sys.stderr)
                return 3
        else:
            t = load_transform(args.transform)
            points = read_table(args.points, LOCAL if args.inverse else SOURCE, allow_result=args.inverse)
            converted = [convert(t, r, args.inverse) for r in points]
            write_table(args.out, RESULT, converted)
            print(f"Converted {len(converted)} points. Audit status {t['status']}")
    except (ArithmeticError, ValueError, OSError, csv.Error) as err:
        parser.error(str(err))
    return 0


if __name__ == "__main__":
    sys.exit(main())
