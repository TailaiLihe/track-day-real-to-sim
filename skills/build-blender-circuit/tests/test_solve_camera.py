# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""End-to-end, synthetic camera tests. No Blender installation required."""

import csv
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "solve_camera.py"
DEMO = ["--size", "1920", "1080", "--intrinsics", "1280", "1280", "943.5", "527.5"]


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


@unittest.skipUnless(hasattr(cv2, "solvePnPRefineLM"), "Needs NumPy and OpenCV with solvePnPRefineLM")
class SolveCameraTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.cli("demo", "--out-dir", "demo")
        self.controls = self.root / "demo/controls.csv"

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), *args], cwd=self.root,
                                encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def fit(self, *options, source="demo/controls.csv", out="fit", code=0, camera=DEMO):
        return self.cli("fit", source, *camera, *options, "--out-dir", out, code=code)

    def read_pose(self, folder):
        return json.loads((self.root / folder / "pose.json").read_text(encoding="utf-8"))

    def test_demo_recovers_pose_and_flags_bad_match(self):
        pose = self.read_pose("demo")
        self.assertEqual(pose["status"], "pass")
        self.assertEqual(pose["source"], "synthetic_demo")
        self.assertEqual(pose["fit"]["n"], 13)
        self.assertEqual(pose["inliers"]["n"], 12)
        self.assertEqual(pose["check"]["n"], 3)
        self.assertEqual(pose["rejected_fit_ids"], ["M"])
        self.assertAlmostEqual(pose["fit"]["max_px"], 100, places=5)
        self.assertLess(pose["inliers"]["max_px"], 1e-5)
        self.assertAlmostEqual(pose["check"]["median_px"], 1.25, places=5)
        self.assertAlmostEqual(pose["check"]["rmse_px"], math.sqrt(8.0625 / 3), places=5)
        self.assertAlmostEqual(pose["check"]["p95_px"], 2.5, places=5)
        self.assertEqual(pose["check"]["worst_id"], "P3")
        np.testing.assert_allclose(pose["matrix_world"],
                                   [[1, 0, 0, 2], [0, 0, -1, -3], [0, 1, 0, 1.6], [0, 0, 0, 1]],
                                   atol=1e-6)
        cam = pose["camera"]
        self.assertEqual(cam["sensor_fit"], "HORIZONTAL")
        self.assertAlmostEqual(cam["lens"], 24)
        self.assertAlmostEqual(cam["shift_x"], 16 / 1920)
        self.assertAlmostEqual(cam["shift_y"], -12 / 1920)
        residuals = {r["id"]: r for r in read_csv(self.root / "demo/residuals.csv")}
        self.assertEqual(residuals["M"]["use"], "rejected")
        self.assertEqual(residuals["P2"]["use"], "held_out")
        self.assertAlmostEqual(float(residuals["P2"]["du_px"]), .75, places=5)
        self.assertAlmostEqual(float(residuals["P2"]["dv_px"]), -1, places=5)
        self.assertAlmostEqual(float(residuals["P2"]["depth_m"]), 19, places=5)

    def test_holdouts_do_not_steer_pose_and_failure_keeps_diagnostics(self):
        self.fit()
        before = self.read_pose("fit")
        self.assertEqual(before["status"], "unrated")
        rows = read_csv(self.controls)
        rows[-1]["u_px"] = "1400"
        write_csv(self.root / "changed.csv", rows)
        self.fit("--max-check-px", "3", source="changed.csv", out="failed", code=3)
        failed = self.read_pose("failed")
        self.assertEqual(failed["status"], "fail")
        self.assertGreater(failed["check"]["max_px"], 270)
        self.assertTrue((self.root / "failed/residuals.csv").is_file())
        for field in ("camera", "matrix_world", "fit", "inliers", "rejected_fit_ids"):
            self.assertEqual(before[field], failed[field])

    def test_subpixel_marking_noise_and_a_gross_mismatch(self):
        rows = read_csv(self.controls)
        rng = random.Random(52)
        for row in rows:
            if row["role"] == "fit" and row["id"] != "M":
                for k in ("u_px", "v_px"):
                    row[k] = float(row[k]) + rng.uniform(-.75, .75)
        write_csv(self.root / "noise.csv", rows)
        self.fit("--max-check-px", "3", source="noise.csv")
        pose = self.read_pose("fit")
        self.assertIn("M", pose["rejected_fit_ids"])
        self.assertGreater(pose["inliers"]["rmse_px"], .1)
        self.assertLess(pose["inliers"]["rmse_px"], 1)
        np.testing.assert_allclose(np.array(pose["matrix_world"])[:3, 3], [2, -3, 1.6], atol=.02)

    def test_rolled_portrait_with_six_fit_points_and_one_check(self):
        # Construct a camera from its world-space basis, independently of OpenCV.
        q = np.array([3., 4., -1.])
        q /= np.linalg.norm(q)
        right = np.cross(q, [.1, .2, 1.])
        right /= np.linalg.norm(right)
        up = np.cross(right, q)
        centre = np.array([11., 7., 2.])
        rows = []
        for i, (a, b, depth) in enumerate([(-2, 4, 6), (3, -5, 10), (-3, -2, 8),
                                            (4, 5, 13), (1, 2, 18), (0, -4, 20), (2, -1, 11)]):
            x, y, z = centre + right * a + up * b + q * depth
            rows.append(dict(id=i, role="fit" if i < 6 else "check", x_m=x, y_m=y, z_m=z,
                             u_px=359.0 + 800 * a / depth, v_px=647.0 - 800 * b / depth))
        write_csv(self.root / "portrait.csv", rows)
        self.fit("--sensor-width-mm", "18", "--max-check-px", "0.01", source="portrait.csv",
                 camera=["--size", "720", "1280", "--intrinsics", "800", "800", "359", "647"])
        pose = self.read_pose("fit")
        self.assertEqual(pose["status"], "pass")
        self.assertEqual(pose["inliers"]["n"], 6)
        self.assertTrue(pose["warnings"])
        np.testing.assert_allclose(pose["matrix_world"][:3],
                                   np.column_stack([right, up, -q, centre]), atol=1e-6)
        self.assertAlmostEqual(pose["camera"]["lens"], 20)
        self.assertAlmostEqual(pose["camera"]["shift_y"], 7.5 / 720)

    def test_refuses_degenerate_or_bad_observations(self):
        original = read_csv(self.controls)
        cases = {
            "no-check": original[:13],
            "too-few": original[:5] + original[-3:],
            "six-including-blunder": original[:5] + original[12:],
            "coplanar": [dict(r, z_m=0) if r["role"] == "fit" else r for r in original],
            "slanted": [dict(r, z_m=float(r["x_m"]) + .2 * float(r["y_m"])) for r in original],
            "line": [dict(r, v_px=200) for r in original],
            "cluster": [dict(r, u_px=250 + i, v_px=300 + i % 3) for i, r in enumerate(original)],
        }
        # The sole elevated fit point is a mismatch. Removing it leaves a plane.
        cases["flat-after-ransac"] = [
            dict(r, z_m=0, v_px=527.5 + 1280 * 1.6 / (float(r["y_m"]) + 3))
            if r["role"] == "fit" and r["id"] != "M" else r for r in original
        ]
        for name, changes in {
            "duplicate-id": dict(id="B"), "bad-role": dict(role="wat"),
            "duplicate-xyz": dict(x_m=-3, y_m=5, z_m=0), "duplicate-uv": dict(u_px=143.5, v_px=783.5),
            "nonfinite": dict(z_m="inf"), "missing": dict(x_m=""),
            "offscreen": dict(v_px=1080), "behind": dict(y_m=-20),
        }.items():
            cases[name] = original[:-1] + [dict(original[-1], **changes)]
        for name, rows in cases.items():
            with self.subTest(name=name):
                write_csv(self.root / (name + ".csv"), rows)
                self.fit(source=name + ".csv", code=2)
                self.assertFalse((self.root / "fit").exists())
        (self.root / "bad.csv").write_text("id,role,x_m,y_m,z_m,u_px,u_px\n", encoding="utf-8")
        self.fit(source="bad.csv", code=2)

    def test_rejects_bad_intrinsics_and_limits(self):
        for args in (["--size", "0", "1080"], ["--intrinsics", "1280", "1250", "960", "540"],
                     ["--intrinsics", "0", "0", "960", "540"], ["--sensor-width-mm", "0.1"],
                     ["--intrinsics", "1280", "1280", "nan", "540"],
                     ["--max-check-px", "inf"], ["--max-check-px", "0"], ["--ransac-px", "-1"]):
            with self.subTest(args=args):
                self.fit(*args, code=2)
                self.assertFalse((self.root / "fit").exists())

    def test_never_reuses_output_directory_or_overwrites_input(self):
        original = self.controls.read_bytes()
        self.cli("demo", "--out-dir", "demo", code=2)
        self.fit(out="demo/controls.csv", code=2)
        self.fit()
        before = (self.root / "fit/pose.json").read_bytes()
        self.fit("--max-check-px", "1", code=2)
        self.assertEqual(original, self.controls.read_bytes())
        self.assertEqual(before, (self.root / "fit/pose.json").read_bytes())
        (self.root / "empty").mkdir()
        self.fit(out="empty", code=2)
        self.assertEqual(list((self.root / "empty").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
