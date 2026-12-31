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
    "evidence": "01 · 照片与底模", "registration": "02 · 标定",
    "surfaces": "03 · 修面", "assemblies": "04 · 装配",
    "finishes": "05 · 材质", "rendering": "06 · 渲染", "delivery": "07 · 验收",
}
TOOLS = {
    "photo-tool": ("照片筛选", "photo_evidence"),
    "camera-tool": ("相机拟合", "fit_camera"),
    "audit-tool": ("网格审计", "audit_mesh"),
    "suspension": ("轮胎行程与子帧", "check_sweep"),
    "passes-tool": ("同机位三图", "review_passes"),
    "normal-lab": ("开孔与法线", "normal_lab"),
    "paint-tool": ("银漆与灯卡", "paint_lab"),
    "probe-tool": ("反射探针", "reflection_probe"),
    "light-tool": ("光位复算", "measure_light"),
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
PROSE = {"README.md": ("readme", "安装与使用"), "SKILL.md": ("skill", "技能说明"),
         "NOTICE.md": ("notice", "来源与许可"), "LICENSE": ("license", "MIT")}
for k in (*CHAPTERS, *TOOLS):
    PROSE["references/"+k+".md"] = (k, CHAPTERS.get(k) or TOOLS[k][0])
ESC = html.escape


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


def download(path, portable):
    if path not in TEXT:
        raise ValueError("Unexpected link " + path)
    if portable:
        return data("text/plain;charset=utf-8", local(path).read_bytes())
    return path


def attachment(path, label, portable):
    url = download(path, portable)
    return f'<a class="line" href="{url}" download="{Path(path).name}">{ESC(label)} ↓</a>'


def transform(path, text, portable):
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
        dest = resolve(url)
        if dest in PROSE:
            a["href"] = "#doc-"+PROSE[dest][0]
        elif dest == "index.html":
            a["href"] = "#top"
        elif dest in MEDIA:
            a["href"] = "#doc-fig-"+Path(dest).stem
        else:
            a["href"] = download(dest, portable)
            a["download"] = Path(dest).name
    for block in scope.select("pre > code"):
        if not block.text.endswith("\n"):
            block.append("\n")
    return str(scope)


def doc(path, portable):
    key, label = PROSE[path]
    text = read(path)
    if key == "skill":
        text = text.split("---\n", 2)[-1]
    if key == "license":
        content = "<h1>MIT License</h1><pre>"+ESC(text.strip())+"</pre>"
    else:
        content = transform(path, text, portable)
    if key in TOOLS:
        download_link = attachment("scripts/"+TOOLS[key][1]+".py", "保存本章脚本", portable)
        content += "<p>"+download_link+"</p>"
    content += '<p class="byline">© 2026 Tailai Lihe　·　'
    if key != "notice":
        content += '<a href="#doc-notice">署名与案例图使用范围</a>'
    else:
        content += '<a href="#doc-license">MIT 许可全文</a>'
    content += "</p>"
    return f'<template id="article-{key}" data-label="{label}">{content}</template>'


def wipe(key, left, right, a, b, ratio, pct, what):
    return f'''<div class="wipe" id="{key}" style="--ar:{ratio};--cut:{pct}%" data-a="{a}" data-b="{b}">
<img id="{key}-right" src="assets/{right}" alt="{what} · {b}" draggable="false">
<img id="{key}-left" class="before" src="assets/{left}" alt="{what} · {a}" draggable="false">
<span class="tag left">{a}</span><span class="tag right">{b}</span>
<span class="wire" aria-hidden="true"><i>↔</i></span>
<input type="range" min="0" max="100" aria-label="{what}，拖动改变左图占比" value="{pct}"></div>'''


def shots():
    rows = list(csv.reader(read("assets/templates/shots.csv").splitlines()))[1:]
    labels = ["编号","部位","机位","要判断的事","画面中保留"]
    return ("<table><thead><tr>"+"".join("<th>"+v+"</th>" for v in labels)+"</tr></thead><tbody>"
            +"".join("<tr>"+"".join("<td>"+ESC(v)+"</td>" for v in r[:5])+"</tr>" for r in rows)
            +"</tbody></table>")


def render(portable):
    raw = read("tools/guide.html.in")
    attach = lambda p, t: attachment(p, t, portable)
    docs = "\n".join(doc(path, portable) for path in PROSE)
    for key, label in [("sun-front","A　偏前光"),("sun-side","B　侧光"),("sun-clean","C　侧光关磨耗")]:
        docs += f'''<template id="article-fig-{key}" data-label="Sonoma · F28">
<h1>{label}</h1><img src="assets/case/{key}.png" alt="{label}">
<p>159 案例图 © Tailai Lihe　·　<a href="#doc-notice">仅随本教程展示</a></p></template>'''
    paint = "references/finishes.md"
    silver = read(paint).split("## 搭一块银漆\n", 1)[1].split("\n## ", 1)[0]
    cyc = "references/rendering.md"
    settings = read(cyc).split("## Cycles 记录卡\n", 1)[1]
    assets = {path:picture(path) for path in MEDIA} if portable else {}
    media = json.dumps(assets, ensure_ascii=False, separators=(",",":"))
    checks = ["车型版本、装配状态和素材来源已经核对", "独立机位也能对上，记录了误差最大的点",
              "白模与光泽素面的反光、轮廓和开孔符合预期", "没有新增穿插，保护件、贴膜和 UV 已复查",
              "原材质已实看，动画另查连续帧、轮胎行程和子帧", "保留回退版本，发布范围和署名已确认"]
    fields = dict(
        HERO=wipe("hero","case/laguna-clay.png","case/laguna.png","白模","Cycles","16/9",39,"拉古纳同帧"),
        RIDE=wipe("ride","case/ride-before.webp","case/ride-after.webp","C1 原厂","J2 降低","2/1",50,"车高阶段"),
        HOOD=wipe("hood","case/hood-crease.jpg","case/hood-survey.jpg","修复前","修复后","1104/900",50,"机盖双槽"),
        TRAVEL=wipe("travel","case/jounce-before.webp","case/jounce-after.webp","原轨迹","修正后","2/1",48,"右前轮压肩"),
        NORMAL=wipe("normal","lab/automatic.png","lab/restored.png","自动","恢复法线","16/9",50,"通用开孔试片"),
        CHECKS="".join('<label><input type="checkbox">'+txt+'</label>' for txt in checks),
        SHOTS=shots(), PAINTSET=transform(paint, silver.strip(), portable), RENDERSET=transform(cyc, settings.strip(), portable),
        SOURCEFILES="".join(attach("assets/templates/"+k+".csv",t) for k,t in
                        [("shots","机位清单"),("sources","来源表"),("observations","照片表"),("cameras","机位记录"),("anchors","标定点")]),
        REVISION=attach("assets/templates/revision.md","本轮改动模板"),
        SKILLFILE=attach("SKILL.md","仅保存 SKILL.md 文本"),
        TOOLS="".join(f'<a href="#doc-{k}"><span>{label}</span><i>{name}.py</i><b>↗</b></a>'
                      for k,(label,name) in TOOLS.items()),
        DOCS=docs, MEDIA='<script type="application/json" id="media">'+media+'</script>',
        STYLE='<link rel="stylesheet" href="assets/guide/guide.css">',
        SCRIPT='<script src="assets/guide/guide.js"></script>',
        EDITION="v1.1　/　离线图册　·　随包图像为光位复算原件。请在包目录运行脚本。"
    )
    if portable:
        fields.update(
            STYLE="<style>"+read("assets/guide/guide.css")+"</style>",
            SCRIPT="<script>"+read("assets/guide/guide.js")+"</script>",
            EDITION="v1.1　/　单文件阅读版　·　内嵌图像供阅读。安装技能、复算原始 16 位像区请用完整 ZIP。"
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
    args = cli.parse_args()
    out = ROOT/"index.html"
    if args.check and args.portable:
        cli.error("Use --check alone")
    if args.portable and (args.portable.exists() or args.portable.is_symlink()
                          or args.portable.suffix.lower() != ".html"):
        cli.error("Specify a new .html file")
    if out.is_symlink():
        cli.error("Refuse to replace a symlink")
    for key in (*MEDIA, *TEXT):
        local(key)
    page = render(False)
    if args.check:
        if page != read("index.html"):
            raise SystemExit("Rebuild index.html")
        print("Local handbook is current")
        return
    out.write_text(page, encoding="utf-8")
    print("Built index.html")
    if args.portable:
        with args.portable.open("x", encoding="utf-8") as out_file:
            out_file.write(render(True))
        print("Built portable handbook")


if __name__ == "__main__":
    main()
