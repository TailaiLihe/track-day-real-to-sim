"""Reopen the demo, verify motion and lamp interpolation in Blender."""

import bpy, sys, csv, math
from pathlib import Path

s = bpy.context.scene
folder = Path(sys.argv[sys.argv.index("--") + 1])
rows = list(csv.DictReader((folder / "motion.csv").open()))
assert s.frame_end == 288
for t in (0, 4.04, 6.52, 7.3, 9.4, 11.96):
    f = 1 + t * 24
    s.frame_set(int(f), subframe=f - int(f))
    r = rows[round(t * 50)]
    root = s.objects["LapRoot"]
    assert abs(root.location.x - float(r["x"])) < 0.001
    assert abs(root.location.y - float(r["y"])) < 0.001
    assert abs(root["light"] - float(r["light"])) < 0.001
    shader = bpy.data.materials["LampDemo"].node_tree.nodes.get("Principled BSDF")
    assert (shader.inputs["Emission Strength"].default_value > 1) == (t == 4.04)
    assert (bpy.data.materials["LampDemo"].diffuse_color[0] > 0.5) == (t == 4.04)
    assert (
        abs(math.degrees(s.objects["Hub_FL"].rotation_euler.z) - float(r["front_deg"]))
        < 0.01
    )
    assert (
        abs(math.degrees(s.objects["Handwheel"].rotation_euler.x) + float(r["steer"]))
        < 0.01
    )
    assert abs(s.objects["Spin_FR"].rotation_euler.y - float(r["spin_FR"])) < 0.001
    assert abs(s.objects["Sprung"].location.z - float(r["heave"])) < 0.0001
# Re-evaluate both sides of every shutter, including the two lamp transitions.
from bisect import bisect_right

times = [float(r["t"]) for r in rows]
edge_states = []
for frame in range(1, s.frame_end + 1):
    state = int(float(rows[bisect_right(times, (frame - 1) / 24 + 1e-8) - 1]["light"]))
    edge_states.append(state)
    for subframe in (-0.49, 0.0, 0.49):
        x = frame + subframe
        s.frame_set(math.floor(x), subframe=x - math.floor(x))
        assert abs(root["light"] - state) < 1e-6
        assert abs(shader.inputs["Emission Strength"].default_value - 5 * state) < 1e-6
        assert (
            abs(
                bpy.data.materials["LampDemo"].diffuse_color[0]
                - (0.9 if state else 0.12)
            )
            < 1e-6
        )
assert sum(a != b for a, b in zip(edge_states, edge_states[1:])) == 2
print("PASS 864 shutter checks, two instant light transitions")
print("PASS demo rig, steering, brake lamp, spin and body")
