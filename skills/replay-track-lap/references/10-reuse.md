# 10 · What to check when you change laps

[Chinese edition](10-reuse.zh-CN.md)

The easiest mistakes to miss on a new circuit can occupy only the last few milliseconds or fall between adjacent frames. Reproduce them with the public exercise here. Keep coordinates, raw readings, landmarks, camera solutions and models for real laps in your own project.

## Save a baseline you can restore

Run the fictional exercise in Chapter 01. Put inputs and configuration for the next lap in a separate directory and make the original logs read-only. Record tool, car and track versions, lap number, timing boundaries, frame rate and clock transforms. Freeze the split between fit and holdout sections. Change one assumption at a time and compare the same cameras, errors over the same sections and images from matching views. A different vehicle or suspension setup invalidates the previous tire-envelope check.

| Symptom | Measure first | Revisit |
|---|---|---|
| Valid lap rejected | Median time step, last step, largest gap | Separate a short tail from missing, out-of-order or duplicate samples |
| Car shoots forward or wheels spin up on the last frame | Path speed, vehicle speed and angular velocity over the last 0.5 seconds | Time derivatives, final spline interval and constraint coverage |
| Clay follows the line but points the wrong way in a turn | View through the windshield, wall ends and steering sign | Keep the original and compute a separate visual-heading version |
| Interleaved holdout looks accurate but several consecutive turns drift | Cross-track and along-track errors over a continuous section, landmarks before and after | Run windowed checks in [Chapter 03](03-path.md). Verify time, axes and annotation density before adding road constraints |
| Lamps fade in or flash under throttle | Raw status, pressure, both thresholds and exposures | Rebuild discrete switches and rerender affected shots only |
| Upshift and audible cut are out of step | Displayed gear, RPM and driven-wheel speed ratio | Retiming with stable evidence on both sides, then audio synthesis |
| Line looks plausible, onboard too steady over a bump | Rigid camera, inertial data and angular image motion | Separate body, mount and stabilization. Save a camera-response version |

## When the finish falls between samples

Suppose a fictional 20 ms log ends at 11.540, 11.560 and 11.566 seconds. The last 6 ms ends at the timing boundary. Dropping the final row loses the finish and padding to 11.580 extends the lap. An older reader enforcing equal spacing would reject the log. Relaxing that check alone leaves another problem. A very short final cubic interval with unconstrained derivatives can cause sudden acceleration.

`replay.clock_grid` accepts an extra-short step only at the end. Retain all original rows. Filter on a temporary uniform grid spanning both endpoints, then interpolate back to the original times. Integration, speed and spline derivatives use real time differences. Equal-length spline intervals span the lap, with speed and curvature penalties including the last row. Check the time base and dropped samples for similar short steps mid-lap. Filtering cannot retrieve actions lost during acquisition.

- Sample pictures at `t=(F−1)/fps` on a half-open interval. At 24 fps, 11.566 seconds requires 278 frames. The last sample is at 11.541667 seconds and playback ends at 11.583333 seconds.
- At 48 kHz, `round(11.566 × 48000)` yields 555168 sample times. Preserve audio duration or explicitly record tail silence. Keep the audio rate unchanged when filling the final video frame.
- Inspect `final_step_s`, `filter_points`, `path_speed_end_mps` and `max_path_to_expected_ratio` in `report.json`. The denominator of the last ratio is vehicle speed times rolling scale. Compare with typical lap deviations. If the end spikes, check the timeline first.

## Use two brake lamp states

Establish the signal's meaning first. Prefer an actual brake switch. Decode packed flags according to the logger definition. If the CSV interpolates switch states, compare them with pressure rise, hold and release. Check stops, light braking, rebound and throttle overlap. Some records show pressure spikes after release.

Add each of the next two JSON fragments at the root of its existing configuration. This example assumes rear-wheel drive, a low state of 0, a high state of 1 and a units row containing `#`. If the channel is absent omit both lamp settings and retain pressure hysteresis and audio thresholds.

```json
{
  "brake_status": {"name": "Brake Status", "unit": "#"}
}
```

Put the preceding fragment in adapter.json and the following one in replay.json. `light_on` and `light_off` remain in bar for pressure comparison.

```json
{
  "brake_status_threshold": 0.5,
  "light_on": 2.0,
  "light_off": 1.0,
  "driven_axle": "rear",
  "shift_search_s": 1.05,
  "shift_support_s": 0.10
}
```

1. In `motion.csv` compare `brake_status`, `brake`, `pressure_light` and `light` side by side. Status at or above threshold is 1. For pressure alone, separate on and off thresholds hold the state. If the lap begins inside the hysteresis band, inspect pre-lap samples to determine the initial state. With lap pressure alone it defaults to dark.
2. Each frame uses the latest reading at or before its sample time. In the exercise, onset at 3.340 s leaves F0081 dark at 3.333 s and F0082 fully lit at 3.375 s. Release at 4.880 s leaves F0118 lit and F0119 dark. See the [lamp comparison](../index.html#lampLab).
3. Blender uses CONSTANT keys at frames 81.5 and 118.5. With a centered 0.42-frame shutter, F0081 covers 80.79–81.21 and F0082 covers 81.79–82.21. Neither exposure crosses the key. Preserve continuous brake pressure for sound and dynamics. Set running lamp brightness separately.
4. In `report.json`, `lamp.events` shows on and off times, peak pressure over the interval and overlap with the pressure gate. `frame_edges` lists actual switched output frames. `unresolved` lists pulses that disappear within a frame or edges with no picture at the end. Some fast events cannot be recovered at 24 fps. Increase the output rate if needed and keep the original event list.

For a quick check without Blender, run the following after Chapter 01. Remove the exercise-specific assertions for a real working directory.

```sh
python - <<'PY'
import csv, json, sys
from pathlib import Path
sys.path.insert(0, "scripts")
from lighting import lamp_plan
p = Path("trial")
fps = json.loads((p / "replay.json").read_text())["fps"]
with (p / "motion.csv").open() as f:
    rows = list(csv.DictReader(f))
plan = lamp_plan([r["t"] for r in rows], [r["light"] for r in rows], fps)
print(plan["edges"], plan["unresolved"])
assert plan["edges"] == [82, 119]
assert plan["states"][80:82] == [0, 1] and plan["states"][117:119] == [1, 0]
PY
```

After baking, run `check_blender.py` to inspect both lamp materials in the exercise. It reads F−0.49, F and F+0.49 for each of 288 frames, 864 evaluations in total. For your car substitute actual material and channel names and check clear covers, post-processing and delivered pixels. Blur and occlusion change the pixels of distant lamps. Inspect curves and pictures together.

## Match shift sounds to the change in RPM

The displayed gear can climb slowly from 3.0 to 4.0, so rounding can miss actual engagement. Enable supporting evidence only after identifying the driven axle. These rules apply directly to front- and rear-wheel drive. Model all-wheel drive, unlocked torque converters, prolonged wheelspin and continuously variable transmissions separately. With unknown drivetrain parameters use the display only and state its uncertainty. The default rear/front difference still measures rear relative to front. Confirm the drivetrain before interpreting it as slip.

1. Group `RPM / mean equivalent linear speed of the two driven wheels` by gear. Estimate ratio centers only while moving with a stable displayed gear. Check that `gear_ratio_rpm_per_mps` decreases with each upshift.
2. Search within 1.05 s by default on either side of the displayed shift for the midpoint between old and new ratios. Test stability 0.20–0.10 s before and 0.10–0.20 s after the midpoint. Retain displayed time for poorly separated centers, missing stable evidence, skipped gears or timing conflicts. Keep search parameters shorter than the usual interval between events.
3. Inspect `displayed_s`, `time_s`, `offset_s` and `source` in `shifts`. A `ratio_supported` result has wheel-speed and RPM support. `display_only` means insufficient evidence. Time the cut envelope from the corrected event while the oscillator follows actual RPM. Preserve the original display for review and keep vehicle speed on the instrument channel.

## Check the rigid front camera before adding vibration

If body collision limits, suspension travel or low-pass filtering reduce high-frequency rotation, check those limits first. Add a camera residual only when both reference and rigid camera attitudes are reliable. Separate landmark errors, leading-car motion, stabilization, heading errors and true yaw. This feature generates no contact forces and leaves all four wheels in place.

Both sequences rotate from Blender camera local space to world space, right-handed with +X right, +Y up and −Z forward. Use WXYZ quaternion order. Each row shares the corresponding motion.csv t in seconds. `ref` is aligned reference attitude and `rig` the rigid camera driven by the existing car animation. Use this exact header for the rotation table.

```csv
t,ref_w,ref_x,ref_y,ref_z,rig_w,rig_x,rig_y,rig_z
```

Normalize each sequence. For an OpenCV world-to-camera R, convert to `R.T @ diag(1,-1,-1)` before the quaternion conversion. Rotation matrices use column vectors. Interpolate sparse poses onto control times using the same clock and spherical interpolation. Avoid bridging data gaps. Keep the rigid version where attitude evidence is inadequate.

```sh
python scripts/response.py work work/orientation.csv --low 1.55 --high 10.75 --cap-deg 1.25
blender -b --factory-startup --disable-autoexec work/replay.blend --python-exit-code 16 --python scripts/director.py -- work --front --response
blender -b --factory-startup --disable-autoexec work/sensor.blend --python-exit-code 16 --python scripts/check_cameras.py -- work
```

`response.py` computes rotation vectors for `R_rig⁻¹ R_ref` and applies an offline zero-phase band-pass on a uniform grid. It outputs radians on camera-local X and Z only. The default 1.55–10.75 Hz band needs sufficient sampling. Keep cutoffs below 49% of the lower grid rate. Soft-limit by axis and taper to zero over 0.35 s at each end. Residuals over 8° raise an error for timing and axis review. `response.json` records digests of the motion, attitude and output tables and peak angles. Rerun after changing motion and review `front.blend` and `sensor.blend` separately.

In a separate practice directory you can exercise the pipeline without measured attitudes. The following fictional vibration checks only computation, signs, binding and shutter timing. Complete the Chapter 01 trial first.

```sh
python -c 'import sys;sys.path.insert(0,"scripts");from check import response_fixture;response_fixture("trial")'
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/director.py -- trial --front --response
blender -b --factory-startup --disable-autoexec trial/sensor.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial
```

## Preflight and public release

Run `python scripts/check.py` first. Tests cover a short tail, time gaps, switch-pressure conflict, heading across ±180°, driven-wheel ratios, short corrections and camera response. `python scripts/check.py trial` also tests audio from the Chapter 01 exercise. Follow Chapters 07 and 09 to verify the front camera with `pair.py --verify-pts` and the movie with `audit_movie.py`. Then complete these checks.

- Inspect both walls, apex and kerbs in a matched shot at the same moment. List problem sections separately. References interpolated between marks cannot serve as independent ground truth. Deliberately corrupt holdout coordinates and headings. The fitted path and heading should stay unchanged, with only holdout scores changing.
- At braking, countersteer and kerb contact compare recording time, handwheel angle, angular velocity, brake pressure, lamp state, tire position, audio and cuts. Check all four wheel angles, suspension extrema and shutter subframes. Passing a sampled wheel-arch envelope check cannot rule out every mesh intersection.
- Keep the shot plan, color management, script versions, corrections, residual errors and render logs private. Ship only listed scripts, exercise settings and approved illustrations. Extract separately and run again. Verify embedded source, image metadata, paths, filenames and archive directories. Exclude models, raw footage, real-car CSVs, location data, cloud credentials and project caches.
