# Practice silver paint on an ellipsoid

[Chinese edition](paint-tool.zh-CN.md)

[paint_lab.py](../scripts/paint_lab.py) builds a generic ellipsoid and five reflection cards in a blank scene. It needs no car, external texture or network. Tested with Blender 5.2.1 LTS, Cycles CPU, 4 threads, 24 samples and 832 × 480. A 71 mm lens makes the normal differences easy to read.

## Step one · Generate the coupon

Run from the skill root. Replace `blender` with your executable path. Choose a new output directory.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/paint_lab.py -- --out paint-study --save-lab
```

**Deliberate miswiring.** Look at the second fine white line. An exaggerated error feeds Scale 104 bumps to the coat at 1300 µm and strength 0.62.

![The thin light breaks up in the exaggerated error](../assets/lab/wrong.png)

**Clean baseline.** Use Geometry Normal to supply an undisturbed shading normal. Leave the base flakes enabled.

![Sharp strip in the baseline for checking light and focus](../assets/lab/smooth.png)

**Separate base and coat.** Restore [three gentle frequencies](finishes.md). Expect a small change. Zoom in on the edge of the fine strip to check continuity. At thumbnail size the last two images should look similar if coat variation is restrained.

![Independent coat preserves the continuous strip](../assets/lab/separate.png)

Omit `--save-lab` for three PNGs alone. With it, open the generated `paint-study/paint-lab.blend`. Select `Coating sample` and compare the three material suffixes in Shader Editor. Alternatively, in a project copy choose File → Append → the lab file → Material → `Silver study / separate`. Recalibrate to the actual units, lights and target image. This branch contains clean paint only. There is no car, grime or regional mask.

## Step two · Predict where the strip will appear

Use the saved sample from the previous step. Run from the same directory.

```sh
blender -b --factory-startup --disable-autoexec paint-study/paint-lab.blend --python-exit-code 1 -P scripts/reflection_probe.py -- --object "Coating sample" --expect-next "Thin strip" --pixel 300 223 --pixel 300 200 --reach 5 --out study-probe.json
```

Pick points on the native 832 × 480 image. At `(300,223)` the ideal reflection rises about 55.09° and travels about 0.819 BU to Thin strip. The field `matches_next` is true. Moving 23 px up to `(300,200)` gives about 49.11° and no other mesh hit within 5 BU. Select `Thin strip` in the saved sample. Change only its world Y from 0.360 m to 0.518 m. Press F12 to check that the strip moves up. Save as `paint-study/paint-moved.blend`. Repeat the preceding command with this file and a fresh output `moved-probe.json`. The first point now misses and the second hits the strip at about 0.879 BU. The paint settings have stayed fixed throughout.

![Moving only the thin card shifts the fine white line upward](../assets/lab/moved.png)

In column 300 the local peak moved from row 223 to 200, exactly 23 px upward. The probe's `next_backface` describes only the hit face orientation. Inspect it on one-sided cards. This probe computes ideal direction and omits microfacets, illuminance, scattering and denoising. See the [reflection guide](probe-tool.md).

## Step three · Rehearse delivery on the same coupon

```sh
blender -b --factory-startup --disable-autoexec paint-study/paint-lab.blend --python-exit-code 1 -P scripts/audit_mesh.py -- --object "Coating sample" --output study-mesh.json
blender -b --factory-startup --disable-autoexec paint-study/paint-lab.blend --python-exit-code 1 -P scripts/review_passes.py -- --object "Coating sample" --samples 24 --out study-passes
```

Check the mesh digest, `clay.png`, `gloss.png`, `color.png` and `report.json`. Previews default to 640 × 369 with depth of field, blur, denoising and compositing off. Use the original full-size sample for step two's probe. Check that clay gives the same silhouette, plain gloss preserves broad reflections and original color resolves the thin strip better. Use fresh output locations each run.

Generic lab and script © 2026 Tailai Lihe · MIT
