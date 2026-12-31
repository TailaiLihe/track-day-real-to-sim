# 04 · From channels to motion and events

[Chinese edition](04-dynamics.zh-CN.md)

## Create a signal log

For every channel record source, original name and units, effective sample rate, axes, signs, time offset, scale, bias, filtering, evidence category and downstream uses. Keep raw and processed values. A 50 Hz export only promises one row every 20 ms. Check repeats, change intervals, spectra and logger settings for effective bandwidth.

| Input | Direct use | Inference or depiction | Unsupported claim |
|---|---|---|---|
| Speed and wheel speeds | Display and wheel phase | Speed scale, slip candidates, road noise | Precise ground speed or tire temperature |
| RPM, gear, throttle | Crank phase and load envelope | Shift sound and likely engagement windows | Exact torque curve |
| Front and rear pressure, switch | Pressure and brake lights | Squeal control and brake intervals | Unmeasured ABS activation or rotor temperature |
| Steering wheel and yaw rate | Driver input and body rotation | Front wheel angle and countersteer candidates | Instantaneous steering ratio |
| ax, ay, az | Acceleration and impacts | Dive, roll, heave and rattles | Actual damper travel and wheel loads |
| Three-axis gyro | Rates and transients | Short-term pose and drift removal | Absolute heading |
| Front view and track | Visual position and ground | Kerb contact, roll and pitch constraints | Forces on hidden tires |

### Calibrate signs and timing

Choose straights, left and right turns, braking and acceleration outside the target event. Compare correlation signs per axis and use robust regression with an intercept. For long-term calibration fit a three-axis mounting matrix and biases against CAN or another trusted reference. A mount rotation should be nearly orthogonal. Otherwise label it a channel mapping. Align time before comparing scale. State the delay direction explicitly, for example “corrected t samples raw t−δ”. Cross-validate by time blocks across the lap. Never tune signs against a desired slide peak. At logger offset r from the center of mass, rigid-body acceleration also includes α×r and ω×(ω×r). Remove these only with known position and axes.

### Separate slow motion and transients

1. Always retain raw extremes and durations. Check short spikes against other channels or images. Interpolate only isolated codes without a physical counterpart and log repaired indices.
2. For offline work use a third-order Butterworth in second-order sections, forward and backward. The example uses 5 Hz for steering, yaw and wheels, 4 Hz for horizontal acceleration, 1.8 Hz for slow body response and residual motion up to about 10 Hz. Two-pass filtering changes amplitudes and can create edge artifacts. Include padding outside the lap before trimming. This is an offline procedure.
3. Compare 3, 5 and 8 Hz against raw signals. Report peak ratios, timing, durations and energy. If countersteer disappears or wheel lift precedes the kerb, revisit group delay, frame offsets, smoothing windows and channel clocks. Choose a separate timescale for impacts.
4. Use zero-order hold or hysteresis for gears, switches and discrete states. Unwrap angles first. For irregular references remove duplicates, label breaks and integrate in original time. Band-limit before downsampling.

## Steering, wheels and gear

Approximate central road wheel angle δ=θ/i from steering wheel angle θ and ratio i. Substitute a piecewise δ(θ,v) or preferably measured road angle. To split the fronts use R=L/tan(|δ|), δ_inner=atan(L/(R−W/2)) and δ_outer=atan(L/(R+W/2)), assigning sides by steering sign. Set near-zero angles to zero. Real linkage can deviate from Ackermann. Drive the handwheel with steering wheel angle and the caliper with the knuckle. Rim and rotor spin about the axle while the caliper stays with the knuckle.

Estimate each k_i=median(v_prior/v_i) on straights. Compute ω_i=k_i·v_i/R_eff and integrate continuous angle by trapezoids over actual intervals. Preserve unwrapped cumulative phase. Static loaded radius sets hub height. Dynamic rolling radius sets rotation rate and can differ. Without wheel speeds, project hub velocity from vehicle speed, yaw and lateral wheel positions. Label estimates and drop independent wheel differential evidence.

Check the gear source. Preserve interpolated display values, round and debounce. Compute q=RPM/v_drive using mean driven speed and estimate median q_g per reliable label in stable regions without slip or shifts. Choose the candidate minimizing absolute log(q/q_g) with duration, neighboring gears and clutch state. Label transitions unknown as needed. Confirm timing against RPM drops, throttle and recorded sound. The teaching solver defaults to rounding and a five-sample median. When the drive axle is known, set `driven_axle` to `front` or `rear` in replay.json. `shifts.py` checks for sustained evidence on both sides of adjacent ratio changes. It preserves `gear_display` and writes `gear`. See [chapter 10](10-reuse.md) for rejection criteria and reports.

## How braking drives picture and sound

Prefer the measured brake switch for lamps. With pressure alone use hysteresis. For example, turn on rising through 2 bar, off falling through 1 bar and hold between them. Estimate zero drift in nonbraking windows. Preserve genuine trail braking. Log onset, peak, release and end. Body dive comes from longitudinal G, pitch and grade. Pressure gates and shapes brake sound. Allow physical delays among lamp, sound and body. Lift-off deceleration may leave lamps dark and braking may be silent.

Switch lights directly from binary state. Map the measured column in adapter.json and define thresholds in replay.json. Always retain `pressure_light` for diagnosis. Drive lamps by pressure hysteresis only if a switch is unavailable. Decode unknown status codes before use. Avoid connecting raw pressure or fractional ramps directly to emission strength.

## Identify slip and countersteer

Let χ be travel direction, ψ body heading and β=wrap(χ−ψ). Use r in rad/s and ay in m/s². For sufficient speed, small sideslip and controlled gravity and mount effects, compare changes in short windows with the following relation.

```text
Δψ = ∫ r dt
Δχ ≈ ∫ ay/v dt
Δβ ≈ ∫ (ay/v − r) dt
Relative rear speed gain = (mean rear speed / mean front speed) / straight baseline − 1
```

This is a change. Unknown starting angle, banking, body roll, speed error, lateral slip and accelerometer mounting all matter. The teaching script removes low frequencies from the integral to produce beta_proxy. Animation preserves the relative change. Absolute β remains unmeasured. Redefine driven wheel evidence for FWD and AWD.

**Find events independently.** Use calibrated IMU and speed before looking at steering. Search roughly 0.6 s windows for persistent one-way turning, for example |r|&gt;8°/s and mean |r|&gt;15°/s. Rank by sign(mean r)×(Δψ−Δχ) and merge adjacent peaks. Keep positive and negative windows plus ordinary corners prone to false positives as controls. This is a production analysis step.

**Check the driver's correction next.** Log intervals where steering and r have opposite signs, |θ|&gt;10° and |r|&gt;3°/s for at least 0.2 s. Inspect throttle, braking, driven wheel gain, lateral G and stationary background rotation. Wheel speed change and continuing yaw followed by opposite lock, closing speed difference and recentering support a deliberate exit correction. Transitions, inside unloading, kerb strikes, abrupt steady-speed turns and steering zero error can trigger some criteria. A small slide can occur without sustained correction. The script flags opposite-sign candidates only. Inspect the rest of the evidence yourself.

**Report confidence.** Use half-open [a,b) intervals. Include peak time, integration window, speed, steering, yaw, throttle, pressure, relative wheel difference, visual support, counterevidence and confidence. Vary speed scale, alignment by ±1–2 samples, filters and bank compensation. Check whether conclusions change. Sensitivity sweeps cannot establish independent detection rates. Without IMU, report only visual and vehicle evidence. Without steering, label a yaw anomaly candidate and avoid claims of driver countersteer.
