# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""One ideal reflection at a pixel, in a read-only Blender background process."""

from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def options():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--pixel", type=int, nargs=2, action="append", required=True,
                   metavar=("X", "Y"), help="Zero-based full-frame pixel index, from top left")
    p.add_argument("--object", help="Require this exact first-hit mesh name")
    p.add_argument("--expect-next", help="Test the second hit against this mesh name")
    p.add_argument("--reach", type=float, default=100.0, help="Reflection limit in Blender units")
    p.add_argument("--out", type=Path, help="New local JSON file, otherwise stdout")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if len(args.pixel) > 32 or not 0 < args.reach <= 1e6:
        p.error("Use at most 32 pixels and a reach in (0, 1000000] BU")
    if args.out and (args.out.suffix.lower() != ".json" or args.out.exists()
                     or args.out.is_symlink() or not args.out.parent.is_dir()):
        p.error("Choose a new .json file in an existing directory")
    return args


def unit(x):
    length = np.linalg.norm(x)
    if not math.isfinite(length) or length < 1e-14:
        raise ValueError("Unusable direction")
    return x / length


def elevation(v):
    return round(math.degrees(math.asin(float(np.clip(v[2], -1, 1)))), 5)


def camera_rays(scene, dg, pixels):
    r = scene.render
    if not scene.camera or r.use_border or r.use_multiview:
        raise ValueError("Need an active camera, full frame, no multiview")
    cam = scene.camera.evaluated_get(dg)
    d = cam.data
    if d.type not in ("PERSP", "ORTHO"):
        raise ValueError("Only perspective and orthographic cameras are supported")
    width, height = (max(1, n * r.resolution_percentage // 100)
                     for n in (r.resolution_x, r.resolution_y))
    proj = cam.calc_matrix_camera(dg, x=width, y=height, scale_x=r.pixel_aspect_x,
                                  scale_y=r.pixel_aspect_y)
    inv = np.linalg.inv(np.array(proj, dtype=float))
    m = np.array(cam.matrix_world, dtype=float)
    axes = m[:3, :3]
    rotation = np.column_stack([unit(c) for c in axes.T])
    if np.linalg.det(rotation) < 0 or not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-5):
        raise ValueError("Use a camera without shear or negative handedness")
    rays = []
    for x, y in pixels:
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"Pixel outside {width} x {height}")
        p = inv @ [2 * (x + 0.5) / width - 1, 1 - 2 * (y + 0.5) / height, -1, 1]
        near = p[:3] / p[3]
        if d.type == "PERSP":
            ray = unit(near)
            near = ray * (d.clip_start / -ray[2])
        else:
            ray = np.array([0., 0., -1.])
            near[2] = -d.clip_start
        rays.append((rotation @ near, rotation @ ray, (d.clip_end - d.clip_start) / -ray[2]))
    return (width, height), m[:3, 3], rays


@dataclass
class Surface:
    number: int
    obj: object
    tree: object
    vertices: np.ndarray
    normal_matrix: np.ndarray

    def normals(self, tri, hit):
        # BVH triangle order = evaluated loop triangle order. Never use vertex
        # normals at a hard edge. Invert-transpose also handles unequal scales.
        mesh = self.obj.data
        face = mesh.loop_triangles[tri]
        ids = list(face.vertices)
        a, b, c = self.vertices[ids]
        basis = np.stack([b - a, c - a], axis=1)
        if np.linalg.cond(basis) > 1e6:
            raise ValueError("Degenerate triangle")
        u, v = np.linalg.lstsq(basis, hit - a, rcond=None)[0]
        weights = np.array([1 - u - v, u, v])
        if weights.min() < -1e-3 or weights.max() > 1.001:
            raise ValueError("Unstable barycentric interpolation")
        local = np.array([mesh.vertices[i].co[:] for i in ids], dtype=float)
        flat = unit(self.normal_matrix @ np.cross(local[1] - local[0], local[2] - local[0]))
        corners = np.array([mesh.corner_normals[i].vector[:] for i in face.loops])
        smooth = unit(self.normal_matrix @ (weights @ corners))
        return flat, smooth


def geometry(layer, dg, origin, args):
    # Evaluate one active layer. Keep camera and glossy visibility independent.
    counts = Counter()
    items = set()
    pending = [layer.layer_collection]
    while pending:
        lc = pending.pop()
        counts["collection_paths"] += 1
        if counts["collection_paths"] > 20000:
            raise ValueError("Use a smaller inspection scene")
        if lc.exclude or lc.collection.hide_render:
            continue
        pending.extend(lc.children)
        items.update(lc.collection.objects)
        if len(items) > 20000:
            raise ValueError("Too many objects. Isolate the inspection region")
    for instance in dg.object_instances:
        if instance.is_instance:
            raise ValueError("Realize instances in a separate inspection copy first")
    surfaces = []
    for source in sorted(items, key=lambda x: (x.name, x.session_uid)):
        if source.hide_render or source.type in ("CAMERA", "LIGHT", "EMPTY", "SPEAKER", "LIGHT_PROBE"):
            continue
        if not source.visible_get(view_layer=layer):
            counts["skipped_viewport_hidden"] += 1
            continue
        obj = source.evaluated_get(dg)
        if obj.hide_render or not (obj.visible_camera or obj.visible_glossy):
            continue
        if obj.type != "MESH":
            counts["skipped_non_mesh"] += 1
            continue
        if source.is_holdout or source.holdout_get() or source.indirect_only_get() or obj.is_shadow_catcher:
            raise ValueError("Holdouts, indirect-only collections and shadow catchers are unsupported")
        if not obj.is_evaluated or obj.mode != 'OBJECT' or obj.is_instancer:
            raise ValueError("Use plain meshes in Object Mode")
        mesh = obj.data
        nv, nt = len(mesh.vertices), len(mesh.loop_triangles)
        if not nt:
            continue
        counts.update(meshes=1, triangles=nt, vertices=nv)
        if counts["meshes"] > 4096 or counts["triangles"] > 1_000_000 or counts["vertices"] > 1_500_000:
            raise ValueError("Reduce this scene to at most 4096 meshes, 1M triangles, 1.5M vertices")
        mat = np.array(obj.matrix_world, dtype=float)
        axes = mat[:3, :3]
        if not np.isfinite(mat).all() or np.linalg.cond(axes) > 1e8:
            raise ValueError("Invalid object transform")
        xyz = np.empty(3 * nv, dtype=np.float32)
        tri = np.empty(3 * nt, dtype=np.int32)
        mesh.vertices.foreach_get("co", xyz)
        mesh.loop_triangles.foreach_get("vertices", tri)
        # Translate the entire scene by the camera centre before float32 BVH work.
        points = xyz.reshape(-1, 3) @ axes.T + (mat[:3, 3] - origin)
        if not np.isfinite(points).all() or np.abs(points).max() > 1e7:
            raise ValueError("Nonfinite or excessively distant geometry")
        tree = BVHTree.FromPolygons(points, tri.reshape(-1, 3), all_triangles=True)
        surfaces.append(Surface(len(surfaces) + 1, obj, tree, points, np.linalg.inv(axes).T))
    for key, visibility in ((args.object, "visible_camera"), (args.expect_next, "visible_glossy")):
        if key is not None:
            selected = [s for s in surfaces if s.obj.name == key and getattr(s.obj, visibility)]
            if len(selected) != 1:
                raise ValueError("Expected mesh unavailable, ambiguous or invisible to this ray")
    return surfaces, dict(counts)


def cast(surfaces, origin, direction, limit, visibility):
    hits = []
    for s in surfaces:
        if not getattr(s.obj, visibility):
            continue
        point, _, tri, distance = s.tree.ray_cast(origin, direction, limit)
        if tri is not None:
            hits.append((distance, s, tri, np.array(point[:])))
    hits.sort(key=lambda v: v[0])
    if not hits:
        return None
    if len(hits) > 1 and hits[1][0] - hits[0][0] < tolerance(hits[0][3]):
        raise ValueError("Nearly coincident objects")
    return hits[0]


def tolerance(point):
    return max(1e-6, float(np.abs(point).max()) * 16 * np.finfo(np.float32).eps)


def probe(surfaces, args, ray):
    _, incident, _ = ray
    first = cast(surfaces, *ray, "visible_camera")
    if first is None:
        return {"state": "no_primary_mesh"}
    _, surface, face, point = first
    result = {"primary_id": surface.number}
    if args.object is not None and surface.obj.name != args.object:
        return dict(result, state="wrong_primary_mesh")
    geom, smooth = surface.normals(face, point)
    if incident @ geom >= -1e-5:
        return dict(result, state="primary_backface_or_grazing")
    if incident @ smooth >= -1e-5 or smooth @ geom <= 0:
        return dict(result, state="inconsistent_shading_normal")
    outgoing = unit(incident - 2 * (incident @ smooth) * smooth)
    if outgoing @ geom <= 1e-5:
        return dict(result, state="reflection_below_surface")
    eps = float(tolerance(point))
    if args.reach <= 16 * eps:
        raise ValueError("Reflection reach is too short relative to scene precision")
    result.update(normal_elevation_deg=elevation(smooth), reflection_elevation_deg=elevation(outgoing),
                  offset_bu=round(eps, 10))
    # Do not exclude the source object. A concave surface can reflect itself.
    checks = [cast(surfaces, point + k * eps * geom, outgoing, args.reach, "visible_glossy")
              for k in (1, 4)]
    if all(h is None for h in checks):
        return dict(result, state="no_mesh_within_reach")
    if (any(h is None for h in checks) or checks[0][1] is not checks[1][1]
            or min(h[0] for h in checks) < 8 * eps
            or abs(checks[0][0] - checks[1][0]) > 100 * eps):
        return dict(result, state="unstable_secondary_hit")
    dist, target, tri, q = checks[0]
    back = target.normals(tri, q)[0] @ outgoing >= 0
    if args.expect_next is not None:
        result["matches_next"] = target.obj.name == args.expect_next
    return dict(result, state="mesh_hit", next_id=target.number,
                same_mesh=target is surface, next_backface=bool(back), travel_bu=round(dist, 7))


def main():
    args = options()
    scene, layer = bpy.context.scene, bpy.context.view_layer
    dg = bpy.context.evaluated_depsgraph_get()
    if not bpy.app.background or dg.mode != 'VIEWPORT':
        raise ValueError("Use background mode outside a render")
    size, origin, rays = camera_rays(scene, dg, args.pixel)
    surfaces, counts = geometry(layer, dg, origin, args)
    rows = []
    for pixel, ray in zip(args.pixel, rays):
        try:
            outcome = probe(surfaces, args, ray)
        except (ValueError, np.linalg.LinAlgError) as err:
            outcome = {"state": "indeterminate", "reason": str(err)}
        rows.append(dict(pixel=pixel, **outcome))
    report = dict(frame=scene.frame_current, resolution_px=size, reach_bu=args.reach,
                  scope="Viewport meshes only. One ideal reflection. A miss does not establish sky.",
                  inventory=counts, samples=rows)
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        print(text, flush=True)


if __name__ == "__main__":
    main()
