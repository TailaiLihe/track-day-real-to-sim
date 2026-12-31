# 07 · Verify the replay before directing the film

[Chinese edition](07-review.zh-CN.md)

## Decide what can change

Before viewing a render, ask one person to annotate real landmarks and times and another to review them. Working alone, freeze the annotations before opening model projections. Reserve contiguous windows for training, tuning and a final holdout. Adjacent frames of the same edge belong in the same split. With limited data report cross-validation and sample counts. Any point used to adjust the line becomes tuning data and loses its blind-test status.

Review in three passes. Check clocks, orientation, landmarks and model scale first. Then compare a matched clay camera and four wheel contacts. Finally review cuts, listening positions, color, materials and motion blur. If an earlier pass fails, return to that step. Keep the error visible until resolved.

## Clay comparison

1. Substitute lightweight vehicle and road proxies for render meshes. Preserve origin, wheelbase, clearance, kerb profiles, bridges and walls. Use dark gray pavement, muted kerbs, a white body and dark glass and tires. Keep the brake lamps red. Add an asymmetric rim mark to check spin. Disable motion blur, depth of field and artificial camera shake for comparisons.
2. Parent the virtual front camera to Sprung. Calibrate focal length, principal point, crop, distortion, mounting position, pitch and roll. Render with and without the hood. The first view verifies framing and the second exposes road edges for measurement. If the action camera has electronic stabilization, put mount correction on a separate layer to preserve physical body motion.
3. Compute `t=(frame−1)/fps` for each output frame. Find the decoded source frame with PTS nearest `a·t+b`. Save its frame number, actual PTS and offset. Compare the recording and corrected clay at the same t. For diagnostics add raw XY in a third column with the same camera attitude, calibration, vertical logic and viewport. Count frames that fall outside the model as failures and keep them in the denominator.
4. Overlay marks at a common resolution on the first two views. Inspect every 2–3 seconds and at least half a second on either side of turn-in, closest wall approach, shifts, kerb strikes, countersteer and brake onset and release. Step through near edges, distant landmarks, horizon and hood. Use a single master clock in the viewer or assemble one synchronized comparison video offline to avoid player drift.
5. When a discrepancy stands out, identify which evidence disagrees. If a near barrier looks too far away while a distant tower aligns, remeasure the wall base, lateral camera offset, road width and vehicle position. If both sides fan out, check focal length first. For a boundary changed by resurfacing, update the road proxy and its version before recalculating contact and sound.

![Front-camera clay at the start. Compare the right wall base and near white line with the distant tower. If only the near field is off, check lateral position and mount offset first.](../assets/stills/onboard-start.jpg)

In the [offline guide's visual exercise](../index.html#study), select a wall base, tire or splitter to see what each of three views can verify.

### Export clay from a color project

**Choose the question first.** Use Workbench for cuts, occlusion, spokes, wheel direction and body motion. Use low-sample Cycles for brake lamp emission, ground shadows and contact. Both images below are F0096 at 3.958 seconds with identical resolution, camera and vehicle position. The engines light scenes differently. Measure clearance from geometry.

![Workbench F0096. Viewport material colors show the body silhouette, tires and tail lamp state.](../assets/render/workbench.jpg)

![Cycles F0096 with four samples. Depth of field and motion blur are off. The original emission nodes drive the lamps.](../assets/render/cycles.jpg)

Run this after building the director cameras in Chapter 01. `clay.py` saves a new file and leaves the source untouched. `--inventory` produces a local list of objects and materials. Use the [supplied color map](../assets/clay-map.json) for the exercise. Adapt it for your project first.

```sh
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/clay.py -- --inventory trial/meshes.json
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/clay.py -- --map assets/clay-map.json --out trial/clay-fast.blend --workbench
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/clay.py -- --map assets/clay-map.json --out trial/clay-cycles.blend --samples 4
blender -b --factory-startup --disable-autoexec trial/clay-fast.blend -f 72,96,157,176
blender -b --factory-startup --disable-autoexec trial/clay-cycles.blend -f 72,96,157,176
```

Files go to `trial/proof_clay-fast` and `trial/proof_clay-cycles`. Lamps are dark at F0072 and bright at F0096. Check steering at F0157 and contact at F0176. Substitute `front.blend` for a front-camera clay render. Retain the original resolution and projection. Point the comparison tool below at the corresponding proof directory.

**Use your own assets.** Find the actual material and object names in the inventory. Edit a local JSON file as shown below. Remove absent names, save it privately and update the `--map` path. Common colors are `clay`, `grey`, `road`, `rubber`, `trim`, `glass`, `land`, `red` and `white`. Use `keep` to preserve a material.

```json
{
  "default": "grey",
  "materials": {
    "BodyPaint": "clay",
    "TireSidewall": "rubber",
    "Tarmac": "road",
    "CurbRed": "red",
    "CurbWhite": "white",
    "BrakeEmission": "keep"
  },
  "objects": {"WingBlade": "clay", "Windshield": "keep"}
}
```

- Object names take precedence over material names, followed by the default color. When lamps and body share an object, map only their materials so the lamps remain visible. Inspect the matching `.slots.csv`. The script handles local Mesh objects enabled for rendering in the current scene and skips non-meshes. Resolve linked libraries, collection instances and Geometry Nodes material overrides first. Alpha-cut fences and foliage can obscure the scene with opaque replacements. Simplify them or keep their materials in Cycles.
- A single textured slot for red and white stripes conceals the individual colors from the mapper. Keep the slot or assign two materials by segment first. A single global override erases the distinction between kerbs, tires and lights.
- `glass` is opaque and dark. For a transparent windshield ahead of a camera, try `keep` in Cycles or hide a separate glass mesh in the preview copy. Workbench reads viewport colors. To see animated emission changes, also key the material's `diffuse_color` with matching stepped keys as in the example.
- Both copies disable depth of field, motion blur, compositing, the sequencer and border renders. Camera, frame rate and geometry stay intact. Return to the director project to test blur. Recheck scenes with existing shutter or camera drivers after saving. Workbench needs a working graphics context. Use Cycles on a machine without a graphics backend.
- **Clay copies still contain the full models.** Preview materials offer no anonymization. Keep `.blend`, `meshes.json` and `.slots.csv` private. Select individual stills for release and check their metadata.

### Generate image pairs

Build `front.blend` in [Chapter 01](01-run.md). The PNGs must match the decoded video's dimensions, distortion and crop. The command below picks eight times and writes to a new directory. The original appears on the left and the virtual camera on the right. `pairs.csv` records both sources. In the exercise only calibration frames contain dots on the left. All others have a dark background. Expect 12 white dots at F0006. The exercise checks frame mapping and projection. Judge visual agreement with your own matching footage.

```sh
blender -b --factory-startup --disable-autoexec trial/front.blend -o "//front_frames/frame_####" -F PNG -f 1,6,72,157,158,177,231,288
python scripts/pair.py trial trial/points.avi trial/front_frames trial/pairs --frames 1 6 72 157 158 177 231 288 --max-error-ms 17
```

For a real car, render the full lap and remove `--frames`. The script advances in display order to each source frame and checks index, time and dimensions. The roughly 17 ms threshold applies to this 30 fps exercise. Choose your own for irregular sampling or exposure offsets. OpenCV reads frames by number by default. For recordings use the strict check below. Install `av` and add `--verify-pts` to decode from the beginning through the last selection and check every presentation time against `pts.csv` to within one microsecond, including skipped frames. Repeated selections reuse the same image. For another video stream add `--stream N` with the same N as `source_pts.py`. Decoding applies no automatic rotation or lens correction. Normalize any rotation flags before calibration. Two different clips with identical timing can both pass. Keep a source checksum and check landmarks visually. Only a complete pass writes `pairs.csv`. Ensure sufficient disk space. Never silently fill gaps in real footage.

```sh
blender -b --factory-startup --disable-autoexec work/front.blend -o "//front_frames/frame_####" -F PNG -a
python -m pip install av
python scripts/pair.py work onboard.mp4 work/front_frames work/pairs --verify-pts
ffmpeg -n -framerate 24 -start_number 1 -i work/pairs/pair_%04d.png -an -c:v libx264 -crf 19 -pix_fmt yuv420p work/private-review.mp4
```

This example assumes 24 fps. For other projects use the fps in `replay.json`. The full-sequence encoding command above needs consecutively numbered frames. Keep the comparison directory private because it includes recorded images.

## Scoring and regression checks

| Check | Measure | Inspect first on failure |
|---|---|---|
| Clock | Signed holdout errors in ms, median absolute error, absolute P95, maximum and trend | Offset, linear drift, cuts, independent audio and video starts |
| Landmarks | Distances to visible segments of the same class and frame, aggregated by point then frame, with degenerate frames listed | Resolution, look-alike features, occlusion, projection distortion |
| Position | Euclidean XY, along-track and lateral errors for raw and fitted paths against independent anchors | Origin, lever arm, reference point, map registration |
| Speed | Residual of 3D finite-difference speed against calibrated vehicle speed on straights, in corners and during possible slip | Tire diameter, repeated scaling, spline overfit |
| Attitude | Integrated yaw against fixed scenery flow, angle extrema and times | Signs, sensor latency, road banking, double counting |
| Contact | Per-wheel height jumps, kerb overlap, class, penetration and minimum wall gap | Boundaries, stacked roads, mesh scale, missed point contacts |
| Action | Plot steering wheel, road wheel angle, yaw, throttle and wheel-speed difference together around corrections | Angle units, steering ratio, reversal, false slip triggers |
| Audio | Delay between trigger and audible onset by stem, peak, 50 ms RMS and tail duration | Sample times, envelopes, duplicated axle events, encoder delay |

Set resolution and tolerances in advance, using repeated annotation scatter when available. A possible target is one source frame for reliable sync pulses. List idle or noisy events separately. Set spatial thresholds from measurement uncertainty. If the estimated wheel-path error exceeds tire width, the path alone cannot establish full-width contact. Report coverage and failed intervals. Keep pixels, meters, angles and levels separate. Without holdout anchors, `null` means unknown.

Change one parameter group per run on identical inputs. Save baseline, candidate and difference images. Compare the same windows with video constraints, attitude residuals, kerbs and camera shake disabled one at a time. Align raw and filtered traces to check spikes. Flag results that hold only over a narrow range of settings.

## Move from onboard to multiple cameras

Build and check the cameras in [Chapter 09](09-director.md). A planning sheet can use `id,t_in,t_out,camera,target,lens,listener,motive` with adjoining boundaries. If a shot must start no earlier than an event, use `ceil(t·fps)` plus one for the frame boundary. Subtract adjacent cut frames for duration. For nearest-frame cuts use round consistently across the timeline. Read the integer in/out values from the supplied shot list for actual cuts. A cut changes the camera and listener while the vehicle and audio timeline continue.

- For a sweeping turn, use a fixed near-vertical overhead view to show the arc and lateral movement. Include entry and exit. Keep the view independent of momentary heading and check scale against car length.
- For countersteer, establish an external reference first. A low chase along the smoothed travel direction shows how the tail moves relative to the road. A fender insert should include front wheel, fender and moving ground. Attach it to the sprung layer so the steering wheel assembly can rotate in frame. Include normal wheel direction before the correction and a stable recovery. Check that blur preserves the peak.
- Use a rear three-quarter view to connect brake lights and nose dive. Use a low side angle to show tire width on the kerb. Smooth the chase target and camera position independently. Keep the vehicle's world coordinates free of a second low-pass filter.
- Export distance and pan from the camera. Check wall crossings, near clipping, focus and obstructions at tunnels and crests. Provide motion samples on either side of a cut for each camera independently to avoid long blur streaks between viewpoints. Verify steering at subframes with fast wheel rotation. Spokes reversing in one frame may be temporal aliasing.

## Optional export

For the fictional example in Chapter 01, inspect the lamps at frames 81, 82, 118 and 119 before rendering all 288 frames. The demo defaults to 1280×720 at 24 fps and four Cycles samples. It contains only a block car, dashed guides and test pads. Choose final quality separately. These commands require local Blender and, for assembly, FFmpeg with the relevant encoders. Keep earlier deliverables intact.

```sh
mkdir -p trial/stills trial/frames
blender -b --factory-startup --disable-autoexec trial/replay.blend -o "//stills/frame_####" -F PNG -f 81,82,118,119
blender -b --factory-startup --disable-autoexec trial/replay.blend -o "//frames/frame_####" -F PNG -a
ffmpeg -n -framerate 24 -start_number 1 -i trial/frames/frame_%04d.png -i trial/audio/mix.wav -map 0:v:0 -map 1:a:0 -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart trial/review.mp4
ffprobe -v error -count_frames -show_entries stream=codec_type,start_time,duration,nb_read_frames,avg_frame_rate,sample_rate -of json trial/review.mp4
```

With PyAV installed, decode frame by frame using the command below. For silent comparisons add `--silent` and set width and height to the actual dimensions. This check also works without `ffprobe`.

```sh
python -m pip install av
python scripts/audit_movie.py trial trial/review.mp4 --size 1280 720 --out trial/review-check.json
```

The verifier reads the end time from `motion.csv`. It checks a zero start, continuous frame timing at the specified rate, decoded dimensions, frame count, last-frame duration, stereo channels, sample rate and audio continuity. Where duration fields exist, audio presentation duration must be within 2 ms of telemetry. Distinguish valid samples from AAC padding, allowing up to one final packet of padding. The report's `peak_dbfs` is the decoded sample peak. Use a true-peak meter to check reconstructed clipping.

`flags` lists one-based frame numbers. Frames are reduced to 160 × 90 in 8-bit grayscale. Review mean brightness under 6 or over 248, adjacent mean absolute differences below 0.01 and two consecutive mean-brightness changes in opposite directions that both exceed 12. Use `--plan` from Chapter 09 to suppress freeze and flash false alarms at cuts. Even with an empty list inspect fast steering, contacts, intersections and lighting. Small local changes are easy to miss. Continuous samples cannot establish pedal-to-brake-audio sync.

Check the first and last frames, missing sequence numbers, decode failures, black frames, channels, total samples and post-encode sync. When the lap ends between frames, document how the final partial frame is handled. Preserve lap speed. On large scenes time loading, first frame, subsequent frame average and peak VRAM. Prefer continuous rendering in one process to avoid reloading. Use the heaviest angle to assess memory headroom. Transfer only essential private files to the designated machine with the user's explicit consent.

## Delivery record to copy

```text
Input versions and permissions / missing items / selected valid lap and boundary evidence
Clock table and residuals / axes and units / observed sensor update rates / speed scale
Camera calibration and lever arm / training and holdout windows / map and vehicle rig versions
Raw and corrected errors / failure count and worst times / all local edits and reasons
Countersteer, kerb, brake and impact events / evidence for and against / optional design layers
Verified cameras and stems / unverified intervals / reproduction commands / software versions and seeds
```

Build a public repository in a separate clean directory. Copy only reviewed text, generic source, fictional exercises and tests. This package also includes 39 selected clay stills and editing notes. Three lens studies, two renderer comparisons, four inserts, eight switch-adjacent frames, seven synthetic excerpts and a 12-second film come from the fictional exercise. Blender PNGs may contain project paths. Disable filename stamps and inspect final metadata. For other projects list images separately in the permissions and redaction checklist. Inspect reflections, windows and textures. Exclude real models, extracted collision meshes, full coordinate traces, GPS origins, original annotations, recordings, remaining rendered frames, plates, serial numbers, personal paths, connection settings and repository history. Extract the release into a fresh directory and run the demo without private assets. Project authors choose code and documentation licenses. Users supply their own models and verify redistribution rights independently of download access.


## Rebuild the illustrated guide

Readers can open `index.html` directly. In a separate release directory, maintain chapters under `references/`, the page under `assets/guide-source/` and the shot list in `assets/shot-list.csv`. The builder embeds Markdown and local scripts into the page. Run it only on reviewed source. Keep private workspaces separate.

```sh
python -m pip install Markdown==3.7
python scripts/build_guide.py
python scripts/build_guide.py --inline --output ../replay-track-lap.html
```

The first command builds both languages and needs the adjacent assets directory. The second makes a portable English page. Add `--zh` and choose a different filename for the portable Chinese edition. Its tables and images remain accessible, so apply the same release checks as for the archive. When changing fictional motion or cameras, update exercise data, time jumps, captions and video together. The page's practice ZIP contains only the runtime and verification scripts explicitly listed in `build_guide.py`, three configurations and the MIT license. Extract that embedded archive and compare it with reviewed source during release checks. Use the full package to edit or rebuild the guide or install the skill.
