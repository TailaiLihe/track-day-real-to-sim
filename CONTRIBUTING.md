# Contributing

[简体中文](CONTRIBUTING.zh-CN.md) · [Project overview](README.md) · [Publishing](docs/publishing.md) · [Credits](NOTICE.md)

We welcome new data adapters, reproducible experiments and corrections. Reproduce the issue with a bundled fictional exercise first. Include OS, Python and Blender versions, the shortest command that reproduces the issue, what you expected and what happened. When illustrating a problem, use fictional inputs that reproduce the same behavior whenever possible.

Keep private scenes, driving logs, personal paths, credentials and unlicensed photos or models out of submissions. Before adding a teaching image, record its author, source, license, modifications and permitted display scope. Preserve the terms on existing case images. New original code and tutorials follow the [MIT license](LICENSE).

## Local validation

Start at the repository root, preferably in a separate Python 3.11 environment. Use its `python` after installing dependencies. The packages in `requirements-dev.txt` also support document builds and video timing checks. Keep an existing working `cv2` if available. Use only one OpenCV distribution per environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python tools/release.py
python tools/build_demo_data.py --check
python tools/try_demo.py --out ../test-python
python tools/try_demo.py --out ../test-blender --blender blender
```

The last command runs the slower, full Blender check. Replace the last argument with your executable path if needed. Choose a new output directory outside the repository. List any checks you skipped in the submission. On Windows, run `.\.venv\Scripts\python.exe` directly from PowerShell.

For smaller checks, work in the corresponding skill directory.

| Directory | Commands | Coverage |
| --- | --- | --- |
| `skills/build-blender-circuit` | `python -B -m unittest discover -s tests -v` and `python -B tools/pack.py check` | Roads, cameras, review and release boundaries. The video test requires FFmpeg and skips if unavailable. |
| `skills/refine-blender-vehicle` | `python -B tools/check_examples.py --blender blender` and `python -B tools/release.py --check` | Cameras, reflections, protected meshes and subframe interference in temporary scenes. |
| `skills/replay-track-lap` | `python -B scripts/check.py` | Fictional telemetry, visual clock and isolation of held-out points. Pass an existing exercise directory to check the mix. |
| Repository root | `python -B -m unittest discover -s tests -v` | Installation preview, name collisions, tamper detection, exercise timeline, embedded source and language parity. |

## Editing guides and exercises

Edit the Markdown, templates and scripts in each folder. Generated handbook HTML is rebuilt from those sources. Choose the relevant build commands below.

```sh
python -B skills/replay-track-lap/scripts/build_guide.py
python -B skills/refine-blender-vehicle/tools/build_guide.py
python -B skills/build-blender-circuit/tools/build_guide.py
python -B tools/build_demo_data.py
python -B tools/build_gallery.py
python -B tools/build_docs.py
```

After changing top-level or docs text, run the last command to update both languages and the legacy English links. Use `--check` to detect stale pages. English is the default. Keep each `.zh-CN` counterpart in sync with its English source.

Changes to replay scripts require a new embedded exercise ZIP in both handbooks. If you change frame rate, motion or camera timing, update the movie, control table, stems, captions, home page event frames and tests. Check control values, event frames, track duration and peaks first. Floating-point calculations and video encoding can vary by version.

The language tests check matching chapter outlines, figure paths, HTML anchors, camera timing, audio cues and CSV schemas. Keep English at the original paths and use `.zh-CN` before the extension for a translation. Keep runtime identifiers and filenames shared. The default `SKILL.md` and `agents/openai.yaml` in each skill are English. The Chinese files sit alongside them, so an installation registers each skill once.

## Maintaining the gallery

Edit camera, lens and bilingual captions in [`web/shots.json`](web/shots.json). Run `python -B tools/build_gallery.py` followed by `python -B tools/build_docs.py`. Both accept `--check`. The gallery builder replaces only the content between the `gallery:start` and `gallery:end` markers on both home pages and regenerates the Markdown galleries. Review featured shots and counts on the home pages and in both READMEs too.

Each record represents one moment on one track. The circuit codes are `ls` and `so`. Four-digit frame numbers start at 1. Each moment uses one `-real.webp` onboard still with a `-front-clay.webp` and `-front-render.webp` pair, a `-rig-clay.webp` and `-rig-render.webp` pair, or both. Each pair can appear once. Camera groups are `front`, `air`, `chase`, `pan`, `close` and `head`. Verify the onboard clock and virtual frame number before checking that the clay pass and final render share a camera. Keep original aspect ratios and visible differences. Label every simulated image accurately.

Place approved public stills in `web/stills/`. Strip location and other metadata, review each image for privacy and rights, and maintain the [credits](NOTICE.md) and manifest. Keep raw recordings, logs and models out of this directory.

The synchronized comparisons use `web/motion/vp.mp4` and `web/motion/carousel.mp4`. Keep these licensed teaching composites separate from raw single-camera footage. Each has one H.264 video stream, 1920 × 720 at 24 fps for 168 frames or 7 seconds, without audio or location metadata. Each panel is 640 × 320. The top row begins at (0, 40), (640, 40) and (1280, 40) for the recording, clay and render respectively. The exterior clay and render panels start at (640, 400) and (1280, 400). The player in `web/sync.js` crops three panels from one frame. Switching angles must preserve both the recording and frame number. When editing clips, check first frames, cuts, pause points, credits, the video allowlist and tests. Install the development dependencies and run the root tests to decode every frame of both composites.

Open the root `index.html` and its Chinese counterpart at mobile and desktop widths. Test track and camera filters, angle switches, enlargement, wipes, the four material comparisons, clips, five events, prompt copying, navigation, language links and all three handbooks. The home page stills should remain accessible offline or with JavaScript disabled.

## File manifest

`MANIFEST.sha256` defines what ships. Each row contains a lowercase hexadecimal SHA-256 digest, two spaces and a relative path. The manifest excludes itself. Update it with the reviewed files before submitting.

1. Read source changes and generated diffs. Verify image sources, metadata, privacy and embedded resources.
2. Review each new file before adding its digest and relative path manually. Use forward slashes. Remove entries for deleted files and check that no unrelated files are staged.
3. Run `python tools/release.py --refresh` from the root to rehash only listed files. Then run `python tools/release.py`. Review the content independently of its digest.
4. If vehicle or circuit figures change, verify their individual asset lists against the [vehicle guide](skills/refine-blender-vehicle/README.md) or [circuit guide](skills/build-blender-circuit/README.md).

Include reproduction steps, checks performed and known limitations in your contribution.
