# Refining a vehicle in Blender

[简体中文](README.zh-CN.md)

**Tailai Lihe** · Practical guide and Codex skill · No. 159 Toyota GR Supra

Start with what the paint reflects. Seven seconds into Laguna Seca, a ray from the silver panel under the right headlamp points 40.62° above horizontal. The patch travels just 1.65 pixels during the exposure. At Sonoma, the same panel reflects the road and moves 9.55 pixels. Should you change the paint, camera or surface first? This workflow gives you a controlled comparison for each decision.

| Clay rehearsal · H1 F1853 | Cycles frame · same instant |
|---|---|
| ![Clay with environment proxies](assets/case/laguna-clay.png) | ![Silver No. 159 filmed from ahead](assets/case/laguna.png) |

*No. 159 clay and render © Tailai Lihe, for display with this tutorial only. [Base model, environment and full credits](NOTICE.md)*

## Choose a starting point

- **Browse the images.** Extract the download and double-click [index.html](index.html). Drag the divider across clay and final renders, measure two points in your own photo, switch assembly states or inspect six regions in matched shots. If your code host shows HTML source, open the downloaded page locally.
- **Use Codex.** Follow the [Codex skill directory guide](https://developers.openai.com/codex/skills/). Place the full `refine-blender-vehicle` folder under `~/.agents/skills/` or use `.agents/skills/` for this repository only. Existing installations under `$CODEX_HOME/skills/` or `~/.codex/skills/` can keep that convention. Install once and check that [SKILL.md](SKILL.md) sits directly under `refine-blender-vehicle/`. Try the prompt below in a new chat. Restart Codex if necessary.
- **Run a lab.** Start with the photo inventory, either standalone Blender sample or the tire subframe check. No vehicle model, special Blender add-on or MCP service is required.

```text
Use $refine-blender-vehicle to check my car. Verify the year, build stage and base mesh license first.
Only fix the broken reflection by the hood vent. Preserve the fenders, lettering and decals.
Check from an independent view. Show before and after, clay, plain gloss and final color.
```

## Seven practical steps

| Step | Question | Working material |
|---|---|---|
| 01 [Base mesh and photographs](references/evidence.md) | Which original supports tracing? When should the owner reshoot? | [Shot list](assets/templates/shots.csv) · [Source rights](assets/templates/sources.csv) · [Photo inventory](references/photo-tool.md) |
| 02 [Scale and camera matching](references/registration.md) | How do I separate hub, pose and camera errors? | [Camera fitting](references/camera-tool.md) · [Camera log](assets/templates/cameras.csv) |
| 03 [Surfaces and normals](references/surfaces.md) | Why does a vent look pinched? | [Normals lab](references/normal-lab.md) · [Matched passes](references/passes-tool.md) |
| 04 [Assembly](references/assemblies.md) | Is this a cut, an occlusion, a film or a removable part? | [Mesh audit](references/audit-tool.md) |
| 04b [Tires and suspension travel](references/suspension.md) | Why does the tire hide the gold stripe on a kerb? | [Frame and subframe checks](scripts/check_sweep.py) |
| 05 [Materials and nodes](references/finishes.md) | How can flakes show through while a window reflection stays sharp? | [Silver paint lab](references/paint-tool.md) |
| 06 [Lighting and rendering](references/rendering.md) | Why does the same car look more convincing from another angle? | [Reflection probe](references/probe-tool.md) · [Reproduce 18 readings](references/light-tool.md) |
| 07 [Acceptance and delivery](references/delivery.md) | How do I catch regressions elsewhere? | [Revision log](assets/templates/revision.md) |

## Learn to inspect subframes from a tire collision

| Tire hides the stripe on the kerb | Revised suspension and body response |
|---|---|
| ![Right front tire on the old path](assets/case/jounce-before.webp) | ![Recheck at the same frame and viewpoint](assets/case/jounce-after.webp) |

*Sonoma F1622 · 33 mm. No. 159 case © Tailai Lihe, for display with this tutorial only. [Full credits](NOTICE.md)*

Watch the gold stripe on the arch and check whether the tire stays on the kerb. Use the [assembly supplement](references/suspension.md) to calculate wheel rate and spot repeated camber or incorrect travel. The fixture needs no car. Vary `--substeps` to reproduce a miss between integer frames. Chapter four also includes a draggable comparison, spring mounting options and a wheel rate calculator.

## Try a surface first

Work in a writable practice copy. Keep private projects and generated files outside the release copy. Run the commands here from this directory. Substitute your Blender executable for `blender`. The scripts were tested in background mode on Blender 5.2.1 LTS. A typical macOS installation uses `/Applications/Blender.app/Contents/MacOS/Blender`. Choose fresh output directory names.

```sh
python3 scripts/photo_evidence.py assets/templates/observations.csv --part wing-chord --part mount-holes
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/normal_lab.py -- --out normal-study --save-lab
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/paint_lab.py -- --out paint-study --save-lab
```

The first command reads a fictional inventory with Python 3.9+ and no extra packages. The next two each build a generic coupon in an empty scene. Omit `--save-lab` for images only. Neither fixture contains car data.

| Automatic normals at the opening | Normals restored from the intact surface |
|---|---|
| ![Bent highlight around opening](assets/lab/automatic.png) | ![Restored reflection on identical geometry](assets/lab/restored.png) |

Only camera fitting and the 16-bit lighting measurements need NumPy and OpenCV in system Python. An existing `cv2` works. For isolation, use the commands below. On Windows replace `.venv/bin/python` with `.venv\Scripts\python.exe`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy opencv-python-headless
.venv/bin/python scripts/fit_camera.py assets/templates/anchors.csv --width 1600 --height 1000 --unit mm --sensor 36 --lens 35 50 70 --check-mm P01 P02 1440 1 --out camera.json
.venv/bin/python scripts/measure_light.py
```

The inventory and calibration fixture are separate fictional examples. Only the lighting measurement reads the three No. 159 PNGs. The fitted matrix is in meters and belongs to one photograph. Review each script's limits and save a copy of your project before use.

## Maintain and package the handbook

Reading and installation require no build. Maintainers can run these commands in a fresh extraction. Rebuild `index.html` and `index.zh-CN.html` from Markdown after chapter edits. This overwrites both generated pages. For a Chinese standalone handbook, add `--zh` to the `--portable` command and choose a different filename. Source lives in `tools/guide.html.in`, `assets/guide/` and the Markdown chapters. Use unused filenames for the standalone edition and ZIP.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Markdown==3.7 beautifulsoup4==4.12.3 numpy opencv-python-headless
.venv/bin/python -B tools/check_examples.py
.venv/bin/python -B tools/build_guide.py
.venv/bin/python -B tools/build_guide.py --check
.venv/bin/python -B tools/release.py --check
.venv/bin/python -B tools/build_guide.py --portable ../vehicle-guide.html
.venv/bin/python -B tools/release.py --zip ../refine-blender-vehicle.zip
```

- Tested with Python 3.11. Run `.venv/bin/python -B tools/check_examples.py --blender blender` to render both fixtures on CPU in a temporary directory and check reflections, mesh protection and three passes. Substitute the full executable path for the final `blender` as needed. Run `.venv/bin/python -B tools/check_examples.py --blender blender --sweep-only` for subframe intersections, strict mode and file protection without rendering.
- The handbook build and packaging require only Markdown and Beautiful Soup. If `cwebp` is available, the portable edition compresses PNGs for reading. For precise measurements use the original 16-bit files in the ZIP.
- The packer reads only listed files and checks `tools/images.sha256`, the local page and licenses. External files, caches and new projects stay out of the ZIP. A hash can flag changed images but cannot verify permissions. Review rights, credits, pixels and metadata before replacing examples and updating the manifest and sources. Check text and templates for personal data before publishing.

## Credits and terms

Workflow by **Tailai Lihe, Refining a vehicle in Blender**. Code, tutorial text, templates and generic coupons use the [MIT license](LICENSE). Retain the copyright and permission notices in copies or substantial portions. The No. 159 images, including embedded copies, may only be displayed with the credited tutorial. See [credits, modifications and image terms](NOTICE.md) for base mesh, environment and circuit sources.

The base [Toyota GR Supra](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca) by Rtag63 / 3dmodels.cars is adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include bodywork, wheels, aero, interior, livery and rig. The package supplies the workflow and approved 2D examples. **It excludes the No. 159 model, project files, original photographs and reconstructable vehicle geometry.**
