"""Build the offline manual from this package's trusted Markdown and public assets.

Optional maintainer tool. Run 'python -m pip install Markdown==3.7' once.
Run 'python scripts/build_guide.py --output index.html' from the skill directory.
Add --inline and choose another HTML output path for a portable one-file edition.
"""

import argparse, base64, csv, json, re, io, zipfile
from html import escape
from pathlib import Path
import markdown

root = Path(__file__).resolve().parent.parent
assets = root / "assets"
source = assets / "guide-source"
labels = [
    "安装与示例",
    "时钟与前摄",
    "车线与地图",
    "G 值与反打",
    "四轮与车身",
    "合成声音",
    "白模验收",
    "Sonoma 案例",
    "导演与渲染",
    "换数据与排错",
]


def read(path):
    return path.read_text(encoding="utf-8")


def csv_rows(name):
    with (assets / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def lab_source():
    """Bundle reviewed runtime files only, independent of what else is in the checkout."""
    paths = [
        "scripts/" + name + ".py"
        for name in (
            "aim audit_movie blender_lap check check_blender check_cameras clay corridor demo director "
            "guidance lesson lighting optical_clock pair replay response shifts sound source_pts validate_windows vision"
        ).split()
    ]
    paths.extend(
        ["LICENSE", "assets/try-shots.json", "assets/flight-insert.json", "assets/clay-map.json"]
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for path in sorted(paths):
            f = root / path
            if f.is_symlink() or not f.resolve().is_relative_to(root.resolve()):
                raise ValueError("Keep the lab sources local")
            member = zipfile.ZipInfo("replay-lab/" + path, (2026, 12, 29, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(
                member,
                f.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
    return "data:application/zip;base64," + base64.b64encode(buf.getvalue()).decode(
        "ascii"
    )


def chapters():
    nav, book = [], []
    for i, label in enumerate([*labels, "回放指令"], 1):
        appendix = i > len(labels)
        idx = "skill" if appendix else f"{i:02}"
        anchor = "skill" if appendix else "ch" + idx
        if appendix:
            _, metadata, raw = read(root / "SKILL.md").split("---\n", 2)
            if "name: replay-track-lap" not in metadata:
                raise ValueError("Expected the replay Skill's front matter")
            raw = raw.lstrip().replace("# Real to Sim\n", "# 附录　回放指令 · $replay-track-lap\n", 1)
        else:
            (path,) = (root / "references").glob(idx + "-*.md")
            raw = read(path)
        body = markdown.markdown(
            raw, extensions=["tables", "fenced_code", "sane_lists"]
        )
        body = body.replace("../assets/", "assets/").replace(
            'href="../index.html"', 'href="#shots"'
        )
        body = body.replace('href="../index.html#', 'href="#')
        body = body.replace('href="assets/practice.mp4"', 'href="#practice"')
        body = body.replace('href="index.html"', 'href="#shots"')
        body = re.sub(r'href="(?:references/)?(\d\d)-[\w-]+\.md"', r'href="#ch\1"', body)
        body = re.sub(
            r'<p><img alt="(.*?)" src="([^"]+)" /></p>',
            r'<figure><img loading="lazy" width="1280" height="720" alt="\1" src="\2"><figcaption>\1</figcaption></figure>',
            body,
        )
        body = body.replace(
            "<table>", '<div class="table" tabindex="0"><table>'
        ).replace("</table>", "</table></div>")
        nav.append(f'<a href="#{anchor}"><b>{"附" if appendix else idx}</b> {label}</a>')
        toc = []
        counter = 0

        def heading(m):
            nonlocal counter
            level = int(m[1]) + 1
            title = m[2]
            if level == 2:
                return f"<h2>{title}</h2>"
            counter += 1
            key = f"sec-{idx}-{counter}"
            if i == 7 and title.startswith("从彩色工程"):
                key = "clay"
            if i == 9:
                for prefix, tag in [
                    ("T6", "t6"),
                    ("T7", "t7"),
                    ("高位跟随", "insert"),
                    ("T10", "t10"),
                    ("先试两张", "angles"),
                    ("先把镜头", "modes"),
                    ("在 Blender", "exercise"),
                ]:
                    if title.startswith(prefix):
                        key = tag
            if level == 3:
                toc.append(f'<a href="#{key}">{title}</a>')
            return f'<h{level} id="{key}">{title}</h{level}>'

        body = re.sub(r"<h([123])>(.*?)</h[123]>", heading, body)
        body = body.replace(
            "</h2>", '</h2><nav class="inside">' + "".join(toc) + "</nav>", 1
        )
        next_link = (
            f'<a class="jump" href="#ch{i+1:02}">下一章　{labels[i]} →</a>'
            if i < len(labels)
            else '<a class="jump" href="#shots">回到分镜 ↑</a>'
        )
        if i == len(labels):
            next_link = '<a class="jump" href="#skill">附录　回放指令 →</a>'
        book.append(f'<article id="{anchor}">{body}{next_link}</article>')
    return "\n".join(nav), "\n".join(book)


def build(inline=False):
    shots = csv_rows("shot-list.csv")
    prev = 0
    for idx, s in enumerate(shots, 1):
        for k in ("in", "out", "cut", "mm"):
            s[k] = int(s[k])
        for k in ("shutter", "start_s", "stop_s", "fstop"):
            s[k] = float(s[k])
        s["stills"] = [int(f) for f in s["stills"].split()]
        assert s["in"] == prev + 1 and idx == s["cut"]
        assert all(
            s["in"] <= f <= s["out"] and (assets / f"stills/f{f:04}.jpg").exists()
            for f in s["stills"]
        )
        prev = s["out"]
    assert prev == 2376 and len(shots) == 33
    plan = json.loads(read(assets / "try-shots.json"))
    signals = [
        {k: float(v) for k, v in row.items()}
        for row in csv_rows("practice-signals.csv")
    ]
    assert len(signals) == 601 and signals[-1]["t"] == 12 and plan[-1]["out"] == 288
    # The lamp figures and captions must use the same left-held signal as the rig.
    from lighting import lamp_plan

    edge = lamp_plan([r["t"] for r in signals], [r["light"] for r in signals], 24)
    assert edge["edges"] == [82, 119] and not edge["unresolved"]
    assert all(edge["states"][i] == signals[i * 50 // 24]["light"] for i in range(288))
    clips = json.loads(read(assets / "ear/list.json"))
    assert len(clips) == 7 and all(
        (assets / "ear" / (clip["key"] + ".wav")).is_file() for clip in clips
    )
    nav, book = chapters()
    html = read(source / "template.html")
    options = "".join(
        f'<option value="{i}">{i+1:02}　{escape(s["turn"])} · {escape(s["title"])}</option>'
        for i, s in enumerate(shots)
    )
    for key, value in {
        "LAB": lab_source(),
        "CREDITS": markdown.markdown(read(root / "NOTICE.md").replace("](LICENSE)", "](#mit)")).replace("<h1>", "<h2>").replace("</h1>", "</h2>"),
        "MIT": escape(read(root / "LICENSE")),
        "CSS": read(source / "guide.css"),
        "JS": read(source / "guide.js"),
        "NAV": nav,
        "CHAPTERS": book,
        "OPTIONS": options,
    }.items():
        html = html.replace("@@" + key + "@@", value)
    media = {}

    def uri(target, mime):
        return (
            "data:"
            + mime
            + ";base64,"
            + base64.b64encode((root / target).read_bytes()).decode()
        )

    if inline:
        # Embed only referenced public files. Ignore other files in the same directories.
        images = {
            f"assets/stills/f{f:04}.jpg" for shot in shots for f in shot["stills"]
        }
        images.update(
            "assets/stills/" + n + ".jpg" for n in ("onboard-start", "onboard-approach")
        )
        images.update(
            "assets/optics/" + n + ".jpg" for n in ("45-near", "70-near", "70-far")
        )
        images.update("assets/render/" + n + ".jpg" for n in ("workbench", "cycles"))
        images.update(
            "assets/insert/" + n + ".jpg"
            for n in ("frame_0143", "frame_0155", "hidden_0155", "frame_0167")
        )
        images.update(
            f"assets/switch/{engine}-{frame:04}.jpg"
            for engine in ("cycles", "fast")
            for frame in (81, 82, 118, 119)
        )
        for name in sorted(images):
            media[name] = uri(name, "image/jpeg")
            html = html.replace('src="' + name + '"', 'data-image="' + name + '"')
        for c in clips:
            name = "assets/ear/" + c["key"] + ".wav"
            media[name] = uri(name, "audio/wav")
        html = html.replace(
            'src="assets/practice.mp4"',
            'src="' + uri("assets/practice.mp4", "video/mp4") + '"',
        )
        html = html.replace(
            "const num=",
            """all('[data-image]').forEach(el=>el.src=file(el.dataset.image));
const num=""",
            1,
        )
    for k, mime in [
        ("shot-list.csv", "text/csv"),
        ("practice-signals.csv", "text/csv"),
        ("try-shots.json", "application/json"),
        ("flight-insert.json", "application/json"),
        ("clay-map.json", "application/json"),
    ]:
        url = "assets/" + k
        address = uri(url, mime) if inline else url
        html = html.replace(
            'href="' + url + '" download="' + k + '"', 'href="' + url + '"'
        )
        html = html.replace(
            'href="' + url + '"', 'href="' + address + '" download="' + k + '"'
        )
    text = json.dumps(
        dict(shots=shots, signals=signals, plan=plan, clips=clips, media=media),
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    return html.replace("@@DATA@@", text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inline", action="store_true")
    parser.add_argument("--output", type=Path, default=root / "index.html")
    opt = parser.parse_args()
    if opt.output.suffix.lower() != ".html":
        parser.error("Choose an HTML filename")
    opt.output.write_text(build(opt.inline), encoding="utf-8")
    print(opt.output.name, opt.output.stat().st_size, "bytes")
