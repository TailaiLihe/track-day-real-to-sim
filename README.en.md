# Track Day Real to SIM

Reconstruct a track day in Blender using onboard video and telemetry. Three open-source Skills cover lap replay, vehicle modeling and circuit modeling. Once the lap is in 3D, move the camera down to a wheel or straight above a corner to see the entire line.

**[中文](README.md)** · [All 24 camera comparisons](docs/gallery.en.md) · [Install](#install-the-skills) · [Your own data](docs/first-lap.md) · [Credits](NOTICE.md)

## From the windshield to trackside

**Watch two 7-second comparisons** · [Laguna Seca, VP Bridge to Turn 6](web/motion/vp.mp4) · [Sonoma, the Carousel](web/motion/carousel.mp4)

The top row shows the onboard recording, clay preview and final render. The lower row follows the same lap clock from outside the car, in clay and in color. Both clips are silent. Use the [interactive player](index.html#sync-vp) to pause on the curb or at the apex, then switch cameras without advancing the frame.

**Laguna Seca · VP Bridge**　`44.708 s`　Check the bridge opening and the right-hand curb from the forward camera.

| Onboard | Clay · Onboard | Render · Onboard |
| :--- | :--- | :--- |
| [![Laguna Seca B4 · VP Bridge · Onboard](web/stills/ls-1074-real.webp)](web/stills/ls-1074-real.webp) | [![Laguna Seca B4 · VP Bridge · Clay · Onboard](web/stills/ls-1074-front-clay.webp)](web/stills/ls-1074-front-clay.webp) | [![Laguna Seca B4 · VP Bridge · Render · Onboard](web/stills/ls-1074-front-render.webp)](web/stills/ls-1074-front-render.webp) |

**Same lap, same instant**　`44.708 s`　Keep the recorded frame and move the virtual camera behind the car. Look at the gap between the right tires and the edge line.

| Onboard | Clay · Rear chase | Render · Rear chase |
| :--- | :--- | :--- |
| [![Laguna Seca B4 · VP Bridge · Onboard](web/stills/ls-1074-real.webp)](web/stills/ls-1074-real.webp) | [![Laguna Seca B4 · VP Bridge · Clay · Rear chase](web/stills/ls-1074-rig-clay.webp)](web/stills/ls-1074-rig-clay.webp) | [![Laguna Seca B4 · VP Bridge · Render · Rear chase](web/stills/ls-1074-rig-render.webp)](web/stills/ls-1074-rig-render.webp) |

**Laguna Seca · T6**　`48.375 s`　The curb has disappeared under the hood. A low front camera shows the wheels crossing the painted strip.

| Onboard | Clay · Low front left | Render · Low front left |
| :--- | :--- | :--- |
| [![Laguna Seca T6 · Inside curb · Onboard](web/stills/ls-1162-real.webp)](web/stills/ls-1162-real.webp) | [![Laguna Seca T6 · Inside curb · Clay · Low front left](web/stills/ls-1162-rig-clay.webp)](web/stills/ls-1162-rig-clay.webp) | [![Laguna Seca T6 · Inside curb · Render · Low front left](web/stills/ls-1162-rig-render.webp)](web/stills/ls-1162-rig-render.webp) |

**Sonoma · Carousel**　`41.000 s`　Look down on the car to see how much room it leaves to the inside curb.

| Onboard | Clay · High chase | Render · High chase |
| :--- | :--- | :--- |
| [![Sonoma T6 · Carousel apex · Onboard](web/stills/so-0985-real.webp)](web/stills/so-0985-real.webp) | [![Sonoma T6 · Carousel apex · Clay · High chase](web/stills/so-0985-rig-clay.webp)](web/stills/so-0985-rig-clay.webp) | [![Sonoma T6 · Carousel apex · Render · High chase](web/stills/so-0985-rig-render.webp)](web/stills/so-0985-rig-render.webp) |

**Sonoma · Carousel**　`42.417 s`　Watch the corner exit from behind. Use the rear wing and the track edge as references.

| Onboard | Clay · Low chase | Render · Low chase |
| :--- | :--- | :--- |
| [![Sonoma T6 · Carousel exit · Onboard](web/stills/so-1019-real.webp)](web/stills/so-1019-real.webp) | [![Sonoma T6 · Carousel exit · Clay · Low chase](web/stills/so-1019-rig-clay.webp)](web/stills/so-1019-rig-clay.webp) | [![Sonoma T6 · Carousel exit · Render · Low chase](web/stills/so-1019-rig-render.webp)](web/stills/so-1019-rig-render.webp) |

**[See all 24 comparisons →](docs/gallery.en.md)** including an overhead view of the Corkscrew, a wheel-level shot at T2 and a long-lens pan at T10. All exterior views are virtual. The recorded still is the nearest onboard frame to the replay time. Body attitude and tire contact include estimates. Case images © 2026 Tailai Lihe. [Credits and usage](NOTICE.md).

## Explore offline

Extract the repository and open [`index.html`](index.html). GitHub displays HTML source in the file browser. Read the [static gallery](docs/gallery.en.md) there or use a local copy or GitHub Pages for the interactive features.

- Browse [18 moments](index.html#gallery) across two tracks. Six let you change the virtual angle without changing time. Click any image to enlarge it. Press `1`, `2`, or `3` for the recorded frame, clay or render. Use the arrow keys for other shots and `Esc` to close.
- Drag the divider to [compare the forward cameras](index.html#ls-1074-front) or inspect [four more clay and material studies](index.html#passes). Arrow keys adjust a focused slider.
- Scrub the [12-second fictional replay](index.html#practice) to inspect steering, yaw, gear changes and synthesized sound. [Download the movie](skills/replay-track-lap/assets/practice.mp4) or [inspect the 50 Hz controls](skills/replay-track-lap/assets/practice-signals.csv).

## Choose a workflow

Each directory is a self-contained Codex Skill with scripts, references and an interactive Chinese-language handbook. You can also run the scripts directly.

| Skill | Inputs | Purpose |
| --- | --- | --- |
| [replay-track-lap](skills/replay-track-lap/SKILL.md) | Onboard footage, telemetry, rigged vehicle and driveable surfaces | Synchronize clocks, estimate a trajectory, check independent landmarks, animate wheels and body, mix sound and direct cameras. |
| [refine-blender-vehicle](skills/refine-blender-vehicle/SKILL.md) | Photos, dimensions and your own or a licensed base mesh | Fit cameras, refine geometry and materials, check suspension clearance and compare passes. |
| [build-blender-circuit](skills/build-blender-circuit/SKILL.md) | Dated track references, footage, elevation and aerial imagery where available | Match the layout, build road sections and curbs, refine the surroundings and review paired views. |

Use your own licensed assets for a real lap. Calibrate the camera, survey known dimensions and verify signal conventions before rendering. Regions outside the camera view require additional references or estimates. Countersteering is a useful review cue, but it cannot establish a measured slip angle on its own.

## Install the Skills

Run from the project root with Python 3.10+. The first command previews file copies. The second installs all three in `~/.agents/skills/`. Existing skill directories are never replaced.

```sh
python3 tools/install.py
python3 tools/install.py --apply
```

Select just one by adding `--only replay-track-lap`. Specify a different destination with `--dest PATH`. To install manually, copy the desired subdirectories of `skills/` intact to your personal Skills directory or to `.agents/skills/` in a separate project. Start a new session and try the following request.

> Use $replay-track-lap to inspect my onboard video, telemetry, vehicle and circuit. Identify valid laps and verify the timing, units and axes. Show two short aligned clay previews with independent validation errors before creating the full replay.

## Run the offline exercises

These fixtures use fictional geometry, signals and sounds. Initial dependency installation may need a network connection. No account, private model, cloud renderer or additional footage is needed to run the fixtures.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/try_demo.py --out ../track-day-demo
```

On Windows use `py -3 -m venv .venv` and `.venv\Scripts\python.exe`. Inspect `lap/frame_map.csv` (288 frame mappings) and `lap/report.json` (independent holdout errors). The AVI is a calibration pattern. If MJPG is unavailable, add `--no-video` to use synthetic point pairs directly.

To include Blender, run the following in the same environment. Replace the last `blender` with the executable path if necessary. Choose a fresh directory outside the repository for every run.

```sh
.venv/bin/python tools/try_demo.py --out ../track-day-3d --blender blender
```

Open `corner/study.blend` for the separate circuit lab. The replay lives in `lap/replay.blend`, with `lap/front.blend` for the forward camera, `lap/director.blend` for the seven-shot edit, and `lap/audio/mix.wav` for the synchronized stereo mix. The exercises do not automatically assemble a real track or encode a new movie. See [camera and export instructions](skills/replay-track-lap/references/09-director.md) and [how to connect your own assets](docs/first-lap.md).

## Distribution

Run `python3 tools/release.py` to verify the reviewed file list and the embedded lab download. See the [contributor notes](CONTRIBUTING.md) and [Pages instructions](docs/publishing.md).

Original code, tutorial text and fictional exercises are [MIT licensed](LICENSE) © 2026 Tailai Lihe. **Case images and the two synchronized clips are separately licensed for display and redistribution with these tutorials only.** Preserve [credits and third-party notices](NOTICE.md). The real vehicle and circuit models, full recorded trajectories, original session data and raw footage are not included.
