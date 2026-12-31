# Reconstruct a first lap with your car and circuit

[简体中文](first-lap.zh-CN.md) · [Home](../index.html) · [Project overview](../README.md) · [Replay setup](../skills/replay-track-lap/references/01-run.md)

Start with a straight that has fixed landmarks and one braking zone into a corner. Reserve a separate section for a blind check. Keep inputs in a private directory outside the repository and work on a copy of the scene. Once the car, road and clock agree, extend the replay to your fastest valid lap.

## 1. Decide what your data can support

| Available input | Start with | Still needed |
| --- | --- | --- |
| Forward camera only | Identify viewpoints, kerbs, bridges and braking markers. Build a lap contact sheet. | Check scale, camera mount, body motion and occluded areas independently. |
| Forward camera and log | Identify valid laps, extract timestamps, check channels and draw a 2D line with event markers. | Exterior views need a vehicle, drivable surfaces and calibrated coordinates. |
| Car and circuit models | Check scale, orientation, separate wheels, road surface and cameras. | Time mapping and independent landmarks. |
| Photos and geographic references | Use the vehicle and circuit skills to complete each part of the scene. | Verify provenance, rights and year for all assets. |

Reference images and measurements belong to their individual cases. Set thresholds, steering ratio, rolling radius and suspension travel for your own car.

## 2. Connect the vehicle and road

**Vehicle.** The [vehicle guide](../skills/refine-blender-vehicle/index.html) covers appearance, dimensions and assembly. Check units before appending the vehicle collection to a copy of the track. Use +X forward, +Y left and +Z up in vehicle space, with one meter per unit. Record wheelbase, front and rear track widths, tire width, effective rolling radius, steering ratio and the forward camera’s location relative to the body.

Use the following replay controls. Start with zero rotation, unit scale and an identity parent inverse. Keep model-specific camber and toe on child objects.

```text
LapRoot                     Ground projection of the midpoint between axles
├── Sprung                  Body, fixed onboard camera and sprung motion
│   └── Handwheel           Optional steering wheel
├── Hub_FL ── Spin_FL       Front left
├── Hub_FR ── Spin_FR       Front right
├── Hub_RL ── Spin_RL       Rear left
└── Hub_RR ── Spin_RR       Rear right
```

Parent calipers to Hub and rims and brake discs to Spin. With the car stationary, test straight ahead, left and right lock, brake dive and compression. Inspect subframes for intersections when steering and compression combine. See the [four-wheel rig](../skills/replay-track-lap/references/05-rig.md) and [travel checks](../skills/refine-blender-vehicle/references/suspension.md).

**Track.** The [circuit guide](../skills/build-blender-circuit/index.html) uses a `sections.csv` cross-section table that shares seven columns with the optional replay `road.csv`. Confirm a common local metric frame, increasing distance in the direction of travel and positive half-widths on both sides. Then copy your circuit table to the replay tools.

```csv
x_m,y_m,z_m,left_m,right_m,bank_pct,crown_m
```

This table constrains the line in plan view. Blender also needs an evaluated road mesh to check all four wheel heights and kerb contact. Separate contact surfaces from stands, barriers, bridge decks above the road, vehicles and trees. Populate `surfaces.json` with actual scene object names. The tooth pitch below illustrates the format only.

```json
{
  "RoadProxy": ["road", 0],
  "PaintedApron": ["flat", 0],
  "InsideCrown": ["crest", 0],
  "ExitStrip": ["teeth", 0.24]
}
```

Use footage from the relevant year to distinguish flat, raised and sawtooth kerbs. Measure tooth pitch separately from the length of each red or white block. Check grade-separated crossings, forks and overlapping routes section by section. The fictional bend and replay exercise each use their own coordinate frame. Transform them before combining them.

## 3. Synchronize footage and telemetry

1. **Choose the same interval.** Use timing boundaries to select a valid lap, excluding pit entry, pit exit and resets. The first log row may precede the start. Preserve the presentation timestamp (PTS) of every source frame. If you also have a video with a dashboard overlay, check the overlay timing against the original.
2. **Normalize the channels.** The first column in `lap.csv` is lap time in seconds. Use meters in the common local frame for positions, m/s for vehicle speed and equivalent linear wheel speeds, bar for pressure, g for acceleration and degrees per second for angular rates. Steering left is positive. Preserve separate channels for vehicle speed, GPS position and wheel speeds. If tire diameter changed, check the scale error on a steady-speed straight. See [input channels and sample rates](../skills/replay-track-lap/references/01-run.md).
3. **Align the clocks.** Identify shared events independently near the beginning, middle and end. Fit `pts = a × t + b`. The offset is `b` and the clock scale is `a`. File names and nominal frame rates alone cannot establish alignment. Blender starts at frame 1, so `t = (frame − 1) / fps`. Use `round(t × sample_rate)` for audio. Keep the lap clock running through camera changes.
4. **Fit and hold out.** Mark fixed landmarks and reserve independent checks outside the fit. Check camera intrinsics and mounting first. Compare along-track and lateral errors before and after fitting. If you have only the logger data, keep the uncertainty visible. See [clocks and annotations](../skills/replay-track-lap/references/02-time.md) and [trajectory fitting](../skills/replay-track-lap/references/03-path.md).
5. **Verify motion.** Compare steering, yaw rate, lateral acceleration and wheel speeds to flag possible countersteer. Preserve abrupt changes and check each sensor’s effective update rate. Use raw signals as a baseline and compare peaks and phase after filtering. Treat mount vibration, body motion and road elevation separately. See [body dynamics](../skills/replay-track-lap/references/04-dynamics.md).

## 4. Minimum checks before delivery

| Check | Evidence |
| --- | --- |
| Camera and timing at the start, middle and end | `frame_map.csv`, onboard and matched clay views, timing of kerb and bridge crossings |
| Trajectory improvement | Independent checkpoint errors in `report.json`. Exclude these points from fitting. |
| Ground contact | `contacts.csv`, side views and close-ups of each wheel arch. Check landing positions and intersections wheel by wheel. |
| Braking and sound | Brake switch or pressure threshold, brake lights, gear and RPM changes. Listen to synthesized stems individually. |
| Multicamera output | Consecutive frames, cuts, listener position and duration. Check that picture and sound share one clock at both ends. |

Start with an onboard clay preview, then set up the director cameras. Omit `--demo` when running `blender_lap.py` on a real project. Use [Chapter 01](../skills/replay-track-lap/references/01-run.md) for configuration, [Chapter 06](../skills/replay-track-lap/references/06-audio.md) for sound and [Chapter 09](../skills/replay-track-lap/references/09-director.md) for movie export.

These steps support visual review and filmmaking. Label raw sensor data, fitted results and artistic decisions about lighting, sound and cameras separately.

## 5. Check two cameras at the same instant

1. **Align the onboard views first.** Open the [Laguna Seca VP Bridge](../index.html#ls-1074-front) and use the wipe to inspect the opening, guardrail and right kerb. The bridge aligns fairly well in the distance, but the right road edge still differs nearby. With your own footage, check lens, mount height, trajectory and timing separately. A single landmark cannot establish full-lap accuracy.
2. **Lock lap time.** Frame 1074 corresponds to `(1074 − 1) / 24 ≈ 44.708` seconds. Switch to [rear chase](../index.html#ls-1074-rig). Hold body pose and wheel spin fixed and change only the camera. The same onboard frame remains visible. Check the right tires against the modeled road edge. Actual contact positions need independent evidence.
3. **Choose an angle for the question.** The [T2 wheel view](../index.html#ls-0345-rig) shows the tire and paint on exit. The [overhead Corkscrew view](../index.html#ls-1468-rig) reveals the route hidden by the crest. The [Sonoma Carousel chase](../index.html#so-1019-rig) frames the wing and track edge together to show heading. To evaluate a correction, check steering and yaw rate on either side of that instant.

**Check continuity.** In the [Laguna Seca replay](../index.html#sync-vp), select “Bridge” and switch to “Exterior”. Step a few frames with the arrow keys. Watch the bridge shadow cross the hood and then the roof. In the [Sonoma replay](../index.html#sync-carousel), select “Exit” and switch to the chase view. Compare heading across neighboring frames. Account for camera motion and cuts before interpreting a sudden change in direction.

In your own project, export recorded references, clay passes and final renders with their original framing and frame numbers. Note changes in lens, exposure or scene version in the caption. Browse the [full gallery](gallery.md) for more setups.

## 6. Make a three-panel comparison

Follow the [review procedure](../skills/replay-track-lap/references/07-review.md) to check clocks and forward cameras first. Run this example from the repository root with your material in a sibling `my-lap/` folder. Replace names, frames, paths and dimensions with yours. The example frame numbers belong to the fictional exercise and are independent of the two real circuit examples.

1. Place `camera.json`, `replay.json`, `pts.csv` and `frame_map.csv` in one replay directory. Use the same undistorted coordinates and resolution for the recording and virtual forward camera. Start the render sequence at `frame_0001.png` and include at least the selected frames.
2. Check source presentation times with the bundled script, then export side-by-side frames from the recording and matching render. This uses PyAV and OpenCV. The example assumes development dependencies are installed and `check/` does not yet exist.

```sh
python3 skills/replay-track-lap/scripts/pair.py ../my-lap ../my-lap/onboard.mp4 ../my-lap/front_render ../my-lap/check --frames 157 158 --verify-pts
```

3. Open `check/pairs.csv` and inspect source frame indices and `delta_ms`. If a requested time falls inside a video gap, check the recording first. The left half of `pair_0157.png` is the recording and the right half is the forward render. Keep the recording and insert a matching clay pass by frame number. This FFmpeg example assumes 1280 × 720 for all three sources. Adjust for your actual dimensions. The result is a new triptych.

```sh
ffmpeg -n -i ../my-lap/check/pair_0157.png -i ../my-lap/front_clay/frame_0157.png -filter_complex "[0:v]split=2[a][b];[a]crop=1280:720:0:0[real];[b]crop=1280:720:1280:0[final];[real][1:v][final]hstack=inputs=3[out]" -map "[out]" -frames:v 1 -map_metadata -1 ../my-lap/check/trio_0157.png
```

For an exterior version, keep the same recorded left panel. Replace the middle and right panels with the exterior clay and render at that frame and label the virtual camera. Scale proportionally and pad when aspect ratios differ. Preserve each panel’s timing and geometry even if they disagree. Keep results in your private workspace until you have reviewed permissions, plates and personal information frame by frame.
