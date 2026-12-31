# Build a Race Circuit in Blender

[简体中文](README.zh-CN.md)

**From one onboard lap to a verifiable 3D circuit** · Tailai Lihe · English · 1.0

[Offline illustrated guide](index.html) · [Skill instructions](SKILL.md) · [Your first corner](references/workshop.md) · [Credits and plates](NOTICE.md) · [MIT](LICENSE)

![Blender tracking render of the No. 159 Supra at Sonoma](assets/case/sonoma-color.webp)

Use Laguna Seca, Sonoma Long and Thunderhill East Bypass to learn how to choose a layout, measure the road and restore features after resurfacing. Then use the No. 159 GR Supra to check tire contact, perceived speed and reflections. Render by Tailai Lihe. See [image credits](NOTICE.md) for the base vehicle artist and display terms.

## Choose your starting point

- **Explore the result.** Download, extract and open `index.html`. Drag between clay and color, then bring up onboard views of Sonoma's yellow kerb and cones. The tools include a 12-item reshoot checklist, photo pixel calculator and interactive sections for serrations and boundary crossings. Download both section studies as practice JSON and build them in Blender. Everything works offline. If a hosting service shows raw HTML, open the file locally. Chapters 7, 8, 10 and 11 include switchable node diagrams for asphalt, grass, world lighting and silver paint. You can also read the Markdown chapters below.
- **Work in Codex.** Follow the [skill directory guide](https://developers.openai.com/codex/skills/) to copy the complete `build-blender-circuit` folder into either `~/.agents/skills/` or this project's `.agents/skills/`. Install once. The extracted folder is enough. Existing `$CODEX_HOME/skills/` installations can keep that location. Check that `build-blender-circuit/SKILL.md` is directly inside the skill folder. Start a fresh session with this request.
- **Run a standalone exercise.** From the skill root, build a fictional bend under a fresh `work` directory with the commands below. If working elsewhere, point the script paths back to this package. No special Blender add-on, car asset or private footage is needed.

```text
Use $build-blender-circuit to reconstruct this resurfaced section of my circuit.
Confirm the year, layout, direction and available base model. Use my onboard to list missing photographs.
Start with one representative corner with grade and kerbs. Deliver the reference, clay, matched-light before and after, and a cross section.
Preserve the original project and cameras. Identify measured and estimated dimensions. Wait for my review before expanding to the full lap.
```

```sh
python3 scripts/circuit.py demo --out-dir work/bend
python3 scripts/circuit.py check work/bend
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --source work/bend --out-dir work/bend-v1 --save
```

Expect `clay.png`, `color.png`, `report.json` and a locally generated `study.blend`. Replace `blender` with the executable path if needed. Audit trusted scenes only. Keep exercise output separate from real work. Run the first [scene audit](references/audit.md) command on the saved file.

| Count teeth in clay | Check paint blocks and white lines in color |
|---|---|
| ![Fictional right turn in clay](assets/lab/corner-clay.webp) | ![The same right turn with materials](assets/lab/corner-color.webp) |

**Try the review board first.** Run `python3 scripts/review_board.py assets/review-demo.csv --out work/first-review.html` from the skill root and open the generated page in a browser. Six stations cover three circuits. To use your images follow the [lap review guide](references/review.md).

## Follow the production sequence

| Stage | Question to answer | Chapters |
|---|---|---|
| 01 · Gather evidence | Which branch, which resurfacing year and how many pixels on a distant sign? | [Route and base models](references/route.md) · [Photos and onboard video](references/capture.md) |
| 02 · Register | Can you project road edges back onto aerial imagery or align a frame without GPS? | [Metric registration](references/registration.md) · [Camera pose](references/pose.md) |
| 03 · Build clay | Which side of the line carries the kerb, how high are the teeth and do cone bases cross? | [Corner lab](references/workshop.md) · [Kerbs and runoff](references/curbs.md) |
| 04 · Build surroundings | What is missing in aggregate, rubber, roots, ridges, stands and air? | [Asphalt](references/asphalt.md) · [Hills and grass](references/landscape.md) · [Buildings](references/buildings.md) · [Sky and air](references/air.md) |
| 05 · Shoot a section | What does the paint reflect, do the tires touch and will more samples help? | [Vehicle](references/vehicle.md) · [Cameras and imaging](references/cycles.md) |
| 06 · Review by station | What changed from the same viewpoint and can another machine reproduce it? | [Review board](references/review.md) · [Scene audit](references/audit.md) · [Delivery and publication](references/release.md) |

## Tool dependencies

The scripts target Python 3.10+ and were primarily tested with Python 3.11 and Blender 5.2.1 LTS. Two selected onboard frames are included. Original photos, complete recordings and GPS data stay private. Quote paths containing spaces and use fresh output names.

| Tool | Purpose | Extra dependencies |
|---|---|---|
| [evidence.py](scripts/evidence.py) | Sample by presentation time and count usable photo pixels | None for pixel budgets, Pillow for photos, FFmpeg for local video |
| [fit_grid.py](scripts/fit_grid.py) | Horizontal registration, residuals and forward/inverse transforms | Standard library. Use GIS for geographic projection |
| [solve_camera.py](scripts/solve_camera.py) | Recover 3D camera pose from a calibrated frame | NumPy and OpenCV 4 |
| [circuit.py](scripts/circuit.py) | Connect sections by point ID, build kerbs and check bases | Standard library |
| [corner_lab.py](scripts/corner_lab.py) | Generate an editable corner and Cycles comparisons | Blender Python |
| [road_check.py](scripts/road_check.py) | Recompute the bright-grain fraction on published plates | NumPy and OpenCV |
| [review_board.py](scripts/review_board.py) | Compare reference, clay, previous and revised images around a lap | Standard library and browser |
| [audit_scene.py](scripts/audit_scene.py) | Compare saved roads, cameras and resources | Blender Python |

Install optional imaging dependencies in a virtual environment with `python3 -m pip install Pillow numpy opencv-python-headless`. Skip OpenCV if you already have a working `cv2`. Install FFmpeg locally and set its path with `--ffmpeg` if needed. Scripts keep data local. Copy [shots](assets/templates/shots.csv), [sources](assets/templates/sources.csv), [stations](assets/templates/stations.csv), [sections_by_id](assets/templates/sections_by_id.csv), [renders](assets/templates/renders.csv), [issues](assets/templates/issues.csv) and [review](assets/templates/review.csv) into a private project before filling them in.

## Maintenance and tests

Maintainers can install `python3 -m pip install Markdown==3.7 beautifulsoup4==4.12.3 Pillow`. Follow the [release checklist](references/release.md) and run in a clean directory. The first command rebuilds `index.html` and its Chinese counterpart from reviewed content. The standalone page defaults to English. Add `--zh` to the first command for Chinese. Choose new output names for the optional single page and archive. Keep your personal skill directory out of release builds.

```sh
python3 -B tools/build_guide.py --standalone ../build-blender-circuit.html
python3 -B -m unittest discover -s tests
python3 -B tools/pack.py check --standalone ../build-blender-circuit.html
python3 -B tools/pack.py zip ../build-blender-circuit.zip --standalone ../build-blender-circuit.html
```

## License scope

Original tutorials, scripts, UI, templates and fictional exercise images are under [MIT](LICENSE). **Display and distribute the 48 project plates and embedded copies only with this tutorial.** Retain the [credits and third-party notices](NOTICE.md). The package contains 2 onboard stills, 46 project renders and 7 generic practice renders. It excludes car and circuit models. Measurements and vehicle contact tests serve production and animation review. They cannot substitute for a survey, road design or on-site driving judgment.
