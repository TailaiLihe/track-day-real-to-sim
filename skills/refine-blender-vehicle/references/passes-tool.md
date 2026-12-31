# Three surfaces from one camera

[Chinese edition](passes-tool.zh-CN.md)

[review_passes.py](../scripts/review_passes.py) renders three local checks in background Blender with one frame, lens and original lighting. Keep surrounding assemblies to reveal reflection breaks between shell, lamp, glass and trim. Save a working copy first. Set the active camera and place a bright-dark boundary across the suspect surface.

## Try the default cube first

From the skill directory, replace `blender` with your executable if needed. The commands below were tested on Blender 5.2.1 LTS.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/review_passes.py -- --object Cube --out checks
```

Choose an unused output directory with an existing parent. The factory scene defaults to 640 × 360. Once `report.json` appears, open the three PNGs side by side at the same scale.

| Output | Material | Inspect |
|---|---|---|
| `clay.png` | Linear RGB 0.305 each, roughness 0.43, metallic 0 | Silhouette, openings, fit and occlusion |
| `gloss.png` | Linear RGB 0.21 each, roughness 0.205, metallic 0.42 | Pinching at slot ends and jumps over creases |
| `color.png` | Original materials with depth of field, motion blur, denoising, compositor and sequencer still off | If only color breaks, inspect UVs, maps, base and coat normals |

## Use a project copy

Replace `review.blend`, `Hood`, `Fender` and `Paint` with the actual path and exact names. Put `--disable-autoexec` before the project. The example covers only faces assigned `Paint` on the two objects and preserves grilles and other materials. Omitting `--material` covers all selected material slots. Omit `--object Fender` to inspect the hood alone.

```sh
blender -b --factory-startup --disable-autoexec review.blend --python-exit-code 1 -P scripts/review_passes.py -- --object Hood --object Fender --material Paint --width 960 --samples 24 --seconds 40 --out pass-01
```

- The script renders original materials first, temporarily links selected slots at object level, substitutes new Principled BSDFs and restores the slots. It leaves shared meshes, nodes and textures intact without saving the project. Checks retain scene color transform, exposure and background. Cycles CPU runs 4 threads with fixed seed 159 and defaults to at most 12 samples and 30 seconds sampling per image.
- Specify width 64 to 1600 px. Rounded proportional height must be 32 to 1600 px with at most 1.6 million pixels. Choose 1 to 64 samples and 1 to 120 seconds sampling per image. Loading, evaluation, synchronization and saving take additional time. Each pass evaluates the whole scene. For large files prepare a lighter copy that retains reflected objects.
- Use one scene, one view layer and the active perspective or orthographic camera at the current frame. Only the active camera is used. Bound camera cuts, multiview stereo, render borders or layer material and world overrides stop the check. Use local ordinary meshes with an sRGB display device. Check missing textures, color spaces and lights first. Disabled automatic execution can affect scripted drivers.
- Use this only when target materials are assigned to the base mesh. Overrides also remove material displacement, alpha cutouts and emission. Instances, geometry nodes and modifiers can change final assignments. Confirm subjects are visible. The script does not check individual occlusion across multiple objects. Byte-identical passes block delivery. Different images still require visual inspection.
- Outputs are 8-bit previews and a parameter report without paths. PNG text and EXIF are stripped. Inspect plates, names, screens and reflections before publication. Recheck at final resolution with production focus, shutter and compositing.

From Tailai Lihe's vehicle refinement workflow. Copyright (c) 2026 Tailai Lihe · MIT
