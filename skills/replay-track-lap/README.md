# Lap replay · Real to Sim

[简体中文](README.zh-CN.md)

Align onboard footage and telemetry for one lap, then animate an existing car and circuit. Match the front camera before moving to external views. Driving line, wheels, suspension, brake lights, synthesized effects and cameras share a timeline.

[Open the handbook](index.html) · [Watch the fictional exercise](assets/practice.mp4) · [Browse 33 shots](assets/shot-list.csv) · [Skill instructions](SKILL.md)

## Start with 12 seconds

Open `index.html` in a browser. Under “Practice” watch steering, braking and tire contact follow the shots. To reproduce the analysis use this directory and a fresh Python 3.10+ environment. These commands generate fictional input and computed results only. Choose a location without an existing `trial` directory.

```sh
python -m pip install numpy scipy opencv-python-headless
python scripts/demo.py trial --video
python scripts/vision.py trial --video trial/points.avi
python scripts/replay.py trial
python scripts/check.py
```

Inspect 288 mappings in `trial/frame_map.csv`, sample trajectories in `trial/motion.csv` and independent validation errors in `trial/report.json`. The dot AVI is a timing and camera fixture only. If MJPG is unavailable, remove both `--video` options and the AVI path.

Use [chapter 01](references/01-run.md) to generate the Blender project, wheel contact table, front and directed views and synthesized soundtrack. Chapter 09 covers movie output. The included short plays without Blender.

## Use your own onboard data

Put the full `replay-track-lap` directory in a supported personal skills directory. Keep real assets in a separate workspace. Try this prompt.

> Use $replay-track-lap to inspect my front camera, lap log, vehicle and track projects. Identify the fastest valid lap, sensor units and clock offset. Separate measurements from estimates. Make a front-camera clay preview of one ordinary turn and a heavy braking zone. Report independent validation before directing exterior views.

| Stage | Reading order |
| --- | --- |
| Input and space | [01 Setup](references/01-run.md) → [02 Clocks](references/02-time.md) → [03 Path](references/03-path.md) |
| Vehicle and sound | [04 Dynamics](references/04-dynamics.md) → [05 Rig](references/05-rig.md) → [06 Sound](references/06-audio.md) |
| Review and output | [07 Checks](references/07-review.md) → [08 Sonoma](references/08-case.md) → [09 Direction](references/09-director.md) → [10 Porting](references/10-reuse.md) |

The Sonoma chapter includes 39 clay stills and the reasoning behind the shots. Real car models, circuit projects, complete telemetry and original footage are excluded. © 2026 Tailai Lihe. Original code and tutorial use [MIT](LICENSE). See separate [case credits and terms](NOTICE.md).
