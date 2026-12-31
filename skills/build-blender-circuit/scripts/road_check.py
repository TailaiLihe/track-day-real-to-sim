#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Compare local bright flecks and grayscale distributions in two matched asphalt views without modifying them. See references/asphalt.md."""

import argparse
import json
from pathlib import Path


SAMPLE = Path(__file__).resolve().parents[1] / "assets" / "case"
SAMPLE_ROI = (219, 123, 1569, 709)
SIGMA_PX = 2.1
THRESHOLD = 8


def read_gray(name):
    try:
        import cv2
    except ImportError as error:
        raise ValueError("Install NumPy and OpenCV with numpy and opencv-python-headless") from error

    if "://" in str(name) or str(name).startswith(("//", "\\")):
        raise ValueError("Only local images are supported")
    path = Path(name).expanduser()
    if not path.is_file():
        raise ValueError("Image file does not exist")
    #  Use the original 8-bit grayscale decode for the case. Keep external bit depth to detect accidental linear data.
    mode = cv2.IMREAD_GRAYSCALE
    if path.suffix.lower() not in (".webp", ".jpg", ".jpeg"):
        mode |= cv2.IMREAD_ANYDEPTH
    try:
        gray = cv2.imread(str(path), mode)
    except cv2.error as error:
        raise ValueError("OpenCV could not decode this image") from error
    if gray is None or gray.ndim != 2 or gray.dtype.name != "uint8":
        raise ValueError("Use an 8-bit display image readable by OpenCV. Check WebP support and file bit depth")
    return gray.astype("f")


def measure(gray, roi):
    import cv2
    import numpy as np

    x, y, width, height = roi
    #  Include neighbors outside the region in the blur. Use signed floating-point differences.
    smooth = cv2.GaussianBlur(gray, (0, 0), SIGMA_PX)
    region = np.s_[y:y + height, x:x + width]
    local = gray[region]
    bright = int(np.count_nonzero(local - smooth[region] > THRESHOLD))
    return {
        "bright_pct": round(100 * bright / local.size, 3),
        "bright_pixels": bright,
        "gray_p10_p50_p90": np.percentile(local, [10, 50, 90]).round(3).tolist(),
    }


def compare(paths, roi=None):
    if len(paths) not in (0, 2):
        raise ValueError("Supply both before and after images or omit both to run the example")
    if not paths:
        paths = [SAMPLE / f"asphalt-{variant}.webp" for variant in ("old", "new")]
        if roi is None:
            roi = SAMPLE_ROI
    old, new = map(read_gray, paths)
    if old.shape != new.shape:
        raise ValueError("Images must have the same dimensions. This tool does not scale or register them")
    h, w = old.shape
    x, y, width, height = (0, 0, w, h) if roi is None else roi
    if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > w or y + height > h:
        raise ValueError(f"Empty or out-of-bounds region for a {w} × {h} image. Supply top-left X Y and width height")
    region = (x, y, width, height)
    return {
        "roi_xywh": list(region), "pixels": width * height,
        "sigma_px": SIGMA_PX, "threshold_8bit": THRESHOLD,
        "old": measure(old, region), "new": measure(new, region),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="*", metavar="IMAGE", help="Local before and after images. Defaults to the Laguna example")
    parser.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                        help="Zero-based region. Defaults to the example crop or your entire image")
    args = parser.parse_args(argv)
    try:
        result = compare(args.images, args.roi)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
