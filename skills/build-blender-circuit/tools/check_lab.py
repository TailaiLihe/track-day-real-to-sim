# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Smoke test for the saved, unmodified default study. Run in a new Blender process."""
import bpy
import json
from pathlib import Path
import sys

if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Run with --background --factory-startup, no file")
arg, = sys.argv[sys.argv.index("--")+1:]
base = Path(arg).resolve(strict=True)
report = json.loads((base/"report.json").read_text(encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=str(base/"study.blend"), load_ui=False, use_scripts=False)
scene = bpy.context.scene
assert scene.render.engine == "CYCLES" and scene.camera.name == "Lab"
assert not bpy.context.view_layer.material_override
assert all(i.source == 'GENERATED' or i.type in {"RENDER_RESULT", "COMPOSITING"}
           for i in bpy.data.images)
assert not bpy.data.libraries and all(x.type != 'FONT' for x in scene.objects)
count = 0
for ob in scene.objects:
    if ob.type != 'MESH' or not ob.name[0].isdigit():
        continue
    me = ob.data
    assert me.uv_layers.active.name == 'Metres'
    assert all(m and m.node_tree for m in me.materials)
    n_top = int(ob.get("top_faces", len(me.polygons)))
    assert all(f.area > 0 and (f.index >= n_top or f.normal.z > 0)
               for f in me.polygons), ob.name
    if "top_faces" in ob:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), ob.name
        bm.free()
        n = len(me.vertices)//2
        for i in range(n):
            top, bottom = me.vertices[i].co, me.vertices[i+n].co
            assert top.xy == bottom.xy and top.z-bottom.z >= .0399, ob.name
    assert all(e.vertices[0] != e.vertices[1] for e in me.edges)
    assert all((me.vertices[e.vertices[0]].co-me.vertices[e.vertices[1]].co).length > 0
               for e in me.edges), ob.name
    me.calc_loop_triangles()
    assert all(t.area > 0 and (t.polygon_index >= n_top or t.normal.z > 0)
               for t in me.loop_triangles), ob.name
    count += n_top
assert report['clear'] and count == report['faces'] == 8090, count
assert [c['teeth'] for c in report['curbs']] == [29, 0, 0, 140]
assert sum(ob.name.startswith("Marker • foot") for ob in scene.objects) == 4
print(f"Default lab reopened. Verified {count} top faces, UV, four feet and camera.")
