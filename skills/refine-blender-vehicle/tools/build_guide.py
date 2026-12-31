#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Build the local handbook and, optionally, a portable edition. No network."""
import argparse
import base64
import csv
import html
import json
import posixpath
import re
import shutil
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup
import markdown

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = {
    "evidence": "01 · Photos and base", "registration": "02 · Registration",
    "surfaces": "03 · Surfaces", "assemblies": "04 · Assembly",
    "finishes": "05 · Materials", "rendering": "06 · Rendering", "delivery": "07 · Delivery",
}
TOOLS = {
    "photo-tool": ("Photo inventory", "photo_evidence"),
    "camera-tool": ("Camera fitting", "fit_camera"),
    "audit-tool": ("Mesh audit", "audit_mesh"),
    "suspension": ("Tire travel and subframes", "check_sweep"),
    "passes-tool": ("Matched passes", "review_passes"),
    "normal-lab": ("Cutouts and normals", "normal_lab"),
    "paint-tool": ("Paint and light cards", "paint_lab"),
    "probe-tool": ("Reflection probe", "reflection_probe"),
    "light-tool": ("Lighting measurements", "measure_light"),
}
CASES = """arch-before.jpg arch-clay.jpg arch-weave.jpg brake-clay.png brake-off.webp
brake-on.webp cargo.jpg floor-after.jpg floor-before.jpg hood-after.jpg
hood-before.jpg hood-crease.jpg hood-survey.jpg jounce-before.webp jounce-after.webp laguna-clay.png laguna.png
ride-after.webp ride-before.webp seat.jpg sonoma.png steering-off.jpg steering-on.jpg
sun-clean.png sun-front.png sun-side.png tower-dressed.jpg tower-open.jpg""".split()
LAB = "automatic.png restored.png wrong.png smooth.png separate.png moved.png".split()
MEDIA = ["assets/case/"+s for s in CASES] + ["assets/lab/"+s for s in LAB]
TEMPLATES = "anchors.csv cameras.csv observations.csv revision.md shots.csv sources.csv".split()
TEXT = ["SKILL.md", "LICENSE", "README.md", "NOTICE.md", "agents/openai.yaml"]
TEXT += ["assets/templates/"+s for s in TEMPLATES]
TEXT += ["scripts/"+stem+".py" for _, stem in TOOLS.values()]
PROSE = {"README.md": ("readme", "Installation"), "SKILL.md": ("skill", "Skill instructions"),
         "NOTICE.md": ("notice", "Credits and terms"), "LICENSE": ("license", "MIT")}
for k in (*CHAPTERS, *TOOLS):
    PROSE["references/"+k+".md"] = (k, CHAPTERS.get(k) or TOOLS[k][0])
ESC = html.escape
LABELS_ZH = {
    "01 · Photos and base": "01 · 照片与底模",
    "02 · Registration": "02 · 标定",
    "03 · Surfaces": "03 · 修面",
    "04 · Assembly": "04 · 装配",
    "05 · Materials": "05 · 材质",
    "06 · Rendering": "06 · 渲染",
    "07 · Delivery": "07 · 验收",
    "Photo inventory": "照片筛选",
    "Camera fitting": "相机拟合",
    "Mesh audit": "网格审计",
    "Tire travel and subframes": "轮胎行程与子帧",
    "Matched passes": "同机位三图",
    "Cutouts and normals": "开孔与法线",
    "Paint and light cards": "银漆与灯卡",
    "Reflection probe": "反射探针",
    "Lighting measurements": "光位复算",
    "Installation": "安装与使用",
    "Skill instructions": "技能说明",
    "Credits and terms": "来源与许可"
}
TRANSLATED = (set(PROSE) - {"LICENSE"}) | {
    "agents/openai.yaml", "assets/case/NOTICE.md", "assets/guide/guide.js", "tools/guide.html.in",
    "index.html", *("assets/templates/" + t for t in TEMPLATES if t != "anchors.csv"),
}


def tr(english, chinese_text, chinese):
    return chinese_text if chinese else english


def source(path, chinese):
    p = Path(path)
    if chinese and path in TRANSLATED:
        return p.with_name(p.stem + ".zh-CN" + p.suffix).as_posix()
    return path



def local(path):
    p = ROOT/path
    if not p.is_file() or p.is_symlink() or p.resolve() != p.absolute():
        raise ValueError("Missing or linked input " + path)
    return p


def read(path):
    return local(path).read_text(encoding="utf-8")


def data(mime, raw):
    return "data:"+mime+";base64,"+base64.b64encode(raw).decode("ascii")


def picture(path):
    p = local(path)
    if p.suffix == ".png" and shutil.which("cwebp"):
        encoded = subprocess.check_output(["cwebp", "-quiet", "-q", "94", "-m", "5", "-sharp_yuv",
                                           "-metadata", "none", str(p), "-o", "-"])
        return data("image/webp", encoded)
    mime = {".jpg":"image/jpeg",".webp":"image/webp",".png":"image/png"}[p.suffix]
    return data(mime, p.read_bytes())


def download(path, portable, chinese=False):
    if path not in TEXT:
        raise ValueError("Unexpected link " + path)
    path = source(path, chinese)
    if portable:
        return data("text/plain;charset=utf-8", local(path).read_bytes())
    return path


def attachment(path, label, portable, chinese=False):
    url = download(path, portable, chinese)
    return f'<a class="line" href="{url}" download="{Path(path).name}">{ESC(label)} ↓</a>'


def transform(path, text, portable, chinese=False):
    result = markdown.markdown(text, extensions=["fenced_code", "tables", "sane_lists"])
    scope = BeautifulSoup(result, "html.parser")
    for table in scope.select("table"):
        table.wrap(scope.new_tag("div", attrs={"class":"tablebox", "tabindex":"0"}))
    resolve = lambda url: posixpath.normpath(posixpath.join(posixpath.dirname(path), url))
    for t in scope.select("img"):
        src = resolve(t["src"])
        if src not in MEDIA:
            raise ValueError("Unknown illustration " + src)
        if portable:
            del t["src"]
            t["data-src"] = src
        else:
            t["src"] = src
    for a in scope.select("a"):
        url = a["href"]
        if url.startswith("https://"):
            a["rel"] = "noopener noreferrer"
            a["target"] = "_blank"
            continue
        dest = resolve(url).replace(".zh-CN.", ".")
        if dest in PROSE:
            a["href"] = "#doc-"+PROSE[dest][0]
        elif dest == "index.html":
            a["href"] = "#top"
        elif dest in MEDIA:
            a["href"] = "#doc-fig-"+Path(dest).stem
        else:
            a["href"] = download(dest, portable, chinese)
            a["download"] = Path(dest).name
    for block in scope.select("pre > code"):
        if not block.text.endswith("\n"):
            block.append("\n")
    return str(scope)


def doc(path, portable, chinese=False):
    key, label = PROSE[path]
    text = read(source(path, chinese))
    if chinese:
        label = LABELS_ZH.get(label, label)
    if key == "skill":
        text = text.split("---\n", 2)[-1]
    # The reader has a persistent language switch. Drop the Markdown-only link.
    text = re.sub(r"(?m)^\[(?:简体中文|Chinese edition|English)\]\([\w.-]+\.md\)\n", "", text, count=1)
    if key == "license":
        content = "<h1>MIT License</h1><pre>"+ESC(text.strip())+"</pre>"
    else:
        content = transform(path, text, portable, chinese)
    if key in TOOLS:
        download_link = attachment("scripts/"+TOOLS[key][1]+".py", tr("Save chapter script", "保存本章脚本", chinese), portable, chinese)
        content += "<p>"+download_link+"</p>"
    content += '<p class="byline">© 2026 Tailai Lihe　·　'
    if key != "notice":
        content += '<a href="#doc-notice">' + tr('Credits and image terms', '署名与案例图使用范围', chinese) + '</a>'
    else:
        content += '<a href="#doc-license">' + tr('MIT license', 'MIT 许可全文', chinese) + '</a>'
    content += "</p>"
    return f'<template id="article-{key}" data-label="{label}">{content}</template>'


def wipe(key, left, right, a, b, ratio, pct, what, chinese=False):
    return f'''<div class="wipe" id="{key}" style="--ar:{ratio};--cut:{pct}%" data-a="{a}" data-b="{b}">
<img id="{key}-right" src="assets/{right}" alt="{what} · {b}" draggable="false">
<img id="{key}-left" class="before" src="assets/{left}" alt="{what} · {a}" draggable="false">
<span class="tag left">{a}</span><span class="tag right">{b}</span>
<span class="wire" aria-hidden="true"><i>↔</i></span>
<input type="range" min="0" max="100" aria-label="{what}{tr(", drag to set the left image width", "，拖动改变左图占比", chinese)}" value="{pct}"></div>'''


def shots(chinese=False):
    rows = list(csv.reader(read(source("assets/templates/shots.csv", chinese)).splitlines()))[1:]
    labels = [tr("ID", "编号", chinese),tr("Part", "部位", chinese),tr("View", "机位", chinese),tr("Question", "要判断的事", chinese),tr("Keep in frame", "画面中保留", chinese)]
    return ("<table><thead><tr>"+"".join("<th>"+v+"</th>" for v in labels)+"</tr></thead><tbody>"
            +"".join("<tr>"+"".join("<td>"+ESC(v)+"</td>" for v in r[:5])+"</tr>" for r in rows)
            +"</tbody></table>")


def render(portable, chinese=False):
    raw = read(source("tools/guide.html.in", chinese))
    attach = lambda p, t: attachment(p, t, portable, chinese)
    docs = "\n".join(doc(path, portable, chinese) for path in PROSE)
    for key, label in [("sun-front",tr("A · Front", "A　偏前光", chinese)),("sun-side",tr("B · Side", "B　侧光", chinese)),("sun-clean",tr("C · Side, wear off", "C　侧光关磨耗", chinese))]:
        docs += f'''<template id="article-fig-{key}" data-label="Sonoma · F28">
<h1>{label}</h1><img src="assets/case/{key}.png" alt="{label}">
<p>{tr("No. 159 images © Tailai Lihe ·", "159 案例图 © Tailai Lihe　·", chinese)}　<a href="#doc-notice">{tr("Display with tutorial only", "仅随本教程展示", chinese)}</a></p></template>'''
    paint = "references/finishes.md"
    silver = read(source(paint, chinese)).split(tr("## Build a silver paint sample\n", "## 搭一块银漆\n", chinese), 1)[1].split("\n## ", 1)[0]
    cyc = "references/rendering.md"
    settings = read(source(cyc, chinese)).split(tr("## Cycles settings\n", "## Cycles 记录卡\n", chinese), 1)[1]
    assets = {path:picture(path) for path in MEDIA} if portable else {}
    media = json.dumps(assets, ensure_ascii=False, separators=(",",":"))
    checks = [tr("I checked the vehicle revision, assembly state and sources", "车型版本、装配状态和素材来源已经核对", chinese), tr("A second view matches and I recorded the worst residual", "独立机位也能对上，记录了误差最大的点", chinese),
              tr("I inspected silhouettes, openings and reflections in clay and gloss", "白模与光泽素面的反光、轮廓和开孔符合预期", chinese), tr("I checked intersections, protected parts, vinyl and UVs", "没有新增穿插，保护件、贴膜和 UV 已复查", chinese),
              tr("I reviewed color and, for animation, consecutive frames, tire travel and subframes", "原材质已实看，动画另查连续帧、轮胎行程和子帧", chinese), tr("I kept a rollback version and verified permissions and credits", "保留回退版本，发布范围和署名已确认", chinese)]
    fields = dict(
        LANG="" if portable else (
            '<a class="language" href="index.html" lang="en" hreflang="en">English</a>' if chinese else
            '<a class="language" href="index.zh-CN.html" lang="zh-CN" hreflang="zh-CN">简体中文</a>'),
        HERO=wipe("hero","case/laguna-clay.png","case/laguna.png",tr("Clay", "白模", chinese),"Cycles","16/9",39,tr("Laguna, same frame", "拉古纳同帧", chinese), chinese),
        RIDE=wipe("ride","case/ride-before.webp","case/ride-after.webp",tr("C1 stock", "C1 原厂", chinese),tr("J2 lowered", "J2 降低", chinese),"2/1",50,tr("Ride height", "车高阶段", chinese), chinese),
        HOOD=wipe("hood","case/hood-crease.jpg","case/hood-survey.jpg",tr("Before", "修复前", chinese),tr("After", "修复后", chinese),"1104/900",50,tr("Twin hood vents", "机盖双槽", chinese), chinese),
        TRAVEL=wipe("travel","case/jounce-before.webp","case/jounce-after.webp",tr("Original", "原轨迹", chinese),tr("Revised", "修正后", chinese),"2/1",48,tr("Right front on the curb", "右前轮压肩", chinese), chinese),
        NORMAL=wipe("normal","lab/automatic.png","lab/restored.png",tr("Automatic", "自动", chinese),tr("Restored", "恢复法线", chinese),"16/9",50,tr("Cutout coupon", "通用开孔试片", chinese), chinese),
        CHECKS="".join('<label><input type="checkbox">'+txt+'</label>' for txt in checks),
        SHOTS=shots(chinese), PAINTSET=transform(paint, silver.strip(), portable, chinese), RENDERSET=transform(cyc, settings.strip(), portable, chinese),
        SOURCEFILES="".join(attach("assets/templates/"+k+".csv",t) for k,t in
                        [("shots",tr("Shot list", "机位清单", chinese)),("sources",tr("Sources", "来源表", chinese)),("observations",tr("Photos", "照片表", chinese)),("cameras",tr("Cameras", "机位记录", chinese)),("anchors",tr("Anchors", "标定点", chinese))]),
        REVISION=attach("assets/templates/revision.md",tr("Revision log", "本轮改动模板", chinese)),
        SKILLFILE=attach("SKILL.md",tr("Save SKILL.md only", "仅保存 SKILL.md 文本", chinese)),
        TOOLS="".join(f'<a href="#doc-{k}"><span>{LABELS_ZH[label] if chinese else label}</span><i>{name}.py</i><b>↗</b></a>'
                      for k,(label,name) in TOOLS.items()),
        DOCS=docs, MEDIA='<script type="application/json" id="media">'+media+'</script>',
        STYLE='<link rel="stylesheet" href="assets/guide/guide.css">',
        SCRIPT='<script src="'+source("assets/guide/guide.js", chinese)+'"></script>',
        EDITION=tr("v1.1 / Offline handbook · Use the bundled originals for measurements. Run scripts in this skill directory.", "v1.1　/　离线图册　·　随包图像为光位复算原件。请在包目录运行脚本。", chinese)
    )
    if portable:
        fields.update(
            STYLE="<style>"+read("assets/guide/guide.css")+"</style>",
            SCRIPT="<script>"+read(source("assets/guide/guide.js", chinese))+"</script>",
            EDITION=tr("v1.1 / Portable edition · Images are for reading. Use the full ZIP for installation and 16-bit measurements.", "v1.1　/　单文件阅读版　·　内嵌图像供阅读。安装技能、复算原始 16 位像区请用完整 ZIP。", chinese)
        )
    for k,v in fields.items():
        key = "@@"+k+"@@"
        if key not in raw:
            raise ValueError("Missing placeholder "+key)
        raw = raw.replace(key,v)
    if portable:
        raw = re.sub(r'(<img\b[^>]*?)\ssrc="(assets/[^"]+)"', r'\1 data-src="\2"', raw)
    if re.search(r"@@[A-Z]+@@",raw):
        raise ValueError("Unresolved placeholder")
    return raw


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--portable", type=Path, help="Also write an independent HTML at this path")
    cli.add_argument("--check", action="store_true", help="Compare the local index without writing")
    cli.add_argument("--zh", action="store_true", help="Use Simplified Chinese for --portable")
    args = cli.parse_args()
    if args.zh and not args.portable:
        cli.error("Use --zh with --portable. The regular build writes both languages.")

    if args.check and args.portable:
        cli.error("Use --check alone")
    if args.portable and (args.portable.exists() or args.portable.is_symlink()
                          or args.portable.suffix.lower() != ".html"):
        cli.error("Specify a new .html file")

    for key in (*MEDIA, *TEXT):
        local(key)
    for chinese in (False, True):
        name = source("index.html", chinese)
        out = ROOT / name
        if out.is_symlink():
            cli.error("Refuse to replace a symlink")
        page = render(False, chinese)
        if args.check:
            if page != read(name):
                raise SystemExit("Rebuild " + name)
            print("Checked", name)
        else:
            out.write_text(page, encoding="utf-8")
            print("Built", name)
    if args.portable:
        with args.portable.open("x", encoding="utf-8") as out_file:
            out_file.write(render(True, args.zh))
        print("Built portable handbook")


if __name__ == "__main__":
    main()
