# Check for road or camera movement after material edits

[Chinese edition](audit.zh-CN.md)

[audit_scene.py](../scripts/audit_scene.py) reads a saved file in a separate Blender background process, evaluates specified frames and writes a fresh JSON report. It leaves the scene on disk untouched, skips rendering and makes no attempt to recover assets. Run only on trusted files. Disabling automatic scripts can affect scripted drivers and cannot isolate an untrusted file.

## Verify on the fictional bend

After the [corner exercise](workshop.md) and saving `work/v01/study.blend`, run the command below. If you started from the repository quick example, replace `work/v01` with `work/bend-v1`. The road name contains a solid bullet surrounded by single spaces.

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/audit_scene.py -- --input work/v01/study.blend --out work/baseline.json --road "01 • Road" --camera Lab --evaluated --strict
```

Change the output to `work/recheck.json`, append `--compare work/baseline.json` and rerun with the same Blender version. Without changes, expect both `summary.errors` and `summary.changed_fields` to be 0. Raise the camera by 5 cm, save a new scene and compare it with the original baseline using new input and report names. Strict mode should record the change and return nonzero. Inspect the report for a changed camera field.

## Build a baseline for your circuit

Run from the skill root. Replace `blender` with the local executable and substitute your project and quoted **object names**. Use the object row in the Outliner. The mesh data name below it may differ. Create the output directory first.

```sh
blender --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python scripts/audit_scene.py -- \
  --input clay.blend --out baseline.json \
  --road "Main Road" --road "Exit Kerb" --camera "Onboard" \
  --frames 1 24 48 --evaluated --strict
```

Open `baseline.json`, resolve `summary.errors` and review warnings in `issues` individually. The baseline's `changed` value is `null` because no comparison has run. Keep the approved clay scene. Save a versioned copy and run a second check after material changes.

```sh
blender --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python scripts/audit_scene.py -- \
  --input shaded.blend --out checks.json --compare baseline.json \
  --road "Main Road" --road "Exit Kerb" --camera "Onboard" \
  --frames 1 24 48 --evaluated --strict
```

Match object order, frame numbers and `--evaluated` between commands. Change filenames for another comparison. Existing reports are protected. With `--strict` the script writes the report before returning nonzero for errors or changes in compared fields. Warnings alone pass. Without it a successful report write permits a normal exit. Inspect the result yourself. Argument errors and scene-load failures can leave no report.

For a quick missing-image and current-camera scan keep the first command through `--out baseline.json` and remove its trailing continuation marker. The default is the saved integer frame. Omitting `--camera` uses the scene camera at that frame. Repeat the option to check only selected cameras. Omitting `--road` produces `no_road_selected`, meaning no road was verified. Only listed mesh objects and cameras in the active scene are checked. Resolve duplicate names, missing view-layer membership and wrong types first.

## Trace changes by field

When `changed` is `[]` the selected fields match. For example, `frames/24/road_2/world` means the world transform at frame 24 of the second `--road`. Investigate these fields separately.

| Changed field | Inspect first |
|---|---|
| `road_1/world` | Position, rotation, scale, parents and constraints |
| `road_1/source/local_xyz` | Local coordinates and ordering of source vertices |
| `road_1/source/topology` | Edge endpoints, face connectivity, winding or reindexing alongside vertex and face counts |
| Only `road_1/viewport` | Changes in the evaluated viewport mesh. Inspect modifiers, shape keys and Geometry Nodes. Use `--evaluated` on both runs |
| `camera_1/world`, `lens_mm`, `sensor`, `shift`, `focus` | Pose, lens, sensor, shift, focus and aperture. Check `focus_target` separately |
| `image`, `border`, `frame_rate`, `shutter` | Output size, crop, frame rate and shutter. Expect differences between half-resolution clay and a full-size final |
| `id`, `scene_id`, `meters_per_unit` | Renamed objects or scenes, changed selection order or unit scale |

## Inspect textures and external links

- `resources.inventory` identifies packed, project-relative and other external references. Move external resources with the project or make the paths portable. `missing_file`, `missing_reference` and `missing_tile` indicate absent files, invalid references and missing UDIM tiles respectively. The tool checks registered libraries, images, fonts, clips, sounds, volumes and caches. Sequences and partly packed atlases are marked incompletely verified.
- `check_data_color_space` prompts a check that height, normal, roughness and metallic outputs are read as data. `image_direct_to_normal` marks images wired directly to a normal socket. Usually read tangent maps as Non-Color and route them through Normal Map into Normal. Feed height to Bump Height. See [vehicle and circuit](vehicle.md).
- Report locations use zero-based indices without names or paths. For `collection` of `materials`, `index` 3 and `node_index` 7, inspect `bpy.data.materials[3].node_tree.nodes[7].name` in the Blender Python console of the same unchanged file. For entry 0 of `images` use `bpy.data.images[0].name`. For shader groups use `bpy.data.node_groups[i].nodes[j]`. Keep console logs private because Blender may print local paths.

## Where images still matter

The audit digests coordinates and matrices exactly. Vertex order, tiny floating-point changes, Blender versions or evaluation conditions can trigger a difference. Retest with the same version, inspect changed fields and judge the visual effect. Resource and shader checks apply to the current run. They do not compare individual texture contents, UVs, custom normals, materials, lights or composites.

Loaded data blocks include unused materials that can still raise warnings. Node checks trace direct image links and reroutes only. They cannot infer intent across channel separation, Math nodes or groups. Review deliberate color-to-roughness setups manually. An existing file might fail to decode. Check missing sequence frames, internal library dependencies and custom add-ons separately.

Camera checks cover common projection parameters by default. Distortion, bone-driven focus and complete shutter curves need separate verification. Viewport meshes omit render-only subdivision, material displacement and unrealized instances. Sampling can miss intersections between frames. Finish by comparing matched clay and color and playing through kerb strikes, crests and fast turns.

## Check drivers separately

`drivers.status` always reads `unverified`. `curves_scanned` counts driver curves in common data blocks. `flagged_invalid` and `autoexec_blocked` record only invalidity and blocked-script signals currently reported by Blender. Silence cannot verify all dependencies. Two copies missing the same driver can still have matching static digests.

Open a project copy in a reviewed, trusted environment. Compare steering angle, contact and framing against the original at steering reversal, tire compression and lens changes. Inspect the Drivers editor and missing dependencies. Record the objects and frames actually checked. List unverified dynamics separately. Keep scripts from unfamiliar files disabled.
