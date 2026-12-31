# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Read-only local mesh checks for Blender. See references/audit-tool.md."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("--object", action="append", help="Exact mesh name, repeatable")
    target.add_argument("--collection", help="Exact recursive collection name")
    p.add_argument("--allow-boundary", action="append", default=[], metavar="NAME",
                   help="Acknowledge all single-face edges of this named mesh")
    p.add_argument("--output", type=Path, required=True, help="New .json file")
    p.add_argument("--baseline", type=Path, help="Earlier report to compare")
    p.add_argument("--protect", action="append", default=[], metavar="NAME",
                   help="Require this selected mesh to match baseline, repeatable")
    p.add_argument("--budget", type=int, default=5_000_000,
                   help="Total records across both stages, maximum 10000000")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not 0 < args.budget <= 10_000_000:
        p.error("--budget out of range")
    if args.output.suffix.lower() != ".json" or args.output.exists():
        p.error("--output must be a new .json file")
    if args.output.is_symlink() or not args.output.parent.is_dir():
        p.error("Choose a normal file in an existing directory")
    if bool(args.baseline) != bool(args.protect):
        p.error("Use --baseline and --protect together")
    return args


def selected(args):
    scene = bpy.context.scene
    if args.object:
        names = set(args.object)
        objects = [o for o in scene.objects if o.name in names and o.type == 'MESH']
        if {o.name for o in objects} != names:
            raise ValueError("Mesh absent from current scene or not a mesh")
    else:
        groups = [scene.collection, *scene.collection.children_recursive]
        found = [c for c in groups if c.name == args.collection]
        if len(found) != 1:
            raise ValueError("Collection absent or ambiguous")
        objects = [o for o in found[0].all_objects if o.type == 'MESH']
    names = {o.name for o in objects}
    if not 0 < len(objects) <= 256 or len(names) != len(objects):
        raise ValueError("Select 1–256 meshes with unambiguous names")
    if not set(args.allow_boundary + args.protect).issubset(names):
        raise ValueError("Every acknowledged or protected object must be selected")
    layer_objects = set(bpy.context.view_layer.objects)
    for o in objects:
        if re.search(r'(^[/~]|[A-Za-z]:[/\\]|\\\\|/(Users|home|private|tmp|Volumes)/)', o.name):
            raise ValueError("Refusing to include a possible file path as a mesh name")
        if o.data.is_editmode or o not in layer_objects:
            raise ValueError("Use Object Mode and include the selected mesh in the active view layer")
    return sorted(objects, key=lambda o: o.name)


def read(items, key, width=1, dtype=np.int32):
    buf = np.empty(len(items) * width, dtype=dtype)
    if len(items):
        items.foreach_get(key, buf)
    return buf.reshape((-1, width)) if width > 1 else buf


def digest(*values):
    h = hashlib.sha256()
    for v in values:
        if isinstance(v, np.ndarray):
            chunk = v.astype(v.dtype.newbyteorder("<"), copy=False).tobytes()
        else:
            chunk = json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode()
        h.update(len(chunk).to_bytes(8, "little"))
        h.update(chunk)
    return h.hexdigest()


def transform(obj):
    world = np.asarray(obj.matrix_world, dtype=np.float64)
    if not np.isfinite(world).all():
        raise ValueError("Check the non-finite world transform first")
    ax = world[:3, :3]
    scale = np.linalg.norm(ax, axis=0)
    det = float(np.linalg.det(ax))
    return {
        "world_hash": digest(world),
        "axis_lengths": [round(float(x), 7) for x in scale],
        "mirrored": det < 0,
        "singular": det == 0,
        "non_uniform": not np.allclose(scale, scale[0], rtol=1e-5, atol=1e-8),
        "hide_render": obj.hide_render,
        "parent_hash": digest(obj.parent.name if obj.parent else None),
        "material_slots_hash": digest([slot.material.name if slot.material else None
                                       for slot in obj.material_slots]),
    }


def summarize(mesh):
    # Each loop references the edge leading to the next loop in its polygon.
    coords = read(mesh.vertices, "co", 3, np.float32)
    edges = read(mesh.edges, "vertices", 2)
    vertex = read(mesh.loops, "vertex_index")
    edge = read(mesh.loops, "edge_index")
    starts = read(mesh.polygons, "loop_start")
    areas = read(mesh.polygons, "area", dtype=np.float32)
    incidence = np.bincount(edge, minlength=len(edges))
    forward = np.bincount(edge[edges[edge, 0] == vertex], minlength=len(edges))
    inconsistent = (incidence == 2) & (forward != 1)
    corner = read(mesh.corner_normals, "vector", 3, np.float32)
    bad_normals = ~np.isfinite(corner).all(axis=1) | (np.linalg.norm(corner, axis=1) < 1e-8)
    uv_layers, invalid_uv = [], 0
    for layer in mesh.uv_layers:
        uv = read(layer.uv, "vector", 2, np.float32)
        invalid_uv += int((~np.isfinite(uv).all(axis=1)).sum())
        uv_layers.append(digest(layer.name, layer.active_render, uv))
    return {
        "vertices": len(coords), "edges": len(edges), "faces": len(areas),
        "corners": len(vertex), "loose_edges": int((incidence == 0).sum()),
        "boundary_edges": int((incidence == 1).sum()),
        "overfull_edges": int((incidence > 2).sum()),
        "inconsistent_winding_edges": int(inconsistent.sum()),
        "zero_length_edges": int(np.all(coords[edges[:, 0]] == coords[edges[:, 1]], axis=1).sum()),
        "zero_area_faces": int((areas == 0).sum()),
        "nonfinite_faces": int((~np.isfinite(areas)).sum()),
        "nonfinite_vertices": int((~np.isfinite(coords).all(axis=1)).sum()),
        "custom_normals": bool(mesh.has_custom_normals),
        "normal_domain": mesh.normals_domain,
        "invalid_corner_normals": int(bad_normals.sum()),
        "corner_normals_missing": len(corner) != len(vertex),
        "uv_layers": len(uv_layers), "nonfinite_uv": invalid_uv,
        "positions_hash": digest(coords),
        "topology_hash": digest(edges, starts, vertex, edge),
        "normal_hash": digest(corner),
        "shading_hash": digest(read(mesh.polygons, "use_smooth", dtype=np.bool_),
                               read(mesh.edges, "use_edge_sharp", dtype=np.bool_)),
        "uv_hash": digest(mesh.uv_layers.active_index, uv_layers),
        "material_index_hash": digest(read(mesh.polygons, "material_index")),
    }


def record_count(mesh):
    return (len(mesh.vertices) + len(mesh.edges) + len(mesh.polygons) +
            len(mesh.loops) * (1 + len(mesh.uv_layers)))


def compare(previous, current, prefix=""):
    for key in sorted(set(previous) | set(current)):
        a, b = previous.get(key), current.get(key)
        if isinstance(a, dict) and isinstance(b, dict):
            yield from compare(a, b, prefix + key + ".")
        elif a != b:
            yield prefix + key


def main():
    args = parse_args()
    objects = selected(args)
    scene = bpy.context.scene
    meta = {"schema": 1, "blender": bpy.app.version_string, "frame": scene.frame_current,
            "subframe": scene.frame_subframe, "units": scene.unit_settings.system,
            "unit_scale": scene.unit_settings.scale_length,
            "scene_hash": digest(scene.name), "view_layer_hash": digest(bpy.context.view_layer.name)}
    if args.baseline:
        if not args.baseline.is_file() or args.baseline.stat().st_size > 8_000_000:
            raise ValueError("Choose a normal baseline file under 8 MB")
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        if baseline.get("context") != meta:
            raise ValueError("Match schema, Blender version, frame, scene, layer and units first")
        if not set(args.protect).issubset(baseline["meshes"]):
            raise ValueError("Missing protected mesh in baseline")

    if sum(record_count(o.data) for o in objects) > args.budget:
        raise ValueError("Original meshes exceed budget. Narrow the selection")
    dg = bpy.context.evaluated_depsgraph_get()
    if dg.mode != 'VIEWPORT':
        raise ValueError("Run as a background audit outside a render")
    stages, total = [], 0
    for o in objects:
        e = o.evaluated_get(dg)
        if not e.is_evaluated or e.type != 'MESH' or not e.data:
            raise ValueError("Mesh unavailable in viewport dependency graph")
        total += record_count(o.data) + record_count(e.data)
        if total > args.budget:
            raise ValueError("Evaluated meshes exceed budget. Narrow the selection")
        stages.append((o, e))

    report = {"context": meta, "meshes": {}, "review": {}, "protected_changes": {}}
    checks = ("loose_edges", "overfull_edges", "inconsistent_winding_edges",
              "zero_length_edges", "zero_area_faces", "nonfinite_faces",
              "nonfinite_vertices", "invalid_corner_normals", "corner_normals_missing",
              "nonfinite_uv")
    for o, e in stages:
        row = {"placement": transform(e), "original": summarize(o.data),
               "viewport": summarize(e.data)}
        report["meshes"][o.name] = row
        flags = [key for key in ("mirrored", "singular", "non_uniform") if row["placement"][key]]
        for stage in ("original", "viewport"):
            s = row[stage]
            flags.extend(stage + "." + key for key in checks if s[key])
            if s["faces"] == 0:
                flags.append(stage + ".no_faces")
            if s["boundary_edges"] and o.name not in args.allow_boundary:
                flags.append(stage + ".boundary_edges")
        report["review"][o.name] = {"boundary_acknowledged": o.name in args.allow_boundary,
                                    "inspect": flags}
        if o.name in args.protect:
            diff = list(compare(baseline["meshes"][o.name], row))
            if diff:
                report["protected_changes"][o.name] = diff
    report["protected"] = sorted(set(args.protect))
    output = json.dumps(report, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
    with args.output.open("x", encoding="utf-8") as f:
        f.write(output + "\n")
    count = sum(bool(x["inspect"]) for x in report["review"].values())
    print(f"Read {len(stages)} meshes. Review {count}. Protected changes "
          f"{len(report['protected_changes'])}.")
    if report["protected_changes"]:
        raise RuntimeError("Protected mesh changed. Inspect protected_changes in the new report")


if __name__ == "__main__":
    main()
