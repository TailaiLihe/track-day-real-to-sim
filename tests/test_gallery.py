"""Verify the public gallery and short films without any private replay files."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_gallery import check_gallery, render, outputs
from package_files import check_name, read_manifest, local_bytes


class Gallery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {k: local_bytes(k, digest) for k, digest in read_manifest().items()
                     if k.startswith("web/stills/") or k in {"index.html", "index.zh-CN.html", "web/shots.json",
                                                            "docs/gallery.zh-CN.md",
                                                            "docs/gallery.md", "docs/gallery.en.md"}}
        cls.rows = json.loads(cls.files["web/shots.json"])

    def test_static_gallery_and_translations(self):
        check_gallery(self.files)
        pages, media = outputs(self.rows, self.files["index.html"].decode("utf-8"))
        self.assertEqual(len(self.rows), 18)
        self.assertEqual(sum(len(r["shots"]) for r in self.rows), 24)
        self.assertEqual(sum(len(r["shots"]) == 2 for r in self.rows), 6)
        self.assertEqual(len(media), 66)
        self.assertEqual(sum(file.endswith("-real.webp") for file in media), 18)
        self.assertEqual(sum(file.endswith("-clay.webp") for file in media), 24)
        self.assertEqual(sum(file.endswith("-render.webp") for file in media), 24)
        self.assertTrue(all(pages[doc].count("[![") == 72 for doc in pages if doc.endswith(".md")))
        self.assertIn("44.708 s", pages["index.html"])
        self.assertIn("48.375 s", pages["index.html"])
        html = pages["index.html"]
        zh = self.files["index.zh-CN.html"].decode()
        self.assertIn("VP Bridge", html)
        self.assertIn("VP 桥", zh)
        for row in self.rows:
            self.assertIn(row["en"], html)
            self.assertIn(row["name"], zh)
            for cam, caption in row["captions_en"]:
                self.assertIn(caption, html)
        self.assertEqual(self.files["docs/gallery.md"], self.files["docs/gallery.en.md"])
        self.assertEqual(html.count('<a class="motion-link"'), 12)
        for clip, cues in (("vp", (1040, 1074, 1162)), ("carousel", (940, 985, 1019))):
            for frame in cues:
                link = (f'<a class="motion-link" href="web/motion/{clip}.mp4" '
                        f'data-sync="{clip}" data-freeze="{frame}"')
                self.assertEqual(html.count(link), 2, f"{clip}, frame {frame}")

    @unittest.skipUnless(find_spec("av"), "Install the development dependencies to decode videos")
    def test_motion_examples(self):
        import av

        manifest = read_manifest()
        for clip in ("vp", "carousel"):
            name = f"web/motion/{clip}.mp4"
            with self.subTest(clip=clip):
                check_name(name)
                local_bytes(name, manifest[name])
                with av.open(str(ROOT / name)) as movie:
                    self.assertEqual(len(movie.streams), 1)
                    video = movie.streams.video[0]
                    self.assertEqual(video.codec_context.name, "h264")
                    self.assertEqual((video.width, video.height), (1920, 720))
                    self.assertEqual(video.average_rate, 24)
                    self.assertEqual(video.frames, 168)
                    self.assertEqual(video.duration * video.time_base, 7)
                    for key in set(movie.metadata) | set(video.metadata):
                        self.assertNotRegex(key.lower(), r"location|gps|latitude|longitude")
                    count = 0
                    for frame in movie.decode(video):
                        self.assertEqual(frame.pts * frame.time_base * 24, count)
                        count += 1
                    self.assertEqual(count, 168)

    def test_gallery_paths(self):
        for name in ("web/motion/recording.mp4", "web/motion/vp-copy.mp4",
                     "web/stills/ls-0000.mp4", "web/stills/my-replay.jpg",
                     "web/stills/ls-1074-front-real.webp", "web/stills/so-0010-real.png",
                     "web/stills/ls-0001-backup.webp", "web/stills/ls-0012-real.webp.bak"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_name(name)

    def test_images(self):
        # Inspect container and dimensions without requiring an external decoder.
        for path, data in self.files.items():
            if not path.endswith(".webp"):
                continue
            with self.subTest(path=path):
                self.assertEqual(data[:4], b"RIFF")
                self.assertEqual(data[8:16], b"WEBPVP8 ")
                self.assertEqual(int.from_bytes(data[4:8], "little") + 8, len(data))
                payload = int.from_bytes(data[16:20], "little")
                self.assertEqual(20 + payload + payload % 2, len(data))
                self.assertEqual(int.from_bytes(data[26:28], "little") & 16383, 1280)
                wide = "-rig-" in path or "ls-0193-front" in path
                self.assertEqual(int.from_bytes(data[28:30], "little") & 16383, 640 if wide else 720)

    def test_reject_bad_set_or_missing_image(self):
        with self.assertRaises(ValueError):
            render([self.rows[0], self.rows[0]])
        with self.assertRaises(ValueError):
            render([dict(self.rows[0], id="so-0000")])
        with self.assertRaises(ValueError):
            render([dict(self.rows[0], shots=self.rows[0]["shots"] * 2)])
        files = self.files.copy()
        files.pop("web/stills/ls-1074-real.webp")
        with self.assertRaisesRegex(ValueError, "assets"):
            check_gallery(files)
        with self.assertRaisesRegex(ValueError, "gallery"):
            check_gallery(dict(self.files, **{"docs/gallery.md": b""}))


if __name__ == "__main__":
    unittest.main()
