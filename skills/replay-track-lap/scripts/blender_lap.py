"""Run with Blender in background. Local +X forward +Y left +Z up, one unit = 1 m."""

import bpy, csv, json, math, sys, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lighting import lamp_plan

args = sys.argv[sys.argv.index("--") + 1 :]
folder = Path(args[0]).resolve()
demo = "--demo" in args
dst = folder / "replay.blend"
if dst.exists():
    raise FileExistsError(dst)
cfg = json.loads((folder / "replay.json").read_text())
rows = [
    {k: float(v) for k, v in r.items()}
    for r in csv.DictReader((folder / "motion.csv").open())
]
fps = cfg["fps"]
if demo:
    bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s["lap_motion_sha256"] = hashlib.sha256(
    (folder / "motion.csv").read_bytes()
).hexdigest()
s.render.use_stamp_filename = False
s.render.fps = fps
s.render.fps_base = 1
s.frame_start = 1
s.frame_end = math.ceil(rows[-1]["t"] * fps - 1e-7)
wheels = ["FL", "FR", "RL", "RR"]


def empty(name, parent=None):
    ob = bpy.data.objects.new(name, None)
    s.collection.objects.link(ob)
    ob.parent = parent
    return ob


def cube(name, loc, dim, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.parent = parent
    o.location = loc
    o.dimensions = dim
    return o


def round_edges(obj, radius):
    # For the demo primitives only. Bake their scale in metres before the fillet.
    obj.data.transform(Matrix.Diagonal((*obj.scale, 1.0)))
    obj.scale = (1, 1, 1)
    mod = obj.modifiers.new("Soft edge", "BEVEL")
    mod.width = radius
    mod.segments = 4
    mod.harden_normals = True
    return obj


def build():
    s["lap_fixture"] = True
    s.render.resolution_x = 1280
    s.render.resolution_y = 720
    s.render.resolution_percentage = 100
    s.render.engine = "CYCLES"
    s.render.image_settings.file_format = "PNG"
    s.cycles.samples = 4
    s.world = bpy.data.worlds.new("Sky")
    s.world.color = (0.72, 0.79, 0.88)

    def paint(obj, name, color):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color = (*color, 1)
        if m.node_tree is None:
            m.use_nodes = True
        shader = m.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        obj.data.materials.append(m)
        return m

    root = empty("LapRoot")
    body = empty("Sprung", root)
    hull = round_edges(cube("Demo hull", (0, 0, 0.58), (4, 1.62, 0.56), body), 0.098)
    paint(hull, "Clay", (0.85, 0.86, 0.88))
    cabin = cube("Demo cabin", (-0.2, 0, 1.082), (2.6, 1.37, 0.52), body)
    for vert in cabin.data.vertices:
        if vert.co.z > 0:
            vert.co.x = vert.co.x * 0.51 - 0.05
            vert.co.y *= 0.85
    paint(round_edges(cabin, 0.065), "Canopy", (0.12, 0.16, 0.20))
    for side in (-1, 1):
        lamp = round_edges(
            cube("Front", (1.994, side * 0.52, 0.702), (0.03, 0.35, 0.081), body), 0.012
        )
        paint(lamp, "Headlamp", (0.28, 0.36, 0.42))
    lip = round_edges(
        cube("Reference lip", (1.988, 0, 0.31), (0.11, 1.56, 0.055), body), 0.02
    )
    paint(lip, "Dark trim", (0.07, 0.078, 0.082))
    empty("Handwheel", body)
    for k in wheels:
        hub = empty("Hub_" + k, root)
        spin = empty("Spin_" + k, hub)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32,
            radius=cfg["radius_m"],
            depth=0.24,
            rotation=(math.pi / 2, 0, 0),
        )
        ob = bpy.context.object
        ob.parent = spin
        paint(round_edges(ob, 0.012), "Rubber", (0.035, 0.035, 0.04))
        bar = round_edges(
            cube("Rim bar " + k, (0.036, 0, 0), (0.43, 0.25, 0.047), spin), 0.008
        )
        paint(bar, "Clay", (0.85, 0.86, 0.88))
        sign = 1 if k[1] == "L" else -1
        for a in range(1, 5):
            spoke = cube("Spoke", (0, sign * 0.123, 0), (0.435, 0.017, 0.026), spin)
            spoke.rotation_euler.y = a * math.pi / 5
            paint(spoke, "Alloy", (0.27, 0.3, 0.34))
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32, radius=0.065, depth=0.27, rotation=(math.pi / 2, 0, 0)
        )
        centre = bpy.context.object
        centre.parent = spin
        paint(centre, "Alloy", (0.27, 0.3, 0.34))
    global mat, emission
    for a in [-0.55, 0.55]:
        lamp = cube("Lamp", (-1.994, a, 0.7), (0.04, 0.34, 0.1), body)
        mat = paint(round_edges(lamp, 0.016), "LampDemo", (0.18, 0.002, 0))
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = (1, 0.003, 0.002, 1)
        emission = shader.inputs["Emission Strength"]
    for r in rows[::10]:
        angle = math.radians(r["course"])
        for offset in [-4, 4]:
            mark = cube(
                "Guide",
                (
                    r["x"] - offset * math.sin(angle),
                    r["y"] + offset * math.cos(angle),
                    0.002,
                ),
                (2.1, 0.12, 0.004),
            )
            mark.rotation_euler.z = angle
    cube("Ground", (120, 50, -0.1), (1500, 1500, 0.2))
    paint(bpy.context.object, "Road", (0.21, 0.225, 0.24))
    # Fictitious, wide test pads centred on the path, not real track geometry.
    for name, t, height in [("Serrated", 7.3, 0.022), ("Crown", 9.4, 0.04)]:
        r = min(rows, key=lambda r: abs(r["t"] - t))
        pad = cube(name, (r["x"], r["y"], height / 2), (4, 5, height))
        paint(
            pad,
            name + " paint",
            (0.5, 0.25, 0.21) if name == "Serrated" else (0.52, 0.45, 0.23),
        )
        pad.rotation_euler.z = math.radians(r["heading"])
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    cam.parent = root
    cam.location = (-6.2, -4.8, 3.0)
    cam.rotation_euler = Vector((6.6, 4.8, -2.3)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 38
    s.camera = cam
    bpy.ops.object.light_add(type="SUN")
    bpy.context.object.rotation_euler = (0.42, -0.48, 0.2)
    bpy.context.object.data.energy = 3.2
    bpy.context.object.data.angle = 0.125
    bpy.context.view_layer.update()
    return dict(Ground=["road", 0], Serrated=["teeth", 0.22], Crown=["crest", 0])


surfaces = build() if demo else json.loads((folder / "surfaces.json").read_text())
objects = s.objects
root = objects["LapRoot"]
body = objects["Sprung"]
nodes = [root, body] + [objects[p + k] for p in ("Hub_", "Spin_") for k in wheels]
if "Handwheel" in objects:
    nodes.append(objects["Handwheel"])
for ob in nodes:
    if (
        ob.animation_data
        or ob.constraints
        or ob.matrix_basis.to_quaternion().angle > 1e-5
        or ob.delta_location.length > 1e-6
        or ob.delta_scale != Vector((1, 1, 1))
        or ob.scale != Vector((1, 1, 1))
        or ob.matrix_parent_inverse != Matrix.Identity(4)
    ):
        raise ValueError("Need clean, unconstrained controls " + ob.name)
    if ob.name.startswith("Spin_") and ob.location.length > 1e-6:
        raise ValueError("Spin must be at its hub origin: " + ob.name)
    ob.rotation_mode = "XYZ"
if (
    root.parent
    or body.parent != root
    or ("Handwheel" in objects and objects["Handwheel"].parent != body)
):
    raise ValueError("Check rig hierarchy")
for k in wheels:
    if (
        objects["Hub_" + k].parent != root
        or objects["Spin_" + k].parent != objects["Hub_" + k]
    ):
        raise ValueError("Check wheel parents")
dg = bpy.context.evaluated_depsgraph_get()
trees = []
for key, (kind, spacing) in surfaces.items():
    obj = objects[key].evaluated_get(dg)
    mesh = obj.to_mesh()
    if kind not in ("road", "flat", "teeth", "reference", "crest") or (
        kind in ("teeth", "reference") and spacing <= 0
    ):
        raise ValueError(key)
    trees.append(
        (
            BVHTree.FromPolygons(
                [obj.matrix_world @ v.co for v in mesh.vertices],
                [p.vertices[:] for p in mesh.polygons],
            ),
            kind,
            spacing,
        )
    )
    obj.to_mesh_clear()


def ground(x, y, z):
    hits = []
    for tree, kind, spacing in trees:
        point = tree.ray_cast(
            Vector((x, y, z + cfg.get("search_m", 2))),
            Vector((0, 0, -1)),
            2 * cfg.get("search_m", 2),
        )[0]
        if point is not None:
            hits.append((point.z, kind, spacing))
    if not hits:
        raise ValueError(
            f"No surface at {x:.3f} {y:.3f}. Check search height or track alignment."
        )
    return max(hits, key=lambda v: (v[0], v[1] != "road"))


def key(ob, f, *paths):
    for path in paths:
        ob.keyframe_insert(data_path=path, frame=f)


def rad(a):
    return math.radians(a)


L = cfg["wheelbase_m"]
W = cfg["track_m"]
z = cfg.get("start_z_m", 0)
last = None
with (folder / "contacts.csv").open("w", newline="") as fd:
    out = csv.writer(fd)
    out.writerow(["t", "wheel", "kind", "pitch_m", "x", "y", "z", "distance_m"])
    prev = {}
    dist = {k: 0 for k in wheels}
    for r in rows:
        f = 1 + r["t"] * fps
        u = Vector((math.cos(rad(r["heading"])), math.sin(rad(r["heading"])), 0))
        left = Vector((-u.y, u.x, 0))
        p = Vector((r["x"], r["y"], 0))
        hit = []
        for k in wheels:
            q = (
                p
                + u * (L / 2 if k[0] == "F" else -L / 2)
                + left * (W / 2 if k[1] == "L" else -W / 2)
            )
            q.z, kind, spacing = ground(q.x, q.y, z)
            if k in prev:
                dist[k] += (q - prev[k]).length
            prev[k] = q
            hit.append(q)
            out.writerow([r["t"], k, kind, spacing, *q, dist[k]])
        z = sum(q.z for q in hit) / 4
        p.z = z
        forward = (hit[0] + hit[1] - hit[2] - hit[3]).normalized()
        up = forward.cross(hit[0] + hit[2] - hit[1] - hit[3]).normalized()
        basis = Matrix((forward, up.cross(forward), up)).transposed()
        root.location = p
        last = basis.to_euler("XYZ", last) if last else basis.to_euler("XYZ")
        root.rotation_euler = last
        key(root, f, "location", "rotation_euler")
        body.location = (0, 0, r["heave"])
        body.rotation_euler = (rad(r["roll"]), -rad(r["pitch"]), 0)
        key(body, f, "location", "rotation_euler")
        for k, q in zip(wheels, hit):
            hub = objects["Hub_" + k]
            spin = objects["Spin_" + k]
            hub.location = basis.transposed() @ (q - p) + Vector(
                (0, 0, cfg["radius_m"])
            )
            hub.rotation_euler.z = rad(r["front_deg"]) if k[0] == "F" else 0
            spin.rotation_euler.y = r["spin_" + k]
            key(hub, f, "location", "rotation_euler")
            key(spin, f, "rotation_euler")
        if "Handwheel" in objects:
            objects["Handwheel"].rotation_euler.x = -rad(r["steer"])
            key(objects["Handwheel"], f, "rotation_euler")
        for field in (
            "brake",
            "rpm",
            "gear",
            "gas",
            "ax",
            "ay",
            "steer",
            "counter",
            "tire",
        ):
            root[field] = float(r[field])
            key(root, f, '["' + field + '"]')
plan = lamp_plan([r["t"] for r in rows], [r["light"] for r in rows], fps)
if len(plan["states"]) != s.frame_end:
    raise ValueError("Mismatched output and brake lamp clocks")
for f, value in plan["keys"]:
    root["light"] = float(value)
    key(root, f, '["light"]')
    if demo:
        mat.diffuse_color = (0.9 if value else 0.12, 0.003, 0.002, 1)
        key(mat, f, "diffuse_color")
        emission.default_value = 5.0 if value else 0.0
        key(emission, f, "default_value")
if plan["unresolved"]:
    print("Brake transitions not resolved at this fps", plan["unresolved"])
for ob in nodes + ([mat, mat.node_tree] if demo else []):
    if not ob.animation_data:
        continue
    action = ob.animation_data.action
    if hasattr(action, "layers"):
        curves = [
            c
            for layer in action.layers
            for strip in layer.strips
            for bag in strip.channelbags
            for c in bag.fcurves
        ]
    else:
        curves = action.fcurves
    for c in curves:
        mode = (
            "CONSTANT"
            if c.data_path.endswith("default_value")
            or c.data_path in ('["light"]', '["gear"]', '["counter"]', "diffuse_color")
            else "LINEAR"
        )
        for k in c.keyframe_points:
            k.interpolation = mode
s.frame_set(1)
print("BAKED", len(rows), "samples", s.frame_end, "frames", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dst), copy=True)
