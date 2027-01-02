# Track Day Real to SIM

<p align="center">
  <strong>Supported by CyberBrain</strong><br><br>
  <a href="https://cyberbrain.us/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="web/cyberbrain-stacked-3-white.png">
      <img src="web/cyberbrain-stacked-3-black.png" width="420" alt="CYBERBRAIN">
    </picture>
  </a>
</p>

Reconstruct a track day in Blender using onboard video and telemetry. Three open-source Skills cover lap replay, vehicle modeling and circuit modeling. Once the lap is in 3D, move the camera down to a wheel or straight above a corner to see the entire line.

**English** · [简体中文](README.zh-CN.md) · [Download ZIP](https://github.com/TailaiLihe/track-day-real-to-sim/archive/refs/heads/main.zip) · [All 24 camera comparisons](docs/gallery.md) · [Install](#install-the-skills) · [Your own data](docs/first-lap.md) · [Credits](NOTICE.md)

To try it offline, extract the ZIP and open [`index.html`](index.html) in your browser. English opens by default. Choose **简体中文** to switch to the Chinese edition. The sample replay runs without private footage or models.

## From the windshield to trackside

**Watch two 7-second comparisons** · [Laguna Seca, VP Bridge to Turn 6](web/motion/vp.mp4) · [Sonoma, the Carousel](web/motion/carousel.mp4)

The top row shows the onboard recording, clay preview and final render. The lower row follows the same lap clock from outside the car, in clay and in color. Both clips are silent. Use the [interactive player](index.html#sync-vp) to pause on the kerb or at the apex, then switch cameras without advancing the frame.

**Laguna Seca · VP Bridge** `44.708 s` Check the bridge opening and the right-hand kerb from the forward camera.

| Onboard | Clay · Onboard | Render · Onboard |
| :--- | :--- | :--- |
| [![Laguna Seca B4 · VP Bridge · Onboard](web/stills/ls-1074-real.webp)](web/stills/ls-1074-real.webp) | [![Laguna Seca B4 · VP Bridge · Clay · Onboard](web/stills/ls-1074-front-clay.webp)](web/stills/ls-1074-front-clay.webp) | [![Laguna Seca B4 · VP Bridge · Render · Onboard](web/stills/ls-1074-front-render.webp)](web/stills/ls-1074-front-render.webp) |

**Same lap, same instant** `44.708 s` Keep the recorded frame and move the virtual camera behind the car. Look at the gap between the right tires and the edge line.

| Onboard | Clay · Rear chase | Render · Rear chase |
| :--- | :--- | :--- |
| [![Laguna Seca B4 · VP Bridge · Onboard](web/stills/ls-1074-real.webp)](web/stills/ls-1074-real.webp) | [![Laguna Seca B4 · VP Bridge · Clay · Rear chase](web/stills/ls-1074-rig-clay.webp)](web/stills/ls-1074-rig-clay.webp) | [![Laguna Seca B4 · VP Bridge · Render · Rear chase](web/stills/ls-1074-rig-render.webp)](web/stills/ls-1074-rig-render.webp) |

**Laguna Seca · T6** `48.375 s` The kerb has disappeared under the hood. A low front camera shows the wheels crossing the painted strip.

| Onboard | Clay · Low front left | Render · Low front left |
| :--- | :--- | :--- |
| [![Laguna Seca T6 · Inside kerb · Onboard](web/stills/ls-1162-real.webp)](web/stills/ls-1162-real.webp) | [![Laguna Seca T6 · Inside kerb · Clay · Low front left](web/stills/ls-1162-rig-clay.webp)](web/stills/ls-1162-rig-clay.webp) | [![Laguna Seca T6 · Inside kerb · Render · Low front left](web/stills/ls-1162-rig-render.webp)](web/stills/ls-1162-rig-render.webp) |

**Sonoma · Carousel** `41.000 s` Look down on the car to see how much room it leaves to the inside kerb.

| Onboard | Clay · High chase | Render · High chase |
| :--- | :--- | :--- |
| [![Sonoma T6 · Carousel apex · Onboard](web/stills/so-0985-real.webp)](web/stills/so-0985-real.webp) | [![Sonoma T6 · Carousel apex · Clay · High chase](web/stills/so-0985-rig-clay.webp)](web/stills/so-0985-rig-clay.webp) | [![Sonoma T6 · Carousel apex · Render · High chase](web/stills/so-0985-rig-render.webp)](web/stills/so-0985-rig-render.webp) |

**Sonoma · Carousel** `42.417 s` Watch the corner exit from behind. Use the rear wing and the track edge as references.

| Onboard | Clay · Low chase | Render · Low chase |
| :--- | :--- | :--- |
| [![Sonoma T6 · Carousel exit · Onboard](web/stills/so-1019-real.webp)](web/stills/so-1019-real.webp) | [![Sonoma T6 · Carousel exit · Clay · Low chase](web/stills/so-1019-rig-clay.webp)](web/stills/so-1019-rig-clay.webp) | [![Sonoma T6 · Carousel exit · Render · Low chase](web/stills/so-1019-rig-render.webp)](web/stills/so-1019-rig-render.webp) |

**[See all 24 comparisons →](docs/gallery.md)** including an overhead view of the Corkscrew, a wheel-level shot at T2 and a long-lens pan at T10. All exterior views are virtual. The recorded still is the nearest onboard frame to the replay time. Body attitude and tire contact include estimates. Case images © 2026 Tailai Lihe. [Credits and usage](NOTICE.md).

## Explore offline

Extract the repository and open [`index.html`](index.html). GitHub displays HTML source in the file browser. Read the [static gallery](docs/gallery.md) there or use a local copy or GitHub Pages for the interactive features.

- Browse [18 moments](index.html#gallery) across two tracks. Six let you change the virtual angle without changing time. Click any image to enlarge it. Press `1`, `2`, or `3` for the recorded frame, clay or render. Use the arrow keys for other shots and `Esc` to close.
- Drag the divider to [compare the forward cameras](index.html#ls-1074-front) or inspect [four more clay and material studies](index.html#passes). Arrow keys adjust a focused slider.
- Scrub the [12-second fictional replay](index.html#practice) to inspect steering, yaw, gear changes and synthesized sound. [Download the movie](skills/replay-track-lap/assets/practice.mp4) or [inspect the 50 Hz controls](skills/replay-track-lap/assets/practice-signals.csv).
- Open the [replay handbook](skills/replay-track-lap/index.html) for a Sonoma example with 33 shots and 39 clay stills. The hands-on lab uses separate fictional geometry and signals.

## Choose a workflow

If you already have a car and circuit, start with replay. Otherwise, build the two models separately and agree on units, axes, wheel centers and contact surfaces before combining them. Each folder is a self-contained Codex skill with scripts, references and an interactive handbook in both languages. The scripts also run without Codex.

| Skill | Inputs | Purpose |
| --- | --- | --- |
| [Replay a lap](skills/replay-track-lap/README.md) · [Skill](skills/replay-track-lap/SKILL.md) | Onboard footage, telemetry, rigged vehicle and drivable surfaces | Synchronize clocks, estimate a trajectory, check independent landmarks, animate wheels and body, mix sound and direct cameras. |
| [Build a car](skills/refine-blender-vehicle/README.md) · [Skill](skills/refine-blender-vehicle/SKILL.md) | Photos, dimensions and your own or a licensed base mesh | Fit cameras, refine geometry and materials, check suspension clearance and compare passes. |
| [Build a circuit](skills/build-blender-circuit/README.md) · [Skill](skills/build-blender-circuit/SKILL.md) | Dated track references, footage, elevation and aerial imagery where available | Match the layout, build road sections and kerbs, refine the surroundings and review paired views. |

Use your own licensed assets for a real lap. Calibrate the camera, survey known dimensions and verify signal conventions before rendering. Regions outside the camera view require additional references or estimates. Countersteering is a useful review cue, but it cannot establish a measured slip angle on its own.

## Install the Skills

Run from the project root with Python 3.10+. The first command previews file copies. The second installs all three in `~/.agents/skills/`. Existing skill directories are never replaced.

```sh
python3 tools/install.py
python3 tools/install.py --apply
```

Select just one by adding `--only replay-track-lap`. Specify a different destination with `--dest PATH`. To install manually, copy the desired subdirectories of `skills/` intact to your personal Skills directory or to `.agents/skills/` in a separate project. Keep each `SKILL.md` at the top of its skill folder with the scripts, references and assets beside it. Each installed skill uses English by default. The `SKILL.zh-CN.md` files are the translated instructions. You can request Chinese in a prompt.

To install just the replay skill in the standard location, use this command instead of the all-skills install.

```sh
python3 tools/install.py --only replay-track-lap --dest ~/.agents/skills --apply
```

Open a new Codex session and start with the task you need.

> Use $replay-track-lap to inspect my onboard video, telemetry, vehicle and circuit. Identify valid laps and verify the timing, units and axes. Show two short aligned clay previews with independent validation errors before creating the full replay.

> Use $refine-blender-vehicle to check my base car against my photos and measurements. Verify wheelbase, ride height, tire clearance and suspension travel. Preserve the source and refine a copy.

> Use $build-blender-circuit to verify the layout and paving year. Start with one turn. Match the driver’s camera, road grade and kerb profile. Deliver matched clay and color views before extending to the full circuit.

## Run the offline exercises

### Python only

These fixtures use fictional geometry, signals and sounds. Initial dependency installation may need a network connection. No account, private model, cloud renderer or additional footage is needed to run the fixtures.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/try_demo.py --out ../track-day-demo
```

On Windows, run these commands in PowerShell.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools\try_demo.py --out ..\track-day-demo
```

The demo checks vehicle photo selection, camera fit and lighting, builds road sections for a fictional bend and solves a 12-second trajectory from synthetic image points and telemetry. Inspect `lap/frame_map.csv` (288 frame mappings) and `lap/report.json` (independent holdout errors). The AVI is a calibration pattern. If MJPG is unavailable, add `--no-video` to use synthetic point pairs directly.

### Add Blender

To include Blender, run the following in the same environment. Replace the last `blender` with the executable path if necessary. Choose a fresh directory outside the repository for every run.

```sh
.venv/bin/python tools/try_demo.py --out ../track-day-3d --blender blender
```

- `corner/study.blend` is a standalone bend study. Compare `clay.png`, `color.png` and the cross-section check from the same viewpoint.
- `lap/replay.blend` contains the simplified car, road and contact test. `lap/front.blend` and `lap/director.blend` share that motion for the onboard and seven-shot edits.
- `lap/audio/mix.wav` contains the synthesized stereo mix from the cameras’ listening positions. `lap/lesson/` contains the controls and seven audio examples.

The exercises use separate scenes and coordinates. To combine animation and sound into a movie, see [camera and export instructions](skills/replay-track-lap/references/09-director.md). For a real project, follow the [first lap guide](docs/first-lap.md).

## Distribution

Run `python3 tools/release.py` to verify the reviewed file list in [MANIFEST.sha256](MANIFEST.sha256) and the embedded lab downloads. See the [contributor notes](CONTRIBUTING.md) and [Pages instructions](docs/publishing.md).

Original code, tutorial text and fictional exercises are [MIT licensed](LICENSE) © 2026 Tailai Lihe. **Case images and the two synchronized clips are separately licensed for display and redistribution with these tutorials only.** Preserve [credits and third-party notices](NOTICE.md). The real vehicle and circuit models, full recorded trajectories, original session data and raw footage are not included.
