#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""只读检查同机位两张柏油图的局部亮粒与灰度分布。见 references/asphalt.md。"""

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
        raise ValueError("需要 NumPy 和 OpenCV。可安装 numpy 与 opencv-python-headless") from error

    if "://" in str(name) or str(name).startswith(("//", "\\")):
        raise ValueError("只接受本地图片")
    path = Path(name).expanduser()
    if not path.is_file():
        raise ValueError("图片文件不存在")
    # 样例严格复用原测量的 8 位灰度解码。外部图额外保留位深以拒绝误传的线性数据。
    mode = cv2.IMREAD_GRAYSCALE
    if path.suffix.lower() not in (".webp", ".jpg", ".jpeg"):
        mode |= cv2.IMREAD_ANYDEPTH
    try:
        gray = cv2.imread(str(path), mode)
    except cv2.error as error:
        raise ValueError("OpenCV 无法解码图片") from error
    if gray is None or gray.ndim != 2 or gray.dtype.name != "uint8":
        raise ValueError("请使用 OpenCV 可读取的 8 位显示图，检查 WebP 支持和文件位深")
    return gray.astype("f")


def measure(gray, roi):
    import cv2
    import numpy as np

    x, y, width, height = roi
    # 模糊必须使用测区外的邻域。浮点相减保留正负号，不取绝对值。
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
        raise ValueError("请同时提供修改前、后两张图片，或省略两张以运行示例")
    if not paths:
        paths = [SAMPLE / f"asphalt-{variant}.webp" for variant in ("old", "new")]
        if roi is None:
            roi = SAMPLE_ROI
    old, new = map(read_gray, paths)
    if old.shape != new.shape:
        raise ValueError("两图需等尺寸，此工具不缩放或配准图片")
    h, w = old.shape
    x, y, width, height = (0, 0, w, h) if roi is None else roi
    if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > w or y + height > h:
        raise ValueError(f"测区越界或为空。画幅为 {w} × {h}，参数为左上角 X Y 和宽高")
    region = (x, y, width, height)
    return {
        "roi_xywh": list(region), "pixels": width * height,
        "sigma_px": SIGMA_PX, "threshold_8bit": THRESHOLD,
        "old": measure(old, region), "new": measure(new, region),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="*", metavar="IMAGE", help="修改前后两张本地图片。省略时读取 Laguna 样例")
    parser.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                        help="从零起算的测区。省略时用样例固定框或自有图片整幅")
    args = parser.parse_args(argv)
    try:
        result = compare(args.images, args.roi)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
