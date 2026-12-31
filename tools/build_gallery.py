#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Build the offline photo gallery from its reviewed shot list. No media generation."""

import argparse
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = "      <!-- gallery:start -->"
END = "      <!-- gallery:end -->"
NAMES = {"ls": "Laguna Seca", "so": "Sonoma"}
GROUPS = {"front", "chase", "pan", "air", "close", "head"}
FPS = 24


def checked_text(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError("Empty caption")
    return escape(s.strip())


def render(shots, english=True):
    """Generate static triptychs so the whole gallery also works without JS."""
    blocks, ids, media = [], set(), set()
    for row in shots:
        key = row["id"]
        if not re.fullmatch(r"(?:ls|so)-[0-9]{4}", key) or key in ids:
            raise ValueError("Check frame identifier " + key)
        ids.add(key)
        track, code = key.split("-")
        frame = int(code)
        if not frame:
            raise ValueError("Use one-based frame numbers")
        title = NAMES[track] + " · " + checked_text(row["turn"])
        name = checked_text(row["en" if english else "name"])
        time = f"{(frame-1) / FPS:06.3f}"
        if len(row["captions_en"]) != len(row["shots"]):
            raise ValueError("Check translated captions for " + key)
        if not row["shots"]:
            raise ValueError("Expected a camera at " + key)
        buttons, sets, angles = [], [], set()
        for idx, (group, camera, lens, caption) in enumerate(row["shots"]):
            if english:
                camera, caption = row["captions_en"][idx]
            view = "front" if group == "front" else "rig"
            if group not in GROUPS or view in angles or not 1 <= lens <= 500:
                raise ValueError("Check shot setup " + key)
            angles.add(view)
            camera = checked_text(camera)
            caption = checked_text(caption)
            item = f"{key}-{view}"
            buttons.append(f'<button type="button" aria-controls="{item}" data-angle="{view}">{camera}</button>')
            images = []
            stages = ("Real", "Clay", "Render") if english else ("实拍", "白模", "渲染")
            zoom = "Enlarge " if english else "放大"
            for i, suffix in enumerate(("real", view + "-clay", view + "-render")):
                stage = stages[i]
                cam = ("Onboard" if english else "车载前摄") if i == 0 else camera
                sep = ", " if english else "，"
                alt = sep.join((title, name, f"{stage} · {cam}", f"F{code}"))
                path = f"web/stills/{key}-{suffix}.webp"
                media.add(path)
                height = 720 if not i or (view == "front" and key != "ls-0193") else 640
                images.append(f'''            <a class="still" href="{path}" aria-label="{zoom}{alt}">
              <img loading="lazy" decoding="async" src="{path}" alt="{alt}" width="1280" height="{height}">
              <span class="stage-tag"><b>{stage}</b>{cam}</span>
              <svg class="enlarge" aria-hidden="true"><use href="#expand"/></svg>
            </a>''')
            trio = "\n".join(images)
            clip = ""
            if len(row["shots"]) == 2:
                movie = "vp" if track == "ls" else "carousel"
                link_title = (f"Replay seven seconds at {title}, {name}, {camera}" if english
                              else f"从{title}，{name}的{camera}查看七秒同步对照")
                replay = "Sync replay · 7 s" if english else "同步回放 · 7 秒"
                clip = (f'<a class="motion-link" href="web/motion/{movie}.mp4" data-sync="{movie}" '
                        f'data-freeze="{frame}" aria-label="{link_title}">'
                        f'<svg aria-hidden="true"><use href="#go"/></svg>{replay}</a>')
            sets.append(f'''        <div class="shot-set" id="{item}" data-group="{group}" data-label="{camera}" data-lens="{lens:g}">
          <div class="trio">
{trio}
          </div>
          <div class="commentary"><span class="glass">{lens:g} mm</span><p>{caption}</p>{clip}</div>
        </div>''')
        switch = ""
        if len(angles) > 1:
            angle_title = f"Change camera at {title}" if english else f"切换{title}的虚拟机位"
            switch = f'<div class="angle-switch" role="group" aria-label="{angle_title}">{"".join(buttons)}</div>'
        wipe = "Compare" if english else "拉帘对照"
        strips = "\n".join(sets)
        blocks.append(f'''      <article class="moment" id="{key}" data-track="{track}" aria-labelledby="{key}-name">
        <header class="shot-head">
          <div>
            <h3 id="{key}-name"><span>{title}</span> {name}</h3>
            <div class="timing"><span>F{code}</span> <span>{time} s</span></div>
          </div>
          <div class="shot-tools" hidden>{switch}<button type="button" class="loupe" aria-label="{wipe}{sep}{title}{sep}{name}"><svg aria-hidden="true"><use href="#divide"/></svg>{wipe}</button></div>
        </header>
{strips}
      </article>''')
    return "\n".join(blocks), media


def album(rows, english=True):
    """Printable contact sheet for GitHub and offline readers, ordered along the lap."""
    if english:
        parts = ["# Camera gallery", "[Project](../README.md) · [Interactive gallery](../index.html#gallery) · [简体中文](gallery.zh-CN.md) · [Credits](../NOTICE.md)",
                 "Each row starts with the actual forward-facing camera. The next two images use the same virtual camera, first in clay and then fully shaded. Where two views share a lap time, the recorded image stays the same. The exterior shots are virtual.",
                 "Frame numbers start at 1. Lap time is `(frame − 1) / 24` seconds. The reference is the nearest recorded frame. The lens values describe the virtual camera. Click an image for its original aspect ratio.",
                 "Case images © 2026 Tailai Lihe. Keep the [image credits and third-party terms](../NOTICE.md) with this tutorial."]
        parts.insert(2, "Watch both synchronized edits (7 seconds each, silent) · [Laguna Seca, VP Bridge to Turn 6](../web/motion/vp.mp4) · [Sonoma, Carousel](../web/motion/carousel.mp4). The top row follows the onboard view. The bottom row follows the exterior cameras. [Switch angles in the player](../index.html#sync-vp).")
        stages = ["Recorded onboard", "Clay", "Final render"]
    else:
        parts = ["# 赛道镜头图集", "[项目说明](../README.zh-CN.md) · [交互图集](../index.zh-CN.html#gallery) · [English](gallery.md) · [来源与署名](../NOTICE.zh-CN.md)",
                 "每组按车载实拍、白模预演、最终渲染排列。后两张来自同一虚拟机位。同一时刻切换视角时，会重复展示那张实拍前摄。所有车外视角均为虚拟摄影。",
                 "帧号从 1 开始，圈内秒数为 `(帧号 − 1) / 24`。实拍取录像中时刻最近的一帧。焦距指虚拟相机参数。点图可查看原始比例。",
                 "案例图 © 2026 Tailai Lihe。请随教程保留[图像来源、署名与第三方许可](../NOTICE.zh-CN.md)。"]
        parts.insert(2, "两段同步短片各 7 秒，均为静音。[Laguna Seca 过桥压路肩](../web/motion/vp.mp4) · [Sonoma 跑过 Carousel](../web/motion/carousel.mp4)。上排对照实拍与两幅前摄，下排对照车外机位的白模与渲染。也可以[在播放器切换视角](../index.zh-CN.html#sync-vp)。")
        stages = ["实拍前摄", "白模预演", "最终渲染"]
    for track, circuit in NAMES.items():
        sequence = sorted((r for r in rows if r["id"].startswith(track + "-")), key=lambda r: r["id"])
        parts.append("## " + circuit)
        for row in sequence:
            frame = int(row["id"][-4:])
            seconds = (frame-1) / FPS
            title = row["turn"] + " · " + row["en" if english else "name"]
            parts.append(f'### {title} · {seconds:06.3f} s')
            for i, (group, cam, lens, note) in enumerate(row["shots"]):
                if english:
                    cam, note = row["captions_en"][i]
                elif len(row["captions_en"]) != len(row["shots"]):
                    raise ValueError("Check translated captions for " + row["id"])
                view = "front" if group == "front" else "rig"
                key = row["id"]
                parts.append(f"**{cam}** · {lens:g} mm · F{frame:04}")
                heads = "| " + " | ".join(stages) + " |\n| :--- | :--- | :--- |\n"
                cells = []
                for col, suffix in enumerate(["real", view + "-clay", view + "-render"]):
                    path = f"../web/stills/{key}-{suffix}.webp"
                    alt = f"{circuit} {title} · {stages[col]}" + (f" · {cam}" if col else "")
                    cells.append(f"[![{alt}]({path})]({path})")
                parts.extend([heads + "| " + " | ".join(cells) + " |", note])
    return "\n\n".join(parts) + "\n"


def outputs(shots, source, english=True):
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError("Missing or duplicate gallery markers")
    body, paths = render(shots, english)
    value = source.split(START)[0] + START + "\n" + body + "\n" + END + source.split(END)[1]
    if english:
        gallery = album(shots)
        return {"index.html": value, "docs/gallery.md": gallery, "docs/gallery.en.md": gallery}, paths
    return {"index.zh-CN.html": value, "docs/gallery.zh-CN.md": album(shots, False)}, paths


def bilingual_outputs(shots, source, zh_source):
    pages, media = outputs(shots, source)
    chinese, zh_media = outputs(shots, zh_source, False)
    if media != zh_media:
        raise ValueError("Both gallery editions must use the same media")
    return {**pages, **chinese}, media


def check_gallery(files):
    outputs_by_name, paths = bilingual_outputs(
        json.loads(files["web/shots.json"]), files["index.html"].decode(), files["index.zh-CN.html"].decode())
    if {n for n in files if n.startswith("web/stills/")} != paths:
        raise ValueError("Gallery assets do not match the shot list")
    for name, expected in outputs_by_name.items():
        if files[name] != expected.encode():
            raise ValueError("Regenerate the gallery with tools/build_gallery.py: " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    shots = json.loads((ROOT / "web/shots.json").read_text(encoding="utf-8"))
    pages, paths = bilingual_outputs(
        shots, (ROOT / "index.html").read_text(encoding="utf-8"),
        (ROOT / "index.zh-CN.html").read_text(encoding="utf-8"))
    if paths != {p.relative_to(ROOT).as_posix() for p in (ROOT / "web/stills").glob("*.webp")}:
        raise SystemExit("Review image list against web/shots.json")
    for name, value in pages.items():
        if args.check:
            if (ROOT / name).read_bytes() != value.encode():
                raise SystemExit("Regenerate the gallery with python tools/build_gallery.py")
        else:
            (ROOT / name).write_bytes(value.encode())
    print("Gallery:", len(shots), "moments,", sum(len(s["shots"]) for s in shots), "views,", len(paths), "stills")


if __name__ == "__main__":
    main()
