# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Check the English defaults and the integrity of the parallel Chinese edition."""

import csv
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from package_files import SKILLS, read_manifest


def chinese(name):
    stem, ext = name.rsplit(".", 1)
    return f"{stem}.zh-CN.{ext}"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.language = None
        self.switches = set()
        self.ids = []
        self.assets = []
        self.feed(read(name))
        self.close()

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "html":
            self.language = props.get("lang")
        if tag == "a" and "hreflang" in props:
            self.switches.add((props["hreflang"], props.get("href")))
        if props.get("id"):
            self.ids.append(props["id"])
        if tag in ("img", "audio", "video", "source", "script") and props.get("src"):
            self.assets.append(props["src"])


class Languages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = set(read_manifest())

    def test_pages_and_anchors(self):
        pages = ["index.html", *("skills/" + s + "/index.html" for s in SKILLS)]
        pages += ["docs/" + s + ".html" for s in
                  ("index", "gallery", "contributing", "first-lap", "notice", "publishing")]
        for name in pages:
            with self.subTest(page=name):
                en, zh = Page(name), Page(chinese(name))
                self.assertEqual((en.language, zh.language), ("en", "zh-CN"))
                self.assertEqual(en.switches, {("zh-CN", Path(chinese(name)).name)})
                self.assertEqual(zh.switches, {("en", Path(name).name)})
                self.assertEqual(len(set(en.ids)), len(en.ids))
                self.assertCountEqual(en.ids, zh.ids)
                self.assertCountEqual(en.assets, [s.replace(".zh-CN.", ".") for s in zh.assets])
                for link in en.assets + zh.assets:
                    self.assertFalse(link.startswith(("/", "http:", "https:")), link)
        for alias in ("docs/english.html", "docs/gallery.en.html"):
            self.assertEqual(Page(alias).language, "en")
        self.assertEqual(read("README.md"), read("README.en.md"))
        self.assertEqual(read("docs/gallery.md"), read("docs/gallery.en.md"))

    def test_paired_documents(self):
        for name in sorted(self.names):
            if ".zh-CN." in name:
                self.assertIn(name.replace(".zh-CN.", "."), self.names)
                continue
            if not name.endswith((".md", ".yaml")) or name.endswith(".en.md"):
                continue
            with self.subTest(source=name):
                self.assertIn(chinese(name), self.names)
                en, zh = read(name), read(chinese(name))
                if name.endswith(".md"):
                    for pattern in (r"^(##+) ", r"^```(.*)$", r"!\[.*?\]\((.*?)\)"):
                        self.assertEqual(re.findall(pattern, en, re.M), re.findall(pattern, zh, re.M))
        for slug in SKILLS:
            base = f"skills/{slug}/"
            self.assertIn(f"\nname: {slug}\n", read(base + "SKILL.md"))
            self.assertIn("$" + slug, read(base + "agents/openai.yaml"))
            self.assertEqual([n for n in self.names if n.startswith(base) and n.endswith("/SKILL.md")],
                             [base + "SKILL.md"])

    def test_default_copy(self):
        # Language switches are intentionally labeled in the target language.
        for name in sorted(self.names):
            if ".zh-CN." in name or not name.endswith(
                    (".md", ".yaml", ".js", ".html", ".in", ".csv")):
                continue
            with self.subTest(file=name):
                text = read(name).replace("简体中文", "")
                m = re.search(r"[\u3400-\u9fff]", text)
                self.assertIsNone(m, f"Check the English text in {name}")

    def test_templates_and_timing(self):
        for zh in sorted(n for n in self.names if n.endswith(".zh-CN.csv")):
            with self.subTest(csv=zh):
                en = zh.replace(".zh-CN.", ".")
                a, b = (list(csv.reader(io.StringIO(read(p)))) for p in (en, zh))
                self.assertEqual(a[0], b[0])
                self.assertEqual([len(row) for row in a], [len(row) for row in b])
                if en.endswith("/shot-list.csv"):
                    for i, key in enumerate(a[0]):
                        if key not in {"turn", "title", "why", "how"}:
                            self.assertEqual([row[i] for row in a], [row[i] for row in b])
        clips = "skills/replay-track-lap/assets/ear/list.json"

        def audio(name):
            return [{k: v for k, v in row.items() if k not in {"label", "note"}}
                    for row in json.loads(read(name))]

        self.assertEqual(audio(clips), audio(chinese(clips)))

    def test_embedded_data(self):
        def payload(name, key):
            result = re.search(rf'<script\b[^>]*\bid="{key}"[^>]*>(.*?)</script>', read(name), re.S)
            self.assertIsNotNone(result, f"No {key} data block in {name}")
            return json.loads(result[1])

        circuit = "skills/build-blender-circuit/index.html"
        a, b = [payload(p, "book") for p in (circuit, chinese(circuit))]
        self.assertEqual(set(a["docs"]), set(b["docs"]))
        self.assertEqual(set(a["images"]), set(b["images"]))
        for name in a["images"]:
            self.assertEqual(a["images"][name][:3], b["images"][name][:3])
        self.assertEqual(len(a["plates"]), len(b["plates"]))
        for x, y in zip(a["plates"], b["plates"]):
            for key in ("id", "page", "mode"):
                self.assertEqual(x[key], y[key])
            self.assertEqual([i[0] for i in x["frames"]], [i[0] for i in y["frames"]])

        replay = "skills/replay-track-lap/index.html"
        a, b = [payload(p, "data") for p in (replay, chinese(replay))]
        for key in ("plan", "signals"):
            self.assertEqual(a[key], b[key])
        self.assertEqual(len(a["shots"]), len(b["shots"]))
        for x, y in zip(a["shots"], b["shots"]):
            for key in ("cut", "in", "out", "stills", "mm", "shutter", "fstop"):
                self.assertEqual(x[key], y[key])


if __name__ == "__main__":
    unittest.main()
