#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""按显示时间选取本地车载参考帧，或估算实拍素材的像素预算。Python 3.10+。"""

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
        raise ValueError(f"{label}必须是有限正数")


def local_path(name):
    if "://" in str(name) or str(name).startswith(("//", "\\\\")):
        raise ValueError("仅接受本地路径")
    return Path(name).expanduser()


def local_file(name):
    path = local_path(name)
    if not path.is_file():
        raise ValueError("请输入有权使用的本地文件，链接、播放列表和设备不受支持")
    return path.resolve()


def moment(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("请填写秒数，例如 7.5 或 1/30") from error


def inspect_photo(name, roi):
    try:
        from PIL import Image, ImageChops, ImageOps, ImageStat
    except ImportError as error:
        raise ValueError("读取照片需要 Pillow，也可以改用 --source 手填有效区域宽高") from error

    with Image.open(local_file(name), formats=("JPEG", "PNG", "WEBP", "TIFF", "BMP")) as image:
        photo = ImageOps.exif_transpose(image)
        if photo.mode not in {"RGB", "L", "RGBA", "P"}:
            raise ValueError("请先导出 8 位 RGB 或灰度预览再检查亮度，保留原片")
        x, y, w, h = roi if roi else (0, 0, *photo.size)
        if min(x, y) < 0 or min(w, h) < 1 or x + w > photo.width or y + h > photo.height:
            raise ValueError("ROI 超过照片范围，请按方向校正后的左上角填 X Y 宽 高")
        gray = photo.crop((x, y, x + w, y + h)).convert("L")
        counts = gray.histogram()

    def contrast(d):
        # 只比较有对应点的像素。分别取横纵灰度差的均值，避开边界填充。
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
    positive(source, "源像素数")
    positive(target, "投影像素数")
    if not math.isfinite(margin) or margin < 1:
        raise ValueError("余量倍率须为不小于 1 的有限数")
    def divide(a, b):
        return [x / y for x, y in zip(a, b)]

    ratio = divide(target, source)
    need = [math.ceil(t * Fraction(str(margin))) for t in target]
    warnings = []
    if max(ratio) > 1:
        warnings.append("局部放大超过一比一。优先换更近的正面原图")
    elif any(a < b for a, b in zip(source, need)):
        warnings.append("像素够覆盖当前构图，仍未达到指定的透视和裁边余量")
    result = {
        "source_px": list(source), "target_px": list(target),
        "screen_px_per_source_px": ratio, "max_stretch": max(ratio),
        "margin": margin, "suggested_source_px": need, "warnings": warnings,
    }
    if size_m is not None:
        positive(size_m, "实物尺寸")
        result.update(size_m=list(size_m), source_m_per_px=divide(size_m, source),
                      source_px_per_m=divide(source, size_m), target_m_per_px=divide(size_m, target))
    return result


def photo_budget(args):
    if args.roi and not args.photo:
        raise ValueError("--roi 需要同时给出 --photo")
    source, quality = (args.source, None) if args.source else inspect_photo(args.photo, args.roi)
    result = budget(source, args.target, args.size_m, args.margin)
    if quality:
        result["photo"] = quality
        warnings = result["warnings"]
        if max(quality["near_black_pct"], quality["near_white_pct"]) >= 5:
            warnings.append("至少 5% 的灰度接近黑或白，请检查暗部、白漆和高光是否仍有层次")
        if "delta_1px" not in quality:
            warnings.append("选区过小，跳过清晰度检查")
        elif quality["delta_1px"] < 0.35 * quality["delta_4px"]:
            warnings.append("细尺度反差偏弱。请与同一对象的邻帧比较，排查失焦、拖影或平滑渐变")
    return result


# 只解码明确的本地容器，避免自动探测为播放列表或分片清单。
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
    """读取同一解码器 showinfo 的整数时间戳，拒绝无时间轴或滤镜重启。"""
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
                        raise ValueError("视频时基无效或发生变化，请按原始分段分别核对")
                    base = base_new
                    continue
                row = FRAME.search(line)
                if not row:
                    if re.search(r"\bn:\s*\d+\s+pts:", line):
                        raise ValueError("无法读出显示帧时间或尺寸，请检查 FFmpeg 版本")
                    continue
                if not base or int(row[1]) != len(ticks) or not re.fullmatch(r"-?\d+", row[2]):
                    raise ValueError("显示序号中断或时间戳缺失，停止选帧")
                pts = int(row[2])
                current = (int(row[3]), int(row[4]))
                if (size and size != current) or (ticks and pts <= ticks[-1]):
                    raise ValueError("画幅变化或 PTS 重复、回退，请检查分段和源文件")
                size = current
                ticks.append(pts)
        except BaseException:
            proc.kill()
            raise
        if proc.wait():
            raise ValueError("FFmpeg 解码失败\n" + "\n".join(tail))
    if not ticks:
        raise ValueError("未取得有效的显示帧，请检查容器、视频流和 showinfo 支持")
    return base, size, ticks


def choose(ticks, base, every, start, end, windows, points):
    """时间均以首个显示帧为零点。保留每段两端、最近帧及重叠原因。"""
    last = (ticks[-1] - ticks[0]) * base
    end = last if end is None else end
    if not 0 <= start <= end <= last:
        raise ValueError(f"取样范围需位于 0 至末个显示帧 {float(last):.9f} 秒之间")
    selected = {}
    def add(t, reason):
        if not start <= t <= end:
            raise ValueError("加密窗口和指定秒数须在取样范围内")
        pos = ticks[0] + t / base
        right = bisect.bisect_left(ticks, pos)
        index = right - 1 if right and pos - ticks[right-1] <= ticks[right] - pos else right
        selected.setdefault(index, set()).add(reason)

    def grid(lo, hi, step, label):
        if step <= 0 or hi < lo or not start <= lo <= hi <= end:
            raise ValueError("间隔须大于零，窗口起止须有序且在取样范围内")
        # 极密的网格改为遍历帧，避免对同一帧做无数次二分查找。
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
                # 两个帧时间的中点归前帧。首尾由两端的 add() 覆盖。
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
    """把连续编号折成区间，用平衡表达式控制 FFmpeg 的求值深度。"""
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
        raise ValueError("不支持的容器，可用 " + " ".join(DEMUX))
    out = local_path(args.output).absolute()
    if os.path.lexists(out):
        raise ValueError("输出目录已存在，请改用新目录")
    if not 1 <= args.width <= 65536:
        raise ValueError("预览宽度需在 1–65536 像素之间")
    if args.every <= 0 or args.start < 0 or (args.end is not None and args.end < args.start):
        raise ValueError("请检查取样时段和间隔")
    for lo, hi, step in args.window:
        if step <= 0 or not args.start <= lo <= hi or (args.end is not None and hi > args.end):
            raise ValueError("请检查加密窗口起止和间隔")
    ff = shutil.which(args.ffmpeg)
    if not ff:
        raise ValueError("找不到 FFmpeg，请用 --ffmpeg 指定本地可执行文件")
    ff = str(Path(ff).resolve())
    version = subprocess.check_output([ff, "-version"], env=ff_env(), text=True, errors="replace").partition("\n")[0]
    if not version.startswith("ffmpeg version "):
        raise ValueError("无法识别 FFmpeg 版本")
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
        # 先读取原始 PTS，再给 JPEG 编码器单调的临时序号，防止 VFR 时间舍入丢帧。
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
            raise ValueError("两次解码的时基、尺寸、帧序或图数不一致，停止写入")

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
            raise ValueError("原视频在处理过程中被修改，停止写入")
        (root / "summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        out.mkdir()
        for name in ("frames", "frames.csv", "index.csv", "summary.json"):
            (root / name).rename(out / name)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("budget", help="比较同一对象的原始像素和目标构图像素")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--source", nargs=2, type=int, metavar=("W", "H"), help="对象的有效源像素")
    src.add_argument("--photo", help="本地照片，需 Pillow")
    p.add_argument("--roi", nargs=4, type=int, metavar=("X", "Y", "W", "H"), help="照片左上角起算，省略时用整张")
    p.add_argument("--target", required=True, nargs=2, type=int, metavar=("W", "H"), help="目标构图中对象占用的像素")
    p.add_argument("--size-m", nargs=2, type=float, metavar=("W", "H"), help="可选实物宽高，单位米")
    p.add_argument("--margin", type=float, default=1.25, help="建议的线性余量，默认 1.25")
    v = commands.add_parser("video", help="按真实显示时间选取含加密窗口的参考帧")
    v.add_argument("input", help="本地车载录像")
    v.add_argument("output", help="尚不存在的输出目录")
    v.add_argument("--every", type=moment, default=Fraction(5, 2), help="常规间隔秒数，默认 2.5")
    v.add_argument("--start", type=moment, default=Fraction(0), help="首个显示帧起算的秒数")
    v.add_argument("--end", type=moment, help="截止秒数，默认末个显示帧")
    v.add_argument("--window", nargs=3, type=moment, action="append", default=[],
                   metavar=("START", "END", "STEP"), help="加密窗口，起、止、步长均为秒，可重复")
    v.add_argument("--at", type=moment, action="append", default=[], help="指定秒数，可重复")
    v.add_argument("--width", type=int, default=1280, help="预览最大宽度，不上采样")
    v.add_argument("--ffmpeg", default=os.getenv("FFMPEG", "ffmpeg"), help="FFmpeg 可执行文件，默认读 FFMPEG 或 PATH")
    args = parser.parse_args(argv)
    try:
        result = photo_budget(args) if args.command == "budget" else extract(args)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, OSError, OverflowError, ZeroDivisionError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
