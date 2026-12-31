# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Check evaluated tyre and wheel-house surfaces at frames and subframes in Blender.
No render, geometry export or .blend write. See references/suspension.md.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--demo", action="store_true", help="Test a synthetic moving torus and plate")
    p.add_argument("--wheel", help="Exact name of a tyre mesh")
    p.add_argument("--obstacle", action="append", default=[], help="One mesh, repeat for each part")
    p.add_argument("--hub", help="Empty at the wheel centre, paired with --body")
    p.add_argument("--body", help="Reference object fixed to the sprung body, paired with --hub")
    p.add_argument("--start", type=int, help="First frame, inclusive")
    p.add_argument("--end", type=int, help="Last frame, inclusive")
    p.add_argument("--substeps", type=int, default=4, help="Intervals per frame, 1 to 64")
    p.add_argument("--probes", type=int, default=256, help="Vertices per mesh for proximity hints, 0 to 20000")
    p.add_argument("--strict", action="store_true", help="Raise after writing if any overlap is found")
    p.add_argument("--output", required=True, type=Path, help="New local .json file")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    f = a.output
    if f.suffix.lower() != ".json" or f.exists() or f.is_symlink() or not f.parent.is_dir():
        p.error("Choose a new .json inside an existing output folder")
    if not 1 <= a.substeps <= 64 or not 0 <= a.probes <= 20000:
        p.error("Check --substeps and --probes")
    if a.demo:
        if a.wheel or a.obstacle or a.hub or a.body or a.start is not None or a.end is not None:
            p.error("--demo uses no scene objects or user frame range")
        a.start, a.end, a.wheel, a.obstacle = 1, 2, "Test ring", ["Test plate"]
    elif (not a.wheel or not a.obstacle or a.start is None or a.end is None
          or bool(a.body) != bool(a.hub) or (a.hub and a.hub == a.body)):
        p.error("Give --wheel, --obstacle, --start, --end and optionally both --body and --hub")
    if len(set([a.wheel, *a.obstacle])) != len(a.obstacle)+1:
        p.error("Wheel and obstacle names must be distinct")
    if not 0 <= (a.end-a.start)*a.substeps < 25000 or len(a.obstacle) > 64:
        p.error("Check frame order or split into shorter runs")
    return a


def demo(frame):
    # A 330 mm outer radius. The ring rises 32 mm between two clear integer frames.
    u = math.sin(math.pi*(frame-1))**2
    centre = np.array([-5*u, 1.5*u, 330+32*u])
    x = np.arange(80)*2*math.pi/80
    y = np.arange(16)*2*math.pi/16
    t, h = np.meshgrid(x, y, indexing="ij")
    r = 276+54*np.cos(h)
    v = np.stack([65*np.sin(h), r*np.sin(t), r*np.cos(t)], axis=-1).reshape(-1, 3)
    angle = math.radians(-2-u)
    c, s = math.cos(angle), math.sin(angle)
    v = v @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + centre
    ids = np.arange(len(v)).reshape(t.shape)
    i, j, k, l = [np.roll(ids, step, (0, 1)).ravel() for step in [(0, 0), (1, 0), (1, 1), (0, 1)]]
    faces = np.vstack([np.c_[i, j, k], np.c_[i, k, l]])
    plate = np.array([[-170., -195, 681], [170., -195, 681], [170., 195, 681], [-170., 195, 681]])
    return (v, faces), [(plate, np.array([[0, 1, 2], [0, 2, 3]]))], centre


def mesh(obj, origin, scale):
    if obj.type != "MESH" or obj.hide_render or obj.hide_viewport or obj.hide_get():
        raise ValueError(f"Expected an enabled visible mesh: {obj.name}")
    m = obj.to_mesh()
    try:
        m.calc_loop_triangles()
        if not len(m.loop_triangles) or len(m.loop_triangles) > 3000000:
            raise ValueError(f"Expected 1 to 3000000 evaluated triangles: {obj.name}")
        v = np.empty(3*len(m.vertices), dtype=np.float32)
        tri = np.empty(3*len(m.loop_triangles), dtype=np.int32)
        m.vertices.foreach_get("co", v)
        m.loop_triangles.foreach_get("vertices", tri)
        mat = np.asarray(obj.matrix_world, dtype=np.float64)
        linear = mat[:3, :3]
        if not np.all(np.isfinite(mat)) or np.linalg.matrix_rank(linear) < 3:
            raise ValueError("Invalid mesh transform")
        verts = (v.reshape(-1, 3) @ linear.T + (mat[:3, 3]-origin))*scale
        if not np.isfinite(verts).all():
            raise ValueError("Invalid mesh coordinates")
        return verts, tri.reshape(-1, 3)
    finally:
        obj.to_mesh_clear()


def read_scene(a, scene, f, scale):
    scene.frame_set(math.floor(f), subframe=f-math.floor(f))
    dg = bpy.context.evaluated_depsgraph_get()

    def ev(name):
        obj = bpy.context.view_layer.objects.get(name)
        if obj is None or not obj.visible_get():
            raise ValueError(f"Missing or hidden in active view layer: {name}")
        return obj.evaluated_get(dg)

    ty = ev(a.wheel)
    origin = np.array(ty.matrix_world.translation, dtype=float)
    center = None
    if a.hub:
        mat = np.array(ev(a.body).matrix_world, dtype=float)
        axes = mat[:3, :3]
        if not np.allclose(axes.T @ axes, np.eye(3), atol=1e-4) or np.linalg.det(axes) < 0:
            raise ValueError("Provide a right-handed unit-scale rigid --body reference")
        center = (np.array(ev(a.hub).matrix_world.translation)-mat[:3, 3]) @ axes * scale
    return mesh(ty, origin, scale), [mesh(ev(n), origin, scale) for n in a.obstacle], center


def tree(pair):
    v, t = pair
    return BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)


def near(pair, target, count):
    # Exclude loose vertices. Only points on triangles bound the surface minimum.
    v, tris = pair
    used = np.zeros(len(v), dtype=bool)
    used[tris] = True
    ids = np.flatnonzero(used)
    chosen = ids[np.linspace(0, len(ids)-1, min(len(ids), count), dtype=int)]
    return min(target.find_nearest(tuple(v[i]))[-1] for i in chosen)


def scan(a):
    scene = bpy.context.scene
    unit = scene.unit_settings
    scale = 1. if a.demo else 1000.*unit.scale_length
    old = scene.frame_current, scene.frame_subframe
    rows = []
    try:
        for step in range((a.end-a.start)*a.substeps+1):
            f = a.start+step/a.substeps
            ty, obs, center = demo(f) if a.demo else read_scene(a, scene, f, scale)
            wheel_bvh = tree(ty)
            record = {"frame": f, "checks": []}
            if center is not None:
                record["hub_body_mm"] = np.round(center, 4).tolist()
            for name, ob in zip(a.obstacle, obs):
                other = tree(ob)
                count = len(wheel_bvh.overlap(other))
                item = {"part": name, "triangle_pairs": count}
                if a.probes:
                    d = 0. if count else min(near(ty, other, a.probes), near(ob, wheel_bvh, a.probes))
                    item["sampled_distance_mm"] = round(float(d), 4)
                record["checks"].append(item)
            rows.append(record)
    finally:
        if not a.demo:
            scene.frame_set(old[0], subframe=old[1])
    hits = [r for r in rows if any(v["triangle_pairs"] for v in r["checks"])]
    out = {"demo": a.demo, "wheel": a.wheel, "obstacles": a.obstacle, "body": a.body, "hub": a.hub,
           "units": "synthetic mm" if a.demo else f"{unit.system}, 1 BU = {scale:g} mm",
           "blender": bpy.app.version_string, "substeps": a.substeps, "sample_count": len(rows),
           "samples_with_overlap": len(hits), "first_hit": hits[0]["frame"] if hits else None,
           "last_hit": hits[-1]["frame"] if hits else None,
           "scope": "Sampled surface crossings. No continuous collision or containment test. "
                    "Probes give a proximity hint only. Not signed clearance or penetration depth.",
           "rows": rows}
    with a.output.open("x", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2, allow_nan=False)
        fh.write("\n")
    print(f"{len(hits)}/{len(rows)} sampled poses with overlap. First hit: {out['first_hit']}.")
    if hits and a.strict:
        raise RuntimeError("Triangle overlaps detected. Inspect the report.")


if __name__ == "__main__":
    scan(parse_args())
