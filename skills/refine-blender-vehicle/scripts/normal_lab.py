# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Render an aperture in a curved test panel with automatic and restored corner normals."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


N = 192                         # samples per ellipse
RINGS = 12
RX, RY = .148, .099             # opening radii, in metres
A, B = .36, .86                 # z = -A*x*x - B*y*y
VIEW = Vector((0, -.55, .835)).normalized()


def parent_normal(co):
    return Vector((2*A*co.x, 2*B*co.y, 1)).normalized()


def panel():
    """Concentric rings form the skin. The last ring descends into the opening."""
    vertices, faces = [], []
    for row in range(RINGS):
        for i in range(N):
            t = math.tau*i/N
            x = (RX + row*.072)*math.cos(t)
            y = (RY + row*.052)*math.sin(t)
            vertices.append((x, y, -A*x*x - B*y*y))
    for row in range(RINGS - 1):
        for i in range(N):
            a, b = row*N+i, row*N+(i+1) % N
            faces.append((a, a+N, b+N, b))
    for i, (x, y, z) in enumerate(vertices[:N]):
        j = (i+1) % N
        vertices.append((x, y, z-.042))
        faces.append((i, j, j+RINGS*N, i+RINGS*N))
    mesh = bpy.data.meshes.new("01 Automatic")
    mesh.from_pydata(vertices, [], faces)
    for edge in mesh.edges:
        edge.use_edge_sharp = max(edge.vertices) < N
    for face in mesh.polygons:
        face.use_smooth = True
        face.material_index = int(face.index >= len(faces)-N)
    mesh.update()
    return mesh


def restore(before):
    """Zero vectors retain automatic corner normals on the wall."""
    after = before.copy()
    after.name = "02 Restored"
    split = before.polygons[-N].loop_start
    normals = [parent_normal(before.vertices[loop.vertex_index].co) if loop.index < split
               else (0, 0, 0) for loop in before.loops]
    after.normals_split_custom_set(normals)
    after.update()

    def geometry(mesh):
        return ([tuple(v.co) for v in mesh.vertices],
                [(tuple(e.vertices), e.use_edge_sharp) for e in mesh.edges],
                [(tuple(f.vertices), f.material_index, f.use_smooth) for f in mesh.polygons])

    if geometry(before) != geometry(after) or sum(e.use_edge_sharp for e in after.edges) != N:
        raise RuntimeError("Geometry, smoothing, materials or sharp edges changed")
    old = [c.vector.copy() for c in before.corner_normals]
    new = [c.vector.copy() for c in after.corner_normals]
    def peak_degrees(values):
        delta = max((values[i] - normals[i]).length for i in range(split))
        return math.degrees(2*math.asin(delta/2))

    def wall_error(i):
        co = after.vertices[after.loops[i].vertex_index].co
        inward = Vector((-co.x/RX**2, -co.y/RY**2, 0)).normalized()
        return (new[i] - inward).length

    wall = range(split, len(new))
    wall_delta = max((new[i] - old[i]).length for i in wall)
    # Allow for custom normal quantization and the polygonal ellipse.
    if peak_degrees(new) > .06 or wall_delta > 1e-5 or max(map(wall_error, wall)) > .001:
        raise RuntimeError("Unexpected skin or wall normals")
    print(json.dumps(dict(geometry_equal=True, sharp_edges=N, wall_corners=len(wall),
                          wall_delta=wall_delta, automatic_degrees=peak_degrees(old),
                          restored_degrees=peak_degrees(new))))
    return after


def studio(scene):
    """A procedural studio surround with two reflected strips."""
    world = scene.world = bpy.data.worlds.new("Strip lights")
    if world.node_tree is None:
        world.use_nodes = True
    tree = world.node_tree
    tex = tree.nodes.new("ShaderNodeTexCoord")
    dot = tree.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (0, VIEW.z, VIEW.y)
    remap = tree.nodes.new("ShaderNodeMath")
    remap.operation = "MULTIPLY_ADD"
    remap.inputs[1].default_value = remap.inputs[2].default_value = .5
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    elements = ramp.color_ramp.elements
    elements[0].color = elements[1].color = (.009, .012, .018, 1)
    for p, color in [
        (.14, (.07, .11, .19)), (.24, (1.1, 1.44, 1.95)), (.274, (.57, .75, 1.)),
        (.288, (16, 17, 18)), (.299, (16, 17, 18)), (.301, (.25, .37, .55)),
        (.48, (.046, .075, .11)), (.687, (.14, .18, .22)),
        (.699, (15, 12., 9.)), (.71, (15, 12., 9.)), (.712, (.15, .18, .19)),
        (.78, (.66, .58, .5)), (.86, (.026, .029, .037))]:
        elements.new(p).color = (*color, 1)
    for node, x in [(tex, -1220), (dot, -1000), (remap, -800), (ramp, -600)]:
        node.location = x, 320
    tree.links.new(tex.outputs["Generated"], dot.inputs[0])
    tree.links.new(dot.outputs["Value"], remap.inputs[0])
    tree.links.new(remap.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], tree.nodes["Background"].inputs["Color"])


def setup():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.threads_mode, scene.render.threads = "FIXED", 4
    scene.cycles.samples, scene.cycles.seed = 48, 17
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.resolution_x, scene.render.resolution_y = 1024, 576
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_stamp = False
    for prop in scene.render.bl_rna.properties:
        if prop.identifier.startswith("use_stamp_") and prop.type == "BOOLEAN":
            setattr(scene.render, prop.identifier, False)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    camera = bpy.data.cameras.new("Study camera")
    camera.type, camera.ortho_scale = "ORTHO", .76
    cam = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = VIEW * 2
    cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(-11))
    studio(scene)
    mesh = panel()
    for name, color, roughness in [("Skin", (.127, .26, .41), .073),
                                  ("Wall", (.045, .052, .067), .31)]:
        mat = bpy.data.materials.new(name)
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.)
        bsdf.inputs["Metallic"].default_value = .86
        bsdf.inputs["Roughness"].default_value = roughness
        mesh.materials.append(mat)
    sample = bpy.data.objects.new("Aperture study", mesh)
    scene.collection.objects.link(sample)
    bpy.context.view_layer.objects.active = sample
    sample.select_set(True)
    return scene, sample


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="New output directory")
    cli.add_argument("--save-lab", action="store_true", help="Save both mesh variants in a new file")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if (not bpy.app.background or not bpy.app.factory_startup or bpy.data.filepath
            or bpy.data.is_dirty or "--factory-startup" not in sys.argv[:sys.argv.index("--")]):
        cli.error("Use background factory startup without any input file or prior edits.")
    out = args.out.expanduser().absolute()
    if out.exists() or out.is_symlink() or not out.parent.is_dir():
        cli.error("Choose a new directory under an existing folder.")
    out.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, sample = setup()
    before, after = sample.data, restore(sample.data)
    for name, mesh in [("automatic", before), ("restored", after)]:
        mesh.use_fake_user = True
        sample.data = mesh
        scene.render.filepath = str(out / (name + ".png"))
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError("Render interrupted")
    if args.save_lab:
        scene.render.filepath = "//study"
        if "FINISHED" not in bpy.ops.wm.save_as_mainfile(
                filepath=str(out / "normal-lab.blend"), compress=True):
            raise RuntimeError("Could not save lab")


if __name__ == "__main__":
    main()
