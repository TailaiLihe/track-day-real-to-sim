# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Run with python3 -B -m unittest discover -s tests -p test_road_check.py."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None


TOOL = Path(__file__).resolve().parents[1] / "scripts" / "road_check.py"
spec = importlib.util.spec_from_file_location("road_check", TOOL)
road = importlib.util.module_from_spec(spec)
spec.loader.exec_module(road)


@unittest.skipIf(cv2 is None, "Asphalt region tests require NumPy and OpenCV")
class RoadChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, pixels):
        path = self.root / name
        self.assertTrue(cv2.imwrite(str(path), pixels))
        return path

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                              cwd=self.root, text=True, capture_output=True, timeout=30)

    def test_laguna_packaged_pair(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(TOOL.parent), result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["roi_xywh"], [219, 123, 1569, 709])
        self.assertEqual(report["pixels"], 1112421)
        self.assertEqual(report["old"]["gray_p10_p50_p90"], [52, 74, 104])
        self.assertEqual(report["new"]["gray_p10_p50_p90"], [41, 53, 62])
        for key, count, pct in (("old", 278040, 24.994), ("new", 30886, 2.776)):
            self.assertEqual(report[key]["bright_pixels"], count)
            self.assertEqual(report[key]["bright_pct"], pct)

    def test_blur_before_crop_and_no_unsigned_wrap(self):
        dark = np.zeros((15, 18), dtype=np.uint8)
        dark[6, 11] = 90
        a = self.write("one bright.png", dark)
        b = self.write("one dark.png", 255 - dark)
        result = self.run_cli(a, b, "--roi", 11, 6, 1, 1)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.root), result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["old"]["bright_pct"], 100)
        self.assertEqual(report["new"]["bright_pct"], 0)
        self.assertEqual(report["new"]["gray_p10_p50_p90"], [165] * 3)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), [a.name, b.name])

    def test_custom_full_size_and_threshold(self):
        image = np.full((21, 21), 64, dtype=np.uint8)
        image[5, 5] += 8
        image[15, 15] += 9
        path = self.write("grey.png", image)
        report = road.compare([path, path])
        self.assertEqual(report["roi_xywh"], [0, 0, 21, 21])
        self.assertEqual(report["old"]["bright_pixels"], 1)
        self.assertEqual(report["new"], report["old"])

    def test_reject_out_of_bounds_and_empty_regions(self):
        a = self.write("a.png", np.zeros((15, 12), dtype=np.uint8))
        for roi in ((0, 0, 12, 16), (1, 0, 12, 15), (-1, 0, 10, 10),
                    (0, -1, 1, 1), (0, 0, 10, 0), (0, 0, -1, 1)):
            with self.subTest(roi=roi), self.assertRaises(ValueError):
                road.compare([a, a], roi)

    def test_reject_non_matching_inputs(self):
        a = self.write("a.png", np.zeros((2, 3), dtype=np.uint8))
        b = self.write("b.png", np.zeros((3, 2), dtype=np.uint8))
        deep = self.write("16bit.png", np.zeros((2, 3), dtype=np.uint16))
        for paths in ([a], [a, b], [a, deep], [a, a, b], ["https://example.invalid/a.png", b]):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                road.compare(paths)
        result = self.run_cli(a, b)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
