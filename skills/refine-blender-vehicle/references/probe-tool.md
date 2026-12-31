# What does this patch of paint reflect?

[Chinese edition](probe-tool.zh-CN.md)

Verify the setup with the default cube, then probe a missing highlight in the final view. Run from the skill directory using Blender 5.2.1's Python and NumPy. The script reads the current frame without rendering or saving.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/reflection_probe.py -- --pixel 960 540 --pixel 0 0 --object Cube
```

In the default 1920 × 1080 scene the first reflection points down about 26.45° and misses other meshes within 100 BU. The upper-left ray misses the cube. Blender logs surround the JSON on screen. For automated reading save a fresh file with `--out`.

## Use your own scene

```sh
blender -b --factory-startup --disable-autoexec inspection.blend --python-exit-code 1 -P scripts/reflection_probe.py -- --pixel 722 449 --pixel 726 449 --object "Front paint" --expect-next "Softbox card" --reach 80 --out probe.json
```

1. Keep bodywork, occluding parts, ground and reflected environment in a copy. Substitute your project, two mesh names, distance and pixels. Use mesh cards. Area lights are excluded. With automatic execution disabled, check poses that depend on scripts or drivers.
2. Pick on the full original at **actual output dimensions** after applying the resolution percentage. Index from `0 0` at the top left with X right and Y down. Input `722 449` samples center (722.5, 449.5). Use a frame before cropping or post lens distortion. Perspective and orthographic cameras, lens shift and nonsquare pixels work. Maximum 32 points.
3. `--object` constrains the first mesh seen by the camera. `--expect-next` checks another object only on a secondary hit. Both are optional. Inspect a cluster away from glass, badge and seams. Reproject the same paint patch when changing views.
4. Lock camera and material. Move the card and watch which misses become hits. Confirm with Cycles at the same camera. If direction looks right but the stripe is still soft, check coat normals, roughness, focus and exposure motion individually.

## Interpret the report

The script intersects viewport-evaluated world triangles and interpolates corner normals with barycentric weights. An inverse transpose handles nonuniform scale. For incident direction `I` and unit smooth normal `N` the reflected direction is `I − 2(I·N)N`. Elevations use world XY as zero and +Z as positive. Camera rays respect near and far clips. Set reflection distance independently with `--reach` in Blender units (BU).

| Field or state | Meaning |
| --- | --- |
| `normal_elevation_deg`, `reflection_elevation_deg` | Normal and mirror elevations. An upward ray may still hit a ceiling. |
| `mesh_hit` | Check `travel_bu`, `same_mesh` and optional `matches_next`. Anonymous IDs are local to one report. If `next_backface` is true check culling and thin shells. |
| `no_mesh_within_reach` | No participating mesh within range. Sky visibility remains unconfirmed. |
| `no_primary_mesh`, `wrong_primary_mesh` | Target missed. Check frame dimensions, occlusion and object name. |
| Other states | Backface, grazing angle, self-hit risk, close neighbors or abnormal normal. Check face direction and sample nearby. The script tests two geometric normal offsets and withholds unstable secondary hits. |

## Scope

Only meshes visible in the active viewport layer and enabled for rendering qualify. Camera and glossy visibility apply separately. Inspect skip counts in `inventory`. Match viewport and render modifiers, collection switches and subdivision. Maximum 4,096 meshes, 1 million triangles and 1.5 million vertices. For large scenes prepare a reduced check copy that preserves required occluders and reflections.

Instances, panoramic views, stereo, render regions and special masks are unsupported. Nonmeshes such as curves and volumes are excluded. Glass and alpha cards count as opaque geometry. Bump, shader displacement, roughness, sky brightness, aperture, shutter, multiple bounces and compositing are omitted. Use this to isolate path issues. It cannot measure brightness, reflectance or final image quality.

In the test, a tilted mirror's center reflected at 30° and hit a card about 2 BU away. Removing the card or disabling its glossy visibility both produced misses.

© 2026 Tailai Lihe · MIT
