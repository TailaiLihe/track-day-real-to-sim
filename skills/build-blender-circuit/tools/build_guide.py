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
                           reviewed_images, safe_text, text, edition)
import labels_zh

CHAPTERS = [
    ("route", "Layout and base mesh", "Model year, forks and public starting points", "fork-wide"),
    ("capture", "Photos and onboard", "Select originals, sample by time and check pixels", "cones-ref"),
    ("registration", "Metric registration", "From orthophotos to elevations and sections", "fork"),
    ("pose", "Camera pose", "Solve one view with known 3D landmarks", "roadside"),
    ("workshop", "Bend lab", "Generate an editable 80 m bend", "corner-color"),
    ("curbs", "Kerbs and lines", "Pitch, ridges, tapers and cone bases", "teeth-sonoma"),
    ("asphalt", "Asphalt and rubber", "Measure flecks and separate aggregate from rubber", "asphalt-new"),
    ("landscape", "Terrain and plants", "Match slopes, canopies and backlit grass", "ridge-after"),
    ("buildings", "Buildings and fences", "Eaves, bridges, signs and wall bases", "pit-new"),
    ("air", "Sky and atmosphere", "Match clouds, shadows and aerial perspective", "ridge-sun"),
    ("vehicle", "Tires and paint", "Check ground contact and silver reflections", "sonoma-color"),
    ("cycles", "Camera and rendering", "Separate sampling noise from image formation", "hood-color"),
    ("review", "Lap review", "Build an onboard and render comparison board", "yellow-ref"),
    ("audit", "Scene audit", "Compare roads, cameras and links in two saves", "laguna-clay"),
    ("release", "Release and handoff", "Share the method and protect source assets", "contact-color"),
]
GROUPS = [(0, "Fieldwork"), (4, "Road geometry"), (7, "Landscape and light"), (10, "Camera and car"), (12, "Review and handoff")]

# The order inside a plate controls reading order. 'wipe' means two aligned views.
PLATES = [
    ("chase", "vehicle", "Sonoma", "Tracking car 159", "A · F0040", "wipe",
     "Compare motion blur on the door number, rims and grandstand from the same camera. The glossy panels reflect the roadside.",
     "sonoma-clay|Clay", "sonoma-color|Cycles render"),
    ("yellow", "curbs", "Sonoma", "Which side is the yellow kerb on?", "T5 · F7907", "row",
     "Follow the white line into the distance. The kerb rises on the grass side, peaking about 100 mm above the right road edge.",
     "yellow-ref|Onboard", "yellow-old|Earlier model", "yellow-new|Revised model"),
    ("straight", "vehicle", "Laguna Seca", "Silver paint and a thin contact shadow", "H1 · F1853", "wipe",
     "Line up the splitter, tires and long shadow. Use the lower-resolution clay pass to compare silhouettes and framing.",
     "laguna-clay|Clay", "laguna-color|Cycles render"),
    ("valley", "air", "Thunderhill", "One crest in two kinds of weather", "T9 · E037", "wipe",
     "Same geometry and camera. Switch the sky and lighting together. Look at red poles, shadows below trees and distant hills.",
     "ridge-grey|Overcast", "ridge-sun|Sunny"),
    ("cones", "curbs", "Sonoma", "A cone base can still overlap the line", "T11 · F9478", "row",
     "Check the cone bases against the guide line by the left wall. A car can miss the cones even when the bases intrude.",
     "cones-ref|Onboard", "cones-old|Earlier model", "cones-new|Revised model"),
    ("texture", "asphalt", "Laguna Seca", "White flecks on asphalt", "CAM 16", "wipe",
     "Both images are renders. Look at the direction of rubber streaks and the density of bright grains. Both material and output processing changed.",
     "asphalt-old|Earlier render", "asphalt-new|Resurfaced look"),
    ("paint", "vehicle", "Sonoma", "Move the sun or change the paint?", "V25 · F0028", "row",
     "Change lighting and occlusion first, then disable wear separately. Compare brightness below the badge and on the door.",
     "sun-front|A · Front light", "sun-side|B · Side light", "sun-clean|C · Wear off"),
    ("cut", "workshop", "Practice bend", "Can you count teeth before painting?", "11 M · R", "wipe",
     "Generate this section yourself. Try five teeth per block and compare shadows in the clay pass with the number of paint blocks.",
     "corner-clay|Practice clay", "corner-color|Color pass"),
    ("overview", "route", "Thunderhill", "The two routes at T5", "EAST BYPASS", "row",
     "Move from an oblique overview to the driver’s seat. Yellow cones mark the right branch. The valley opens beyond the left crest.",
     "fork-wide|A02 · Fork", "fork|E018 · Entry", "crest|E020 · Crest"),
    ("tier", "route", "Sonoma", "Grass and braking marks below the stands", "T4 · SO17", "row",
     "The clay pass keeps the edge lines. Kerbs, slope shape, materials and lighting all changed between renders.",
     "track-clay|Clay", "track-old|Early render", "track-new|Revised render"),
    ("yellow-low", "curbs", "Sonoma", "Measure the edge from below", "T5 · LOW", "single",
     "Find the ramp start and peak. Verify tooth height against the actual edge Z coordinate. The paint alone cannot tell you the height.",
     "yellow-low|Low camera"),
    ("teeth", "curbs", "Across circuits", "Teeth per paint block", "T8A · T10", "row",
     "The profiles differ. This Laguna section has one tooth per block and the Sonoma section has about five.",
     "teeth-laguna|Laguna · Right apex", "teeth-sonoma|Sonoma · Left entry"),
    ("narrow", "curbs", "Laguna Seca", "Where does the white line taper?", "T11 · F8903", "single",
     "Follow both edges beyond the final red block and check whether the width decreases.", "line-taper|Paint taper"),
    ("repair", "asphalt", "Thunderhill", "Changing only the road surface", "T4 · E017", "wipe",
     "Weather and camera match. Inspect patch edges, sealant and highlights as the surface changes.",
     "surface-weather|Old surface", "surface-final|New surface"),
    ("hill", "landscape", "Sonoma", "Ridgelines and tree groups", "T1 · SO06", "wipe",
     "Locate the saddle and foreground occlusion before comparing canopy density. The lighting also changed.",
     "hill-old|Early", "hill-new|Revised"),
    ("extra", "landscape", "Thunderhill", "What did aerial images add?", "T9 · E037", "wipe",
     "Look at the gully behind the red poles and either side of the vanishing point. Ground detail improved while ridge elevation stayed nearly constant.",
     "ridge-before|V03", "ridge-after|V03b"),
    ("island", "landscape", "Sonoma", "Grass, soil and the raised island kerb", "T7 · SO40", "wipe",
     "Adjust vegetation and wear together. Check the junction of compacted ground, soil and kerb.",
     "island-old|Early", "island-new|Revised"),
    ("turf", "landscape", "Thunderhill", "Flatten grass and expose soil", "T2 · E009", "wipe",
     "Look for two ruts on the left, the blade height and exposed soil at the edge. The slope stays the same between seasons.",
     "grass-old|Before green-up", "grass-new|Season and ruts"),
    ("roof", "buildings", "Sonoma", "Buildings left of the straight", "T1 · SO03", "wipe",
     "Follow the large eaves toward the second building. Model glazing, louvers and canopies separately.",
     "pit-old|Old building", "pit-new|Rebuilt"),
    ("stand", "buildings", "Sonoma", "Where do the stands end?", "T7 · SO39", "wipe",
     "Trace the island tip from the end of the left stands. Then compare the wall, two lines of cones and grassy bank.",
     "stand-old|Early", "stand-new|Revised"),
    ("mesh", "buildings", "Thunderhill", "What can you see under the bridge?", "E052", "single",
     "Check sign faces, wall ends, fence mesh and exposure under the bridge.", "roadside|Back straight · Render"),
    ("air", "air", "Sonoma", "Why does haze fade in the distance?", "E · F0234", "wipe",
     "Compare depth at the tail, garages and distant slope. Buildings also changed here. See T11 for cone positions.",
     "air-old|V32", "air-new|V33"),
    ("tyre", "vehicle", "Laguna Seca", "The inside wheels cross the kerb", "H4 · F2048", "wipe",
     "Check the landing against the red and white blocks. Measure contact distance to rule out tire penetration hidden by the wide view.",
     "contact-clay|High clay view", "contact-color|High render"),
    ("hood", "cycles", "Laguna Seca", "Sky reflected in the hood", "H3 · F1986", "wipe",
     "Both views are simulated. Compare the crest and hood first, then the rail edges and direction of motion.",
     "hood-clay|Onboard clay", "hood-color|Onboard render"),
    ("profile", "workshop", "Practice bend", "A low view, tooth count and plan view", "LAB · 80 M", "row",
     "Three views of the exercise. The right side rises quickly then falls slowly. The left has five teeth per block. Check both ends from above.",
     "tooth|Single tooth", "multi|Dense teeth", "wide|Plan view"),
    ("backing", "workshop", "Practice bend", "A dark gap under the yellow kerb", "LAB · 37.2 M", "wipe",
     "Enlarge the upper-left outer edge. Camera and light are unchanged. Extending the base down the Z axis into its support closes the gap. The empty area at upper right marks the edge of the practice section.",
     "verge-open|Fixed base thickness", "verge-closed|Vertical closure"),
]


def escape_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')


def render_doc(rel, book, plates, alts, inlined, attachments, zh=False):
    raw = text(edition(rel, zh))
    if rel == 'SKILL.md':
        raw = raw.split('---\n', 2)[-1]
    # The reader has a persistent language switch. Drop the Markdown-only link.
    raw = re.sub(r"(?m)^\[(?:简体中文|Chinese edition|English)\]\([\w.-]+\.md\)\n", "", raw, count=1)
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
        if path.endswith(('.md', '.html')):
            path = path.replace('.zh-CN.', '.')
        if path.startswith('references/') and path.endswith('.md'):
            a['href'] = '#'+Path(path).stem
        elif path in ("LICENSE","NOTICE.md","README.md","SKILL.md","index.html"):
            a['href'] = {'LICENSE':'#license', 'NOTICE.md':'#notice','README.md':'#readme',
                         'SKILL.md':'#skill','index.html':'#home'}[path]
        elif inlined:
            if path.startswith('tools/'):
                a['href'] = '#readme'
            elif path.replace('.zh-CN.', '.') in ATTACHMENTS:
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


def render(inlined, zh=False):
    chapters, groups, figures = ((labels_zh.CHAPTERS, labels_zh.GROUPS, labels_zh.PLATES)
                                 if zh else (CHAPTERS, GROUPS, PLATES))
    plates = []
    for pid, chapter, place, name, ref, mode, hint, *pics in figures:
        plates.append(dict(id=pid, page=chapter, place=place, title=name, ref=ref,
                           mode=mode, hint=hint, frames=[v.split('|') for v in pics]))
    docs, alts, attachments = {}, {}, {}
    for slug in [c[0] for c in chapters]+['notice','readme','skill']:
        path = {'notice':'NOTICE.md','readme':'README.md','skill':'SKILL.md'}.get(
            slug, 'references/'+slug+'.md')
        docs[slug] = render_doc(path, slug, plates, alts, inlined, attachments, zh)
    expected = {edition(n, zh) for n in ATTACHMENTS}
    if inlined and set(attachments) != expected:
        raise ValueError('Attachment mismatch: '+str(set(attachments) ^ expected))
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
    shots = list(csv.DictReader(StringIO(text(edition('assets/templates/shots.csv', zh)))))
    if len(shots) != 12 or len({q['id'] for q in shots}) != 12:
        raise ValueError('Check field list')
    content = dict(chapters=chapters, groups=groups, docs=docs, plates=plates, shots=shots,
                   files=attachments, images=pics, inline=inlined, license=text('LICENSE'))
    template = text(edition("tools/reader.html.in", zh))
    switch = ''
    if not inlined:
        target = edition('index.html', not zh)
        lang, label = ('en', 'English') if zh else ('zh-CN', '简体中文')
        switch = f'<a class="lang" href="{target}" lang="{lang}" hreflang="{lang}">{label}</a>'
    template = template.replace('<!-- LANGUAGE -->', switch)
    return template.replace("/* GUIDE_CSS */", text("tools/reader.css")).replace(
        "/* GUIDE_JS */", text(edition("tools/reader.js", zh))).replace("{{BOOK}}", escape_json(content))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--standalone", type=Path)
    p.add_argument("--check", action="store_true")
    p.add_argument("--zh", action="store_true", help="Use Simplified Chinese for --standalone")
    args = p.parse_args()
    pages = {edition("index.html", zh): render(False, zh) for zh in (False, True)}
    for name, data in pages.items():
        out = ROOT / name
        if out.is_symlink() or out.exists() and local(name) != out:
            raise SystemExit("Check file type for " + name)
        safe_text(name, data.encode("utf-8"))
        if args.check and text(name) != data:
            raise SystemExit(name + " is stale")
    if args.check:
        print("Both readers match sources.")
        return
    if args.standalone:
        dest = args.standalone.expanduser().absolute()
        if ROOT in dest.resolve().parents or dest.suffix.lower() != '.html':
            raise SystemExit("Use a new HTML file outside the skill.")
        single = render(True, args.zh)
        with dest.open("x", encoding="utf-8", newline="\n") as f:
            f.write(single)
    for name, data in pages.items():
        (ROOT / name).write_text(data, encoding="utf-8", newline="\n")
    print("Generated both editions. 15 chapters, 26 plates and 55 images each.")


if __name__ == '__main__':
    main()
