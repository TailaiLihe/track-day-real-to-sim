# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""python3 -B -m unittest discover -s tests -p test_evidence.py -v"""

import csv
import hashlib
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory


TOOL = Path(__file__).resolve().parents[1] / "scripts" / "evidence.py"
spec = importlib.util.spec_from_file_location("evidence", TOOL)
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)
FFMPEG = shutil.which(os.environ.get("FFMPEG", "ffmpeg"))
HAS_PIL = importlib.util.find_spec("PIL") is not None


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                          capture_output=True, encoding="utf-8", timeout=90)


def read_rows(name):
    with name.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class PixelBudget(unittest.TestCase):
    def test_weaker_axis_controls_decision(self):
        report = evidence.budget([2000, 200], [1000, 300], [10, 1])
        self.assertEqual(report["screen_px_per_source_px"], [0.5, 1.5])
        self.assertEqual(report["max_stretch"], 1.5)
        self.assertEqual(report["suggested_source_px"], [1250, 375])
        self.assertEqual(report["source_m_per_px"], [0.005, 0.005])
        self.assertEqual(report["source_px_per_m"], [200, 200])
        self.assertTrue(report["warnings"])
        self.assertFalse(evidence.budget([440, 220], [400, 200], margin=1.1)["warnings"])

    def test_invalid_inputs(self):
        for kwargs in (dict(source=(0, 1), target=(1, 1)),
                       dict(source=(1, 1), target=(1, 1), size_m=(1, float("nan"))),
                       dict(source=(1, 1), target=(1, 1), margin=0.9)):
            with self.assertRaises(ValueError):
                evidence.budget(**kwargs)
        p = cli("budget", "--source", 20, 10, "--target", 20, 10, "--roi", 0, 0, 20, 10)
        self.assertEqual(p.returncode, 2, p.stderr)

    @unittest.skipUnless(HAS_PIL, "Requires Pillow")
    def test_orientation_crop_and_clipping_warning(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "side.jpg"
            im = Image.new("RGB", (64, 32), (255, 255, 255))
            exif = im.getexif()
            exif[274] = 6
            im.save(path, exif=exif.tobytes())
            p = cli("budget", "--photo", path, "--target", 16, 16, "--roi", 0, 32, 24, 24)
            self.assertEqual(p.returncode, 0, p.stderr)
            report = json.loads(p.stdout)
            self.assertEqual(report["source_px"], [24, 24])
            self.assertEqual(report["photo"]["oriented_image_px"], [32, 64])
            self.assertEqual(report["photo"]["near_white_pct"], 100)
            self.assertTrue(report["warnings"])
            with self.assertRaises(ValueError):
                evidence.inspect_photo(path, [0, 0, 33, 20])

    @unittest.skipUnless(HAS_PIL, "Requires Pillow")
    def test_gradient_and_tiny_patch(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "slope.png"
            im = Image.new("L", (96, 16))
            im.putdata([x + 32 for x in range(96)] * 16)
            im.save(path)
            p = cli("budget", "--photo", path, "--target", 64, 10)
            self.assertEqual(p.returncode, 0, p.stderr)
            report = json.loads(p.stdout)
            self.assertEqual(report["photo"]["delta_1px"], 0.5)
            self.assertEqual(report["photo"]["delta_4px"], 2.0)
            self.assertTrue(report["warnings"])
            _, tiny = evidence.inspect_photo(path, [1, 0, 2, 4])
            self.assertNotIn("delta_4px", tiny)


class Timeline(unittest.TestCase):
    def test_nearest_ties_overlap_endpoints_and_nonzero_start(self):
        ticks = [180000, 189000, 207000, 234000, 243000, 252000, 261000]
        chosen = evidence.choose(ticks, F(1, 90000), F("0.5"), F(0), None,
                                 [(F("0.3"), F("0.6"), F("0.3"))], [F("0.45")])
        self.assertEqual(chosen, {0: {"grid"}, 2: {"at1", "window1"},
                                  3: {"grid", "window1"}, 6: {"grid"}})
        self.assertEqual(evidence.choose([-900], F(1, 90000), F(1), F(0), None, [], []),
                         {0: {"grid"}})

    def test_irregular_timestamps_agree_with_exhaustive_search(self):
        rng = random.Random(22)
        for _ in range(50):
            ticks = sorted(rng.sample(range(-17, 41), rng.randrange(3, 16)))
            start = F(rng.randrange(0, 5), 10)
            end = F(ticks[-1] - ticks[0]) - F(1, 10)
            step = rng.choice([F(1, 3), F(7, 2), F(11)])
            queries = [start + j * step for j in range((end - start) // step + 1)] + [end]
            expected = {min(range(len(ticks)), key=lambda i: abs(ticks[i] - ticks[0] - q))
                        for q in queries}
            computed = evidence.choose(ticks, F(1), step, start, end, [], [])
            self.assertEqual(set(computed), expected)

    def test_invalid_ranges_and_remote_source(self):
        for window, points in (([(F(0), F(2), F(0))], []), ([], [F("2.01")])):
            with self.assertRaises(ValueError):
                evidence.choose([0, 1, 2], F(1), F(1), F(0), None, window, points)
        with self.assertRaises(ValueError):
            evidence.local_file("https://example.invalid/footage.mov")
        p = cli("video", "x.mov", "unused", "--every", "1/0")
        self.assertEqual(p.returncode, 2)
        self.assertNotIn("Traceback", p.stderr)

    def test_broken_stream_rejected(self):
        prefix = "[Parsed_showinfo_0 @ 0xa] "
        metadata = [prefix + "config in time_base: 1/90000, frame_rate: 30/1",
                    prefix + "n:   0 pts:    12 pts_time:0.0 fmt:rgb24 s:48x48"]
        with TemporaryDirectory() as tmp:
            for bad in ["n: 1 pts: 12", "n: 1 pts: NOPTS", "n: 3 pts: 13"]:
                text = "\n".join(metadata + [prefix + bad + " pts_time:0.1 fmt:rgb24 s:48x48"])
                command = [sys.executable, "-B", "-c", f"import sys\nsys.stderr.write({text!r})"]
                with self.assertRaises(ValueError):
                    evidence.scan(command, tmp)


@unittest.skipUnless(FFMPEG, "Install FFmpeg or set FFMPEG")
class VideoIntegration(unittest.TestCase):
    def test_vfr_with_b_frames_and_nonzero_pts(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "Onboard é ('test') & 1%.mov"
            dest = Path(tmp) / "review 40%"
            subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
                            "-f", "lavfi", "-i", "testsrc2=size=96x64:rate=10:duration=1",
                            "-vf", "select='not(eq(n,2)+eq(n,4)+eq(n,5))',setpts=PTS+2/TB",
                            "-fps_mode", "passthrough", "-c:v", "mpeg4", "-bf", "1",
                            "-video_track_timescale", "90000", str(source)], check=True, timeout=60)
            opts = ("video", source, dest, "--every", "0.5", "--window", "0.3", "0.6",
                    "0.3", "--at", "0.45", "--width", 60)
            p = cli(*opts)
            self.assertEqual(p.returncode, 0, p.stderr)
            report = json.loads(p.stdout)
            self.assertEqual(report, json.loads((dest / "summary.json").read_text(encoding="utf-8")))
            self.assertEqual(report["source_sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertNotIn(tmp, p.stdout)
            self.assertEqual(report["time_base"], "1/90000")
            self.assertEqual(report["decoded"], 7)
            self.assertEqual(report["selected"], 4)
            full = read_rows(dest / "frames.csv")
            self.assertEqual([int(row["pts"]) for row in full],
                             [180000, 189000, 207000, 234000, 243000, 252000, 261000])
            self.assertEqual(full[-1]["next_gap_s"], "")
            rows = read_rows(dest / "index.csv")
            self.assertEqual([int(row["frame"]) for row in rows], [0, 2, 3, 6])
            self.assertEqual(rows[1]["reason"], "at1+window1")
            self.assertEqual(rows[1]["elapsed_s"], "0.300000000")
            self.assertEqual(rows[1]["pts_s"], "2.300000000")
            for row in rows:
                image = dest / row["image"]
                self.assertEqual(image.name, f"F{int(row['frame']):06d}.jpg")
                self.assertEqual(hashlib.sha256(image.read_bytes()).hexdigest(), row["sha256"])
                if HAS_PIL:
                    from PIL import Image
                    with Image.open(image) as preview:
                        self.assertEqual(preview.size, (60, 40))
            self.assertEqual(cli(*opts).returncode, 2)
            self.assertEqual(read_rows(dest / "index.csv"), rows)
            bad = Path(tmp) / "out-of-range"
            self.assertEqual(cli("video", source, bad, "--end", "1").returncode, 2)
            self.assertFalse(bad.exists())


if __name__ == "__main__":
    unittest.main()
