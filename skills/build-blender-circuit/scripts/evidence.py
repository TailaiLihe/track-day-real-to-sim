#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Pick local onboard frames by presentation time or estimate the pixel budget for a photo. Python 3.10+."""

import argparse
import bisect
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from collections import deque
from fractions import Fraction
from tempfile import TemporaryDirectory


def positive(values, label):
    if any(not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError(f"{label} must be finite and positive")


def local_path(name):
    if "://" in str(name) or str(name).startswith(("//", "\\\\")):
        raise ValueError("Only local paths are supported")
    return Path(name).expanduser()


def local_file(name):
    path = local_path(name)
    if not path.is_file():
        raise ValueError("Use an authorized local file. Links, playlists and devices are unsupported")
    return path.resolve()


def moment(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("Enter seconds, for example 7.5 or 1/30") from error


def inspect_photo(name, roi):
    try:
        from PIL import Image, ImageChops, ImageOps, ImageStat
    except ImportError as error:
        raise ValueError("Reading a photo needs Pillow. Alternatively supply the region dimensions with --source") from error

    with Image.open(local_file(name), formats=("JPEG", "PNG", "WEBP", "TIFF", "BMP")) as image:
        photo = ImageOps.exif_transpose(image)
        if photo.mode not in {"RGB", "L", "RGBA", "P"}:
            raise ValueError("Keep the original and export an 8-bit RGB or grayscale preview for the luminance check")
        x, y, w, h = roi if roi else (0, 0, *photo.size)
        if min(x, y) < 0 or min(w, h) < 1 or x + w > photo.width or y + h > photo.height:
            raise ValueError("ROI outside the photo. Measure X Y width height from the top left after correcting orientation")
        gray = photo.crop((x, y, x + w, y + h)).convert("L")
        counts = gray.histogram()

    def contrast(d):
        #  Compare only matched pixels. Average horizontal and vertical grayscale differences without border padding.
        left, right = (0, 0, w - d, h), (d, 0, w, h)
        top, bottom = (0, 0, w, h - d), (0, d, w, h)
        def delta(a, b):
            return ImageStat.Stat(ImageChops.difference(gray.crop(a), gray.crop(b))).mean[0]
        return round((delta(left, right) + delta(top, bottom)) / 2, 4)

    quality = {
        "oriented_image_px": list(photo.size), "roi_xywh": [x, y, w, h],
        "near_black_pct": round(100 * sum(counts[:6]) / (w * h), 3),
        "near_white_pct": round(100 * sum(counts[250:]) / (w * h), 3),
    }
    if min(w, h) > 4:
        quality.update(delta_1px=contrast(1), delta_4px=contrast(4))
    return (w, h), quality


def budget(source, target, size_m=None, margin=1.25):
    positive(source, "Source pixels")
    positive(target, "Projected pixels")
    if not math.isfinite(margin) or margin < 1:
        raise ValueError("The margin must be a finite number of at least 1")
    def divide(a, b):
        return [x / y for x, y in zip(a, b)]

    ratio = divide(target, source)
    need = [math.ceil(t * Fraction(str(margin))) for t in target]
    warnings = []
    if max(ratio) > 1:
        warnings.append("This area needs upscaling. Try a closer, head-on original")
    elif any(a < b for a, b in zip(source, need)):
        warnings.append("The source covers this framing but falls short of the requested margin for perspective and cropping")
    result = {
        "source_px": list(source), "target_px": list(target),
        "screen_px_per_source_px": ratio, "max_stretch": max(ratio),
        "margin": margin, "suggested_source_px": need, "warnings": warnings,
    }
    if size_m is not None:
        positive(size_m, "Physical dimensions")
        result.update(size_m=list(size_m), source_m_per_px=divide(size_m, source),
                      source_px_per_m=divide(source, size_m), target_m_per_px=divide(size_m, target))
    return result


def photo_budget(args):
    if args.roi and not args.photo:
        raise ValueError("--roi also requires --photo")
    source, quality = (args.source, None) if args.source else inspect_photo(args.photo, args.roi)
    result = budget(source, args.target, args.size_m, args.margin)
    if quality:
        result["photo"] = quality
        warnings = result["warnings"]
        if max(quality["near_black_pct"], quality["near_white_pct"]) >= 5:
            warnings.append("At least 5% of the grayscale values are near black or white. Inspect detail in shadows, white paint and highlights")
        if "delta_1px" not in quality:
            warnings.append("Region too small for the sharpness check")
        elif quality["delta_1px"] < 0.35 * quality["delta_4px"]:
            warnings.append("Low fine-scale contrast. Compare adjacent frames of the same subject for missed focus, motion blur or a smooth gradient")
    return result


#  Decode explicit local containers only, without autodetection of playlists or segment manifests.
DEMUX = {".mp4": "mov", ".mov": "mov", ".m4v": "mov", ".mkv": "matroska",
         ".webm": "matroska", ".avi": "avi", ".ts": "mpegts", ".mts": "mpegts",
         ".m2ts": "mpegts"}
TIMEBASE = re.compile(r"config in time_base:\s*(\d+)/(\d+)")
FRAME = re.compile(r"\bn:\s*(\d+)\s+pts:\s*(\S+)\s+pts_time:.*?\bs:(\d+)x(\d+)\b")


def ff_env():
    env = dict(os.environ, AV_LOG_FORCE_NOCOLOR="1")
    env.pop("AV_LOG_FORCE_COLOR", None)
    env.pop("FFREPORT", None)
    return env


def scan(command, cwd):
    """Read integer showinfo timestamps from one decoder. Reject missing timelines and filter restarts."""
    ticks, base, size = [], None, None
    tail = deque(maxlen=6)
    with subprocess.Popen(command, cwd=cwd, env=ff_env(), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                          text=True, encoding="utf-8", errors="replace") as proc:
        try:
            for line in proc.stderr:
                if not line.startswith("[Parsed_showinfo_"):
                    tail.append(line.rstrip()[-240:])
                    continue
                config = TIMEBASE.search(line)
                if config:
                    base_new = Fraction(int(config[1]), int(config[2]))
                    if base_new <= 0 or (base and base != base_new):
                        raise ValueError("Video time base invalid or changed. Check original segments individually")
                    base = base_new
                    continue
                row = FRAME.search(line)
                if not row:
                    if re.search(r"\bn:\s*\d+\s+pts:", line):
                        raise ValueError("Cannot read frame times or dimensions. Check your FFmpeg version")
                    continue
                if not base or int(row[1]) != len(ticks) or not re.fullmatch(r"-?\d+", row[2]):
                    raise ValueError("Missing frame index or presentation timestamp. Selection stopped")
                pts = int(row[2])
                current = (int(row[3]), int(row[4]))
                if (size and size != current) or (ticks and pts <= ticks[-1]):
                    raise ValueError("Frame dimensions changed or PTS repeated or reversed. Check the segments and source")
                size = current
                ticks.append(pts)
        except BaseException:
            proc.kill()
            raise
        if proc.wait():
            raise ValueError("FFmpeg decoding failed\n" + "\n".join(tail))
    if not ticks:
        raise ValueError("No valid display frames. Check the container, video stream and showinfo support")
    return base, size, ticks


def choose(ticks, base, every, start, end, windows, points):
    """Use the first displayed frame as time zero. Keep endpoints, nearest frames and overlapping selection reasons."""
    last = (ticks[-1] - ticks[0]) * base
    end = last if end is None else end
    if not 0 <= start <= end <= last:
        raise ValueError(f"Sample within 0 to {float(last):.9f} seconds, ending at the last displayed frame")
    selected = {}
    def add(t, reason):
        if not start <= t <= end:
            raise ValueError("Dense windows and explicit timestamps must fall inside the sampling range")
        pos = ticks[0] + t / base
        right = bisect.bisect_left(ticks, pos)
        index = right - 1 if right and pos - ticks[right-1] <= ticks[right] - pos else right
        selected.setdefault(index, set()).add(reason)

    def grid(lo, hi, step, label):
        if step <= 0 or hi < lo or not start <= lo <= hi <= end:
            raise ValueError("Intervals must be positive and window endpoints must be ordered and inside the sampling range")
        #  For very dense grids, walk the frames instead of repeatedly bisecting for the same one.
        add(lo, label)
        add(hi, label)
        count = (hi - lo) // step
        if count <= len(ticks):
            for i in range(1, count + 1):
                add(lo + i * step, label)
        else:
            for i in range(1, len(ticks) - 1):
                left = (ticks[i-1] + ticks[i] - 2*ticks[0]) * base / 2
                right = (ticks[i] + ticks[i+1] - 2*ticks[0]) * base / 2
                #  Assign ties to the earlier frame. Both endpoints are covered by add().
                j = max(0, (left - lo) // step + 1)
                if j <= count and lo + j * step <= right:
                    selected.setdefault(i, set()).add(label)

    grid(start, end, every, "grid")
    for number, (lo, hi, step) in enumerate(windows, start=1):
        grid(lo, hi, step, f"window{number}")
    for number, t in enumerate(points, start=1):
        add(t, f"at{number}")
    return dict(sorted(selected.items()))


def selector(numbers):
    """Group consecutive indices into ranges and balance the expression to limit FFmpeg evaluation depth."""
    parts = []
    for n in numbers:
        if parts and parts[-1][1] + 1 == n:
            parts[-1][1] = n
        else:
            parts.append([n, n])

    def build(a, b):
        if b - a == 1:
            lo, hi = parts[a]
            return f"eq(n,{lo})" if lo == hi else f"between(n,{lo},{hi})"
        mid = (a + b) // 2
        return f"if(lt(n,{parts[mid][0]}),{build(a, mid)},{build(mid, b)})"
    return build(0, len(parts))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def seconds(t):
    return f"{float(t):.9f}"


def extract(args):
    source = local_file(args.input)
    fmt = DEMUX.get(source.suffix.lower())
    if not fmt:
        raise ValueError("Unsupported container. Choose from " + " ".join(DEMUX))
    out = local_path(args.output).absolute()
    if os.path.lexists(out):
        raise ValueError("Output directory exists. Choose a new directory")
    if not 1 <= args.width <= 65536:
        raise ValueError("Preview width must be between 1 and 65536 pixels")
    if args.every <= 0 or args.start < 0 or (args.end is not None and args.end < args.start):
        raise ValueError("Check the sampling range and interval")
    for lo, hi, step in args.window:
        if step <= 0 or not args.start <= lo <= hi or (args.end is not None and hi > args.end):
            raise ValueError("Check the dense window endpoints and interval")
    ff = shutil.which(args.ffmpeg)
    if not ff:
        raise ValueError("FFmpeg not found. Set --ffmpeg to the local executable")
    ff = str(Path(ff).resolve())
    version = subprocess.check_output([ff, "-version"], env=ff_env(), text=True, errors="replace").partition("\n")[0]
    if not version.startswith("ffmpeg version "):
        raise ValueError("Unrecognized FFmpeg version")
    stamp = source.stat()
    command = [ff, "-hide_banner", "-nostdin", "-nostats", "-loglevel", "info",
               "-xerror", "-n", "-copyts", "-protocol_whitelist", "file", "-f", fmt,
               "-i", str(source), "-map", "0:V:0", "-map_metadata", "-1", "-an", "-sn", "-dn"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        root = Path(temp)
        show = "showinfo=checksum=0"
        base, size, ticks = scan(command + ["-vf", show, "-fps_mode", "passthrough", "-f", "null", "-"], root)
        chosen = choose(ticks, base, args.every, args.start, args.end, args.window, args.at)
        images = root / "frames"
        images.mkdir()
        #  Read original PTS first. Give the JPEG encoder monotonic indices to avoid VFR rounding losses.
        filters = (f"select='{selector(chosen)}',{show},scale='min(iw,{args.width})':-1,"
                   "settb=1/25,setpts=N")
        vf = ["-vf", filters]
        if len(filters) > 16000:
            (root / "select.txt").write_text(filters, encoding="ascii")
            legacy = re.match(r"ffmpeg version n?[56]\.", version)
            vf = ["-filter_script:v" if legacy else "-/filter:v", "select.txt"]
        second = scan(command + vf + ["-fps_mode", "passthrough", "-enc_time_base", "1/25",
                      "-threads", "1", "-q:v", "2", "-start_number", "0", "frames/%09d.jpg"], root)
        if second != (base, size, [ticks[i] for i in chosen]) or len(list(images.iterdir())) != len(chosen):
            raise ValueError("Time base, dimensions, frame order or frame count differ between decoding passes. Write stopped")

        columns = ["frame", "pts", "time_base", "pts_s", "elapsed_s", "next_gap_s"]
        tb = f"{base.numerator}/{base.denominator}"
        gaps = [(b-a) * base for a, b in zip(ticks, ticks[1:])]
        with (root / "frames.csv").open("x", newline="", encoding="utf-8") as full, \
             (root / "index.csv").open("x", newline="", encoding="utf-8") as table:
            all_rows, selected = csv.writer(full), csv.writer(table)
            all_rows.writerow(columns)
            selected.writerow(columns + ["reason", "image", "sha256"])
            preview = 0
            for i, pts in enumerate(ticks):
                row = [i, pts, tb, seconds(pts * base), seconds((pts-ticks[0]) * base),
                       seconds(gaps[i]) if i < len(gaps) else ""]
                all_rows.writerow(row)
                if i in chosen:
                    image = images / f"F{i:06d}.jpg"
                    (images / f"{preview:09d}.jpg").rename(image)
                    preview += 1
                    selected.writerow(row + ["+".join(sorted(chosen[i])), f"frames/{image.name}", digest(image)])

        report = {
            "source_sha256": digest(source), "ffmpeg": version, "stream": "0:V:0",
            "source_px": list(size), "time_base": tb, "first_pts": ticks[0],
            "last_elapsed_s": seconds((ticks[-1]-ticks[0]) * base),
            "decoded": len(ticks), "selected": len(chosen), "max_width": args.width,
            "max_pts_gap_s": seconds(max(gaps, default=0)),
            "max_selected_gap_s": seconds(max(((b-a)*base for a, b in zip(second[2], second[2][1:])), default=0)),
            "every_s": str(args.every), "start_s": str(args.start),
            "end_s": str(args.end) if args.end is not None else None,
            "windows_s": [[str(n) for n in row] for row in args.window],
            "at_s": [str(v) for v in args.at],
        }
        check = source.stat()
        if (stamp.st_size, stamp.st_mtime_ns, stamp.st_ino) != (check.st_size, check.st_mtime_ns, check.st_ino):
            raise ValueError("Source video changed during processing. Write stopped")
        (root / "summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        out.mkdir()
        for name in ("frames", "frames.csv", "index.csv", "summary.json"):
            (root / name).rename(out / name)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("budget", help="Compare source pixels with the projected size of the same object")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--source", nargs=2, type=int, metavar=("W", "H"), help="Effective source size of the object in pixels")
    src.add_argument("--photo", help="Local photo (requires Pillow)")
    p.add_argument("--roi", nargs=4, type=int, metavar=("X", "Y", "W", "H"), help="Region from the top left of the photo. Defaults to the full image")
    p.add_argument("--target", required=True, nargs=2, type=int, metavar=("W", "H"), help="Size of the object in the target framing in pixels")
    p.add_argument("--size-m", nargs=2, type=float, metavar=("W", "H"), help="Optional physical width and height in meters")
    p.add_argument("--margin", type=float, default=1.25, help="Suggested linear margin (default 1.25)")
    v = commands.add_parser("video", help="Select reference frames by presentation time with optional dense windows")
    v.add_argument("input", help="Local onboard video")
    v.add_argument("output", help="New output directory")
    v.add_argument("--every", type=moment, default=Fraction(5, 2), help="Regular interval in seconds (default 2.5)")
    v.add_argument("--start", type=moment, default=Fraction(0), help="Seconds since the first displayed frame")
    v.add_argument("--end", type=moment, help="End time in seconds (default last displayed frame)")
    v.add_argument("--window", nargs=3, type=moment, action="append", default=[],
                   metavar=("START", "END", "STEP"), help="Dense window with start, end and interval in seconds. Repeatable")
    v.add_argument("--at", type=moment, action="append", default=[], help="Specific timestamp in seconds. Repeatable")
    v.add_argument("--width", type=int, default=1280, help="Maximum preview width without upscaling")
    v.add_argument("--ffmpeg", default=os.getenv("FFMPEG", "ffmpeg"), help="FFmpeg executable (defaults to FFMPEG or PATH)")
    args = parser.parse_args(argv)
    try:
        result = photo_budget(args) if args.command == "budget" else extract(args)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, OSError, OverflowError, ZeroDivisionError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
