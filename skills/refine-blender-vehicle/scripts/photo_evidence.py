#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Compare manually observed, same-feature pixel spans. No image access or uploads."""

import argparse
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path


COLUMNS = ("photo part view role stage clarity visibility width_px height_px "
           "span_px target_px scale ruler_px ruler_mm").split()
ROLES = {"fit": "Fit", "check": "Holdout", "context": "Context", "need": "Planned"}
TAGS = {
    "stage": {"same": "", "other": "other build or configuration", "unknown": "unverified version"},
    "clarity": {"sharp": "", "soft": "soft edge", "blur": "defocus or motion blur"},
    "visibility": {"full": "", "partial": "partially occluded", "hidden": "hidden"},
    "scale": {"local": "", "other": "incompatible ruler", "none": "no ruler"},
}


def number(row, key):
    try:
        v = float(row[key])
    except ValueError:
        raise ValueError(f"{key} must be numeric") from None
    if not math.isfinite(v) or v <= 0:
        raise ValueError(f"{key} must be finite and positive")
    if key in ("width_px", "height_px", "target_px") and not v.is_integer():
        raise ValueError(f"{key} must be a positive integer")
    return v


def parse(row, sources):
    """Normalize one observation, withholding unreliable numbers from the report."""
    if not row["part"] or not row["view"] or row["role"] not in ROLES:
        raise ValueError("Supply part, view and role (fit / check / context / need)")
    if any(not s.isprintable() for s in row.values()):
        raise ValueError("Remove control characters from cells")
    if row["target_px"]:
        row["target_px"] = number(row, "target_px")
    if row["role"] == "need":
        if any(v for k, v in row.items() if k not in ("role", "part", "view", "target_px")):
            raise ValueError("A need row accepts only part, view, role and optional target_px")
        return
    photo = row["photo"].casefold()
    if not photo:
        raise ValueError("Missing original photo ID")
    for key, values in TAGS.items():
        if row[key] not in values:
            raise ValueError(f"{key} accepts only {' / '.join(values)}")
    dims = tuple(number(row, k) for k in ("width_px", "height_px"))
    held_out = row["role"] == "check"
    if sources.setdefault(photo, (held_out, dims)) != (held_out, dims):
        raise ValueError("Keep each original in either holdout or development with consistent dimensions")
    diagonal = math.hypot(*dims)
    row["issues"] = [TAGS[k][row[k]] for k in ("stage", "clarity", "visibility")
                     if TAGS[k][row[k]]]
    if row["visibility"] == "full":
        row["span_px"] = number(row, "span_px")
        if row["span_px"] > diagonal:
            raise ValueError("Feature span exceeds the image diagonal")
    elif row["span_px"]:
        raise ValueError("Leave span_px empty for incomplete features")
    if row["scale"] == "none" and (row["ruler_px"] or row["ruler_mm"]):
        raise ValueError("Clear ruler values when scale is none")
    if row["scale"] == "local" or row["ruler_px"] or row["ruler_mm"]:
        px, mm = number(row, "ruler_px"), number(row, "ruler_mm")
        if px > diagonal or not 0 < px / mm < math.inf:
            raise ValueError("Ruler exceeds the diagonal or has an invalid scale")
        if row["scale"] == "local" and not row["issues"] and row["role"] != "context":
            row["density"] = px / mm


def read_table(path):
    groups, targets, sources, keys = defaultdict(list), {}, {}, set()
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, strict=True)
        columns = [k.strip() for k in next(reader, [])]
        if sorted(columns) != sorted(COLUMNS):
            raise ValueError("Check the template header " + ",".join(COLUMNS))
        for cells in reader:
            if not any(s.strip() for s in cells):
                continue
            try:
                if len(cells) != len(columns):
                    raise ValueError("Column count differs from header")
                row = dict(zip(columns, (v.strip() for v in cells)))
                parse(row, sources)
                pair = (row["part"], row["view"])
                key = (*pair, row["photo"].casefold())
                if key in keys:
                    raise ValueError("Duplicate photo, feature and view")
                keys.add(key)
                goal = row["target_px"]
                if goal and targets.setdefault(pair, goal) != goal:
                    raise ValueError("Target span must match for a given feature and view")
                groups[pair].append(row)
            except ValueError as exc:
                raise ValueError(f"Line {reader.line_num} · {exc}") from None
    if not groups:
        raise ValueError("No photo or planned shot rows found")
    for pair, rows in groups.items():
        if pair not in targets:
            continue
        for row in rows:
            if row.get("span_px") and not 0 < row["span_px"] / targets[pair] < math.inf:
                raise ValueError("Invalid span ratio. Check inputs")
    return groups, targets


def report(groups, targets, require_scale):
    lines = ["Reference photos  /  Tailai Lihe", "Matched-view span ratios indicate pixel coverage only. Keep holdouts for validation."]
    requests, checks, fits = [], defaultdict(set), defaultdict(set)
    parts = set()
    for (part, view), rows in groups.items():
        title = f"{part} · {view}"
        goal = targets.get((part, view))
        lines.append(f"\n[{title}] " + (f"Target {goal:g} px" if goal else "Target unspecified"))
        good = []
        for r in rows:
            role = r["role"]
            if role == "need":
                continue
            prefix = f"  {r['photo']} · {ROLES[role]}"
            if r["issues"] or role == "context":
                detail = ", ".join(r["issues"] or ["context only"])
                lines.append(f"{prefix} · {detail}, excluded from fit and holdout coverage")
                continue
            px = r["span_px"]
            text = f"{prefix} · span {px:g} px"
            if goal:
                text += f" · {px / goal:.2f}× target"
            if "density" in r:
                text += f" · about {r['density']:.3g} px/mm locally"
            else:
                text += " · " + TAGS["scale"][r["scale"]] + ", projection only"
            lines.append(text)
            if role == "check":
                checks[part].add(view)
            else:
                fits[part].add(view)
                good.append(r)
        if not any(r["role"] in ("need", "fit") for r in rows):
            continue
        parts.add(part)
        missing_scale = require_scale and not any("density" in r for r in good)
        if not good:
            note = ", with a local coplanar ruler aligned to the feature" if missing_scale else ""
            requests.append(f"{title} · Add a sharp unobstructed close-up of this build with both ends and nearby fixed points" + note)
        else:
            best = max(good, key=lambda r: r["span_px"])
            lines.append(f"  {best['photo']} has the greatest native span among fit candidates")
            if goal and best["span_px"] < goal:
                note = ", with a local coplanar ruler aligned to the feature" if missing_scale else ""
                requests.append(f"{title} · Move closer or zoom optically for a span near {goal:g} px" + note)
            elif missing_scale:
                requests.append(f"{title} · Include an adjacent known length in the same plane and direction")
    for part in sorted({name for name, _ in groups} - parts):
        requests.append(f"{part} · Only context or holdout views available. Add a sharp original for fitting")
    for part, views in fits.items():
        if not checks[part] - views:
            requests.append(f"{part} · Reserve a sharp original from another angle for validation")
    lines.append("\nSuggested shots")
    lines.extend(f"  {i}. {s}" for i, s in enumerate(requests, 1))
    if not requests:
        lines.append("  No extra shots flagged for registered fit or planned views. Verify views, boundaries and build manually.")
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description="Prioritize reference photos and reshoots by manually annotated native pixel spans")
    cli.add_argument("csv", type=Path, help="UTF-8 photo inventory")
    cli.add_argument("--part", action="append", metavar="NAME", help="Report only this exact part. Repeat as needed")
    cli.add_argument("--require-scale", action="store_true", help="Flag missing local rulers in fit views")
    cli.add_argument("--out", type=Path, help="New UTF-8 text file. Defaults to the terminal")
    args = cli.parse_args()
    try:
        groups, targets = read_table(args.csv)
        if args.part:
            wanted = set(args.part)
            missing = wanted - {part for part, _ in groups}
            if missing:
                cli.error("Missing part · " + ", ".join(sorted(missing)))
            groups = {k: v for k, v in groups.items() if k[0] in wanted}
        text = report(groups, targets, args.require_scale)
        if args.out:
            with args.out.open("x", encoding="utf-8") as dst:
                dst.write(text)
        else:
            sys.stdout.write(text)
    except FileExistsError:
        cli.error("Output exists. Choose a different filename")
    except (OSError, ValueError, csv.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
