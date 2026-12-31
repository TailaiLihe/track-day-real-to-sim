#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Build browsable copies of reviewed Markdown. Only run on trusted local sources."""

import argparse
from html import escape
from pathlib import Path
import posixpath

from bs4 import BeautifulSoup
import markdown

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "README.md": ("index.html", "项目说明"),
    "docs/gallery.md": ("gallery.html", "完整镜头图集"),
    "docs/gallery.en.md": ("gallery.en.html", "Camera gallery"),
    "docs/first-lap.md": ("first-lap.html", "接入第一圈"),
    "docs/publishing.md": ("publishing.html", "发布与部署"),
    "CONTRIBUTING.md": ("contributing.html", "参与维护"),
    "NOTICE.md": ("notice.html", "许可与署名"),
    "README.en.md": ("english.html", "English"),
}


def href(source, target):
    if target.startswith(("https://", "#")):
        return target
    if "#" in target:
        file, anchor = target.split("#", 1)
        return href(source, file) + "#" + anchor
    local = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
    if local in PAGES:
        return PAGES[local][0]
    if local == "LICENSE":
        return "notice.html#mit"
    if local.startswith("skills/") and local.endswith(".md"):
        _, skill, part = local.split("/", 2)
        book = "../skills/" + skill + "/index.html"
        stem = Path(part).stem.lower()
        if skill == "replay-track-lap":
            if stem == "skill":
                return book + "#skill"
            if stem == "notice":
                return book + "#credits"
            if part.startswith("references/"):
                return book + "#ch" + stem[:2]
            if stem == "readme":
                return book
        if skill == "refine-blender-vehicle":
            return book + "#doc-" + stem
        if skill == "build-blender-circuit":
            return book + "#" + stem
    return "../" + local


def render(source):
    name, label = PAGES[source]
    english = source.endswith(".en.md")
    heading = "Project home" if english else "项目首页"
    page = BeautifulSoup(markdown.markdown((ROOT / source).read_text(encoding="utf-8"),
                         extensions=["tables", "fenced_code"]), "html.parser")
    for a in page.select("a[href]"):
        a["href"] = href(source, a["href"])
    for img in page.select("img[src]"):
        img["src"] = href(source, img["src"])
        img["loading"] = "lazy"
        img["decoding"] = "async"
    for tab in page.select("table"):
        wrap = page.new_tag("div", attrs={"class": "scroll-x", "tabindex": "0"})
        if tab.find("img"):
            wrap["class"] = "images"
            if len(tab.select("thead th")) == 3:
                wrap["class"] = "images triptych"
                for tr in tab.select("tbody tr"):
                    for td, th in zip(tr.select("td"), tab.select("thead th")):
                        td["data-stage"] = th.get_text(strip=True)
        tab.wrap(wrap)
    if source == "NOTICE.md":
        page.append(BeautifulSoup('<h2 id="mit">MIT License</h2><pre>' +
                    escape((ROOT / "LICENSE").read_text(encoding="utf-8")) + "</pre>", "html.parser"))
    nav = []
    for file, (path, title) in PAGES.items():
        flag = ' aria-current="page"' if source == file else ""
        nav.append(f'<a{flag} href="{path}">{title}</a>')
    jump = []
    for i, tag in enumerate(page.select("h2"), 1):
        tag["id"] = tag.get("id", "s" + str(i))
        # Preserve Markdown links to headings when the reader uses numbered anchors.
        github_id = "#" + tag.get_text().strip().lower().replace(" ", "-")
        for link in page.find_all("a", href=github_id):
            link["href"] = "#" + tag["id"]
        jump.append(f'<a href="#{tag["id"]}">{escape(tag.get_text())}</a>')
    nav_label = "Documentation" if english else "使用文档"
    on_page = "On this page" if english else "本页目录"
    back = "Back to top" if english else "回到顶部"
    return f'''<!doctype html>
<html lang="{"en" if english else "zh-CN"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{label} · Track Day Real to SIM</title>
<link rel="icon" type="image/svg+xml" href="../web/marque.svg">
<link rel="stylesheet" href="../web/style.css">
<link rel="stylesheet" href="../web/docs.css">
</head>
<body id="top">
<header class="header"><div class="wrap nav">
<a class="brand" href="../index.html"><img alt="" src="../web/marque.svg" width="38" height="22"><strong>Real to SIM</strong></a>
<a class="nav-action" href="../index.html">← {heading}</a>
</div></header>
<main class="wrap reading">
<aside>
<div class="tag"><i></i>{nav_label}</div>
<nav aria-label="{nav_label}">{"".join(nav)}</nav>
<div class="onpage"><strong>{on_page}</strong>{"".join(jump)}</div>
</aside>
<article>{page}</article>
</main>
<footer><div class="wrap"><span>© 2026 Tailai Lihe</span><div><a href="../index.html">{heading}</a><a href="#top">{back} ↑</a></div></div></footer>
</body></html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for source, (dest, _) in PAGES.items():
        target = ROOT / "docs" / dest
        output = render(source).encode("utf-8")
        if args.check:
            if not target.is_file() or target.read_bytes() != output:
                raise SystemExit(f"Rebuild {dest} with tools/build_docs.py")
        else:
            target.write_bytes(output)
    print("OK ·", len(PAGES), "documentation pages")


if __name__ == "__main__":
    main()
