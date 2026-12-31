# Reproduce a render on another machine

[Chinese edition](release.zh-CN.md)

Prepare three separate deliverables before handoff. Keep the production project local, make a private comparison for the owner and publish a guide to the method. Each has its own file boundaries. Save a copy before cleaning up resources and leave the active render file alone.

## Hand off a local project

1. **Keep a baseline.** Use sequential versions or dates to identify changes. Keep models, textures, decals, caches and outputs in separate sibling folders. Include the circuit, layout, reference year, revision and weather in the names. Lock the onboard camera and add a separate one for inspection flights. Run [audit_scene.py with the same arguments](audit.md) before and after validation.
2. **Record what could explain a difference.** List the Blender version, units, coordinate and elevation datums, layout forks, direction, station origin, camera fit, render device, sample limit and adaptive settings, denoising, shutter, Look, exposure, texture version, time mapping, estimated sections and verification frames. Use separate columns for measurements and estimates. Reference the same station numbers in camera navigation, orthoimagery and owner feedback.
3. **Make dependencies portable.** Use File → External Data → Pack Resources where supported, then save again. Copy unpacked files with relative paths. Check linked libraries, UDIMs, image sequences, fonts, scripts, geometry caches, drivers and external color management individually. Check [which resources Blender can pack](https://docs.blender.org/manual/en/3.6/files/blend/packed_data.html) even when the packed icon is visible. Reopen a delivery copy somewhere that cannot access the original media mount. Leave the original directory intact.
4. **Reopen and spot-check.** Render a ground-level view, a backlit bridge and fence, a shot with vehicle reflections, a panorama and a dozen consecutive frames from the section most prone to flicker. Check camera paths, grass roots, rubber direction, white line tapers, missing textures, unexpected magenta and viewport and render visibility. Log failures, coverage gaps and the new accepted version. Select the local render device on the destination machine.
5. **Give readers a way around.** Open on a recognizable driver’s view. Include a fixed orthographic camera with branches, distances and local axes marked. Document the default weather, vegetation hidden in the viewport to save memory and the steps for a test render. Deliver a separate [private comparison page](review.md) so the owner can give feedback without downloading the entire scene every time.

## Make each review decision testable

| Symptom | Evidence and checks | When to stop |
|---|---|---|
| Distant hills sit too far left | Check two stationary buildings, roll and principal point in the same framing. Hide trees to inspect bare terrain. | Landmarks and ridgelines agree from an independent viewpoint. |
| A sawtooth kerb looks like a sticker | Disable textures, look across at ground level and sample actual vertex heights above the supporting surface. | Teeth are countable in raking light and the white line stays intact from above. |
| Rubber deposits look oversized and dirty | Hold exposure and output size fixed. Compare median, quantile spread and residuals at several scales. | Deposits stay put across frames, with no baked-in cars or shadows. |
| Fine grass flickers | Test with time-varying seeds and motion blur disabled separately. Check pixel scale, backlighting and switching distance. | Static and moving views stay stable. Near blades are rooted and distant slopes have depth. |
| A visible barrier is missing from paint reflections | Trace the reflection direction from points on the car and check object culling and visibility. | Highlights move across panels without disappearing abruptly. |
| A second machine renders pink or shifts colors | Check missing dependencies, non-color data, view transforms and light paths. | A fresh process reproduces the baseline spot checks within explainable differences. |

## Stage a clean directory for publication

Select only approved tutorials, generic code, synthetic examples, blank or fictional tables and necessary 2D plates. Check each item against the [source register](../assets/templates/sources.csv). Keep original licenses, modification notes and attribution links. Reference-only base meshes, sign photos and private decals still require permission when embedded in a project. Replace any case images without public display rights with your own examples and update the site, scripts and documentation together.

- Keep the full project root and repository history out of the archive. Exclude models and backups, tables that can reconstruct geometry, GIS data, raw telemetry, private project thumbnails, control points, point clouds, video, full-size photos, unpublished textures, caches, logs and symlinks.
- Inspect EXIF, XMP, ICC profiles, comments and thumbnails. Look for visible plates, faces, addresses, window reflections, serial numbers, location tags and timing overlays. Export only authorized 2D images and reopen them for visual inspection. Removing metadata leaves visible details intact. Scan embedded resources again in web pages, presentations and ZIPs.
- Write an allowlist before packaging. Verify filenames and hashes. Extract the archive into an empty directory, disconnect all private dependencies and test the home page, plates, templates and commands. Match the skill name to its folder and keep `SKILL.md` at that folder’s root. A self-contained review page may include private images from an entire lap. Exclude it from the default public attachments.
- Keep licenses with the source, illustrations and standalone pages. See [credits and image permissions](../NOTICE.md) for this package. Pick attribution and licensing for your own contributions and respect third-party terms. The project owner confirms repository visibility, push destination and publication.

## Maintain this skill

Run the following commands in a practice copy. The last two create and check `work/smoke` there. Package a separate clean copy. Some tests skip when optional imaging dependencies or FFmpeg are missing, so read the summary before release. `tools/check_lab.py` validates only the fictional bend generated with the default settings. Use the audit script for your own circuit.

```sh
python3 -B -m unittest discover -s tests
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --out-dir work/smoke --no-render --save
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python tools/check_lab.py -- work/smoke
```

Edit the Markdown sources and repeat the source review whenever plates change. Maintainers can rebuild the site from these chapters with [build_guide.py](../tools/build_guide.py) and check the release with [pack.py](../tools/pack.py). See the [repository guide](../README.md) for commands and dependencies.

1. Copy the files listed in `FILES` in `tools/release_files.py` into a clean directory. Leave out exercise outputs, personal settings and private images. Exclusion patterns are a secondary check. Extra directories can fail validation even when Git ignores them. Preserve your only working copy.
2. When replacing an image, review visible private details, credit, licensing and permitted display by hand. Update only the corresponding reviewed entries in `tools/plates.sha256`. For example, verify an image with `shasum -a 256 assets/lab/wide.webp`. When adding or removing an image, update the inventory, alt text, plate groups, counts and permissions page together. A digest detects changes but cannot establish display rights.
3. Rebuild the site from a clean directory. Run `python3 -B tools/pack.py check --standalone ../build-blender-circuit.html` to check the directory and single-file versions. Extract the archive into an empty folder and run the unit tests, default bend and sample review board. Open both guides offline, search for a turn number, drag a comparison slider and download a template.
