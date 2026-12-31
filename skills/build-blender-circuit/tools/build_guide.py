# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Build the offline reader from the public Markdown sources. No network I/O."""
import argparse
import base64
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path, PurePosixPath
import posixpath
import re

from bs4 import BeautifulSoup
from PIL import Image
import markdown

from release_files import (ATTACHMENTS, FILES, LAB, PLATES as MEDIA, ROOT, local,
                           reviewed_images, safe_text, text)
CHAPTERS = [
    ("route", "路线与底模", "年份、分支和可用的公开模型", "fork-wide"),
    ("capture", "照片与车载", "选原片，按显示时间取证，估算像素", "cones-ref"),
    ("registration", "米制配准", "从正射影像到高程与横断面", "fork"),
    ("pose", "单帧定位", "用已知三维地标反求相机", "roadside"),
    ("workshop", "弯道实验", "生成可编辑的 80 米练习弯", "corner-color"),
    ("curbs", "路肩与白线", "分辨齿距、凸脊、收束和底座越线", "teeth-sonoma"),
    ("asphalt", "柏油与胶痕", "复算亮粒，拆开骨料与积胶", "asphalt-new"),
    ("landscape", "地形与植被", "校正坡形、冠层和草叶背光", "ridge-after"),
    ("buildings", "建筑与围网", "从屋檐、桥底到牌面和墙脚", "pit-new"),
    ("air", "天空与空气", "匹配云层、投影和空气透视", "ridge-sun"),
    ("vehicle", "车辆与地面", "用轮胎接触和银漆倒影验收", "sonoma-color"),
    ("cycles", "相机与渲染", "把采样噪声和成像问题分开", "hood-color"),
    ("review", "沿圈审片", "生成自己的实拍与渲染对照板", "yellow-ref"),
    ("audit", "工程审计", "对比两次保存后的道路、机位和外链", "laguna-clay"),
    ("release", "交付与开源", "带走可复用的流程，保护原始资产", "contact-color"),
]
GROUPS = [(0, "现场与资料"), (4, "几何与路面"), (7, "地景与光照"), (10, "摄影与成像"), (12, "检查与交付")]

# The order inside a plate controls reading order. 'wipe' means two aligned views.
PLATES = [
    ("chase", "vehicle", "Sonoma", "159 号车的侧向跟拍", "A · F0040", "wipe",
     "同一机位，看车门号码、轮圈与看台的拖影。光泽面映出了路旁的地面。",
     "sonoma-clay|白模", "sonoma-color|Cycles 渲染"),
    ("yellow", "curbs", "Sonoma", "黄肩在哪一侧", "T5 · F7907", "row",
     "先沿白线往远处看。黄肩在草侧起坡，右路缘是量取约 100 mm 峰高的基准。",
     "yellow-ref|前摄实拍", "yellow-old|修前模型", "yellow-new|修后模型"),
    ("straight", "vehicle", "Laguna Seca", "车头的银漆和轮下窄影", "H1 · F1853", "wipe",
     "对齐前铲、轮胎和长影。白模分辨率较低，适合对轮廓和机位。",
     "laguna-clay|白模", "laguna-color|Cycles 渲染"),
    ("valley", "air", "Thunderhill", "同一坡顶，两种天气", "T9 · E037", "wipe",
     "同一套几何与相机。切换整套天空和照明，看红杆、树下暗部与远山。",
     "ridge-grey|阴天渲染", "ridge-sun|晴天渲染"),
    ("cones", "curbs", "Sonoma", "车没碰到，底座也可能越线", "T11 · F9478", "row",
     "对照左墙旁的导线与锥桶底座。轨迹离开锥桶并不能证明它们都在主路以外。",
     "cones-ref|前摄实拍", "cones-old|修前模型", "cones-new|修后模型"),
    ("texture", "asphalt", "Laguna Seca", "去掉柏油上的碎白点", "CAM 16", "wipe",
     "两张均为渲染。看胶痕的走向和亮颗粒的密度，旧材质和输出处理都发生过变化。",
     "asphalt-old|旧版渲染", "asphalt-new|重铺外观"),
    ("paint", "vehicle", "Sonoma", "转太阳，还是改车漆", "V25 · F0028", "row",
     "先动光照和相关遮挡，再单独关磨耗。对照车标下方与门板的亮度变化。",
     "sun-front|A · 正面光", "sun-side|B · 改侧光", "sun-clean|C · 关磨耗"),
    ("cut", "workshop", "虚构弯道", "上色前能不能数出齿", "11 M · R", "wipe",
     "这一段可以直接生成。换成每格五齿，观察白模阴影与漆块数的关系。",
     "corner-clay|练习白模", "corner-color|着色版"),
    ("overview", "route", "Thunderhill", "认清 T5 的两条支路", "EAST BYPASS", "row",
     "从斜俯视转回驾驶位。黄色锥桶分出了右支，越过左侧坡顶后谷底逐渐出现。",
     "fork-wide|A02 · 分流口", "fork|E018 · 入弯", "crest|E020 · 越顶"),
    ("tier", "route", "Sonoma", "看台下的草带和刹车痕", "T4 · SO17", "row",
     "白模保留边线。后两版的路肩、坡形、材质与光线均有调整。",
     "track-clay|结构白模", "track-old|早期渲染", "track-new|修订渲染"),
    ("yellow-low", "curbs", "Sonoma", "换个高度量路缘", "T5 · LOW", "single",
     "看起坡位置和高点。通过实际路缘 Z 复核齿高，不能只看正面颜色。",
     "yellow-low|低机位检查"),
    ("teeth", "curbs", "跨场对照", "锯齿和漆块的关系", "T8A · T10", "row",
     "两地的断面不同。Laguna 这段每格一齿，Sonoma 这段每格约五齿。",
     "teeth-laguna|Laguna · 弯心右侧", "teeth-sonoma|Sonoma · 入弯左侧"),
    ("narrow", "curbs", "Laguna Seca", "白线有多长，在哪里变窄", "T11 · F8903", "single",
     "追踪最后一格红漆后的两条边，检查宽度是否真的在缩小。", "line-taper|白漆收束"),
    ("repair", "asphalt", "Thunderhill", "只换道路表面", "T4 · E017", "wipe",
     "天气和镜头相同，观察补铺边缘、封缝与高光是否跟着表面变化。",
     "surface-weather|旧地面，同光照", "surface-final|新版地面"),
    ("hill", "landscape", "Sonoma", "山脊和树群", "T1 · SO06", "wipe",
     "先认鞍部和近坡遮挡，再看树群密度。两版的照明也有变化。",
     "hill-old|早期", "hill-new|修订"),
    ("extra", "landscape", "Thunderhill", "补航片带来多少变化", "T9 · E037", "wipe",
     "对比红杆后的小沟和消失点两侧。这里改善的是地表细节，山脊高度基本不动。",
     "ridge-before|V03", "ridge-after|V03b"),
    ("island", "landscape", "Sonoma", "右岛的草、土和凸肩", "T7 · SO40", "wipe",
     "草地和磨耗需要联动。核对压实带、土壤和路肩怎样相接。",
     "island-old|早期", "island-new|修订"),
    ("turf", "landscape", "Thunderhill", "把草压倒再露出土层", "T2 · E009", "wipe",
     "看左边两道车辙、草高和边缘裸土，换季保留相同的坡形。",
     "grass-old|返青前", "grass-new|当季与压痕"),
    ("roof", "buildings", "Sonoma", "直道左边是一群建筑", "T1 · SO03", "wipe",
     "沿着大檐口向后认第二栋楼，玻璃、百叶和雨棚需要分开。",
     "pit-old|旧建筑", "pit-new|复建后"),
    ("stand", "buildings", "Sonoma", "看台到哪儿结束", "T7 · SO39", "wipe",
     "从左侧的看台终点找到岛尖，再看围墙、两列锥桶与草坡。",
     "stand-old|早期", "stand-new|修订"),
    ("mesh", "buildings", "Thunderhill", "桥下能不能看清背面", "E052", "single",
     "检查牌面、护墙头、网片和桥下曝光。", "roadside|后直道 · 渲染"),
    ("air", "air", "Sonoma", "雾怎么会离得越远越淡", "E · F0234", "wipe",
     "观察车尾、车库和远坡的层次。此组同时修订了建筑，锥桶位置另看 T11。",
     "air-old|V32", "air-new|V33"),
    ("tyre", "vehicle", "Laguna Seca", "车轮刚压过内弯", "H4 · F2048", "wipe",
     "看车辆落点和红白块。靠远景无法排除轮胎穿入，需要接触距离复测。",
     "contact-clay|高位白模", "contact-color|高位渲染"),
    ("hood", "cycles", "Laguna Seca", "机盖反射里的天空", "H3 · F1986", "wipe",
     "两张均为模型。先看坡顶及机盖位置，再看栏杆边缘与运动方向。",
     "hood-clay|车载白模", "hood-color|车载渲染"),
    ("profile", "workshop", "虚构弯道", "低机位、数齿与俯视", "LAB · 80 M", "row",
     "实验片段的三个视角。右侧短升长降，左侧一格五齿，上方看两段的起止。",
     "tooth|单齿", "multi|密齿", "wide|俯视与位置"),
    ("backing", "workshop", "虚构弯道", "黄肩下方的黑缝", "LAB · 37.2 M", "wipe",
     "放大看左上方的黄肩外缘。同一相机和灯光。底面沿 Z 轴进入支承面后，外缘的悬空黑缝消失。画幅右上方的空白处是练习切片边界。",
     "verge-open|固定底厚", "verge-closed|沿竖直方向封边"),
]


def escape_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')


def render_doc(rel, book, plates, alts, inlined, attachments):
    raw = text(rel)
    if rel == 'SKILL.md':
        raw = raw.split('---\n', 2)[-1]
    s = BeautifulSoup(markdown.markdown(raw, extensions=['tables','fenced_code','sane_lists']),
                      'html.parser')
    title = s.h1.get_text()
    s.h1.decompose()
    for i, h in enumerate(s.select('h2')):
        h['id'] = f"{book}-s{i+1}"
    for a in s.find_all('a', href=True):
        link = a["href"]
        if link.startswith("https://"):
            a['rel'] = 'noopener noreferrer'
            a['target'] = '_blank'
            continue
        path = posixpath.normpath(str(PurePosixPath(rel).parent/link))
        if path not in FILES or path in MEDIA:
            raise ValueError(f'{rel} references {link}')
        if path.startswith('references/') and path.endswith('.md'):
            a['href'] = '#'+Path(path).stem
        elif path in ("LICENSE","NOTICE.md","README.md","SKILL.md","index.html"):
            a['href'] = {'LICENSE':'#license', 'NOTICE.md':'#notice','README.md':'#readme',
                         'SKILL.md':'#skill','index.html':'#home'}[path]
        elif inlined:
            if path.startswith('tools/'):
                a['href'] = '#readme'
            elif path in ATTACHMENTS:
                a['href'] = '#tools'
                a['data-file'] = path
                attachments[path] = text(path)
            else:
                raise ValueError(link)
        else:
            a['href'] = path
            a['download'] = path.split('/')[-1]
    for img in s.find_all("img"):
        src = posixpath.normpath(str(PurePosixPath(rel).parent/img["src"]))
        if src not in MEDIA or not img.get("alt", "").strip():
            raise ValueError(f"Unapproved plate or missing caption in {rel}")
        stem = Path(src).stem
        alts.setdefault(stem, img["alt"])
        img['data-pic'] = stem
        del img["src"]
    def make_gallery(images, host):
        keys = [im['data-pic'] for im in images]
        matched = next((p for p in plates if [img[0] for img in p['frames']] == keys), None)
        if matched:
            ref = matched['id']
        elif len(keys) == 1:
            ref = 'image:'+keys[0]
        else:
            raise ValueError(f"Unmapped figure {keys}")
        fig = s.new_tag('div', attrs={'class':'examples','data-plate':ref})
        host.append(fig)
    for table in list(s.find_all('table')):
        if table.find("img"):
            host = s.new_tag('div', attrs={'class':'figures'})
            for row in table.select("tbody tr"):
                make_gallery(row.find_all("img"), host)
            table.replace_with(host)
        else:
            table.wrap(s.new_tag('div', attrs={'class':'tablebox','tabindex':"0"}))
    for p in list(s.find_all('p')):
        if p.img:
            host = s.new_tag('div', attrs={'class':'figures'})
            make_gallery(p.find_all('img'), host)
            p.replace_with(host)
    if s.img:
        raise ValueError(rel)
    return title, str(s)


def render(inlined):
    plates = []
    for pid, chapter, place, name, ref, mode, hint, *pics in PLATES:
        plates.append(dict(id=pid, page=chapter, place=place, title=name, ref=ref,
                           mode=mode, hint=hint, frames=[v.split('|') for v in pics]))
    docs, alts, attachments = {}, {}, {}
    for slug in [c[0] for c in CHAPTERS]+['notice','readme','skill']:
        path = {'notice':'NOTICE.md','readme':'README.md','skill':'SKILL.md'}.get(
            slug, 'references/'+slug+'.md')
        docs[slug] = render_doc(path, slug, plates, alts, inlined, attachments)
    if inlined and set(attachments) != ATTACHMENTS:
        raise ValueError('Attachment mismatch: '+str(set(attachments) ^ ATTACHMENTS))
    approved = reviewed_images()
    pics = {}
    for pid in sorted({p[0] for group in plates for p in group['frames']}):
        folder = 'lab' if pid in LAB else 'case'
        src = 'assets/'+folder+'/'+pid+'.webp'
        im = approved[src]
        with Image.open(BytesIO(im)) as image:
            w, h = image.size
            if (image.format != "WEBP" or image.n_frames != 1 or w*h > 16000000
                    or any(image.info.get(k) for k in ("exif","icc_profile","xmp"))):
                raise ValueError('Unexpected image properties in '+src)
            image.load()
        if inlined:
            src = 'data:image/webp;base64,'+base64.b64encode(im).decode('ascii')
        pics[pid] = [src, w, h, alts[pid], folder]
    if set(pics) != set(alts) or len(pics) != len(approved) or len(pics) != 55:
        raise ValueError(f'Image census failure {set(pics)^set(alts)}')
    shots = list(csv.DictReader(StringIO(text('assets/templates/shots.csv'))))
    if len(shots) != 12 or len({q['id'] for q in shots}) != 12:
        raise ValueError('Check field list')
    content = dict(chapters=CHAPTERS, groups=GROUPS, docs=docs, plates=plates, shots=shots,
                   files=attachments, images=pics, inline=inlined, license=text('LICENSE'))
    template = text("tools/reader.html.in")
    return template.replace("/* GUIDE_CSS */", text("tools/reader.css")).replace(
        "/* GUIDE_JS */", text("tools/reader.js")).replace("{{BOOK}}", escape_json(content))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--standalone", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = render(False)
    out = ROOT/"index.html"
    if out.is_symlink() or out.exists() and local('index.html') != out:
        raise SystemExit('Check index.html file type')
    safe_text('index.html', data.encode('utf-8'))
    if args.check:
        if text('index.html') != data:
            raise SystemExit("index.html is stale")
        print("Reader matches sources.")
        return
    if args.standalone:
        dest = args.standalone.expanduser().absolute()
        if ROOT in dest.resolve().parents or dest.suffix.lower() != '.html':
            raise SystemExit("Use a new HTML file outside the skill.")
        single = render(True)
        with dest.open("x", encoding="utf-8", newline="\n") as f:
            f.write(single)
    with out.open('w', encoding="utf-8", newline="\n") as f:
        f.write(data)
    print("Generated 15 chapters, 26 plates and 55 images.")


if __name__ == '__main__':
    main()
