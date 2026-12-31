"""Build an independent edit or a calibrated onboard camera from a baked scene.
Run in Blender with replay.blend already open. Coordinates in metres, +X forward, +Y left.
"""

import argparse
import hashlib
import csv
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def unit(v):
    if v.length < 1e-6:
        raise ValueError("Zero camera direction or parallel up vector")
    return v.normalized()


def axes(direction, up):
    forward = unit(direction)
    right = unit(forward.cross(up))
    return Matrix((right, right.cross(forward), -forward)).transposed()


def vector(values):
    if len(values) != 3 or not all(math.isfinite(x) for x in values):
        raise ValueError("Expected three finite coordinates")
    return Vector(values)


def ramp(pair, u):
    if len(pair) == 3:
        # Uniform natural cubic through the endpoints and a specified midpoint.
        # The outer second derivatives vanish, the middle one is 6*(p0-2p1+p2).
        a, m, b = map(vector, pair)
        q = 2 * min(u, 1 - u)
        start = a if u <= 0.5 else b
        return start.lerp(m, q) + (a - 2 * m + b) * ((q**3 - q) / 4)
    if len(pair) != 2:
        raise ValueError("Need [start,end] or [start,midpoint,end]")
    return vector(pair[0]).lerp(vector(pair[1]), u)


def flight_bases(poses, sigma):
    """Dampen only the camera carrier. Keep the actual car and suspension intact."""
    if len(poses) < 2:
        raise ValueError("A moving flight shot needs two or more frames")
    radius = math.ceil(3 * sigma)
    w = [math.exp(-0.5 * (k / sigma) ** 2) for k in range(1, radius + 1)]
    total = 1 + 2 * sum(w)
    points = [x[0] for x in poses]

    def at(i):
        # Continue the endpoint velocities so the operator does not stop at the edit.
        if i < 0:
            return points[0] + i * (points[1] - points[0])
        if i >= len(points):
            return points[-1] + (i - len(points) + 1) * (points[-1] - points[-2])
        return points[i]

    path = []
    for i, p in enumerate(points):
        delta = Vector((0, 0, 0))
        for k, weight in enumerate(w, 1):
            delta += ((at(i - k) - p) + (at(i + k) - p)) * weight
        path.append(p + delta / total)
    result = []
    for i, p in enumerate(path):
        d = path[min(len(path) - 1, i + 1)] - path[max(i - 1, 0)]
        if math.hypot(d.x, d.y) < 1e-5:
            d = poses[i][1].col[0]
        yaw = math.atan2(d.y, d.x)
        if result:
            prev = result[-1][1]
            yaw = prev + math.remainder(yaw - prev, 2 * math.pi)
        result.append((p, yaw))
    return result


def set_linear(owner):
    if not owner.animation_data:
        return
    action = owner.animation_data.action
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
        for key in c.keyframe_points:
            key.interpolation = "LINEAR"


def make_cam(scene, name, mm):
    data = bpy.data.cameras.new(name)
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.lens = mm
    data.clip_start = 0.025
    data.clip_end = 5000
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    return cam


def setup_front(scene, cfg):
    # OpenCV basis is right, down, forward. Blender camera basis is right, up, back.
    width, height = cfg["size_wh"]
    K = cfg["K"]
    if (
        any(type(n) is not int or n < 4 for n in (width, height))
        or len(K) != 3
        or any(len(row) != 3 for row in K)
        or not all(math.isfinite(v) for row in K for v in row)
        or K[2] != [0, 0, 1]
        or abs(K[1][0]) > 1e-8
        or not all(math.isfinite(d) for d in cfg["dist"])
    ):
        raise ValueError(
            "Check resolution and a finite 3x3 camera K with bottom row [0,0,1]"
        )
    fx, fy = K[0][0], K[1][1]
    if (
        any(abs(c) > 1e-8 for c in cfg["dist"])
        or abs(fx - fy) > 1e-4
        or abs(K[0][1]) > 1e-8
        or min(fx, fy) <= 0
    ):
        raise ValueError(
            "Front preview needs a rectified, square-pixel pinhole K, fx=fy, zero skew and zero distortion. Rectify first."
        )
    if "forward_body" not in cfg or "up_body" not in cfg:
        raise ValueError(
            "camera.json needs forward_body and up_body in the sprung coordinate frame"
        )
    cam = make_cam(scene, "Lap | Front", fx * 36 / width)
    cam.parent = scene.objects["Sprung"]
    R = axes(vector(cfg["forward_body"]), vector(cfg["up_body"]))
    cam.rotation_quaternion = R.to_quaternion()
    x, y, z = vector(cfg["camera_in_cv_m"])
    cam.location = R @ Vector((x, -y, -z))
    cam.data.shift_x = (width / 2 - K[0][2]) / width
    cam.data.shift_y = (K[1][2] - height / 2) / width
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    if scene.get("lap_fixture"):
        scene.objects["Demo cabin"].hide_render = True
    scene.camera = cam
    marker = scene.timeline_markers.new("Lap | Front", frame=1)
    marker.camera = cam
    scene.frame_set(1)
    bpy.context.view_layer.update()
    # Check the principal point and focal length by projecting three camera-local rays.
    for ax, ay in ((0, 0), (0.15, 0), (0, 0.15)):
        uv = world_to_camera_view(
            scene, cam, cam.matrix_world @ Vector((10 * ax, -10 * ay, -10))
        )
        if (
            abs(uv.x * width - (fx * ax + K[0][2])) > 0.1
            or abs((1 - uv.y) * height - (fy * ay + K[1][2])) > 0.1
        ):
            raise ValueError(
                "Inconsistent camera projection. Check pixel aspect and render gate."
            )
    return [(1, cam)]


def validate(plan, last):
    start = 1
    for shot in plan:
        if shot["mode"] not in ["mount", "track", "pass", "top", "flight"]:
            raise ValueError("Unknown mode")
        if (
            type(shot["in"]) is not int
            or shot["in"] != start
            or type(shot["out"]) is not int
            or shot["out"] < start
        ):
            raise ValueError(f"Missing/overlapping shot. Expected frame {start}")
        if (
            not 1 <= shot["mm"] <= 500
            or not 0 < shot.get("shutter", 0.5) < 1
            or not 0 < shot.get("fstop", 5.6) <= 128
            or not math.isfinite(shot.get("focus_offset_m", 0))
        ):
            raise ValueError("Check lens, aperture and shutter")
        if (
            type(shot.get("anchor", start)) is not int
            or not start <= shot.get("anchor", start) <= shot["out"]
        ):
            raise ValueError("Anchor must be in this shot")
        if "span" in shot:
            lo, hi = shot["span"]
            if (
                shot["mode"] not in ("flight", "top")
                or type(lo) is not int
                or type(hi) is not int
                or not 1 <= lo <= start <= shot["out"] <= hi <= last
            ):
                raise ValueError(
                    "span must contain the shot within the lap for flight/top"
                )
        if shot["mode"] == "flight":
            if not (
                0 <= shot.get("hold", 0) <= 1 and 0 < shot.get("ease_s", 0.24) <= 2
            ):
                raise ValueError("Use 0..1 for hold and 0 < ease_s <= 2 seconds")
        elif "hold" in shot or "ease_s" in shot:
            raise ValueError("Only flight supports hold/ease_s")
        if shot["mode"] == "top":
            if not math.isfinite(shot["up_deg"]):
                raise ValueError("Expected finite up_deg")
            if len(shot["screen"]) != 2:
                raise ValueError("top screen requires two control points")
            for x, y, h in shot["screen"]:
                if not (0 <= x <= 1 and 0 <= y <= 1 and math.isfinite(h) and h > 0):
                    raise ValueError(
                        "Use fractional screen coordinates and positive height"
                    )
        start = shot["out"] + 1
    if start != last + 1:
        raise ValueError(f"Last shot needs to end at {last}")


def build_edit(scene, plan, focus, blur, folder):
    validate(plan, scene.frame_end)
    if blur and scene.animation_data and scene.animation_data.action:
        raise ValueError(
            "Existing scene action. Use the default sharp preview or key the shutter in a clean copy."
        )
    world_up = Vector((0, 0, 1))
    poses = []
    for f in range(1, scene.frame_end + 1):
        scene.frame_set(f)
        root = scene.objects["LapRoot"].matrix_world.copy()
        body = scene.objects["Sprung"].matrix_world.copy()
        flat = root.to_3x3().col[0].copy()
        flat.z = 0
        forward = unit(flat)
        level = Matrix((forward, world_up.cross(forward), world_up)).transposed()
        poses.append((root.translation.copy(), level, body))
    marks = []
    notes = []
    ears = []
    ratio = scene.render.resolution_y / scene.render.resolution_x
    if abs(scene.render.pixel_aspect_x - scene.render.pixel_aspect_y) > 1e-6:
        raise ValueError("Use square pixels")
    flights = {}
    for idx, shot in enumerate(plan, 1):
        a, b, mode = shot["in"], shot["out"], shot["mode"]
        cam = make_cam(scene, f"Lap | {idx:02d} | {mode}", shot["mm"])
        cam.data.dof.use_dof = focus
        cam.data.dof.aperture_fstop = shot.get("fstop", 5.6)
        cam["shutter_frames"] = shot.get("shutter", 0.5)
        if blur:
            scene.render.motion_blur_shutter = cam["shutter_frames"]
            scene.keyframe_insert(data_path="render.motion_blur_shutter", frame=a)
        marker = scene.timeline_markers.new(cam.name, frame=a)
        marker.camera = cam
        marks.append((a, cam))
        ref, basis, _ = poses[shot.get("anchor", (a + b) // 2) - 1]
        old = None
        if mode == "mount":
            cam.parent = scene.objects["Sprung"]
        lo, hi = shot.get("span", [a, b])
        if mode == "flight":
            sigma_s = shot.get("ease_s", 0.24)
            if sigma_s not in flights:
                flights[sigma_s] = flight_bases(poses, sigma_s * scene.render.fps)
            flight = flights[sigma_s]
            anchor_yaw = flight[(lo + hi) // 2 - 1][1]
            hold = shot.get("hold", 0)
        # Keep animating through an insert. Only the visible interval contributes audio.
        for f in range(max(1, lo - 2), min(scene.frame_end, hi + 2) + 1):
            p, L, B = poses[f - 1]
            u = (f - lo) / max(1, hi - lo)
            u = u - 0.355 * math.sin(2 * math.pi * u) / (2 * math.pi)
            if mode == "top":
                # [subject horizontal fraction, subject fraction from top, height above datum]
                x, y, h = ramp(shot["screen"], u)
                if not h > 0:
                    raise ValueError("Top camera below the car")
                theta = math.radians(shot["up_deg"])
                R = axes(-world_up, Vector((math.cos(theta), math.sin(theta), 0)))
                width = h * 36 / shot["mm"]
                eye = (
                    p
                    + world_up * h
                    + R @ Vector(((0.5 - x) * width, (y - 0.5) * width * ratio, 0))
                )
                dist = h
            else:
                local_eye = ramp(shot["eye"], u)
                local_aim = ramp(shot["aim"], u)
                if mode == "mount":
                    eye = local_eye
                    look = local_aim
                elif mode == "flight":
                    centre_smoothed, yaw = flight[f - 1]
                    level_cam = Matrix.Rotation(
                        (1 - hold) * yaw + hold * anchor_yaw, 3, "Z"
                    )
                    eye = centre_smoothed + level_cam @ local_eye
                    look = centre_smoothed + level_cam @ local_aim
                else:
                    eye = (
                        (ref + basis @ local_eye)
                        if mode == "pass"
                        else (p + L @ local_eye)
                    )
                    look = p + L @ local_aim
                R = axes(look - eye, world_up)
                dist = (look - eye).length
            q = R.to_quaternion()
            if old is not None and q.dot(old) < 0:
                q.negate()
            old = q.copy()
            cam.location = eye
            cam.rotation_quaternion = q
            cam.data.dof.focus_distance = max(
                0.05, dist + shot.get("focus_offset_m", 0)
            )
            cam.keyframe_insert(data_path="location", frame=f)
            cam.keyframe_insert(data_path="rotation_quaternion", frame=f)
            cam.data.keyframe_insert(data_path="dof.focus_distance", frame=f)
            if a <= f <= b:
                pos = B @ eye if mode == "mount" else eye
                rot = B.to_3x3() @ R if mode == "mount" else R
                centre = p + Vector((0, 0, 0.6))
                screen = rot.transposed() @ (centre - pos)
                pan = (
                    0
                    if mode == "mount"
                    else max(
                        -0.8,
                        min(0.8, screen.x / max(0.05, -screen.z) * shot["mm"] / 18),
                    )
                )
                ears.append([(f - 1) / scene.render.fps, (centre - pos).length, pan])
                if f in (a, (a + b) // 2, b):
                    notes.append(
                        [
                            idx,
                            f,
                            mode,
                            cam.name,
                            shot["mm"],
                            shot.get("fstop", 5.6),
                            cam["shutter_frames"],
                            round(cam.data.dof.focus_distance, 4),
                            *map(float, pos),
                        ]
                    )
        set_linear(cam)
        set_linear(cam.data)
    if blur:
        ac = scene.animation_data.action
        curves = [
            c
            for l in ac.layers
            for st in l.strips
            for bag in st.channelbags
            for c in bag.fcurves
        ]
        for c in curves:
            if c.data_path == "render.motion_blur_shutter":
                for k in c.keyframe_points:
                    k.interpolation = "CONSTANT"
    scene.camera = marks[0][1]
    for name, header, rows in [
        (
            "camera_check.csv",
            "shot,frame,mode,name,mm,fstop,shutter_frames,focus_m,x,y,z",
            notes,
        ),
        ("cut_listener.csv", "t,distance_m,pan", ears),
    ]:
        with (folder / name).open("w", newline="", encoding="utf-8") as fd:
            w = csv.writer(fd)
            w.writerow(header.split(","))
            w.writerows(rows)
    return marks


def response(scene, cam, folder):
    """Bake the separately calibrated camera residual. No change to the chassis or the path."""
    source = folder / "response.csv"
    report = read(folder / "response.json")
    for path, key in [
        (source, "response_sha256"),
        (folder / "motion.csv", "motion_sha256"),
    ]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != report[key]:
            raise ValueError("Rebuild response from the matching motion and poses")
    with (folder / "motion.csv").open() as f:
        times = [float(r["t"]) for r in csv.DictReader(f)]
    with source.open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len(times):
        raise ValueError("Missing camera time samples")
    q = cam.rotation_quaternion.copy()
    for t, row in zip(times, rows):
        rx, rz = float(row["rx_rad"]), float(row["rz_rad"])
        if (
            not math.isclose(float(row["t"]), t, rel_tol=0, abs_tol=1e-7)
            or not max(abs(rx), abs(rz)) <= math.radians(5)
            or not math.isfinite(rx + rz)
        ):
            raise ValueError("Invalid camera residual time or amplitude")
        v = Vector((rx, 0.0, rz))
        cam.rotation_quaternion = q @ (
            Quaternion(v.normalized(), v.length) if v.length > 1e-9 else Quaternion()
        )
        cam.keyframe_insert(
            data_path="rotation_quaternion", frame=1 + t * scene.render.fps
        )
    set_linear(cam)
    scene["response_sha256"] = report["response_sha256"]
    scene.frame_set(1)


def run():
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path)
    move = cli.add_mutually_exclusive_group(required=True)
    move.add_argument("--front", action="store_true")
    move.add_argument("--plan", type=Path)
    cli.add_argument("--dof", action="store_true")
    cli.add_argument("--blur", action="store_true")
    cli.add_argument(
        "--response",
        action="store_true",
        help="Use --front with response.csv to generate sensor.blend",
    )
    opt = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    folder = opt.folder.resolve()
    if opt.response and not opt.front:
        cli.error("--response requires --front")
    target = folder / (
        "sensor.blend"
        if opt.response
        else "front.blend" if opt.front else "director.blend"
    )
    if target.exists():
        raise FileExistsError(target)
    scene = bpy.context.scene
    motion = folder / "motion.csv"
    if (
        scene.get("lap_motion_sha256")
        and scene["lap_motion_sha256"]
        != hashlib.sha256(motion.read_bytes()).hexdigest()
    ):
        raise ValueError(
            "The motion.csv used to bake this scene has changed. Bake a separate replay.blend first."
        )
    with motion.open() as fd:
        duration = float(list(csv.DictReader(fd))[-1]["t"])
    if (
        scene.frame_end != math.ceil(duration * scene.render.fps - 1e-7)
        or scene.frame_start != 1
        or scene.render.fps_base != 1
        or scene.render.fps != read(folder / "replay.json")["fps"]
    ):
        raise ValueError("Use the matching replay.blend and integer fps")
    if any(m.camera for m in scene.timeline_markers):
        raise ValueError("Use a copy without bound camera markers")
    scene.render.use_stamp_filename = False
    scene.render.use_stamp = False
    scene.render.use_sequencer = False
    scene.render.use_compositing = False
    scene.render.use_border = False
    scene.render.use_motion_blur = bool(opt.blur and not opt.front)
    if scene.render.use_motion_blur:
        scene.render.motion_blur_position = "CENTER"
    if opt.front:
        marks = setup_front(scene, read(folder / "camera.json"))
        if opt.response:
            response(scene, marks[0][1], folder)
    else:
        marks = build_edit(scene, read(opt.plan), opt.dof, opt.blur, folder)
    for a, cam in marks:
        scene.frame_set(a)
        if scene.camera != cam:
            raise ValueError(f"Marker failed at {a}")
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(target), copy=True)
    print(
        f"Saved {target.name}: {len(marks)} camera sections, {scene.frame_end} frames"
    )


if __name__ == "__main__":
    run()
