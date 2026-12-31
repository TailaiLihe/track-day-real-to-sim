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
ROLES = {"fit": "拟合", "check": "留出", "context": "旁证", "need": "计划"}
TAGS = {
    "stage": {"same": "", "other": "异期或不同配置", "unknown": "版本待核"},
    "clarity": {"sharp": "", "soft": "边缘偏软", "blur": "失焦或拖影"},
    "visibility": {"full": "", "partial": "部分遮挡", "hidden": "完全不可见"},
    "scale": {"local": "", "other": "标尺不可比", "none": "无标尺"},
}


def number(row, key):
    try:
        v = float(row[key])
    except ValueError:
        raise ValueError(f"{key} 需填数值") from None
    if not math.isfinite(v) or v <= 0:
        raise ValueError(f"{key} 需为有限正数")
    if key in ("width_px", "height_px", "target_px") and not v.is_integer():
        raise ValueError(f"{key} 需为正整数")
    return v


def parse(row, sources):
    """Normalize one observation, withholding unreliable numbers from the report."""
    if not row["part"] or not row["view"] or row["role"] not in ROLES:
        raise ValueError("需填 part、view 以及 role（fit / check / context / need）")
    if any(not s.isprintable() for s in row.values()):
        raise ValueError("请移除单元格中的控制字符")
    if row["target_px"]:
        row["target_px"] = number(row, "target_px")
    if row["role"] == "need":
        if any(v for k, v in row.items() if k not in ("role", "part", "view", "target_px")):
            raise ValueError("need 行只填写 part、view、role 和可选的 target_px")
        return
    photo = row["photo"].casefold()
    if not photo:
        raise ValueError("缺少原片编号 photo")
    for key, values in TAGS.items():
        if row[key] not in values:
            raise ValueError(f"{key} 只接受 {' / '.join(values)}")
    dims = tuple(number(row, k) for k in ("width_px", "height_px"))
    held_out = row["role"] == "check"
    if sources.setdefault(photo, (held_out, dims)) != (held_out, dims):
        raise ValueError("同一原片不可混入留出和开发两组，原始尺寸也须一致")
    diagonal = math.hypot(*dims)
    row["issues"] = [TAGS[k][row[k]] for k in ("stage", "clarity", "visibility")
                     if TAGS[k][row[k]]]
    if row["visibility"] == "full":
        row["span_px"] = number(row, "span_px")
        if row["span_px"] > diagonal:
            raise ValueError("零件直线跨度超过原图对角线")
    elif row["span_px"]:
        raise ValueError("遮挡时请留空 span_px，勿把可见部分当成完整跨度")
    if row["scale"] == "none" and (row["ruler_px"] or row["ruler_mm"]):
        raise ValueError("scale 为 none 时请清空标尺数据")
    if row["scale"] == "local" or row["ruler_px"] or row["ruler_mm"]:
        px, mm = number(row, "ruler_px"), number(row, "ruler_mm")
        if px > diagonal or not 0 < px / mm < math.inf:
            raise ValueError("标尺超过对角线或比例无效")
        if row["scale"] == "local" and not row["issues"] and row["role"] != "context":
            row["density"] = px / mm


def read_table(path):
    groups, targets, sources, keys = defaultdict(list), {}, {}, set()
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, strict=True)
        columns = [k.strip() for k in next(reader, [])]
        if sorted(columns) != sorted(COLUMNS):
            raise ValueError("请核对模板表头 " + ",".join(COLUMNS))
        for cells in reader:
            if not any(s.strip() for s in cells):
                continue
            try:
                if len(cells) != len(columns):
                    raise ValueError("列数与表头不一致")
                row = dict(zip(columns, (v.strip() for v in cells)))
                parse(row, sources)
                pair = (row["part"], row["view"])
                key = (*pair, row["photo"].casefold())
                if key in keys:
                    raise ValueError("重复的原片、特征与视角")
                keys.add(key)
                goal = row["target_px"]
                if goal and targets.setdefault(pair, goal) != goal:
                    raise ValueError("同一特征与视角的目标跨度需一致")
                groups[pair].append(row)
            except ValueError as exc:
                raise ValueError(f"第 {reader.line_num} 行 · {exc}") from None
    if not groups:
        raise ValueError("表中没有照片或计划行")
    for pair, rows in groups.items():
        if pair not in targets:
            continue
        for row in rows:
            if row.get("span_px") and not 0 < row["span_px"] / targets[pair] < math.inf:
                raise ValueError("跨度比例无效，请复核输入")
    return groups, targets


def report(groups, targets, require_scale):
    lines = ["参考照片核对  /  Tailai Lihe", "同角度下的跨度比只描述像素覆盖。留出图仅用于独立复核。"]
    requests, checks, fits = [], defaultdict(set), defaultdict(set)
    parts = set()
    for (part, view), rows in groups.items():
        title = f"{part} · {view}"
        goal = targets.get((part, view))
        lines.append(f"\n【{title}】 " + (f"目标 {goal:g} px" if goal else "目标跨度未定"))
        good = []
        for r in rows:
            role = r["role"]
            if role == "need":
                continue
            prefix = f"  {r['photo']} · {ROLES[role]}"
            if r["issues"] or role == "context":
                detail = "、".join(r["issues"] or ["仅供观察"])
                lines.append(f"{prefix} · {detail}，不计入拟合或留出覆盖")
                continue
            px = r["span_px"]
            text = f"{prefix} · 跨度 {px:g} px"
            if goal:
                text += f" · 目标的 {px / goal:.2f} 倍"
            if "density" in r:
                text += f" · 局部约 {r['density']:.3g} px/mm"
            else:
                text += " · " + TAGS["scale"][r["scale"]] + "，仅比投影"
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
            note = "，附同面同向的局部标尺" if missing_scale else ""
            requests.append(f"{title}，补同版本无遮挡的清晰近照，保留两端和邻近固定点" + note)
        else:
            best = max(good, key=lambda r: r["span_px"])
            lines.append(f"  拟合候选中 {best['photo']} 的原片像素跨度最大")
            if goal and best["span_px"] < goal:
                note = "，附同面同向的局部标尺" if missing_scale else ""
                requests.append(f"{title}，靠近或光学变焦，尽量让两端相隔 {goal:g} px" + note)
            elif missing_scale:
                requests.append(f"{title}，补拍同平面、同方向、与特征紧邻的已知长度")
    for part in sorted({name for name, _ in groups} - parts):
        requests.append(f"{part}，目前只有旁证或留出图，另找清晰原片作拟合依据")
    for part, views in fits.items():
        if not checks[part] - views:
            requests.append(f"{part}，另留一个不同角度的清晰原片做验证，先不参与拟合")
    lines.append("\n补拍建议")
    lines.extend(f"  {i}. {s}" for i, s in enumerate(requests, 1))
    if not requests:
        lines.append("  已登记的拟合与计划视角未触发补拍提示。请人工核对视角、边界和版本。")
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description="用人工标注的原片像素跨度整理参考照片与补拍顺序")
    cli.add_argument("csv", type=Path, help="UTF-8 照片观察表")
    cli.add_argument("--part", action="append", metavar="NAME", help="仅报告匹配的 part 值，可重复指定")
    cli.add_argument("--require-scale", action="store_true", help="在拟合视角中提示缺少局部标尺")
    cli.add_argument("--out", type=Path, help="写入新的 UTF-8 文本文件，默认输出到终端")
    args = cli.parse_args()
    try:
        groups, targets = read_table(args.csv)
        if args.part:
            wanted = set(args.part)
            missing = wanted - {part for part, _ in groups}
            if missing:
                cli.error("未找到 part · " + "、".join(sorted(missing)))
            groups = {k: v for k, v in groups.items() if k[0] in wanted}
        text = report(groups, targets, args.require_scale)
        if args.out:
            with args.out.open("x", encoding="utf-8") as dst:
                dst.write(text)
        else:
            sys.stdout.write(text)
    except FileExistsError:
        cli.error("输出已存在。请换一个文件名")
    except (OSError, ValueError, csv.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
