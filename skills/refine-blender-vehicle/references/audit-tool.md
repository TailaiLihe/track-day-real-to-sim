# Audit selected meshes

[Chinese edition](audit-tool.zh-CN.md)

Run [audit_mesh.py](../scripts/audit_mesh.py) from the skill directory with Blender's Python and NumPy. It inspects the current scene without saving the project. The commands below were tested in background mode on Blender 5.2.1 LTS. Substitute your executable for `blender`.

## Start with the default cube

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_mesh.py -- --object Cube --output cube.json
```

Compare `meshes.Cube.original` and `viewport`. Each has 8 vertices, 12 edges, 6 faces and 24 corners. Choose a new filename each run. The script creates JSON only in an existing directory. Review selected object names for private identifiers before sharing.

## Edit the hood and protect the windshield

Replace `before.blend`, `after.blend`, `Hood` and `Glass` below with two project copies and exact object names. Match scene, view layer, frame, subframe, unit settings and Blender version.

```sh
blender -b --factory-startup --disable-autoexec before.blend --python-exit-code 1 -P scripts/audit_mesh.py -- --object Hood --object Glass --output before.json
blender -b --factory-startup --disable-autoexec after.blend --python-exit-code 1 -P scripts/audit_mesh.py -- --object Hood --object Glass --baseline before.json --protect Glass --output after.json
```

- Use `--collection "Front assembly"` instead of a set of `--object` arguments to include meshes in child collections. Collection instances stay unexpanded. Objects must evaluate in the active view layer. Exit Edit Mode first.
- Use `--baseline` and `--protect` together. To compare without protected objects, export separate reports and compare corresponding digests.
- Repeat `--protect` for each name. Each must appear in both reports. Changes go to `protected_changes` and produce nonzero status. Selecting a hood alone leaves other parts unprotected.
- `review` lists items for inspection. Warnings alone do not fail the run. Use `--allow-boundary Hood` only after confirming all single-face edges on that part are intentional. It suppresses only boundary warnings while preserving counts and comparisons. Still inspect new holes.
- Select 1 to 256 objects per run. The default limit is 5 million records across source and viewport stages, counting vertices, edges, faces, corners and corners per UV layer. Set `--budget` between 1 and 10 million records. Narrow the selection first. This limits scanning only. Blender still needs memory to load and evaluate modifiers.

## Act on the report

| Finding | Next check |
|---|---|
| `boundary_edges` used by one face | Sheet edges and vents may be intentional. Compare wireframe against old boundaries and check changes stay within the slot |
| `loose_edges` with no face, `overfull_edges` with more than two, `inconsistent_winding_edges` with matching edge direction | Look for isolated edges, coincident faces and face orientation. A wholly inverted shell can have consistent winding |
| `zero_area_faces`, `zero_length_edges`, `nonfinite_*` | Locate collapsed faces, coincident endpoints and invalid numbers in local coordinates. Inspect near-zero slivers in section |
| `mirrored`, `non_uniform`, `singular` | Inspect parent transforms, mirror direction, world axis lengths and singular matrices. Keep a rig backup |
| Changes to `normal_hash`, `shading_hash`, `uv_hash` | Check corner normals, smoothing, sharp edges, UV layers and orientation. For `viewport`-only changes check modifiers and deformation first |

Digests are sensitive to order and floating-point values. Explain changed bytes before inferring visual impact. Reports omit arrays of vertices, UVs and normals. Material checks cover slot name order and face indices only. Inspect nodes, maps, render subdivision, instances, interference, self-intersection, vertex fans, opening connectivity and occlusion separately. Disabling auto-execution may affect scripted drivers. Finish with matched glossy views.

From Tailai Lihe's vehicle refinement workflow. Copyright (c) 2026 Tailai Lihe · MIT
