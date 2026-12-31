# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Blender background-only lab. Generate an independent cutaway in local metres.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python scripts/corner_lab.py -- --out-dir work/example --save
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit


def point_at(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat("-Z", "Y").to_euler()


def mesh(part, mats, solid=0., bevel=0., smooth=False):
    data = bpy.data.meshes.new(part.name)
    data.from_pydata(part.verts, [], part.faces)
    data.update()
    ob = bpy.data.objects.new(part.name, data)
    bpy.context.scene.collection.objects.link(ob)
    names = list(dict.fromkeys(part.paint))
    for m in names:
        data.materials.append(mats[m])
    for f, color in zip(data.polygons, part.paint):
        f.material_index = names.index(color)
        f.use_smooth = smooth
    layer = data.uv_layers.new(name="Metres")
    for p, uv in zip(layer.data, part.uv):
        p.uv = uv
    if solid:
        mod = ob.modifiers.new("Profile backing", 'SOLIDIFY')
        mod.thickness = solid
        mod.use_rim = True
        mod.offset = -1.
        if bevel:
            b = ob.modifiers.new("Light-catching edge", 'BEVEL')
            b.width = bevel
            b.segments = 2
            b.limit_method = 'ANGLE'
            b.angle_limit = .25
    return ob


def surface(name, colors, scale=9., fine=190., rough=.75, height=.0013,
            wear=.65, lane=False):
    """An editable paint/asphalt stack. Noise in metres, tyre wear in road UV."""
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.diffuse_color = (*colors[1], 1.)
    nt = m.node_tree
    nt.nodes.clear()

    def node(kind, x, y, title=""):
        n = nt.nodes.new("ShaderNode"+kind)
        n.location = (x, y)
        n.label = title
        return n

    link = nt.links.new
    coords = node("TexCoord", -1240, 180, "Local metres")
    def noise(x, y, k, d):
        n = node("TexNoise", x, y, f"Scale {k}")
        n.inputs["Scale"].default_value = k
        n.inputs["Detail"].default_value = d
        n.inputs["Roughness"].default_value = .64
        link(coords.outputs["Object"], n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(x, y, fac, low, high, title):
        n = node("ValToRGB", x, y, title)
        for e, (t, c) in zip(n.color_ramp.elements, (low, high)):
            e.position = t
            e.color = (*c, 1.)
        link(fac, n.inputs[0])
        return n.outputs[0]

    def combine(x, y, left, right, weight, mode, title):
        n = node("MixRGB", x, y, title)
        n.blend_type = mode
        n.inputs[0].default_value = weight
        link(left, n.inputs[1])
        link(right, n.inputs[2])
        return n.outputs[0]

    large = noise(-980, 375, scale, 5.)
    grains = noise(-980, -30, fine, 2.5)
    factor = combine(-720, 360, large, grains, .59, 'MIX', "Break up albedo")
    color = ramp(-505, 400, factor, (.353, colors[0]), (.65, colors[1]), "Linear RGB")
    r = ramp(-500, -16, grains, (.27, (rough-.11,)*3),
             (.75, (min(rough+.075, 1.),)*3), "Roughness")
    if lane:
        # Two worn strips. A linear gradient in metric U, with a wandering edge.
        split = node("SeparateXYZ", -963, 710, "Offset m")
        link(coords.outputs["UV"], split.inputs["Vector"])
        clouds = noise(-970, 1180, .29, 3.)
        u = split.outputs[0]

        def op(x, y, a, b, mode):
            n = node("Math", x, y, mode)
            n.operation = mode
            for i, inp in enumerate((a, b)):
                if isinstance(inp, float):
                    n.inputs[i].default_value = inp
                else:
                    link(inp, n.inputs[i])
            return n.outputs[0]

        drift = op(-700, 1050, clouds, u, 'ADD')
        centre = op(-500, 1050, drift, 1.95, 'ADD')
        dist = op(-300, 1050, centre, 0., 'ABSOLUTE')
        tyre = op(-100, 1050, dist, .84, 'SUBTRACT')
        edge = op(100, 1050, tyre, 0., 'ABSOLUTE')
        stain = ramp(310, 1000, edge, (.02, (.31, .30, .30)), (.56, (1.,)*3),
                     "Tyre rubber")
        color = combine(630, 422, color, stain, wear, 'MULTIPLY', "Wear")
    bump = node("Bump", 560, -300, "Fine relief")
    bump.inputs["Strength"].default_value = .28
    bump.inputs["Distance"].default_value = height
    link(grains, bump.inputs["Height"])
    p = node("BsdfPrincipled", 900, 380, name)
    link(color, p.inputs["Base Color"])
    link(r, p.inputs["Roughness"])
    link(bump.outputs[0], p.inputs["Normal"])
    if "Specular IOR Level" in p.inputs:
        p.inputs["Specular IOR Level"].default_value = .27
    out = node("OutputMaterial", 1210, 380)
    link(p.outputs[0], out.inputs[0])
    return m


def palette():
    return dict(
        Asphalt=surface("01 | asphalt", ((.018, .017, .016), (.069, .065, .058)),
                        1.2, 204., .807, .0018, .78, True),
        Red=surface("02 | oxide", ((.24, .012, .006), (.66, .036, .011))),
        White=surface("03 | warm white", ((.27, .247, .215), (.80, .786, .71))),
        Yellow=surface("04 | yellow", ((.38, .17, .015), (.96, .59, .05))),
        Orange=surface("05 | traffic orange", ((.78, .060, .005), (.96, .102, .004)),
                       rough=.53, height=.00014),
        Base=surface("06 | verge", ((.040, .052, .018), (.205, .224, .070)),
                     1.7, 80., .845, .0056),
        Rubber=surface("07 | foot", ((.012,)*3, (.036,)*3), height=.00018),
    )


def verge(road, side, width):
    part = circuit.Strip("Verge L" if side == 1 else "Verge R")
    for i, s in enumerate(road.s[:len(road.rows)]):
        for u in (0., width):
            x, y, z = road.base(s, side, u)
            part.verts.append((x, y, z-.004))
    for i, (a, b) in enumerate(zip(road.s, road.s[1:])):
        lo, hi = i*2, (i+1) % len(road.rows)*2
        part.quad((lo, hi, hi+1, lo+1)[::side], "Base",
                  [(0., a), (0., b), (width, b), (width, a)][::side])
    return part


def marker(road, m, mats):
    side = circuit.LEFT if m["side"] == "L" else circuit.RIGHT
    s, e, w = [float(m[k]) for k in ("s_m", "outside_m", "size_m")]
    x, y, z = road.base(s, side, e)
    # Project each corner onto a local tangent plane.
    i, j, t = road.idx(s)
    nx, ny = circuit.unit((0., 0.), circuit.mix(road.normals[i], road.normals[j], t))
    a, b = road.s[i], road.s[i+1]
    grade = (road.base(b, side, e)[2]-road.base(a, side, e)[2])/(b-a)
    bank = .01*((1.-t)*road.rows[i][5]+t*road.rows[j][5])
    base = circuit.Strip("Marker • foot")
    for xx, yy in road.square(s, side, e, w):
        h = (xx-x)*(nx*bank+ny*grade)+(yy-y)*(ny*bank-nx*grade)
        base.verts.append((xx, yy, z+.030+h))
    base.quad((0, 1, 2, 3), "Rubber", [(0, 0), (1, 0), (1, 1), (0, 1)])
    # Extrude along world Z so the actual bottom corners agree with the plan test.
    base.verts += [(xx, yy, zz-.041) for xx, yy, zz in base.verts]
    for ids in [(7,6,5,4), (1,0,4,5), (2,1,5,6), (3,2,6,7), (0,3,7,4)]:
        base.faces.append(ids)
        base.uv.extend([(0,0), (1,0), (1,1), (0,1)])
        base.paint.append("Rubber")
    mesh(base, mats)
    h = 1.71*w
    for k, (p, q) in enumerate(zip((0., .45, .68), (.45, .68, 1.))):
        bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=w*(.4-.335*p),
            radius2=w*(.4-.335*q), depth=(q-p)*h,
            location=(x, y, z+.027+h*(p+q)*.5))
        ob = bpy.context.object
        ob.name = "Marker • band"
        ob.data.materials.append(mats["White" if k == 1 else "Orange"])
        for f in ob.data.polygons:
            f.use_smooth = len(f.vertices) == 4


def setup(road, parts, stats, args):
    scene = bpy.context.scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.
    mats = palette()
    mesh(parts[0], mats, solid=.20, smooth=True)
    for p in parts[1:]:
        # Vertical skirts cannot lean into the asphalt or hang over a falling verge.
        ob = mesh(p.backed(), mats)
        ob["top_faces"] = len(p.faces)
    for side in (circuit.LEFT, circuit.RIGHT):
        if args.verge > 0.:
            mesh(verge(road, side, args.verge), mats, solid=.19, smooth=True)
    for m in stats["markers"]:
        marker(road, m, mats)
    scene.world = bpy.data.worlds.new("Neutral studio")
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.71, .837, 1., 1.)
    bg.inputs[1].default_value = .6
    sun = bpy.data.lights.new("Raking sun", 'SUN')
    sun.energy = 6.4
    sun.angle = .03
    sun.color = (1., .916, .789)
    light = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(light)
    light.location = (1., -4.6, 2.05)
    point_at(light, (0., 0., 0.))
    camera = bpy.data.cameras.new("Lab")
    ob = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(ob)
    scene.camera = ob
    camera.clip_start = .025
    camera.clip_end = 2000.
    if args.view == "plan":
        verts = parts[0].verts
        xmin, ymin, xmax, ymax = circuit.bounds(verts)
        top = max(p[2] for p in verts)
        camera.type = 'ORTHO'
        camera.ortho_scale = 1.2*max(xmax-xmin, (ymax-ymin)*16./9.)
        ob.location = ((xmin+xmax)/2, (ymin+ymax)/2, top+500.)
        ob.rotation_euler = (0., 0., 0.)
    else:
        s = args.station if args.station is not None else min(11., road.length*.20)
        side = circuit.RIGHT if args.side == "R" else circuit.LEFT
        i, j, t = road.idx(s)
        n = Vector((*circuit.unit((0., 0.), circuit.mix(road.normals[i], road.normals[j], t)), 0))
        d = Vector((n.y, -n.x, 0.))
        target = Vector(road.base(s, side, .42))
        if args.view == "profile":
            camera.lens = 68.
            ob.location = target - side*n*2.9 - d*.88 + Vector((0., 0., .32))
        elif args.view == "wide":
            camera.lens = 48.
            ob.location = target - side*n*8.5 - d*20. + Vector((0., 0., 10.2))
            target += d*5. - side*n*4.4
        else:
            camera.lens = 51.
            ob.location = target - side*n*1.77 - d*4.5 + Vector((0., 0., 1.05))
        point_at(ob, target)
    scene.render.engine = "CYCLES"
    scene.cycles.device = 'CPU'
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.seed = 1701
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width*9./16.)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = '8'
    scene.render.film_transparent = True
    # Transparent background keeps the strip usable on a drawing sheet.
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_stamp = False
    return scene


def run():
    if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
        raise SystemExit("Use a new background process with --factory-startup. Do not open a file.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", required=True, type=Path)
    p.add_argument("--source", type=Path)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--verge", type=float, default=7.5)
    p.add_argument("--view", choices=("plan", "wide", "detail", "profile"), default="detail")
    p.add_argument("--station", type=float)
    p.add_argument("--side", choices=("L", "R"), default="R")
    p.add_argument("--save", action="store_true", help="Write a local exercise .blend as well")
    p.add_argument("--no-render", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not (160 <= a.width <= 7680 and 1 <= a.samples <= 4096 and 0 <= a.verge <= 100):
        p.error("Check width, samples or verge")
    course, parts, info = circuit.build(*circuit.load_inputs(a.source))
    if not info["clear"]:
        p.error("Marker overlaps the road. Run circuit.py check on your input.")
    s = setup(course, parts, info, a)
    out = a.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out/"report.json").write_text(json.dumps(info, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    if not a.no_render:
        clay = bpy.data.materials.new("Inspection clay")
        if not clay.node_tree:
            clay.use_nodes = True
        bs = clay.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (.48, .50, .52, 1.)
        bs.inputs["Roughness"].default_value = .78
        for key, mat in [("clay", clay), ("color", None)]:
            bpy.context.view_layer.material_override = mat
            s.render.filepath = str(out/(key+".png"))
            result = bpy.ops.render.render(write_still=True)
            if "FINISHED" not in result or not (out/(key+".png")).is_file():
                raise RuntimeError("No image produced")
    s.render.filepath = "//frames/"
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(out/"study.blend"), compress=True)


if __name__ == "__main__":
    run()
