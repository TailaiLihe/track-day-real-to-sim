"""Make a clay preview COPY from a local, self-contained, animated Blender scene.
Run once with --inventory to learn the names. Only mesh slots are changed.
A local model is still present in the output blend. Never publish that blend by mistake.
"""

import bpy
import sys
import argparse
import csv
import json
from pathlib import Path

p = argparse.ArgumentParser()
sub = p.add_mutually_exclusive_group(required=True)
sub.add_argument("--inventory", type=Path)
sub.add_argument(
    "--map", type=Path, help="Exact object and source material names, UTF-8 JSON"
)
p.add_argument("--out", type=Path)
p.add_argument("--samples", type=int, default=4)
p.add_argument("--workbench", action="store_true")
opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
scene = bpy.context.scene
meshes = sorted(
    [ob for ob in scene.objects if ob.type == "MESH" and not ob.hide_render],
    key=lambda ob: ob.name,
)
if not meshes:
    raise ValueError("Empty scene. Open the camera blend before running this script.")


def names(ob):
    return [
        slot.material.name if slot.material else "" for slot in ob.material_slots
    ] or [""]


if opt.inventory:
    if opt.inventory.suffix.lower() != ".json":
        p.error("Inventory should be a new local JSON filename")
    with opt.inventory.open("x", encoding="utf-8") as out:
        json.dump(
            {ob.name: names(ob) for ob in meshes}, out, indent=2, ensure_ascii=False
        )
    print("Listed", len(meshes), "mesh objects. Inventory stays private.")
else:
    if not opt.out or opt.out.suffix.lower() != ".blend" or not opt.out.parent.is_dir():
        p.error("Use --out with a new blend filename in an existing folder")
    if opt.samples < 1:
        p.error("Use at least one sample")
    target = opt.out.resolve()
    report = target.with_suffix(".slots.csv")
    for path in (target, report):
        if path.exists():
            raise FileExistsError(path)
    m = json.loads(opt.map.read_text(encoding="utf-8"))
    # Linear RGB values. The script intentionally preserves designated light materials.
    palette = {
        "clay": (0.77, 0.79, 0.81),
        "road": (0.19, 0.20, 0.21),
        "rubber": (0.031, 0.034, 0.039),
        "trim": (0.088, 0.102, 0.112),
        "glass": (0.125, 0.17, 0.195),
        "land": (0.33, 0.40, 0.31),
        "red": (0.51, 0.17, 0.14),
        "white": (0.67, 0.66, 0.61),
        "grey": (0.44, 0.47, 0.48),
    }
    if set(m) - {"objects", "materials", "default"} or "default" not in m:
        raise ValueError(
            "Expected default plus optional objects and materials dictionaries"
        )
    objmap = m.get("objects", {})
    matmap = m.get("materials", {})
    missing = (set(objmap) - {ob.name for ob in meshes}) | (
        set(matmap) - {name for ob in meshes for name in names(ob)}
    )
    if missing:
        raise ValueError(
            f"Unused names {sorted(missing)}. Check inventory and spelling."
        )
    allowed = set(palette) | {"keep"}
    if not {m["default"], *objmap.values(), *matmap.values()} <= allowed:
        raise ValueError(f"Use a role from {sorted(allowed)}")
    replacement = {}
    for role, color in palette.items():
        mat = bpy.data.materials.new("Preview | " + role)
        mat.diffuse_color = (*color, 1)
        if not mat.node_tree:
            mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = 0.85
        replacement[role] = mat
    rows = []
    for ob in meshes:
        orig = names(ob)
        if not ob.is_editable:
            raise ValueError("Make a local editable copy first: " + ob.name)
        for k, source in enumerate(orig):
            role = objmap.get(ob.name, matmap.get(source, m["default"]))
            rows.append([ob.name, k, source, role])
            if role == "keep":
                continue
            if not ob.material_slots:
                # Avoid creating a slot on a second object that shares this mesh.
                if ob.data.users > 1 or not ob.data.is_editable:
                    ob.data = ob.data.copy()
                ob.data.materials.append(replacement[role])
            slot = ob.material_slots[k]
            slot.link = "OBJECT"
            slot.material = replacement[role]
    for layer in scene.view_layers:
        layer.material_override = None
    scene.render.use_stamp_filename = False
    scene.render.use_stamp = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.use_border = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_motion_blur = False
    for ob in scene.objects:
        if ob.type == "CAMERA":
            if not ob.data.is_editable:
                raise ValueError("Make cameras local first")
            ob.data.dof.use_dof = False
    if opt.workbench:
        scene.render.engine = "BLENDER_WORKBENCH"
        shade = scene.display.shading
        shade.light = "STUDIO"
        shade.color_type = "MATERIAL"
        shade.show_shadows = True
        shade.show_cavity = True
        shade.cavity_type = "WORLD"
        shade.show_object_outline = False
        shade.show_specular_highlight = False
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = opt.samples
    scene.render.filepath = "//proof_" + target.stem + "/frame_####"
    with report.open("x", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["object", "slot", "original_material", "role"])
        writer.writerows(rows)
    bpy.ops.wm.save_as_mainfile(filepath=str(target), copy=True, relative_remap=True)
    print(
        "CLAY COPY",
        target.name,
        scene.render.engine,
        len(rows),
        "slots. Both this blend and the report are private.",
    )
