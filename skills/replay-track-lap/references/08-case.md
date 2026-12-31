# 08 · Case study — 98.980 seconds on Sonoma Long

[Chinese edition](08-case.zh-CN.md)

Two corners tell the story of this lap. Relative rear-wheel overspeed reached 14.4% at T2 and only 9.6% at maximum countersteer in T6. Using wheel-speed difference as a measure of rear-end breakaway would emphasize the wrong moment in both picture and sound. The investigation below follows the order in which we cross-checked the sensors.

This retrospective covers a completed private project with selected clay images, a few events and summary statistics. The early fit, local review and audio revision are identified separately. Figures come from working records for those stages. The fictional exercise cannot reproduce them. Models, road meshes, raw logs, full trajectory, camera annotations and original audio remain private. Bring your own car and circuit and start with your timing boundaries in Chapter 01.

![T2 at the crest, F0230, 77 mm. Keep the tread, broad painted strip and horizon in view to check contact while the body shakes.](../assets/stills/f0230.jpg)

Frame numbers below follow the 24 fps director edit. Two front-camera images come from an earlier comparison. Read the camera breakdown in [Chapter 09](09-director.md) or choose a shot in the [illustrated shot list](../index.html).

## A · Find the same action on each clock

The log contained laps of 100.067, 98.980 and 99.277 seconds. The second lap occupies [100.067,199.047) seconds of session time. Including the end boundary there are 4950 samples at 20 ms intervals. All six inertial axes changed row to row. Steering, wheel speed, RPM and other channels showed signs of linear interpolation over five rows, suggesting effective updates near 10 Hz. The export rate alone cannot establish a channel's native frequency.

The front camera ran at about 29.97 fps and an earlier dashboard composite at 30 fps. Masking the instruments and matching 330 views gave a median offset of 229.7198 seconds with an absolute P95 deviation of about 47 ms. We then compared five-frame displacement of central static features against integrated body yaw. The fit used 284 intervals and held out 150. At 960 pixels wide, median absolute error on holdout intervals fell from 3.35 to 1.31 px. This measures agreement between image motion and yaw.

Follow peak steering correction in T6 through every stage. Time t starts at the lap boundary. Extra decimals preserve the mapping for recalculation. Sampling and calibration limit actual precision.

| Reference | Clock or index | t = 42.620 s |
|---|---|---|
| Logged session | 100.067 + t | 142.687 s |
| Lap control point | Zero-based, 50t | 2131 |
| Front-camera image | 232.0531 + t | 274.6731 s |
| Original audio position | 232.1931 + t | 274.8131 s |
| Earlier dashboard overlay | 2.2000 + t | 44.8200 s |
| Same view in earlier edit | 2.3333 + t | 44.9533 s |
| Early 50 fps review scene | 1 + 50t | Frame 2132 |
| Later 24 fps director edit | 1 + 24t | Frame 1023.88, nearest 1024 |
| New 48 kHz audio | Zero-based, 48000t | 2045760 |

The earlier dashboard led the matching image by about four frames. The source audio had a separate offset of about 140 ms, checked with the third engine order in each half of the lap. Mixing up those offsets shifts the steering or sound at the cut. The 24 fps lap needs 2376 frames. The final frame starts at 98.95833 seconds with about 21.67 ms of valid content. The physical lap at 48 kHz spans 4751040 samples.

## B · Keep vehicle speed, wheel speeds and RPM separate

1. We read the instruments in 2970 frames of the earlier edit. Median absolute speed difference was about 0.074 mph versus GPS and 3.606 mph versus CAN. That overlay probably used GPS. For this review the owner selected CAN as the reference. Around RPM extrema and speed changes, GPS speed lagged speed calculated from position differences by about 0.28 seconds. This finding applies only to that speed column.
2. The car had a different rolling diameter. On three low-load straights we divided the 3D chord from horizontal endpoints and model elevation change by integrated CAN speed. The ratios were about 0.9752, 0.9727 and 0.9810. The median of 0.97523 only initialized displacement. In the early reconstruction integrated CAN gave 4045.12 m and the constrained 3D line measured 3964.99 m, a full-lap difference of −1.98%. At peak countersteer CAN read 87.17 mph, model 3D finite differences gave 83.56 mph and the original GPS column read 75.00 mph. Separate instrument and geometric speeds keep these differences traceable.
3. On straights, equivalent front and rear wheel speeds were about 82% and 84% of CAN. Using a low-load rear/front ratio of 1.01854 as the baseline, report `100 × (mean_rear / mean_front / 1.01854 − 1)`. This suppresses fixed diameter differences. Check for unloading of the inside wheel as well.
4. About 26.2% of displayed gear samples differed from integers by more than 0.05. We divided RPM by mean rear-wheel speed on stable segments, classified gears three through six, median-debounced and compared with the display. Both methods found 16 shifts in the same order. The median absolute timing difference was about 0.45 seconds and the maximum about 0.90 seconds. At T6 exit the inferred fourth-to-fifth shift was at 44.36 seconds and the old display changed around 44.40. Engine pitch tracks continuous RPM. The shift gate controls unloading only.

## C · Check map and camera before adjusting the line

The median difference between logged altitude and model elevation was about −69.5 m with an unknown datum. We used the road for ground contact. Of 4950 raw XY points, 581 lay outside the modeled main surface. At 27.64 seconds in T4 the line ran about 4.79 m beyond its left edge. The main surface excludes some usable kerbs. GPS, map, antenna position and sync errors also affect this test. It cannot establish an actual track-limits violation.

The early solution started with straight-line scale, vehicle speed and yaw, then used 72 quality-weighted camera references, a continuous drift spline and soft road boundaries. Median displacement was 1.57 m, P95 was 5.74 m and the maximum was about 7.10 m. The fitted reference points were inside the main surface, an outcome directly affected by the constraint. We ran additional checks.

| Question | Data and result | Interpretation |
|---|---|---|
| How much does omitting views change the line? | Four rotating holdout groups across 49 usable views, median lateral difference 0.71 m, P95 2.02 m | References still share the same model and footage |
| Did projection improve? | 28 frames premarked, one excluded in advance for a cone split. At 960×540, 126 points across 27 frames had median error 23.45 → 13.24 px | 95 points improved. By per-frame median, 20 frames improved and 7 regressed |
| What still needs checking? | Nearby T4 frames about 52.1 → 3.6 px. One T11 frame 211.2 → 55.9 px | T11 retains a visible discrepancy. Check the island nose, white line and cone branch first |
| Do the endpoints meet? | Raw gap about 6.48 m, early fit about 7.17 m | Retain the timing boundaries without forcing closure |

Later the owner saw too much space to the right wall in the starting clay view. We rechecked the wall base and tower along with the left wall to avoid favoring one side. That local revision changed the first-frame camera-to-wall distance in the model from 5.618 to 3.015 m. Median pixel error for 30 nearby right-side marks fell from 19.827 to 1.611. This distance measures the virtual camera to the modeled wall. Actual tire clearance remains unknown. This revision came after the scores above.

## D · Evidence for a brief oversteer event in T6

We hid steering first and calibrated three-axis orientation, scale and bias outside 40–45 seconds. Logger yaw and lateral acceleration had opposite raw signs to the vehicle channels. Against the five held-out seconds, the calibrated axis combinations gave median absolute differences around 0.64°/s and 0.050 g. With positive yaw to the left, we measured how much farther the nose turned than the direction of travel in 0.60-second windows of sustained turning. Using only inertial data and speed, 41.96–42.56 seconds ranked first.

Then we revealed the vehicle channels. Steering is handwheel angle, positive left and negative right. Yaw is in degrees per second. The rear/front difference is normalized on straights.

| t (s) | Handwheel ° | Yaw rate | Pedal | Rear/front delta |
|---:|---:|---:|---:|---:|
| 42.00 | +67.4 | +31.7 | 57% | +5.1% |
| 42.28 | −16.2 | +34.5 | 91% | +7.3% |
| 42.56 | −97.6 | +16.9 | 100% | +9.7% |
| 42.62 | −103.0 | +9.6 | 100% | +9.6% |
| 42.80 | −37.3 | +0.5 | 100% | +8.4% |
| 43.30 | +20.4 | +5.7 | 100% | +0.4% |

![T6 right front at F1024, 42.625 seconds, near peak handwheel correction. Calculate road wheel angle with the steering ratio.](../assets/stills/f1024.jpg)

Near the peak the car was in fourth at about 6669 rpm, 0.93 g left and near-zero front brake pressure. The body was still rotating left while the handwheel corrected right. Yaw and wheel-speed difference then decayed and the handwheel returned left. Requiring opposite signs and magnitudes over 10° and 3°/s respectively left 21 consecutive filtered samples, about 0.42 seconds. Use the steering ratio to convert handwheel to road wheel angle. Hold the right fender view through recovery while the nose continues to follow yaw.

From 42.00–42.62 seconds, vehicle yaw, the calibrated gyro and static front-camera features indicated about 18.24°, 17.85° and 17.03° of leftward rotation respectively. The GPS tangent turned about 12.91°. By Chapter 04's definition, tangent change minus heading change was about −5.34°. The CAN inertial approximation gave −6.36°, calibrated IMU about −7.07° and animation about −5.58°. These are **changes in sideslip** over a shared window. An absolute angle of 5–7° at an individual frame is unsupported. In 180 sensitivity runs varying timing, speed source and bank projection, results ranged from roughly −8.39° to −3.13°. The runs share data and provide no probability estimate.

**Counterexample.** At 9.70 seconds in T2 the normalized wheel-speed difference reached +14.4% at about 30% pedal. At 10.08 seconds the handwheel briefly moved left by only about 4.1° while the car continued right. Both inertial estimates changed by only about 2°. We retained possible minor slip and pronounced body impact without adding an equally dramatic tail slide and sustained tire squeal. An earlier T6 inertial anomaly occurred with continuous left steering and about 6° of road bank. Check gravity projection first.

## E · Recover vibration consistently across the lap

The first version smoothed away much of the abrupt motion at 9–10 seconds. The revision kept low-frequency attitude, short-window gyro residuals, vertical impacts and the camera mount separate. Estimated gyro and vertical acceleration delays in this calibration were about 24 and 19 ms respectively relative to source exposure. Apply the same bands and gates to all reliable windows. Downweight weak optical flow, obstructions from other cars and mount resonance.

One check fitted rotation to static background features over three consecutive frames, took second differences at an equivalent 30 Hz and converted with a focal length of about 533 px. For 30 samples between 9 and 10 seconds the RMS values below are in equivalent pixels/frame².

| Source | Roll | Pitch | Yaw |
|---|---:|---:|---:|
| Recording | 1.625 | 0.920 | 0.699 |
| Smoother version | 0.668 | 0.351 | 0.576 |
| Revised version | 1.614 | 0.857 | 0.662 |

Calibration and comparison used the same source. Visible motion amplitudes now agree more closely. Suspension travel remains unknown. Check transient phase as well, since random noise can inflate RMS.

## F · Review sound, kerbs and cameras together

The source recording first helped identify event times. We synthesized all final effects. At about 6669 rpm in T6, a six-cylinder four-stroke fires at roughly 333.45 Hz. The recording showed a nearby peak around 332 Hz. Tire sound follows wheel-speed difference, lateral G, pedal and the reviewed correction window. Exterior shots reduce cabin impacts and slightly favor tread sounds. A vertical overhead view around 50 seconds shows the full arc of the sweeper.

The owner reported that the new brakes were quiet on the day and requested the usual squeal. We logged it as sound design. The project used five resonance modes with onset at 3.0 bar, release at 1.6 bar, 36 ms attack, 132 ms release and a −19.8 dB level setting. The public example uses generic dual-frequency synthesis. Synthesized squeal gives no evidence of mechanical condition.

The owner also expected deeper left-kerb contact around 75 seconds. We checked tire coverage first and then isolated the kerb stems. The table gives measured relative amplitudes from one mix revision, referenced to T10 entry. All intervals are lap-time audio review windows.

| Section | Seconds | Profile | Sample peak ratio | Max 50 ms RMS ratio |
|---|---|---|---:|---:|
| T2 apex | 8.70–9.94 | Wide flat paint | 0 | 0 |
| T10 entry | 74.90–76.12 | Serrated | 1 | 1 |
| T10 apex | 77.54–78.76 | Raised | 0.069 | 0.074 |
| T10 exit | 80.40–81.16 | Serrated | 0.264 | 0.262 |
| T11 wide paint | 87.32–89.38 | Flat | 0 | 0 |

At T2 strong body motion can coexist with a silent flat-paint stem. At T10 the right crest clearly lifts the wheel and warrants only a light thump on the way down. Combining impact, tooth rumble and scrub into one trigger loses these distinctions.

![T10 apex, F1881, a distant 97 mm view. Compare the left-front close-up at 75 seconds to distinguish the raised right kerb from the serrated left.](../assets/stills/f1881.jpg)

## G · What to recompute after model changes

The last visual adjustment lowered the body 12 mm at the front axle and 7 mm at the rear, adding about 0.116° nose-down rake over a 2470 mm wheelbase. Holding wheel-center paths fixed, we rechecked 181 edge points under the splitter. At 78.34 seconds the model suggested 3.65 mm of local penetration. A smooth local lift of up to 4.65 mm retained about 1 mm of clearance. This solved a rendering intersection. Without a real contact sensor there is no basis for adding a metallic scrape.

When changing only the sprung body, recheck appearance, camera extrinsics, wheel arches, splitter and cuts. Changes to kerb location, track width, orientation, speed, clocks or path also require fresh four-wheel contact, coverage, vibration and audio calculations, followed by the same holdout checks. Deliver a record of each change with the downstream files it affects.
