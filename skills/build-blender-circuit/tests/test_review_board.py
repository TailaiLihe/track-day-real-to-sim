# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Run with python3 -B -m unittest discover -s tests -p test_review_board.py -v."""
import base64
import csv
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zlib


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts" / "review_board.py"
spec = importlib.util.spec_from_file_location("review_board", TOOL)
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


def chunk(tag, payload):
    return (struct.pack(">I", len(payload)) + tag + payload +
            struct.pack(">I", zlib.crc32(tag + payload)))


def png(w=8, h=4, color=130, extra=b""):
    head = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    scan = (b"\0" + bytes([color]) * (3 * w)) * h
    return (board.PNG + chunk(b"IHDR", head) + extra + chunk(b"IDAT", zlib.compress(scan)) +
            chunk(b"IEND", b""))


def tiny_jpeg():
    # One 8x8 grey block, zero-valued DC and end-of-block AC. No borrowed image.
    def marker(code, payload):
        return b"\xff" + bytes([code]) + struct.pack(">H", len(payload) + 2) + payload
    dht = b"\x01" + bytes(16)
    return (b"\xff\xd8" + marker(254, b"private-metadata") +
            marker(219, b"\0" + b"\x01" * 64) +
            marker(192, bytes([8, 0, 8, 0, 8, 1, 1, 17, 0])) +
            marker(196, b"\0" + dht + b"\x10" + dht) +
            marker(218, bytes([1, 1, 0, 0, 63, 0])) + b"\x3f\xff\xd9")


class Review(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "local"
        self.work.mkdir()
        self.csv = self.work / "rows.csv"
        self.out = self.root / "work" / "index.html"
        (self.work / "a.png").write_bytes(png(extra=chunk(b"tEXt", b"note\0private-metadata")))
        (self.work / "b.png").write_bytes(png(4, 3))
        (self.work / "c.jpg").write_bytes(tiny_jpeg())

    def write(self, *rows, route=True):
        fields = list(board.FIELDS) + (["route"] if route else [])
        with self.csv.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fields)
            writer.writeheader()
            for i, row in enumerate(rows):
                writer.writerow({"station": f"S{i+1}", "title": "Corner entry", **row})

    def test_cli_output_is_self_contained_and_exclusive(self):
        self.write({"old": "a.png", "new": "b.png", "time": "01:03.500"})
        args = [sys.executable, "-B", str(TOOL), str(self.csv), "--out", str(self.out)]
        r = subprocess.run(args, capture_output=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stderr)
        text = self.out.read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), text)
        self.assertNotIn("a.png", text)
        self.assertIn("default-src 'none'", text)
        self.assertIn("img-src data:", text)
        self.assertNotIn("innerHTML", text)
        code = text.split("<script>")[1].split("</script>")[0]
        pin = base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + pin + "'", text)
        self.assertNotEqual(subprocess.run(args, capture_output=True, timeout=15).returncode, 0)
        self.assertEqual(self.out.read_text(encoding="utf-8"), text)

    def test_plain_text_fields_cannot_escape_script(self):
        title = '</script><img src=x onerror="alert(1)"> & @@CODE@@ \u2028'
        self.write({"title": title + "!", "real": "a.png", "new": "b.png",
                    "note": 'First line, "Second line"\nNew line', "route": "<PRIVATE>"})
        self.assertEqual(board.build(self.csv, self.out), (1, 2))
        html = self.out.read_text(encoding="utf-8")
        self.assertNotIn("<PRIVATE>", html)
        self.assertEqual(html.count("</script>"), 2)
        raw = re.search(r'id="payload">(.*?)</script>', html, re.S).group(1)
        self.assertEqual(json.loads(raw)["rows"][0]["title"], title + "!")

    def test_slots_no_substitute_and_different_ratios(self):
        self.write({"clay": "a.png"}, {"old": "a.png", "new": "b.png"}, route=False)
        doc = board.collect(self.csv)
        self.assertEqual([row["slots"] for row in doc["rows"]], [{"clay": 0}, {"old": 0, "new": 1}])
        a, b = doc["images"]
        self.assertNotEqual(a["w"] * b["h"], b["w"] * a["h"])
        self.assertIn("a.w*b.h===b.w*a.h", board.JS)
        self.assertIn('$("wipe").disabled=!matched', board.JS)
        self.assertIn("if(!available(l)||!available(r)", board.JS)

    def test_mixed_routes_and_duplicate_station(self):
        self.write({"route": "Long", "clay": "a.png"}, {"station": "S1", "route": "Short", "new": "b.png"})
        self.assertEqual(len(board.collect(self.csv)["rows"]), 2)
        self.write({"old": "a.png"}, {"station": "S1", "new": "b.png"})
        with self.assertRaises(ValueError):
            board.collect(self.csv)

    def test_reject_mislabeled_stills(self):
        (self.work / "same.png").write_bytes(png())
        for name in ("a.png", "same.png"):
            self.write({"real": "a.png", "new": name})
            with self.assertRaisesRegex(ValueError, "duplicate"):
                board.collect(self.csv)

    def test_png_and_jpeg_strip_metadata(self):
        self.write({"real": "a.png", "new": "c.jpg"})
        a, b = board.collect(self.csv)["images"]
        for item, size in ((a, (8, 4)), (b, (8, 8))):
            self.assertEqual((item["w"], item["h"]), size)
            self.assertNotIn(b"private-metadata", base64.b64decode(item["url"].split(",")[1]))

    def test_reject_rotated_exif(self):
        exif = b"II" + struct.pack("<HIHHHIH", 42, 8, 1, 274, 3, 1, 6) + bytes(6)
        with self.assertRaisesRegex(ValueError, "orientation"):
            board.png(png(extra=chunk(b"eXIf", exif)))

    def test_reject_paths_links_and_nonimages(self):
        (self.root / "outside.png").write_bytes(png())
        paths = ["../outside.png", str(self.root / "outside.png"), "a.png/../a.png",
                 r"C:\data\a.png", "//remote/a.png", "https://site.invalid/a.jpg",
                 "file:" + "///not-a-photo.png", "skip.blend", "a.png:secret", ".hidden.png",
                 "absent.jpg", "NUL.png"]
        try:
            (self.work / "symlink.png").symlink_to(self.root / "outside.png")
            (self.work / "dir").symlink_to(self.root, target_is_directory=True)
            (self.work / "hard.png").hardlink_to(self.root / "outside.png")
            paths.extend(["symlink.png", "dir/outside.png", "hard.png"])
        except (OSError, NotImplementedError):
            pass
        for name in paths:
            with self.subTest(path=name):
                self.write({"new": name})
                with self.assertRaises(ValueError):
                    board.build(self.csv, self.out)
                self.assertFalse(self.out.exists())

    def test_malformed_and_appended_payloads(self):
        for name, payload in (("bad.png", b"private"), ("bad.jpg", b"\xff\xd8\xff\xd9"),
                              ("bad.png", png() + b"private"), ("bad.jpg", tiny_jpeg() + b"private"),
                              ("bad.webp", b"RIFF\x04\0\0\0WEBP"), ("bad.png", png()[:-4]),
                              ("bad.png", png(extra=chunk(b"acTL", bytes(8)))),
                              ("bad.jpg", png())):
            with self.subTest(name=name):
                (self.work / name).write_bytes(payload)
                self.write({"new": name})
                with self.assertRaises(ValueError):
                    board.collect(self.csv)

    def test_budget_and_csv_errors(self):
        self.write({"clay": "a.png", "new": "b.png"})
        for key, value in (("ROW_LIMIT", 0), ("TOTAL_LIMIT", 110), ("IMAGE_LIMIT", 40),
                           ("PIXEL_LIMIT", 8)):
            with patch.object(board, key, value), self.assertRaises(ValueError):
                board.collect(self.csv)
        for fields in ({}, {"real": "b.png", "time": "05:61"}, {"title": "", "clay": "a.png"}):
            self.write(fields)
            with self.assertRaises(ValueError):
                board.collect(self.csv)
        self.csv.write_text("station,station\na,a", encoding="utf-8")
        with self.assertRaises(ValueError):
            board.collect(self.csv)

    def test_case_webp_if_available(self):
        case = ROOT / "assets" / "case"
        photos = [case / "contact-clay.webp", case / "contact-color.webp"]
        if not all(f.is_file() for f in photos):
            self.skipTest("optional case images absent")
        for f in photos:
            (self.work / f.name).write_bytes(f.read_bytes())
        self.write({"clay": photos[0].name, "new": photos[1].name})
        a, b = board.collect(self.csv)["images"]
        self.assertEqual(a["w"] * b["h"], b["w"] * a["h"])
        self.assertTrue(a["url"].startswith("data:image/webp;base64,"))
        with self.assertRaises(ValueError):
            board.webp(photos[0].read_bytes() + b"tail")


if __name__ == "__main__":
    unittest.main()
