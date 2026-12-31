# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""A small, independent two-lobe paint experiment. Run in background with factory startup."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def _input(node, name, source):
    if isinstance(source, bpy.types.NodeSocket):
        node.id_data.links.new(source, node.inputs[name])
    else:
        node.inputs[name].default_value = source


def silver_material(*, mode="separate"):
    """Create one unassigned material. Expect 1 BU = 1 m and unscaled object coordinates.

    separate = coat receives its own mild perturbation. smooth = unperturbed geometric
    coat shading normal. wrong = deliberately leak a coarse bump onto the coat.
    """
    if mode not in ("separate", "smooth", "wrong"):
        raise ValueError("Choose separate, smooth or wrong")
    mat = bpy.data.materials.new("Silver study / " + mode)
    if mat.node_tree is None:
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def new(kind, label, x, y):
        node = tree.nodes.new("ShaderNode" + kind)
        node.name = node.label = label
        node.location = x, y
        node.width = 187
        return node

    tc = new("TexCoord", "Object / metre", -1560, 550).outputs["Object"]

    def noise(label, y, scale, detail, rough):
        node = new("TexNoise", label, -1240, y)
        node.noise_dimensions = "3D"
        node.normalize = True
        for k, v in [("Vector", tc), ("Scale", scale), ("Detail", detail), ("Roughness", rough)]:
            _input(node, k, v)
        return node.outputs["Fac"]

    def bump(label, x, y, src, microns, strength, previous=None):
        node = new("Bump", label, x, y)
        _input(node, "Height", src)
        _input(node, "Distance", microns * 1e-6)
        _input(node, "Strength", strength)
        if previous is not None:
            _input(node, "Normal", previous)
        return node.outputs["Normal"]

    def remap(label, x, y, src, a, b, lo, hi):
        node = new("MapRange", label, x, y)
        node.clamp = True
        for k, v in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (src, a, b, lo, hi)):
            _input(node, k, v)
        return node.outputs["Result"]

    vor = new("TexVoronoi", "Base / grain", -1240, 1370)
    vor.voronoi_dimensions = "3D"
    vor.feature = "F1"
    _input(vor, "Vector", tc)
    _input(vor, "Scale", 951.0)
    base = bump("Base normal A", -920, 1300, vor.outputs["Color"], 89, 0.047)
    flake = bump("Base normal B", -920, 795, noise("Base / flake", 810, 191, 2.5, .589), 105, .021)
    slow = noise("Coat / low", 320, 4.31, 2.16, .57)
    mid = noise("Coat / mid", -170, 104, 2.664, .54)
    fine = noise("Coat / fine", -660, 1034, 1.716, .582)
    if mode == "separate":
        a = bump("Coat 1", -920, 300, slow, 179, .25745)
        b = bump("Coat 2", -680, -40, mid, 12.8, .17497, a)
        coat = bump("Coat 3", -445, -400, fine, 3.5, .14685, b)
    elif mode == "wrong":
        # One deliberate wiring error, exaggerated for teaching, not a production value.
        coat = bump("Wrong / coarse on coat", -435, -340, mid, 1300, .62)
    else:
        # Use an explicit surface normal rather than relying on a shader fallback.
        coat = new("NewGeometry", "Undisturbed normal", -450, -400).outputs["Normal"]
    coat_r = remap("Coat / roughness", -695, -860, mid, .214, .776, .0172656, .02178)

    def lobe(index, y, metallic, bounds, normal):
        r = remap("Base roughness " + index, -205, y, fine, .255, .751, *bounds)
        bs = new("BsdfPrincipled", "Silver " + index, 85, y)
        for name, value in [("Base Color", (.417, .454, .512, 1)), ("Metallic", metallic),
                            ("Roughness", r), ("IOR", 1.48), ("Specular IOR Level", .206),
                            ("Coat Weight", .91), ("Coat IOR", 1.497), ("Coat Roughness", coat_r),
                            ("Normal", normal), ("Coat Normal", coat)]:
            _input(bs, name, value)
        for socket in bs.inputs:
            if not socket.is_linked and socket.name not in (
                "Base Color", "Metallic", "IOR", "Specular IOR Level", "Coat Weight", "Coat IOR"):
                socket.hide = True
        return bs.outputs[0]

    a = lobe("A", 1100, .774, (.141928, .172072), base)
    b = lobe("B", 185, .597, (.378, .440), flake)
    mix = new("MixShader", "Clean paint", 390, 725)
    _input(mix, 0, .515)
    _input(mix, 1, a)
    _input(mix, 2, b)
    _input(new("OutputMaterial", "Output", 670, 725), "Surface", mix.outputs[0])
    return mat


def aim(obj, p):
    obj.rotation_euler = (Vector(p) - obj.location).to_track_quat("-Z", "Y").to_euler()


def make_stage():
    sc = bpy.data.scenes.new("Material study")
    bpy.context.window.scene = sc
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.cycles.samples = 24
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.seed = 159
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.denoising_prefilter = "ACCURATE"
    if hasattr(sc.view_layers[0].cycles, "denoising_pass_follow_reflections"):
        sc.view_layers[0].cycles.denoising_pass_follow_reflections = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 832, 480
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_stamp = False
    sc.render.image_settings.compression = 30
    for prop in sc.render.bl_rna.properties:
        if prop.identifier.startswith("use_stamp_") and prop.type == 'BOOLEAN':
            setattr(sc.render, prop.identifier, False)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Grey surround")
    # Diffuse light for clay inspections without adding another highlight.
    if sc.world.node_tree is None:
        sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    _input(bg, "Color", (.048, .061, .088, 1.))
    _input(bg, "Strength", .55)
    bpy.ops.object.light_add(type="AREA", location=(-.54, -.42, .88))
    fill = bpy.context.object
    fill.name = "Diffuse fill"
    fill.data.energy, fill.data.size = 5.8, 1.15
    fill.visible_glossy = False
    aim(fill, (0., 0., 0.))

    # A generic ellipsoid finish sample. No car data.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=240, ring_count=128, radius=1)
    sample = bpy.context.object
    sample.name = "Coating sample"
    sample.scale = (.435, .26, .108)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for face in sample.data.polygons:
        face.use_smooth = True
    scene_center = (0., 0., .034)
    data = bpy.data.cameras.new("Fixed camera")
    cam = bpy.data.objects.new("Fixed camera", data)
    sc.collection.objects.link(cam)
    cam.location = (.32, -1.18, 1.39)
    data.sensor_fit, data.sensor_width, data.lens = "HORIZONTAL", 36, 71
    aim(cam, scene_center)
    sc.camera = cam

    # Reflectors hidden from camera, shadow and diffuse rays.
    def panel(name, pos, w, h, power, color, roll):
        bpy.ops.mesh.primitive_plane_add(size=1., location=pos)
        obj = bpy.context.object
        obj.name = name
        # The camera-style aim() points local -Z at the sample.
        obj.data.flip_normals()
        obj.scale = (w, h, 1.)
        aim(obj, (0, 0, 0))
        obj.rotation_euler.rotate_axis("Z", math.radians(roll))
        obj.visible_camera = obj.visible_shadow = obj.visible_diffuse = False
        material = bpy.data.materials.new(name)
        if material.node_tree is None:
            material.use_nodes = True
        material.cycles.emission_sampling = 'AUTO'
        nodes = material.node_tree.nodes
        em = nodes.new("ShaderNodeEmission")
        _input(em, "Color", (*color, 1.))
        _input(em, "Strength", power)
        _input(nodes.get("Material Output"), "Surface", em.outputs[0])
        obj.data.materials.append(material)

    panel("Upper strip", (-.27, .61, .79), 1.34, .049, 14., (.94, .975, 1.), -15.)
    panel("Thin strip", (-.27, .36, .79), 1.34, .015, 9., (.94, .975, 1.), -15.)
    panel("Sky panel", (.57, .32, .44), .31, 1.15, 3.65, (.57, .75, 1.), 15.)
    panel("Warm card", (-.72, -.27, .56), .58, .48, 2.23, (1., .83, .63), -8.)
    panel("Lower edge", (.27, -.65, .04), .81, .049, 4., (.96, .975, 1.), 4.)
    return sc, sample


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path, help="New output directory")
    cli.add_argument("--save-lab", action="store_true", help="Also save the independent test scene")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if (not bpy.app.background or not bpy.app.factory_startup or bpy.data.filepath
            or bpy.data.is_dirty or "--" not in sys.argv or "--factory-startup" not in sys.argv[:sys.argv.index("--")]):
        cli.error("Start Blender in background with --factory-startup and no input file.")
    dest = args.out.expanduser().absolute()
    if dest.exists() or dest.is_symlink() or not dest.parent.is_dir():
        cli.error("Choose a new directory under an existing folder.")
    dest.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, sample = make_stage()
    mats = {mode: silver_material(mode=mode) for mode in ("wrong", "smooth", "separate")}
    sample.data.materials.append(mats["separate"])
    for mode, mat in mats.items():
        mat.use_fake_user = True
        sample.data.materials[0] = mat
        sc.render.filepath = str(dest / (mode + ".png"))
        if 'FINISHED' not in bpy.ops.render.render(scene=sc.name, write_still=True):
            raise RuntimeError("Render interrupted")
    sc.render.filepath = "//sample"
    bpy.ops.object.select_all(action="DESELECT")
    sample.select_set(True)
    bpy.context.view_layer.objects.active = sample
    if args.save_lab:
        # The fresh start scene has no user content. Keep just the test scene.
        for other in list(bpy.data.scenes):
            if other != sc:
                bpy.data.scenes.remove(other)
        if "FINISHED" not in bpy.ops.wm.save_as_mainfile(
                filepath=str(dest / "paint-lab.blend"), compress=True):
            raise RuntimeError("Could not save test file")
    print(json.dumps({"blender": bpy.app.version_string, "modes": list(mats), "seed": sc.cycles.seed}))


if __name__ == "__main__":
    main()
