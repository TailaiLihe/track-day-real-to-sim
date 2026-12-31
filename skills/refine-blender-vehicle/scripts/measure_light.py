#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Compare median display grays in matching rectangular regions of RGB16 PNGs."""

import argparse
import csv
from pathlib import Path
import sys

try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise SystemExit("Install numpy and opencv-python-headless in this Python environment.") from exc


CASE = Path(__file__).resolve().parents[1] / "assets" / "case"
EXAMPLES = [CASE / f"sun-{key}.png" for key in ("front", "side", "clean")]
REGIONS = [
    ("lip", 827, 394, 883, 405),
    ("nose", 865, 366, 900, 382),
    ("bumper", 725, 409, 778, 419),
    ("door", 436, 364, 456, 392),
    ("rim", 544, 397, 567, 472),
    ("winglet", 582, 490, 597, 509),
]


def read_png(path, expected):
    data = path.read_bytes()
    # Check IHDR as well as the decoded pixels. OpenCV can expand other formats.
    if not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") or data[24:26] != b"\x10\x02":
        raise ValueError(f"{path.name} must be a 16-bit-per-channel RGB PNG")
    bgr = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if bgr is None or bgr.dtype != np.uint16 or bgr.ndim != 3 or bgr.shape[2] != 3:
        raise ValueError(f"Cannot decode {path.name} as 16-bit RGB without alpha")
    h, w = bgr.shape[:2]
    if expected and (w, h) != expected:
        raise ValueError(f"{path.name} is {w}×{h}. Expected {expected[0]}×{expected[1]}")
    return bgr


def median_gray(bgr, region):
    name, *coords = region
    x0, y0, x1, y1 = map(int, coords)
    h, w = bgr.shape[:2]
    if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
        raise ValueError(f"{name} must be a nonempty rectangle within {w}×{h}")
    crop = bgr[y0:y1, x0:x1]
    gray = np.zeros(crop.shape[:2], dtype=np.float32)
    # Round once per RGB multiply-add, independent of CPU/BLAS contraction.
    for index, weight in zip((2, 1, 0), (0.299, 0.587, 0.114)):
        channel = crop[:, :, index].astype(np.float32) / 257
        gray += channel.astype(np.float64) * np.float32(weight)
    return f"{np.median(gray):.5f}"


def main():
    parser = argparse.ArgumentParser(description="Print median display gray as CSV for matched regions of RGB16 PNGs.")
    parser.add_argument("images", type=Path, nargs="*", metavar="PNG", help="Defaults to the three bundled test frames")
    parser.add_argument("--roi", nargs=5, action="append", metavar=("NAME", "X0", "Y0", "X1", "Y1"),
                        help="Replace default regions. Repeat as needed. Include top left and exclude bottom right")
    args = parser.parse_args()
    images = args.images or EXAMPLES
    regions = args.roi or REGIONS
    if len({r[0] for r in regions}) != len(regions) or any(not r[0].strip() for r in regions):
        parser.error("Region names must be unique and nonempty")
    size = None if args.roi else (1280, 720)
    columns = []
    try:
        for path in images:
            bgr = read_png(path, size)
            size = (bgr.shape[1], bgr.shape[0])
            columns.append([median_gray(bgr, region) for region in regions])
    except (OSError, ValueError, cv2.error) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["roi", *(p.name for p in images)])
    writer.writerows(zip((r[0] for r in regions), *columns))


if __name__ == "__main__":
    main()
