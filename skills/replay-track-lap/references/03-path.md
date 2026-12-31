# 03 · Register map, footage and trajectory in one frame

[Chinese edition](03-path.zh-CN.md)

## Define origin, scale and orientation

Use world X east, Y north and Z up, or document the fixed transform into the model. Body axes are X forward, Y left and Z up. Convert all distances to meters before solving. Report angles in degrees and compute trig functions and integrals in radians. Heading ψ increases counterclockwise from world +X. In ENU convert clockwise course from true north to 90°−course. Correct projected grid north separately. Unwrap across ±180° before smoothing.

Document model origin, scale, CRS, horizontal rotation, height datum, circuit revision and outline sources. Remote imagery checks plan position. A road mesh provides local height. Distinguish ellipsoidal height, orthometric height and scene zero. For large scenes place a local origin near the circuit and save the inverse transform. Use the known CRS when available. Fix scene scale errors at their source.

For an ungeoreferenced model use fixed landmarks for 2D registration. Prefer 6 or more controls spanning several quadrants plus reserved checks. Let real local points be p and model points q. Center them and solve the similarity transform minimizing Σw‖q − (sRp + b)‖². Obtain R by SVD of weighted cross-covariance with det(R)=+1. Lock s=1 for known metric scale. For large scale differences check feet, coordinate order, mirroring and layout revision. Holdout error directions distinguish translation, rotation and local modeling errors. Use more than one straight to establish rotation and scale.

## Which point on the car follows this path?

The teaching rig uses the ground projection of the midpoint between axles. Record the antenna offset b from that point and apply P_ref=P_GNSS−R_body·b. During a turn the antenna also has velocity ω×b. A constant world translation cannot correct it. If initial pose is unknown, approximate with initial heading and iterate once. Record uncertainty when mount measurements are missing. Use the same reference for the front camera lever arm.

## Speed and tire size

- Keep original vehicle speed for the display and audiovisual control. Position integration can use scale k. Save both columns and their integrals separately.
- Choose long stable straights with low yaw, light load, little braking and small wheel speed differences. Start with |r|&lt;5°/s, pressure &lt;3 bar, 0&lt;ax&lt;0.32 g continuously for more than 1 s. Manually exclude kerb strikes and obvious slip.
- For each segment take k_j = 3D chord length / ∫v_CAN dt. Use the road network for elevation difference. Short segments are sensitive to position noise and long segments to curvature bias. Vary the intervals, report the median and spread, and prefer landmarks with a known ground scale. If samples are scarce, state the assumption k=1. This estimates only a combined scale.
- GPS position, speed and heading can be filtered separately. Differentiate coordinates via local polynomial fits and estimate relative speed latency and scale by segment. Determine position delay separately.

## Two levels of path solving

### Lightweight script solution

1. Smoothly differentiate metric GNSS to obtain course χ. Integrate measured yaw and use low-frequency χ−ψ to correct initial heading and accumulated drift.
2. Use the short-term β proxy in chapter 04 and take ψ+β as velocity direction. Integrate k·speed·[cos(ψ+β), sin(ψ+β)] to obtain P₀. The example assumes planar travel. Project to horizontal speed first on long steep slopes.
3. Set P(t)=P₀(t)+B(t)c with cubic B-spline basis B. Sample GPS at about 5 Hz to avoid overweighting interpolated data. Place video anchors directly at continuous times. Minimize the following objective, recomputing robust weights from the residuals each iteration.

```text
Σ ρ(‖P−Pgnss‖ / σgps) + Σ ρ(‖P−Pcam‖ / σcam)
 + Σ ‖D(Bc) / σv‖² + Σ ‖D²(Bc) / σa‖²
```

D differences the drift correction in actual seconds. Preserve sharp changes in the original dynamics. The default runs five sparse least squares iterations with soft-L1 style position weights. Shorter knot_s can chase bad marks. Larger σgps increases the influence of video. Smaller σv and σa suppress rapid correction. Select settings by whole-section holdout error, speed consistency and single-frame reversals. Record rejected alternatives.

4. Obtain final χ from the fitted derivative and set ψ=χ−β. Export course, heading, beta_proxy, path_speed and raw and fitted XY. Keep speed for the actual display. If fitted yaw departs from measurements, check timing, axes, marks and excessive constraints. Reliability falls at low speeds, sharp reversals, reverse driving and prolonged large sideslip.

### When GPS course drifts in a bend

With a reliable camera mount, PnP can also provide body heading. Add `"sigma_heading_deg": 1.0` to `camera.json` as a trial and adapt the weight to landmark and calibration errors. The optical axis is `forward_body` and image up is `up_body` in body coordinates. Body X is forward, Y left, Z up. The vectors must be nonparallel. Run vision, then add `"heading_source": "visual"` to `replay.json` and run replay. The default is `"gps"`.

1. Use the optical axis and up vector to build the body-to-OpenCV rotation. Its first column is the car's forward vector in camera coordinates. Premultiply by the transpose of the PnP rotation to return to map coordinates. Use planar atan2(y,x) in degrees counterclockwise from +X. A tilted camera axis is distinct from body heading.
2. In `bearings.csv` the fields `t,heading_deg,sigma_deg,test` must agree row by row with anchors.csv on times and data splits. Supply at least 3 training observations spanning 1 second or more. Resolve circular differences, then fit an initial offset and constant rate correction. The default `gyro_bias_sigma_deg_s` is 0.05 °/s to curb excessive linear drift. Validate that prior against your device.
3. Gyro integration preserves rapid motions in this mode. Correct slow drift with the low-frequency difference between fitted χ−β and integrated heading. In `report.json` inspect `fit`, `holdout`, `rate_correction_deg_s`, `extrapolation_s` and `gyro_vs_body_p95_deg_s` under `orientation`. Report held-out position and heading together. Flag extrapolation across long gaps between landmarks. Unwrap across ±180°.
4. Compare both modes with identical timing and holdout frames. If position P95 improves but heading clearly fails in a tight corner, keep both solutions. Inspect mount orientation, clock drift and steering sign. Avoid hiding bad marks behind higher weights. See [chapter 10](10-reuse.md) for decisions and rechecks.

### Add road and image constraints for production

Build an arc-length indexed centerline with station s, tangent T, left normal N, left and right widths, edges, kerbs and ground heights. Search nearby candidate segments from the preceding solution. Score distance, heading and expected travel. Use continuous segment IDs and elevation for adjacent hairpins, crossing roads and bridges. Allow real apex cuts and legal wheel travel over white lines.

```text
d = (P − C(s))·N(s)
margin = min(width_left − d, width_right + d)
outside = max(0, target_clearance − margin)
```

Apply squared outside distance as a soft penalty. Add normal observations only for current violations, solve, damp the update and reproject each iteration. With car width available check all wheels, front corners, wing, splitter and barriers. A center inside bounds still allows body contact. A kerb outside the main road may be valid. Keep lateral freedom instead of snapping to center. Validate road, kerb and cone geometry independently first.

#### Practice an off-center line

This 12-second route puts a known centerline 0.8 m to the driver's right. Landmark projections, raw GPS error and widths are fictional. Use a fresh practice directory and ordinary Python for these four commands.

```bash
python scripts/demo.py bends --road
python scripts/vision.py bends
python scripts/replay.py bends
python scripts/validate_windows.py bends --seconds 3 --gap 0.5
```

In `motion.csv` expect `lateral_m` near +0.8 and `margin_m` near 3.2. Zero lateral offset everywhere would erase the driver's line. In `windows.json` expect 5 reserved test points and 4 segmented checks on the remaining 14 calibration points. `scripts/check.py` also perturbs test coordinates and headings to verify that computed motion stays byte-identical. Practice widths support fitting only. Define wheel contact meshes separately in Blender.

#### Use your own circuit

Place an aligned `road.csv` in the working directory. Its header follows the centerline fields in `build-blender-circuit`. Two example rows show the format.

```csv
x_m,y_m,z_m,left_m,right_m,bank_pct,crown_m
0,0,10,5.4,5.5,-1.2,0
1,0,10.03,5.4,5.5,-1.2,0
```

- Order stations in driving direction, in meters. Widths are positive distances from center to the respective bounds. `z_m` contributes to grade. The planar solver retains `bank_pct` for crossfall and `crown_m` for crown. The contact surfaces in chapter 05 determine actual pitch, roll and wheel placement.
- Omit the duplicate closing point if desired. If retained, all columns must match. Densify bends. Keep segment length between 0.03 m and `window_m`. Extend both ends of an open course by several meters. For stacked roads, branches, reversing or severe misregistration identify road segments first. This single-layer algorithm cannot tell overpass from underpass.
- Merge the following settings into `replay.json` after visual heading is ready. Remove `road_fit` for the unconstrained baseline. Save each in a separate work directory.

```json
{
  "heading_source": "visual",
  "road_fit": {
    "closed": true,
    "window_m": 20.0,
    "margin_m": 0.0,
    "edge_sigma_m": 0.35,
    "lateral_sigma_factor": 1.0,
    "wheel_blend": 0.0,
    "course_per_g_deg": 0.0,
    "slip_s": 0.55
  }
}
```

| Parameter | How to choose |
|---|---|
| closed, window_m | On closed tracks unwrap laps from calibration anchors and integrated speed. Search the given distance either side of expected progress. Keep it under half a lap and clear of neighboring hairpins. Backtracking, escaping the window or uncovered open endpoints raise errors. Check layout and timing first. |
| margin_m, edge_sigma_m | Margin covers the reference point only. A smaller sigma gives the edge more influence. If outer kerbs are usable verify width definitions so the solver preserves the actual line. |
| lateral_sigma_factor | Multiply longitudinal anchor standard deviation by this factor for lateral uncertainty. Values below 1 suit precise nearby edges with uncertain along-track location. Overall error can hide lateral bias. |
| wheel_blend | 0 disables this. With calibrated rolling radii, verified `driven_axle` and straights, values from 0 to 1 blend variation in mean nondriven speed relative to vehicle speed. Normalize by the straight median and limit corrections to −4% through +1%. Disable for lockup, AWD or bad wheel data. |
| course_per_g_deg, slip_s | The first adds degrees of course compensation per lateral g, default 0. The second sets a Gaussian detrending time in seconds for the short slip proxy. Require independent evidence before interpreting a slide. |

`corridor.py` selects road sections from training locations and vehicle speed and projects speed onto the horizontal plane using grade. It reduces GPS influence locally where calibration points disagree, estimating drift along and across the road separately. The edge term gains influence near or beyond the target. Interpolate tangents between neighboring sections at each update to prevent normal jumps. The solver runs up to 64 iterations. A `last_change_m` below 0.00001 indicates stable coefficients only. It cannot establish that spatial accuracy.

In `motion.csv` inspect `station_m`, `lateral_m`, `margin_m`, `rolling_scale`, `map_grade_pct` and `horizontal_speed`. Station accumulates horizontal meters and increases across the seam. Positive lateral is left. In `report.json` under `road` inspect `converged`, `min_margin_time_s`, `points_below_target` and `distance_outside_m`. The last is maximum incursion. `holdout_raw` and `holdout_fit` break error into along-road and cross-road components. If `converged` is false, margins jump or longitudinal speed looks abnormal, pause downstream work and review source frames.

#### Test travel through a gap in landmarks

After the first successful run execute `python scripts/validate_windows.py work --seconds 10 --gap 1.5` on the full lap. Exclude the original `test=1` points. Temporarily remove a continuous 10 seconds of calibration positions and headings plus a 1.5-second guard at each end. Refit on the remaining anchors and score only the middle 10 seconds. The final window may be shorter. Choose window and guard by speed, annotation density and shared source coverage. Long bends without independent landmarks are more sensitive to extrapolation.

The script solves in temporary directories and creates only `windows.json`. Save alternative settings with `--out work/windows-alt.json`. Require `scored` to equal `eligible`. Inspect per-window `n_fit`, `n_guarded`, `position.worst_s`, heading and peak speed ratio. Window lateral errors use reference body heading. The `road` report uses road normals. `passed_computation` indicates completion and convergence only. Measurements share a clock and model. Interpolated anchors may also share references. These checks cannot establish absolute field accuracy. Finalize settings from training windows before evaluating the sealed test set.

#### Keep checking the images

For visible edges, project the same-side model boundary through camera extrinsics and clip away negative-depth segments. Measure each annotated point's perpendicular distance to a corresponding visible segment. Give left, right, islands, main road and outer walls separate IDs. Avoid a generic nearest-white-line match. Distance features constrain heading, near features constrain lateral offset. When progress is ambiguous, reduce along-track weight while keeping lateral constraints. Adjust the common camera pose using training data only. If one corner fails, check resurfacing, alternate layouts and feature identity first.

## Local corrections and acceptance

Apply manual local corrections only after lap-wide calibration. Log interval, direction, magnitude and review evidence. A quintic smoothstep 6u⁵−15u⁴+10u³ for u from 0 to 1 can blend lateral offset NΔd. Recompute speed, heading, wheel tracks, sound and cameras. Never hide a path error by moving only the camera. The car may take different lines at the start and finish. Require lap evidence before forcing closure. Report peak correction, P95, degraded holdout frames, speed error and extra yaw introduced by the correction.
