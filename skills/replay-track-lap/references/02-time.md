# 02 · Put the same event on the same clock

[Chinese edition](02-time.zh-CN.md)

## Build a clock table

Choose a trustworthy timing boundary. Use physical lap time t as the master axis and preserve session_time = lap_start + t. Use the logger's or event's start and finish definition. A video title, nearest GPS point or painted grid line is insufficient. Check each segment after clock resets. Exclude pit laps, gaps and invalid laps before selecting the requested one.

| Source | Forward map | Reverse check |
|---|---|---|
| Original picture | pts = a × t + b | t = (pts − b) / a, select the nearest adjacent PTS |
| Source audio | source_sample ≈ (a_s × t + b_s − audio_start) × sr | Decode to check leading silence, codec delay and container start |
| Previous dashboard edit | Fit a and b independently for HUD and picture | The HUD may reuse the same log. Treat it as dependent evidence |
| Control samples | i maps to actual t[i] | Keep irregular source time and the resampling map |
| Blender | frame = 1 + fps × t | t = (frame − 1) / fps, including subframes |
| New synthesized sound | sample = round(sr × t) | Round each absolute time independently and keep the clock through cuts |

Map 29.97, 30 and 24 fps sources by time. Frame count = ceil(T × fps), sampled over [0,T). The endpoint t=T supports interpolation only. Record whether output holds the final image for a full frame period. Exposure center may be offset from decoded PTS.

## Extract presentation times

Use ffprobe to export times for every frame and create work/pts.csv. Here frame0 includes the first frame and starts at zero. If source PTS starts above zero, use that same reference for clock anchors.

```sh
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=best_effort_timestamp_time -of json onboard.mp4 > work/pts.json
python - <<'PY'
import csv,json
with open("work/pts.csv","w",newline="") as target:
    out=csv.writer(target)
    out.writerow(["frame0","pts"])
    for i,r in enumerate(json.load(open("work/pts.json"))["frames"]):
        out.writerow([i,r["best_effort_timestamp_time"]])
PY
```

With rotation metadata, cropping, stabilization or automatic zoom, confirm that calibration and annotation use the same decoded orientation and dimensions. Long GOP or VFR seeking can be off by a frame. Decode in PTS order to recheck critical events. Maintain a one-to-one frame and time index. Never renumber around invalid frames. Log gaps from dropped frames.

Without ffprobe, use PyAV instead. Choose one method. The command below decodes sequentially and records presentation times with the original start. It stops if the destination exists to prevent mixing indices.

```sh
python -m pip install av
python scripts/source_pts.py onboard.mp4 work/pts.csv --stream 0
```

`--stream` counts video streams from 0. For multi-camera files choose a front stream and supply that stream alone to subsequent OpenCV steps. Check frame numbers, dimensions and PTS origin at start, middle and end. For resolution changes or backward timestamps, verify calibration and clocks per segment. Flag portions timed only from nominal frame rate as approximate.

### Identify the source frame explicitly

Work backward through the example. Blender F0157 is at 6.500 s. The clock fit places the source at `1 + 6.5 × 1.0004 = 7.5026` s. At 30 fps the nearest zero-based source frame is 225, PTS 7.5000 s, giving −2.6 ms. Find this row in `frame_map.csv`. The audio still uses zero-based sample 312000 for this image. Keep the audio clock independent of rounding to 7.5000 s.

`vision.py` writes this map once it has `lap.csv` and `replay.json`. Define timing error as `1000 × (actual source PTS − target PTS)`. In `vision.json`, `residual_ms` measures clock anchor fit and `frame_map.p95_abs_ms` measures source-frame quantization. Neither includes annotation bias or exposure duration. Missing endpoint coverage fails the check. For interior drops inspect `max_source_gap_s`, repeated indices and maximum absolute error.

## Find independent anchors

1. Choose repeatable direction changes, braking, bridge shadows or visible kerb contacts near the beginning, middle and end. Record source and possible latency per event. Pedal input may precede body response. Include this delay in uncertainty.
2. For a previous composite, mask HUD, hood and corner occlusions from both originals and edit, then pair similar frames. Align numeric speed, RPM and gear independently. Compare GPS and CAN errors to identify the channel used by the old overlay.
3. Cross-check angular displacement of static background against integrated vehicle yaw. Search a wide offset range first and refine near the best match. Use several steering changes from different sectors to disambiguate correlation peaks from repeated bends. A constant-speed straight gives too little information for drift fitting.
4. Put manual pairs in clock.csv. Train on at least 3 widely spaced events and reserve independent checks. Start with median pairwise slopes, remove obvious mismatches and refit. Adjust the vision.py default 80 ms gate for frame rate, shutter and evidence quality. Report a, b, (a−1)×10⁶ ppm, per-segment residuals and P95. If residuals jump, check for pauses or edits by segment. Avoid stretching time across a discontinuity.
5. Check sound independently. Use roughly 40–100 ms spectral windows to track energy near main engine orders and the drops during shifts. Score consistency across several segments for each offset. Cross-check kerb impacts. Harmonics, wind, limiting and other cars can yield false peaks. This can verify RPM and time even when the mix excludes original audio.

## Four calibration inputs

```csv
t,pts
0.0,1.000
5.0,6.002
10.0,11.004
```

The example above is clock.csv. Keep the complete source index in pts.csv. camera.json uses the OpenCV pinhole model with image right, down and optical axis forward. camera_in_cv_m is the body reference to optical center vector expressed in camera coordinates. sigma_m scales position observation weights according to annotation and site quality.

```json
{
  "size_wh": [640,360],
  "K": [[490,0,320],[0,490,180],[0,0,1]],
  "dist": [0,0,0,0,0],
  "camera_in_cv_m": [0,-1.2,0.5],
  "forward_body": [1,0,0],
  "up_body": [0,0,1],
  "sigma_m": 0.25
}
```

Use `frame0,u,v,X,Y,Z,split` for marks.csv. Each row pairs a pixel u,v with a model landmark in meters. Use at least 6 well-distributed, noncoplanar static points per frame, ideally 10–20 across left, right, near and far. Favor wall corners, bridge supports, step ends and fixed signs. Avoid movable cones, shadows, cars ahead and seasonal trees for precision. Assign fit or test to an entire frame and reserve whole road sections. demo.py generates sample marks.

vision.py uses RANSAC PnP, LM refinement on inliers and positive depth checks. Xcv = R Xworld + tvec, camera center C = −Rᵀ tvec and body reference P = C − Rᵀ lever. Send the XY of P to the trajectory solver. With --video the script reads the original frames and draws marks and reprojections. Inspect overlays and rejected frames. Supply landmarks manually. If points are coplanar, optimize road edge projections or add elevated landmarks. Flat pavement points cannot establish full depth. For fisheye sources undistort with the appropriate lens model and use the corrected K once.

## Bring intrinsics and mount geometry into Blender

![Early front clay. The left kerb transition, right wall and corner ahead help separate principal point, pose and lateral errors.](../assets/stills/onboard-approach.jpg)

**Lock the processing order.** In one resolution, lens mode and stabilization state capture calibration board stills at several distances and angles covering all four corners. Calibrate with known dimensions. Reserve frames to check corner distortion. With footage alone, estimate from independently measured high and low landmarks and multiple poses. Record uncertainty. A single flat road view lets focal length, height and pitch compensate for each other.

1. `K` stores focal lengths fx, fy and principal point cx, cy in pixels. Use the same crop for annotations, decoded footage and target camera. After cropping l from the left and t from the top, then scaling uniformly by k, `fx′=k fx` and `cx′=k(cx−l)`. Apply the same logic vertically. Add letterboxing only for delivery.
2. Express camera optical axis and up in body space as `forward_body` and `up_body`. Measure the mount, then refine against distant static objects. Require nonzero, nonparallel vectors. Normalize the forward axis f, set right r=normalize(f×up) and up u=r×f. For measured body origin to optical center vector d, use `camera_in_cv_m = [d·r, −d·u, d·f]`. A level forward mount 0.50 m ahead and 1.20 m up matches this chapter's JSON. The script assumes a rigid mount and cannot estimate flex automatically.
3. A Blender camera looks along local −Z with +Y toward image top. For a 36 mm horizontal gate and square pixels use `lens_mm = 36 fx / width`. The example gives 27.5625 mm. Set `shift_x=(width/2−cx)/width` and `shift_y=(cy−height/2)/width`. This follows the tool's continuous pixel convention. Reconcile principal point conventions for calibrators with half-cell centers.
4. `vision.py` accepts standard OpenCV distortion coefficients. `director.py --front` requires a rectified pinhole image with fx=fy, zero skew and zero distortion. Remap the original frames to a chosen new K, transform marks to the same space and supply new K and zero distortion to both tools. Setting dist to zero alone misaligns the edges.
5. Mark pixels on a **zero-based source frame**. For a matching Blender vertex use `obj.matrix_world @ vertex.co` for world coordinates in a metric scene. Use evaluated geometry for modifiers. The first two rows of the exercise's `marks.csv` are the base and top of a single pole. The two rows below illustrate format only. Supply more points to solve.

```csv
frame0,u,v,X,Y,Z,split
36,75.0,238.8,15.016969,5.000001,0.0,fit
36,75.0,72.2,15.016969,5.000001,3.4,fit
```

Separate two checks. Dots in `check_*.jpg` use that frame's PnP pose and test the correspondences. The projection in `front.blend` combines continuous path, suspension and mount. Compare it separately as in [chapter 07](07-review.md). A lap may have a systematic path offset even when the dots agree.

## Optional optical flow refinement

Run sparse flow over static background at original PTS. Divide the image into upper, lower and central regions. Detect corners and track them both ways with pyramidal Lucas–Kanade. Reject unstable points by reverse error, border proximity, texture strength and RANSAC. Favor distant features to reduce nearby translational parallax. Back-project pixels through inverse K to unit rays. Estimate small inter-frame rotations by minimizing angular residuals between matched rays. Retain inlier counts, regional agreement and robust residual statistics. With a level front camera turning slightly left, distant objects move right. With left yaw and rightward pixels positive, the central approximation is Δu≈fx·Δyaw in radians. Verify signs on a known turn. Integrate gyro over actual exposure intervals. Downweight occlusion, rolling shutter, mount twist and stabilization. The script below implements the clock part. Full three-axis optical flow and suspension fusion require mount-specific calibration and IMU orientation checks.

### Can the front camera and yaw rate recover lap start?

Use a local search. Find an approximate start in a player and convert it to source PTS. Identify the correct lap first. Confirm left and right turns in both sources. No old HUD composite or RRP project is needed. A short straight alone cannot identify a lap.

Provide `lap.csv` for that lap, full `pts.csv` and the original. In `lap.csv` start `t` at zero with `yaw` in degrees per second, positive left. Here the coarse start is 15.2 s with a search of 0.6 s either side. Substitute your own times. The dot video has sparse marks, simplified motion and no stable horizon features. Use `python scripts/check.py` instead for built-in image translation and known-offset tests.

```sh
python -m pip install av
python scripts/optical_clock.py work onboard.mp4 --start 15.2 --radius 0.6 --step 5 --out work/sync
```

1. Decode sequentially and verify original PTS. Measure motion every 5 displayed frames. Aim for roughly 0.16 s, such as 5 frames at 30 fps or 10 at 60 fps. Resize to 960 px width with principal point at center by default. For offset optics supply `--principal cx cy` scaled to width 960. Prefer a rigid forward-facing unstabilized camera. With strong translation, roll or distortion, treat the result as a clue. Use the indexed `--stream` for multistream files.
2. Track both ways with pyramidal Lucas–Kanade in the upper image. Keep tracks passing round-trip and other checks with midpoints within 55 px either side of the principal point and between 80 px above and 14 px below. Require at least 6 points and absolute median horizontal displacement of at least 7 px per interval. Inspect tracks and dx in `all_flow.csv`. Windshield stickers, traffic, rain and nearby objects in this area can bias motion. Grain can produce spurious features.
3. Integrate yaw by trapezoids to obtain ψ(t) in radians. Set `PTS = b + a × t`. Predicted interval displacement is `f × [ψ((pts₂−b)/a) − ψ((pts₁−b)/a)]`. Fix a at 1 to search b and effective pixel scale f. Refine b, clock drift and scale with a robust loss. The fit absorbs parallax and orientation error into f. Calibrate the 3D lens separately.
4. Starting at the coarse origin, use consecutive 4-second blocks indexed from 0. Reserve blocks 2, 6, 10 and every fourth thereafter for checks. Exclude edge and cross-block measurements. Require at least 30 training intervals, 8 check intervals and two usable check windows. Inspect texture and steering coverage before adjusting `--block` or `--min-move`. For repeated warnings return to manual `clock.csv` and check for the wrong lap, mid-video edits, reversed steering sign or heavy stabilization.
5. Open `optical.json`. Compare `holdout_before` and `holdout_after`. The baseline uses the coarse start, rate 1 and refitted pixel scale. Both report **displacement residual in pixels per interval**. Inspect individual windows, `review` warnings and the change at start and end when each sequential fifth of training is left out. Pixel residuals do not directly translate to meters or milliseconds. The effective offset also includes sensor latency.

After confirming landmarks, turns, shifts and independent events at the beginning, middle and end, pass the report to `vision.py`. Prepare `replay.json`. Without landmarks or intrinsics, generate a frame map in a new directory first.

```sh
python scripts/vision.py work --map-only --optical work/sync/optical.json
```

This mode writes only `timing.json` and `frame_map.csv` and stops on existing results. If `clock.csv` is present, it reports timing differences per row, otherwise null. Never repackage the optical fit as three manual events to validate itself. Reports are bound to the contents of `lap.csv` and `pts.csv`. Recompute after changes and investigate warnings before use.

For spatial observations and frame overlays prepare the calibration tables and use the following command. It rebuilds the frame map and spatial observations. Use separate working directories to compare solutions.

```sh
python scripts/vision.py work --video onboard.mp4 --optical work/sync/optical.json
```

Omit `--optical` for the manual clock. Compare the same footage by the difference in b at the start and `Δb + T × Δa` at the finish. Even a subframe difference can select adjacent source frames. Check `frame0` and `delta_ms` before recutting.
