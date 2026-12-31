# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""End-to-end tests on fictitious data. No Blender or GIS libraries required."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fit_grid.py"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, rows, fields=None):
    with path.open("x", encoding="utf-8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=fields or rows[0].keys(), extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


class FitGridTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cli("demo", "--out-dir", "demo")
        self.controls = self.root / "demo/controls.csv"
        self.transform = self.root / "audit/transform.json"

    def cli(self, *args, code=0):
        r = subprocess.run([sys.executable, "-B", str(SCRIPT), *args], cwd=self.root,
                           capture_output=True, encoding="utf-8")
        self.assertEqual(r.returncode, code, f"{r.stdout}\n{r.stderr}")
        return r

    def fit(self, input_name="demo/controls.csv", *, folder="audit",
            limit=None, crs="FICTIONAL_GRID_M", code=0):
        args = ["fit", input_name, "--origin", "10000", "20000", "--crs", crs,
                "--source-unit", "unit", "--out-dir", folder]
        if limit is not None:
            args.extend(["--max-error-m", str(limit)])
        return self.cli(*args, code=code)

    def test_known_fit_and_held_out_errors(self):
        self.fit(limit=.12)
        t = json.loads(self.transform.read_text(encoding="utf-8"))
        self.assertEqual(t["status"], "pass")
        for k, value in {"a": 1.2, "b": .5, "metres_per_source_unit": 1.3,
                         "tx_m": 35, "ty_m": -12, "rotation_deg_ccw_from_east": 22.61986495}.items():
            self.assertAlmostEqual(t[k], value)
        self.assertEqual(t["fit"]["n"], 4)
        self.assertLess(t["fit"]["max_m"], 1e-8)
        self.assertEqual(t["check"]["n"], 3)
        self.assertEqual(t["check"]["worst_id"], "K2")
        self.assertAlmostEqual(t["check"]["rmse_m"], .005 ** .5)
        self.assertAlmostEqual(t["check"]["median_m"], .05)
        self.assertAlmostEqual(t["check"]["p95_m"], .10)
        k = read(self.root / "audit/residuals.csv")[4]
        self.assertAlmostEqual(float(k["de_m"]), -.03)
        self.assertAlmostEqual(float(k["dn_m"]), -.04)

    def test_source_local_inverse_and_turn_sign(self):
        self.fit()
        self.cli("apply", self.transform, "demo/points.csv", "--out", "local.csv")
        points = read(self.root / "local.csv")
        self.assertEqual(points[0]["id"], "P0")
        for i, (x, y) in enumerate([(35, -12), (47, -7), (42, 5), (54, 10)]):
            self.assertAlmostEqual(float(points[i]["local_x_m"]), x)
            self.assertAlmostEqual(float(points[i]["local_y_m"]), y)
            self.assertAlmostEqual(float(points[i]["e_m"]), x + 10000)
            self.assertAlmostEqual(float(points[i]["n_m"]), y + 20000)
        xy = [complex(float(p["local_x_m"]), float(p["local_y_m"])) for p in points]
        u, v, w = [b - a for a, b in zip(xy, xy[1:])]
        self.assertGreater((u.conjugate() * v).imag, 0)  # left
        self.assertLess((v.conjugate() * w).imag, 0)  # right
        write(self.root / "inverse.csv", points, ("id", "local_x_m", "local_y_m"))
        self.cli("apply", self.transform, "inverse.csv", "--inverse", "--out", "back.csv")
        self.cli("apply", self.transform, "local.csv", "--inverse", "--out", "back-full.csv")
        self.assertEqual(read(self.root / "back.csv"), read(self.root / "back-full.csv"))
        for old, new in zip(read(self.root / "demo/points.csv"), read(self.root / "back.csv")):
            self.assertEqual(old["id"], new["id"])
            for axis in ("x", "y"):
                self.assertAlmostEqual(float(old[axis]), float(new[axis]))

    def test_limit_includes_its_exact_boundary(self):
        self.fit(limit=.10)
        self.fit(limit=.0999, folder="below", code=3)

    def test_bad_holdout_never_affects_fit_but_blocks_rated_apply(self):
        self.fit()
        rows = read(self.controls)
        rows[-1]["e_m"] = str(float(rows[-1]["e_m"]) + 80)
        write(self.root / "bad.csv", rows)
        self.fit("bad.csv", folder="rejected", limit=.2, code=3)
        original = json.loads(self.transform.read_text(encoding="utf-8"))
        failed = json.loads((self.root / "rejected/transform.json").read_text(encoding="utf-8"))
        for key in ("a", "b", "tx_m", "ty_m", "fit"):
            self.assertEqual(original[key], failed[key])
        self.assertEqual(original["status"], "unrated")
        self.assertEqual(failed["status"], "fail")
        self.assertEqual(failed["check"]["worst_id"], "K3")
        self.assertTrue((self.root / "rejected/residuals.csv").is_file())
        self.cli("apply", "rejected/transform.json", "demo/points.csv", "--out", "fail.csv", code=2)
        self.assertFalse((self.root / "fail.csv").exists())

    def test_mirrored_or_collinear_input(self):
        for kind in ("mirror", "collinear", "near"):
            with self.subTest(kind=kind):
                rows = read(self.controls)
                for i, r in enumerate(rows):
                    if kind == "mirror":
                        r["y"] = str(-float(r["y"]))
                    else:
                        r["x"] = i
                        r["y"] = i + (1e-9 if kind == "near" and i == 1 else 0)
                write(self.root / (kind + ".csv"), rows)
                result = self.fit(kind + ".csv", code=2)
                if kind == "mirror":
                    self.assertIn("Mirrored", result.stderr)
                self.assertFalse(self.transform.exists())

    def test_reject_invalid_controls(self):
        cases = {
            "nonfinite": (0, {"e_m": "inf"}),
            "empty": (3, {"y": ""}),
            "duplicate": (-1, {"x": "0", "y": "0"}),
            "id": (1, {"id": "A"}),
            "role": (0, {"role": "maybe"}),
        }
        for kind, (index, change) in cases.items():
            with self.subTest(kind=kind):
                rows = read(self.controls)
                rows[index].update(change)
                write(self.root / (kind + ".csv"), rows)
                self.fit(kind + ".csv", code=2)
        write(self.root / "fit-only.csv", read(self.controls)[:4])
        self.fit("fit-only.csv", code=2)
        write(self.root / "too-few.csv", read(self.controls)[2:])
        self.fit("too-few.csv", code=2)
        self.fit(crs="EPSG:4326", code=2)
        self.fit(limit="NaN", code=2)
        self.assertFalse(self.transform.exists())

    def test_existing_outputs_and_inputs_survive(self):
        before = self.controls.read_bytes()
        self.cli("demo", "--out-dir", "demo", code=2)
        self.fit()
        snapshot = self.transform.read_bytes()
        self.fit(code=2)
        self.cli("apply", self.transform, "demo/points.csv", "--out", self.transform, code=2)
        self.cli("apply", self.transform, "demo/points.csv", "--out", self.controls, code=2)
        self.assertEqual(before, self.controls.read_bytes())
        self.assertEqual(snapshot, self.transform.read_bytes())

    def test_tampered_scale_and_bad_columns(self):
        self.fit()
        t = json.loads(self.transform.read_text(encoding="utf-8"))
        t["a"] = 0
        (self.root / "bad.json").write_text(json.dumps(t), encoding="utf-8")
        self.cli("apply", "bad.json", "demo/points.csv", "--out", "bad.csv", code=2)
        self.cli("apply", self.transform, self.controls, "--out", "bad.csv", code=2)
        self.assertFalse((self.root / "bad.csv").exists())


if __name__ == "__main__":
    unittest.main()
