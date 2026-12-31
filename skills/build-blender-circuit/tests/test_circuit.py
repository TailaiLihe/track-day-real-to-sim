# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
import contextlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import circuit as c


class ProfileTests(unittest.TestCase):
    def straight(self):
        return c.Course([(0, i, 1., 5., 5., 2., .025) for i in range(51)])

    def test_signs_and_crown(self):
        curve = self.straight()
        self.assertEqual(curve.point(0, 0), (0., 0., 1.))
        self.assertAlmostEqual(curve.base(50., c.LEFT)[2], 1.075)
        self.assertAlmostEqual(curve.base(25., c.RIGHT, 1.)[2], .855)
        self.assertAlmostEqual(curve.base(2.5, c.LEFT, .5)[0], -5.5)

    def test_markers_have_real_footprints(self):
        road = self.straight()
        for side in (c.LEFT, c.RIGHT):
            for distance, area in [(0., .0648), (.17, .0036), (.18, 0.), (1., 0.), (-.2, .1296)]:
                square = road.square(15., side, distance, .36)
                self.assertAlmostEqual(road.overlap(square), area)
            self.assertAlmostEqual(road.overlap(road.square(0., side, 0., .4)), .04)
        with self.assertRaises(ValueError):
            road.overlap(square[::-1])

    def test_triangles_facing_up_uv_and_seams(self):
        curve, parts, report = c.build(*c.sample())
        self.assertAlmostEqual(curve.length, 80., places=5)
        self.assertEqual([q["teeth"] for q in report["curbs"]], [29, 0, 0, 140])
        self.assertAlmostEqual(report["curbs"][1]["highest_above_reference_m"], .1)
        self.assertTrue(report["clear"])
        self.assertLess(report["curbs"][0]["arc_m"], 26.)
        self.assertGreater(report["curbs"][-1]["arc_m"], 28.)
        for p in parts:
            self.assertEqual(len(p.faces)*4, len(p.uv))
            self.assertEqual(len(p.faces), len(p.paint))
            for face in p.faces:
                a, b, d, e = [p.verts[k] for k in face]
                self.assertGreater(c.cross(a, b, d), 0.)
                self.assertGreater(c.cross(a, d, e), 0.)
        self.assertEqual(parts[0].paint.count("White"), 320)
        first = parts[1]
        last = parts[4]
        self.assertLess(math.dist(first.verts[0], curve.base(6., c.RIGHT)), 1.e-5)
        self.assertLess(math.dist(first.verts[-10], curve.base(32., c.RIGHT)), 1.e-5)
        self.assertLess(math.dist(last.verts[0], curve.base(39., c.LEFT)), 1.e-5)
        for surf, n in [(first, 29), (last, 28)]:
            self.assertEqual(1+sum(a != b for a, b in zip(surf.paint, surf.paint[1:])), n)

    def test_no_collapsed_edges_after_conversion_to_blender_float32(self):
        import struct
        _, parts, _ = c.build(*c.sample())
        for p in parts:
            v = [struct.unpack("=3f", struct.pack("=3f", *v)) for v in p.verts]
            for f in p.faces:
                a, b, e, d = (v[j] for j in f)
                self.assertEqual(len({a,b,e,d}), 4)
                self.assertGreater(c.cross(a,b,e), 0.)
                self.assertGreater(c.cross(a,e,d), 0.)

    def test_saw_profile_on_flat_road(self):
        curve = self.straight()
        spec = dict(side="L", start_m=10, end_m=20, kind="saw",
                    width_m=1, height_m=.042, pitch_m=.2,
                    teeth_per_paint=5, taper_m=1., rise=.15)
        p, info = curve.curb(spec, "r")
        self.assertAlmostEqual(info["pitch_m"], .2)
        self.assertEqual(info["paint_blocks"], 10)
        self.assertEqual(info["teeth"], 50)
        edge = p.verts[5::10]
        heights = [v[2]-curve.base(v[1], c.LEFT, .7)[2] for v in edge]
        self.assertAlmostEqual(max(heights), .042)
        self.assertAlmostEqual(heights[0], 0.)
        self.assertAlmostEqual(heights[-1], 0.)
        self.assertEqual(sum(v > .00001 for v in heights), 50)
        self.assertAlmostEqual(edge[1][1], 10.03)

    def test_closed_loop_with_distinct_uv_end(self):
        for hand in (-1, 1):
            pts = [(20*math.cos(i*math.tau/32), hand*20*math.sin(i*math.tau/32),
                    0, 4., 4., 0, .02) for i in range(32)]
            curve = c.Course(pts+[pts[0]], closed=True)
            road = curve.road()
            self.assertEqual(len(road.verts), 32*15)
            self.assertEqual(len(road.faces), 32*14)
            self.assertEqual(road.faces[-1][2], 14)
            self.assertAlmostEqual(road.uv[-2][1], curve.length)
            self.assertEqual(road.uv[0][1], 0)
            self.assertEqual(curve.base(0, c.LEFT), curve.base(curve.length, c.LEFT))

    def test_white_line_inset_and_yellow_over_edge(self):
        rows, opt = c.sample()
        opt["inset_m"] = .085
        opt["line_m"] = .13
        opt["curbs"][1].update(gap_m=.009, height_base="edge", height_m=.10)
        road, parts, info = c.build(rows, opt)
        u = parts[0].verts
        self.assertEqual(parts[0].paint[:3], ["Asphalt", "White", "Asphalt"])
        self.assertAlmostEqual(math.dist(u[1][:2], u[0][:2]), .085)
        self.assertAlmostEqual(math.dist(u[2][:2], u[1][:2]), .13)
        self.assertAlmostEqual(math.dist(u[15][:2], u[16][:2]), .085)
        self.assertAlmostEqual(info["curbs"][1]["highest_above_reference_m"], .10)
        crows = parts[2].verts
        self.assertAlmostEqual(max(crows[i+5][2]-crows[i][2] for i in range(0,len(crows),10)), .1)
        self.assertAlmostEqual(math.dist(crows[0][:2], road.base(34., c.RIGHT)[:2]), .009, places=5)

    def test_reject_upright_paper_thin_quad_in_float32(self):
        p = c.Strip("sliver")
        p.verts = [(1000.,0.,0.), (1000.00002,0.,.000001),
                   (1000.00002,.14,.000001), (1000.,.14,0.)]
        with self.assertRaises(ValueError):
            p.quad((0,1,2,3), "Asphalt", [(0,0)]*4)

    def test_join(self):
        with tempfile.TemporaryDirectory() as home:
            a, b = Path(home)/"p.csv", Path(home)/"h.csv"
            a.write_text("id,x,y,local_x_m,local_y_m,e_m,n_m\nA,0,0,35,-12,10035,19988\nB,10,0,47,-7,10047,19993\n")
            b.write_text("id,h_m,left_m,right_m,bank_pct,crown_m\nB,151,3,4,0,0\nA,150.25,3,3,2,0\n")
            points = c.from_grid(a,b,150.)
            self.assertEqual(points[0], (35.,-12.,.25,3.,3.,2.,0.))
            self.assertEqual(c.build(points,{})[0].length, 13.)
            b.write_text(b.read_text().replace("B,", "C,"))
            with self.assertRaises(ValueError):
                c.from_grid(a,b,150.)

    def test_bad_layout(self):
        rows, _ = c.sample()
        for data in [[], None, {"curbs": ""}, {"markers": {}}, {"markers": [23]}]:
            with self.assertRaises(ValueError):
                c.build(rows, data)
        self.assertEqual(c.build(rows, {})[2]["marker_count"], 0)

    def test_bad_inputs(self):
        rows, settings = c.sample()
        for s in ([], rows[:1], [rows[0], rows[0]], [rows[0], rows[1], rows[0]],
                  [(0, 1, 0, 2, float('nan'), 0, 0), rows[0]]):
            with self.assertRaises(ValueError):
                c.Course(s)
        with self.assertRaises(ValueError):
            c.Course([(1., 0., 0, 10., 10., 0., 0), (2., 0., 0, 10., 10., 0., 0),
                      (2., 1., 0, 10., 10., 0., 0)]).road()
        spec = settings["curbs"][0]
        for bad in [dict(side="P"), dict(end_m=0), dict(start_m=60),
                    dict(kind="dashed"), dict(height_m=0), dict(teeth_per_paint=2.5),
                    dict(typo="spelling"), dict(pitch_m=float("inf"))]:
            with self.assertRaises(ValueError):
                c.build(rows, {"curbs": [dict(spec, **bad)]})
        with self.assertRaises(ValueError):
            c.build(rows, {"curbs": [spec, spec]})

    def test_string_and_mixed_numbers_are_ordered_numerically(self):
        rows, options = c.sample()
        spec = options["curbs"][0]
        for second in ("10", 10):
            with self.assertRaisesRegex(ValueError, "overlap"):
                c.build(rows, {"curbs": [
                    dict(spec, start_m="9", end_m="15"),
                    dict(spec, start_m=second, end_m="18")
                ]})

    def test_kerb_backing_closes_without_changing_the_footprint(self):
        from collections import Counter
        _, parts, _ = c.build(*c.sample())
        for p in parts[1:]:
            shell = p.backed()
            n = len(p.verts)
            self.assertEqual(shell.verts[:n], p.verts)
            self.assertEqual(len(shell.verts), n*2)
            self.assertEqual(len(shell.uv), 4*len(shell.faces))
            self.assertEqual(len(shell.paint), len(shell.faces))
            for (x,y,z), (xx,yy,zz), support in zip(p.verts, shell.verts[n:], p.support_z):
                self.assertEqual((x,y), (xx,yy))
                self.assertAlmostEqual(zz, min(z,support)-.04)
            edges = Counter((a,b) for face in shell.faces for a,b in zip(face,face[1:]+face[:1]))
            self.assertTrue(all(count==1 and edges[b,a]==1 for (a,b), count in edges.items()))

    def test_falling_verge_support(self):
        p, _ = self.straight().curb(dict(side="R", start_m=2, end_m=22, kind="raised",
                    width_m=2, height_m=.1, height_base="edge"), "outer")
        shell = p.backed()
        self.assertAlmostEqual(shell.verts[len(p.verts)+9][2], .875-.04-.04)
        with self.assertRaises(ValueError):
            p.backed(0)

    def test_custom_raised_profile_matches_guide_on_both_sides(self):
        curve = self.straight()
        profile = [[0, 0], [.07, .13], [.32, .63], [.60, 1], [.85, .80], [.96, .32], [1, 0]]
        for sign, side in [(c.LEFT, "L"), (c.RIGHT, "R")]:
            p, info = curve.curb(dict(side=side, start_m=1, end_m=41, kind="raised",
                profile=profile, gap_m=.009, width_m=1.16, height_m=.1, height_base="edge"), "shoulder")
            self.assertAlmostEqual(info["first_peak_offset_m"], .705)
            edge = curve.base(21, sign)
            row = [v for v in p.verts if abs(v[1]-21.) < 1.e-8]
            self.assertEqual(len(row), len(profile))
            for (x, y, z), (u, h) in zip(row, profile):
                self.assertAlmostEqual(abs(x-edge[0]), .009+1.16*u)
                self.assertAlmostEqual(z-edge[2], .10*h)
            self.assertAlmostEqual(p.verts[3][2], edge[2])

    def test_custom_profile_rejects_ambiguous_shapes(self):
        curve = self.straight()
        spec = dict(side="R", start_m=10, end_m=20, kind="raised", width_m=1, height_m=.1)
        for bad in ([], [[0, 0], [1, 1]], [[0, 0], [.5, 1], [.5, .65], [1, 0]],
                    [[0, .1], [.3, 1], [1, .1]], [[0, 0], [.6, .5], [1, 0]],
                    [[0, 0], [1.1, 1], [1, 0]], [[.1, 0], [.3, 1], [1, .1]],
                    [[0, 0], [.3, 1], [1, -1]], [[0, 0], [1], [1, .1]]):
            with self.assertRaises(ValueError):
                curve.curb(dict(spec, profile=bad), "bad")
        with self.assertRaises(ValueError):
            curve.curb(dict(spec, kind="saw", profile=[[0, 0], [.5, 1], [1, 0]]), "bad")

    def test_demo_with_exported_layout(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root)
            src, out = home/"test.json", home/"custom"
            layout = dict(inset_m=.085, line_m=.13, curbs=[dict(side="R", start_m=34,
                end_m=54, kind="raised", gap_m=.009, width_m=1.16, height_m=.1,
                height_base="edge", profile=[[0, 0], [.6, 1], [1, 0]])])
            src.write_text(json.dumps(layout))
            args = ["circuit.py", "demo", "--layout", str(src), "--out-dir", str(out)]
            with patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(c.main(), 0)
            rows, actual = c.load_inputs(out)
            self.assertEqual(layout, actual)
            self.assertAlmostEqual(c.build(rows, actual)[2]["curbs"][0]["first_peak_offset_m"], .705)
            src.write_text('{"inset_m":-1}')
            args[-1] = str(home/"invalid")
            with patch.object(sys, "argv", args), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    c.main()
            self.assertFalse((home/"invalid").exists())

    def test_demo_report_and_no_clobber(self):
        def invoke(*args):
            with patch.object(sys, 'argv', ["circuit.py"]+list(map(str, args))), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return c.main()
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)/"demo"
            self.assertEqual(invoke("demo", "--out-dir", p), 0)
            with self.assertRaises(SystemExit):
                invoke("demo", "--out-dir", p)
            report = p/"ok.json"
            self.assertEqual(invoke("check", p, "--report", report), 0)
            path = p/"layout.json"
            data = json.loads(path.read_text())
            data["markers"][0]["outside_m"] = .1
            path.write_text(json.dumps(data))
            self.assertEqual(invoke("check", p), 3)
            with self.assertRaises(SystemExit):
                invoke("check", p, "--report", report)
            self.assertTrue(json.loads(report.read_text())["clear"])


if __name__ == "__main__":
    unittest.main()
