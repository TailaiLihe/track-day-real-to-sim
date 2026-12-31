# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Read a trusted .blend in a fresh background process. Never save the scene.

Usage and validation scope are documented in references/audit.md.
"""
import argparse
from array import array
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy


SCHEMA = "circuit-scene-audit/1"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--compare", type=Path)
    p.add_argument("--road", action="append", default=[], metavar="MESH_OBJECT")
    p.add_argument("--camera", action="append", default=[], metavar="CAMERA_OBJECT")
    p.add_argument("--frames", type=int, nargs="+", help="Integer frames, default saved frame")
    p.add_argument("--evaluated", action="store_true", help="Also check viewport modifier output")
    p.add_argument("--strict", action="store_true", help="Fail after writing on errors or changes")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not a.input.is_file() or a.input.suffix.lower() != ".blend":
        p.error("--input must point to an existing .blend")
    if a.out.suffix.lower() != ".json" or not a.out.parent.is_dir():
        p.error("--out must be a .json in an existing directory")
    if a.out.exists() or a.out.is_symlink():
        p.error("refusing to overwrite --out")
    if a.frames and any(abs(f) > 1048574 for f in a.frames):
        p.error("frame outside Blender frame range")
    return a


def digest(data):
    """Stable token for labels, or exact signature of JSON-compatible numbers."""
    raw = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def token(block):
    # Do not export names, filenames, comments, paths or node labels.
    return digest([block.bl_rna.identifier, block.name])[:16]


def matrix_id(obj):
    return digest([float(v) for row in obj.matrix_world for v in row])


def mesh_signature(mesh):
    """Hash contiguous buffers independently. Do not copy the mesh into the report."""
    def feed(h, items, attr, code, width=1):
        values = array(code, [0]) * (len(items) * width)
        if len(items):
            items.foreach_get(attr, values)
        if sys.byteorder != "little":
            values.byteswap()
        h.update(len(values).to_bytes(8, "little"))
        h.update(values)

    topology, position = hashlib.sha256(), hashlib.sha256()
    feed(topology, mesh.edges, "vertices", "i", 2)
    feed(topology, mesh.loops, "vertex_index", "i")
    feed(topology, mesh.polygons, "loop_start", "i")
    feed(topology, mesh.polygons, "loop_total", "i")
    feed(position, mesh.vertices, "co", "f", 3)
    return {"vertices": len(mesh.vertices), "edges": len(mesh.edges),
            "faces": len(mesh.polygons), "topology": topology.hexdigest(),
            "local_xyz": position.hexdigest()}


def resources(issue):
    counts = Counter({"packed": 0, "external": 0})
    inventory = []
    kinds = ("libraries", "images", "fonts", "movieclips", "sounds", "volumes", "cache_files")
    for kind in kinds:
        for index, item in enumerate(getattr(bpy.data, kind, ())):
            ref = dict(collection=kind, index=index, id=token(item))
            src = getattr(item, "source", "")
            if src in {"GENERATED", "VIEWER"} or getattr(item, "is_builtin", False):
                continue
            raw = getattr(item, "filepath", "")
            if raw == "<builtin>":
                continue
            parts = getattr(item, "packed_files", ())
            if getattr(item, "packed_file", None) or len(parts):
                counts["packed"] += 1
                inventory.append(dict(storage="packed", **ref))
                if src in {"TILED", "SEQUENCE"}:
                    issue("warning", "packed_set_unverified", **ref)
                continue
            counts["external"] += 1
            storage = "blend_relative" if raw.startswith("//") else "other_external"
            inventory.append(dict(storage=storage, **ref))
            if not raw or getattr(item, "is_missing", False):
                issue("error", "missing_reference", **ref)
                continue
            if src == "SEQUENCE" or getattr(item, "is_sequence", False) or "#" in raw:
                issue("warning", "sequence_unverified", **ref)
                continue
            lib = getattr(item, "parent", None) if kind == "libraries" else item.library
            path = bpy.path.abspath(raw, library=lib)
            if src == "TILED":
                if "<UDIM>" not in path and "<UVTILE>" not in path:
                    issue("warning", "tile_set_unverified", **ref)
                    continue
                for tile in item.tiles:
                    row, column = divmod(tile.number - 1001, 10)
                    candidate = path.replace("<UDIM>", str(tile.number)).replace(
                        "<UVTILE>", f"u{column + 1}_v{row + 1}")
                    if not os.path.isfile(candidate):
                        issue("error", "missing_tile", tile=int(tile.number), **ref)
            elif not os.path.isfile(path):
                issue("error", "missing_file", **ref)
    return dict(counts, inventory=inventory)


def shading(issue):
    """Trace direct links and reroutes only. Flag suspicious data, never change it."""
    counts = Counter()
    checked = set()
    for kind in ("materials", "worlds", "lights", "node_groups"):
        for index, block in enumerate(getattr(bpy.data, kind)):
            tree = block if kind == "node_groups" else getattr(block, "node_tree", None)
            if tree is None or tree.type != "SHADER" or tree.as_pointer() in checked:
                continue
            checked.add(tree.as_pointer())
            links = {link.to_socket.as_pointer(): link for link in tree.links
                     if link.is_valid and not getattr(link, "is_muted", False)}
            for j, node in enumerate(tree.nodes):
                if node.mute:
                    continue
                ref = dict(collection=kind, index=index, id=token(block), node_index=j)
                if node.type == "TEX_IMAGE" and node.image is None:
                    issue("warning", "empty_image_node", **ref)
                for sock in node.inputs:
                    link = links.get(sock.as_pointer())
                    seen = set()
                    while link and link.from_node.type == "REROUTE":
                        key = link.from_node.as_pointer()
                        if key in seen:
                            link = None
                            break
                        seen.add(key)
                        link = links.get(link.from_node.inputs[0].as_pointer())
                    if not link or link.from_node.type != "TEX_IMAGE":
                        continue
                    image = link.from_node.image
                    if image is None:
                        continue
                    if sock.name in {"Normal", "Coat Normal"}:
                        issue("warning", "image_direct_to_normal", socket=sock.name, **ref)
                    if link.from_socket.name != "Color":
                        continue
                    data_use = ((node.type == "NORMAL_MAP" and sock.name == "Color")
                                or (node.type == "BUMP" and sock.name == "Height")
                                or sock.name in {"Roughness", "Coat Roughness", "Metallic",
                                                 "Normal", "Coat Normal"})
                    if data_use:
                        counts["direct_data_links"] += 1
                        if not image.colorspace_settings.is_data:
                            issue("warning", "check_data_color_space", socket=sock.name, **ref)
    counts["shader_trees"] = len(checked)
    return dict(counts)


def camera_signature(obj, depsgraph):
    camera = obj.evaluated_get(depsgraph)
    data = camera.data
    dof = data.dof
    target = dof.focus_object
    return {
        "id": token(obj), "world": matrix_id(camera), "type": data.type,
        "lens_mm": data.lens, "sensor": [data.sensor_fit, data.sensor_width, data.sensor_height],
        "shift": [data.shift_x, data.shift_y], "ortho_scale": data.ortho_scale,
        "clip": [data.clip_start, data.clip_end],
        "focus": [dof.use_dof, dof.focus_distance, dof.aperture_fstop, dof.aperture_ratio,
                  dof.aperture_blades, dof.aperture_rotation],
        "focus_target": ([token(target), matrix_id(target.evaluated_get(depsgraph)),
                          digest(dof.focus_subtarget)] if target else None),
    }


def capture(scene, args, issue):
    samples = {}
    frames = sorted(set(args.frames or [scene.frame_current]))
    for frame in frames:
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        r = scene.render
        row = {
            "frame": frame, "frame_rate": [r.fps, r.fps_base],
            "image": [r.resolution_x, r.resolution_y, r.resolution_percentage,
                      r.pixel_aspect_x, r.pixel_aspect_y],
            "border": [r.use_border, r.use_crop_to_border, r.border_min_x, r.border_min_y,
                       r.border_max_x, r.border_max_y],
            "shutter": [getattr(r, key, None) for key in
                        ("use_motion_blur", "motion_blur_position", "motion_blur_shutter")],
        }
        for kind, names, expected in (("road", args.road, "MESH"),
                                      ("camera", args.camera or [None], "CAMERA")):
            for i, name in enumerate(names, 1):
                slot = f"{kind}_{i}"
                if name is None:
                    obj = scene.camera
                else:
                    matches = [item for item in scene.objects if item.name == name]
                    if len(matches) > 1:
                        issue("error", "ambiguous_name", slot=slot, frame=frame)
                        row[slot] = None
                        continue
                    obj = matches[0] if matches else None
                if not obj or obj.type != expected:
                    issue("error", "missing_or_wrong_type", slot=slot, frame=frame)
                    row[slot] = None
                elif obj.name not in bpy.context.view_layer.objects:
                    issue("error", "outside_view_layer", slot=slot, frame=frame)
                    row[slot] = None
                elif expected == "CAMERA":
                    row[slot] = camera_signature(obj, graph)
                else:
                    evaluated = obj.evaluated_get(graph)
                    entry = {"id": token(obj), "world": matrix_id(evaluated),
                             "source": mesh_signature(obj.data)}
                    if args.evaluated:
                        entry["viewport"] = mesh_signature(evaluated.data)
                    for key in ("source", "viewport"):
                        if key in entry and not entry[key]["faces"]:
                            issue("error", "empty_mesh", slot=slot, frame=frame, mesh=key)
                    row[slot] = entry
        samples[str(frame)] = row
    return samples


def changed_fields(current, prior, prefix=""):
    # Emit keys only from our own report. A baseline JSON may contain private labels.
    if isinstance(current, dict) and isinstance(prior, dict):
        if set(prior) - set(current):
            yield prefix + "/removed_fields"
        for key, value in current.items():
            if key not in prior:
                yield prefix + "/" + key + "/added"
            else:
                yield from changed_fields(value, prior[key], prefix + "/" + key)
    elif current != prior:
        yield prefix


def main():
    a = parse_args()
    if (not bpy.app.background or "--disable-autoexec" not in sys.argv[:sys.argv.index("--")]
            or bpy.context.preferences.filepaths.use_scripts_auto_execute):
        raise RuntimeError("Use a fresh background Blender with --disable-autoexec")
    baseline = None
    if a.compare:
        baseline = json.loads(a.compare.read_text(encoding="utf-8"))
        if (not isinstance(baseline, dict) or baseline.get("schema") != SCHEMA or
                not isinstance(baseline.get("frames"), dict) or not baseline["frames"]):
            raise ValueError("Invalid baseline or different audit schema")
    result = bpy.ops.wm.open_mainfile(filepath=str(a.input.resolve()), load_ui=False,
                                      use_scripts=False)
    if "FINISHED" not in result:
        raise RuntimeError("Scene did not load")
    issues = []

    def issue(level, code, **where):
        issues.append({"level": level, "code": code, **where})

    scene = bpy.context.scene
    if not a.road:
        issue("warning", "no_road_selected")
    report = {
        "schema": SCHEMA, "blender": bpy.app.version_string,
        "scene_id": token(scene), "meters_per_unit": scene.unit_settings.scale_length,
        "resources": resources(issue), "shading": shading(issue),
        "frames": capture(scene, a, issue), "issues": issues,
    }
    # A script-disabled audit cannot establish that production drivers work.
    seen = set()
    tracks = []
    for name in ("scenes", "objects", "meshes", "shape_keys", "cameras", "curves",
                 "materials", "node_groups", "lights", "worlds", "armatures"):
        for resource in getattr(bpy.data, name, []):
            for owner in (resource, getattr(resource, "node_tree", None)):
                if owner is None or owner.as_pointer() in seen:
                    continue
                seen.add(owner.as_pointer())
                anim = getattr(owner, "animation_data", None)
                if anim:
                    tracks.extend(anim.drivers)
    report["drivers"] = {
        "status": "unverified", "autoexec_blocked": bool(bpy.app.autoexec_fail),
        "curves_scanned": len(tracks),
        "flagged_invalid": sum(not c.is_valid or not c.driver.is_valid for c in tracks)
    }
    if report["drivers"]["autoexec_blocked"]:
        issue("warning", "autoexec_blocked")
    if report["drivers"]["flagged_invalid"]:
        issue("warning", "driver_flagged_invalid")
    changes = []
    if baseline is not None:
        for field in ("scene_id", "meters_per_unit", "frames"):
            changes.extend(changed_fields(report[field], baseline.get(field), field))
        if baseline.get("blender") != report["blender"]:
            issue("warning", "different_blender_version")
    report["changed"] = changes if baseline is not None else None
    errors = sum(item["level"] == "error" for item in issues)
    report["summary"] = {"errors": errors, "warnings": len(issues) - errors,
                         "changed_fields": len(changes) if baseline is not None else None}
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with a.out.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    print("Circuit audit", report["summary"])
    if a.strict and (errors or changes):
        raise RuntimeError("Audit failed. Review the written JSON report.")


if __name__ == "__main__":
    main()
