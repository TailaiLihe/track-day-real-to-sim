"""Reopen a generated camera scene. Read every marker from Blender's evaluated timeline."""

import sys, csv, json, math
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, Matrix, Quaternion
from bisect import bisect_right
import hashlib

scene = bpy.context.scene
args = sys.argv[sys.argv.index("--") + 1 :]
folder = Path(args[0])
plan = json.loads(Path(args[1]).read_text(encoding="utf-8")) if len(args) > 1 else None
fps = json.loads((folder / "replay.json").read_text())["fps"]
with (folder / "motion.csv").open() as f:
    last = float(list(csv.DictReader(f))[-1]["t"])
assert scene.frame_start == 1 and scene.frame_end == math.ceil(last * fps - 1e-7)
assert scene.render.fps == fps and scene.render.fps_base == 1
marks = sorted((m.frame, m.camera.name) for m in scene.timeline_markers if m.camera)
sensor = scene.get("response_sha256")
if plan is None:
    assert marks == [(1, "Lap | Front")]
    cfg = json.loads((folder / "camera.json").read_text())
    w, h = cfg["size_wh"]
    assert (scene.render.resolution_x, scene.render.resolution_y) == (w, h)
    assert not scene.render.use_motion_blur
    if sensor:
        path = folder / "response.csv"
        assert sensor == hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open() as fd:
            rows = list(csv.DictReader(fd))
        ahead = Vector(cfg["forward_body"]).normalized()
        right = ahead.cross(Vector(cfg["up_body"])).normalized()
        base = Matrix((right, right.cross(ahead), -ahead)).transposed()
        x, y, z = cfg["camera_in_cv_m"]
        centre = base @ Vector((x, -y, -z))
        samples = [float(row["t"]) for row in rows]

        def rot(row):
            v = Vector((float(row["rx_rad"]), 0.0, float(row["rz_rad"])))
            return base.to_quaternion() @ (
                Quaternion(v.normalized(), v.length)
                if v.length > 1e-9
                else Quaternion()
            )

        quats = [rot(row) for row in rows]
    if scene.get("lap_fixture"):
        assert scene.objects["Demo cabin"].hide_render
else:
    assert [x[0] for x in marks] == [s["in"] for s in plan]
    assert len(set(c for _, c in marks)) == len(plan)
    with (folder / "cut_listener.csv").open() as g:
        ear = list(csv.DictReader(g))
    assert len(ear) == scene.frame_end
    with (folder / "camera_check.csv").open() as g:
        ref = {int(r["frame"]): r for r in csv.DictReader(g)}
    expected = set(
        f for s in plan for f in (s["in"], (s["in"] + s["out"]) // 2, s["out"])
    )
    assert expected == set(ref)
# Identical setups sharing a span describe a single move hidden under an insert.
bridges = []
known = {}
for j, shot in enumerate(plan or []):
    if "span" not in shot:
        continue
    key = json.dumps(
        {
            k: v
            for k, v in shot.items()
            if k not in ("in", "out", "shutter", "fstop", "focus_offset_m", "mm")
        },
        sort_keys=True,
    )
    if key in known:
        bridges.append((shot["span"], known[key], marks[j][1]))
    known[key] = marks[j][1]
i = 0
for f in range(1, scene.frame_end + 1):
    scene.frame_set(f)
    cam = scene.camera
    matrix = cam.matrix_world
    if plan is None:
        assert cam.name == marks[0][1] and cam.parent == scene.objects["Sprung"]
        if sensor:
            assert (cam.matrix_local.translation - centre).length < 0.0001
            sec = (f - 1) / fps
            j = min(len(samples) - 2, max(0, bisect_right(samples, sec) - 1))
            weight = (sec - samples[j]) / (samples[j + 1] - samples[j])
            q = Quaternion(
                [(1 - weight) * a + weight * b for a, b in zip(quats[j], quats[j + 1])]
            )
            actual = cam.matrix_local.to_3x3()
            assert (
                max((a - b).length for a, b in zip(q.normalized().to_matrix(), actual))
                < 0.0001
            ), f
        else:
            v = cam.matrix_local.inverted() @ Vector((0, 0, 0))
            assert (
                Vector((-v.x, v.y, v.z)) - Vector(cfg["camera_in_cv_m"])
            ).length < 0.0001
            assert (
                -cam.matrix_local.to_3x3().col[2]
                - Vector(cfg["forward_body"]).normalized()
            ).length < 0.0001
        for x, y in ((0, 0), (0.15, 0.1)):
            p = world_to_camera_view(
                scene, cam, matrix @ Vector((10 * x, -10 * y, -10))
            )
            assert abs(w * p.x - cfg["K"][0][0] * x - cfg["K"][0][2]) < 0.15
            assert abs(h * (1 - p.y) - cfg["K"][1][1] * y - cfg["K"][1][2]) < 0.15
        continue
    if f > plan[i]["out"]:
        i += 1
    s = plan[i]
    for (lo, hi), cam_a, cam_b in bridges:
        if lo <= f <= hi:
            A = scene.objects[cam_a].matrix_world
            B = scene.objects[cam_b].matrix_world
            assert (A.translation - B.translation).length < 0.0001, (cam_a, cam_b, f)
            assert all((A.col[k] - B.col[k]).length < 0.0001 for k in range(3)), f
    assert s["in"] <= f <= s["out"] and cam.name == marks[i][1], f
    assert abs(cam.data.lens - s["mm"]) < 1e-4 and cam.data.dof.focus_distance > 0
    assert abs(cam.data.dof.aperture_fstop - s.get("fstop", 5.6)) < 1e-4
    if scene.render.use_motion_blur:
        assert scene.render.motion_blur_position == "CENTER"
        assert scene.render.motion_blur_shutter < 1
        assert abs(scene.render.motion_blur_shutter - s.get("shutter", 0.5)) < 1e-5, f
    assert (cam.parent == scene.objects["Sprung"]) == (s["mode"] == "mount")
    if f in ref:
        assert (
            matrix.translation - Vector([float(ref[f][k]) for k in "xyz"])
        ).length < 0.002, (i, f)
    p = scene.objects["LapRoot"].matrix_world.translation
    r = ear[f - 1]
    assert abs(float(r["t"]) - (f - 1) / fps) < 1e-7 and abs(float(r["pan"])) <= 0.8
    assert (
        abs(
            (matrix.translation - p - Vector((0, 0, 0.6))).length
            - float(r["distance_m"])
        )
        < 0.002
    )
    if s["mode"] == "top":
        lo, hi = s.get("span", [s["in"], s["out"]])
        u = (f - lo) / max(1, hi - lo)
        u = u - 0.355 * math.sin(2 * math.pi * u) / (2 * math.pi)
        x, y, height = Vector(s["screen"][0]).lerp(Vector(s["screen"][1]), u)
        v = world_to_camera_view(scene, cam, p)
        assert (
            abs(v.x - x) < 0.001
            and abs(1 - v.y - y) < 0.001
            and abs(v.z - height) < 0.002
        )
        assert matrix.to_3x3().col[2].z > 0.999999
        a = math.radians(s["up_deg"])
        assert (
            matrix.to_3x3().col[1].dot(Vector((math.cos(a), math.sin(a), 0))) > 0.999999
        )
print(
    "PASS",
    len(marks),
    "camera sections,",
    scene.frame_end,
    "frames,",
    (
        "editorial cuts"
        if plan
        else "response projection" if sensor else "front projection"
    ),
    f"continuous spans: {len(bridges)}",
)
