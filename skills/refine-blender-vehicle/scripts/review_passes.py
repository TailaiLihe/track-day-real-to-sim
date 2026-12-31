# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Three stills of the active camera, with local material swaps in background memory."""

import argparse
import json
from pathlib import Path
import struct
import sys
import tempfile
import time
import zlib

import bpy


def arguments():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--object", action="append", required=True, help="Exact mesh object name, repeatable")
    cli.add_argument("--material", help="Only replace slots using this exact material on each target")
    cli.add_argument("--out", type=Path, required=True, help="A new directory under an existing folder")
    cli.add_argument("--width", type=int, default=640)
    cli.add_argument("--samples", type=int, default=12)
    cli.add_argument("--seconds", type=int, default=30, help="Cycles sampling time limit per pass")
    pre = sys.argv[:sys.argv.index("--")] if "--" in sys.argv else sys.argv
    args = cli.parse_args(sys.argv[len(pre)+1:])
    if (not bpy.app.background or bpy.context.preferences.filepaths.use_scripts_auto_execute
            or "--disable-autoexec" not in pre or "--factory-startup" not in pre
            or "-y" in pre or "--enable-autoexec" in pre):
        cli.error("Run Blender in background with --factory-startup --disable-autoexec before any file")
    blends = [(i, Path(x)) for i, x in enumerate(pre) if x.lower().endswith(".blend")]
    if blends:
        idx, source = blends[0]
        if (len(blends) != 1 or idx < max(pre.index("--disable-autoexec"), pre.index("--factory-startup"))
                or not source.is_file() or not bpy.data.filepath
                or source.resolve() != Path(bpy.data.filepath).resolve()):
            cli.error("Open one existing .blend after --factory-startup --disable-autoexec")
    if bpy.app.autoexec_fail:
        cli.error("Disabled startup code may affect the model. Review dependencies in a trusted copy")
    if not 1 <= len(set(args.object)) == len(args.object) <= 64:
        cli.error("Specify 1 to 64 distinct mesh objects")
    if args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir():
        cli.error("Output must be a new directory under an existing folder")
    if not (64 <= args.width <= 1600 and 1 <= args.samples <= 64 and 1 <= args.seconds <= 120):
        cli.error("Width 64–1600 px, samples 1–64, seconds 1–120")
    return args


def camera_key(scene):
    camera = scene.camera
    c = camera.data
    r = scene.render
    return (camera.name, tuple(float(v) for row in camera.matrix_world for v in row),
            c.type, c.lens, c.ortho_scale, c.sensor_fit, c.sensor_width, c.sensor_height,
            c.shift_x, c.shift_y, c.clip_start, c.clip_end, c.dof.use_dof,
            r.resolution_x, r.resolution_y, r.resolution_percentage,
            r.pixel_aspect_x, r.pixel_aspect_y, scene.frame_current, scene.frame_subframe)


def render_members(layer):
    if layer.exclude or layer.collection.hide_render or layer.holdout or layer.indirect_only:
        return
    yield from layer.collection.objects
    for child in layer.children:
        yield from render_members(child)


def targets(scene, args):
    layer = bpy.context.view_layer
    if (len(bpy.data.scenes) != 1 or len(scene.view_layers) != 1 or not layer.use
            or not layer.use_pass_combined or layer.material_override or layer.world_override
            or scene.render.use_multiview or scene.render.use_border
            or not scene.camera or scene.camera.type != 'CAMERA'
            or scene.camera.data.type not in {'PERSP', 'ORTHO'}
            or any(m.camera for m in scene.timeline_markers)):
        raise ValueError("Use a single scene and layer, active camera, no camera cuts, overrides or borders")
    if scene.camera.data.library or scene.display_settings.display_device != 'sRGB':
        raise ValueError("Use a local camera and sRGB display in the review copy")
    members = set(render_members(layer.layer_collection))
    chosen = []
    for name in args.object:
        obj = scene.objects.get(name)
        if (not obj or obj.type != 'MESH' or obj.library or obj.data.library or obj.override_library
                or obj.hide_render or not obj.visible_camera or obj not in members
                or obj.is_holdout or obj.data.is_editmode or obj.is_instancer):
            raise ValueError(f"Select a local camera-visible mesh in Object Mode: {name!r}")
        slots = [slot for slot in obj.material_slots
                 if args.material is None or (slot.material and slot.material.name == args.material)]
        if not slots:
            raise ValueError(f"Missing material slot on {name!r}. Add a slot in the review copy or check spelling")
        indices = {i for i, slot in enumerate(obj.material_slots) if slot in slots}
        if not any(poly.material_index in indices for poly in obj.data.polygons):
            raise ValueError(f"No base mesh face uses the requested slot on {name!r}")
        # Switch only the selected object's slot link. Never edit a shared material or mesh.
        chosen.extend((slot, slot.link, slot.material) for slot in slots)
    return chosen


def material(label, gray, roughness, metal):
    mat = bpy.data.materials.new(label)
    if not mat.node_tree:
        mat.use_nodes = True
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs["Base Color"].default_value = (gray, gray, gray, 1.0)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metal
    return mat


def setup(scene, args):
    r, cy = scene.render, scene.cycles
    height = round(args.width * r.resolution_y / r.resolution_x)
    if not 32 <= height <= 1600 or args.width * height > 1_600_000:
        raise ValueError("Adjust --width to keep height within 32–1600 and total below 1.6 MP")
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = args.width, height, 100
    r.use_compositing = r.use_sequencer = r.use_motion_blur = r.use_persistent_data = False
    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = None
    r.use_render_cache = False
    if hasattr(r, "use_auto_generate_texture_cache"):
        r.use_auto_generate_texture_cache = False
    scene.camera.data.dof.use_dof = False
    r.threads_mode, r.threads = 'FIXED', 4
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA' if r.film_transparent else 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.color_management = 'FOLLOW_SCENE'
    r.metadata_input = 'SCENE'
    for key in dir(r):
        if key.startswith("use_stamp"):
            setattr(r, key, False)
    cy.device = 'CPU'
    cy.samples, cy.time_limit, cy.seed = args.samples, args.seconds, 159
    cy.use_adaptive_sampling = cy.use_animated_seed = cy.use_sample_subset = False
    cy.use_denoising = False
    bpy.context.view_layer.samples = 0
    cy.use_layer_samples = 'IGNORE'
    bpy.context.view_layer.update()
    return (args.width, height)


def clean_png(raw, expected):
    # Keep color and image data only. Discard text, EXIF and path metadata.
    signature = b"\x89PNG\r\n\x1a\n"
    if not raw.startswith(signature):
        raise ValueError("Expected PNG")
    i, result, seen = 8, [signature], set()
    while i + 12 <= len(raw):
        n, tag = struct.unpack_from(">I4s", raw, i)
        end = i + n + 12
        if end > len(raw) or zlib.crc32(raw[i+4:end-4]) != struct.unpack_from(">I", raw, end-4)[0]:
            raise ValueError("PNG integrity check failed")
        if tag == b'IHDR' and struct.unpack_from(">II", raw, i+8) != expected:
            raise ValueError("Unexpected dimensions")
        if tag in {b'IHDR', b'sRGB', b'cHRM', b'gAMA', b'PLTE', b'tRNS', b'IDAT', b'IEND'}:
            result.append(raw[i:end])
            seen.add(tag)
        if tag == b'IEND':
            break
        i = end
    if not {b'IHDR', b'IDAT', b'IEND'} <= seen:
        raise ValueError("PNG incomplete")
    return b"".join(result)


def main():
    args = arguments()
    scene = bpy.context.scene
    chosen = targets(scene, args)
    dims = setup(scene, args)
    pose = camera_key(scene)
    plates = [("color", None), ("clay", material("Inspection matte", .305, .43, 0.)),
              ("gloss", material("Inspection gloss", .21, .205, .42))]
    images, times = {}, {}
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        try:
            for label, mat in plates:
                if mat:
                    for slot, _, _ in chosen:
                        slot.link = 'OBJECT'
                        slot.material = mat
                bpy.context.view_layer.update()
                if camera_key(scene) != pose or any(mat and slot.material != mat for slot, _, _ in chosen):
                    raise ValueError("Camera or material assignment changed")
                start = time.monotonic()
                if bpy.ops.render.render(write_still=False) != {'FINISHED'} or camera_key(scene) != pose:
                    raise RuntimeError("Render failed or camera changed")
                png = Path(tmp).resolve() / (label + ".png")
                result, = (im for im in bpy.data.images if im.type == 'RENDER_RESULT')
                result.save_render(str(png), scene=scene)
                images[label] = clean_png(png.read_bytes(), dims)
                times[label] = round(time.monotonic() - start, 3)
        finally:
            for slot, link, original in chosen:
                if slot.link == 'OBJECT':
                    slot.material = original if link == 'OBJECT' else None
                    slot.link = link
    if images["clay"] == images["gloss"]:
        raise RuntimeError("Identical diagnostic images. Check framing, occlusion, light and material slots")
    report = dict(blender=bpy.app.version_string, size_px=dims, frame=scene.frame_current,
                  subframe=scene.frame_subframe, camera_type=scene.camera.data.type,
                  objects=len(args.object), slots=len(chosen), single_material=args.material is not None,
                  cycles_device="CPU", max_samples=args.samples, sampling_limit_s=args.seconds,
                  elapsed_s=times, seed=159, denoising=False, dof=False, motion_blur=False,
                  compositor=False, sequencer=False, view_transform=scene.view_settings.view_transform,
                  exposure=scene.view_settings.exposure, gamma=scene.view_settings.gamma)
    data = json.dumps(report, indent=2, allow_nan=False) + "\n"
    args.out.mkdir()
    for label, png in images.items():
        with (args.out / (label + ".png")).open("xb") as f:
            f.write(png)
    with (args.out / "report.json").open("x", encoding="utf-8") as f:
        f.write(data)
    print("Review complete. Inspect the three local material passes at the same scale.")


if __name__ == "__main__":
    main()
