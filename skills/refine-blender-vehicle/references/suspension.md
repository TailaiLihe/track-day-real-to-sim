# Why tires clip through the arch

[Chinese edition](suspension.zh-CN.md)

The car has a gap above its tires on level ground. On a kerb, the gold stripe suddenly ends at the tire shoulder. Lock the frame and the camera relative to the body. Inspect tire and arch in isolation while keeping their parents, constraints and deformers.

| Earlier replay with the stripe hidden at the shoulder | Revised path with a continuous stripe over the tire |
|---|---|
| ![Right front tire protrudes through the fender beside the louvers](../assets/case/jounce-before.webp) | ![Clearance below the louvers after correcting the pose](../assets/case/jounce-after.webp) |

*No. 159 GR Supra · Sonoma F1622 · Blender Cycles · 33 mm. Images © Tailai Lihe, for display with this tutorial only. [Credits and sources](../NOTICE.md)*

## Start with a single frame

We lowered No. 159 while preserving the wheels' original world paths. The straight looked right. Our first review checked the splitter against the road. On the kerb the wheel rose but body heave, roll and the hub's motion relative to the body had yet to be reconciled.

1. **Locate the symptom in the original shot.** Check the order of stripe and shoulder occlusion. Confirm with a section and evaluated geometry. The arch can legitimately hide the top of the tire. The event may follow the reported time. Trace initial contact, peak, departure and rebound.
2. **Measure in body coordinates.** Take rigid body matrix `B`, hub world position `C` and straight-line baseline `C₀`. Compute `p = inverse(B) × [C, 1]`, then subtract baseline `p₀` expressed in the same body frame. Retain separate lateral, longitudinal and vertical columns plus axle direction. Use a hub empty. A point on the spinning rim cannot track the hub.
3. **Separate three heights.** Log kerb height above pavement, hub rise relative to the body and spring shortening independently. With the lowered neutral pose as zero, the right front hub's body-space Z offset in this shot changed from about **+54 mm** to **−3 mm**. Negative means slight extension past neutral. These are same-frame readings from two animations. Their difference does not measure penetration.
4. **Test intersections.** Both shots use 33 mm and differ in body-relative camera translation by less than 0.1 mm. Run this chapter's script against fender and gold film separately. Both intersected the right front tire in the old pose. Neither intersected after the fix. Light, material and outer panel stayed fixed. This is a single-frame geometry check. It cannot validate the full lap or a physical car.

## Identify components before reconstructing motion

| Evidence | Best source | Consequence of a mistake |
|---|---|---|
| Wheels and alignment | Tire width and shoulder, rim offset (ET), spacer, static camber and toe, ride height datum | Nominal diameter misses the shoulder. A spacer may be counted twice |
| Remaining arch parts | Wheel-off photos of this build, louver backs and both ends of each well, logged by axle | Without a liner the hood return, lamp shell or duct may still interfere |
| Kinematics | Manufacturer travel data, K&C curves, measured pivots in one frame or hub position and axle direction at multiple travel states | A profile misses lateral travel and toe. Static negative camber gives only the initial angle |
| Springs and stops | Rate and units, independent spring and damper positions, onset of bump stop contact | Using a separate rear spring ratio on a true coilover can nearly halve the computed wheel rate |
| Dynamics | Actual road wheel angle, travel sensors, wheel loads, synchronized footage, kerb width and crossfall | Confusing steering wheel and road wheel angles or converting full kerb height to compression |

Start with the base, manuals and same-configuration photos. Ask the owner about decisions that change the math. Are the rear liners still fitted after removing both fronts? Is the rear spring on the lower arm or around the damper? For No. 159, **only the front liners were removed, rear liners remain, and the rear spring is coaxial with the damper**. Keep metal wheel housings, lips, louvers and brackets. On a mixed mesh remove only confirmed liner faces and inspect the remaining materials and rear arches.

## Turn travel into a wheel path

Write down the local vehicle convention. The description below uses left, forward and up. Check actual axes, units, mirrors and parent inverse matrices first.

1. Hold the sprung body fixed. Sample each corner at rebound, neutral, compression and near the stop, at straight, inward and outward steering. Record `hub xyz, unit axle vector, knuckle pose, spring length, source` at each point. Preserve actual left-right differences. If data are missing, use a conservative range test and label it an estimate.
2. With travel curves, interpolate hub and axle at matched steering conditions. Check intermediate points for overshoot. Given only reliable pivots, specify hub height and steering, then solve lateral and longitudinal displacement and knuckle rotation. For each rigid link check `|C + R · qᵢ − Pᵢ| ≈ Lᵢ`. Here `qᵢ` is the outer joint in knuckle space, `Pᵢ` the inner body pivot and `Lᵢ` the link length. Seed each solve with the previous pose. Log the largest closure error and any jumps.
3. [Toyota's GR Supra chassis description](https://newsroom.toyota.eu/2020-toyota-gr-supra-20-dpl/) identifies a double-joint MacPherson front and five-link rear. Preserve both independent lower front ball joint constraints. Check the strut axis and upper pivot. Use the tie rod or known road wheel angle. Solve rear toe and camber changes from the five inner and outer pivot pairs. Re-establish the strut direction for changed top mounts. If photo estimates cause branch switching, anomalous toe or large fore-aft shifts, check axes and pivots. For visuals only, constrain unstable degrees of freedom and label the approximation.
4. **Apply static camber once.** Inspect wheel children, baked axes and the source mesh. If a child already carries neutral camber, add only rotation relative to neutral on its parent. For absolute samples use `ΔR = R_sample × inverse(R_neutral)` in a shared frame. Avoid deriving travel from `lateral shift = compression × tan(camber)`. Different linkage layouts can share a static angle.
5. Rig the body and four wheels independently. Hub, disc and rim spin about the axle. The caliper follows the knuckle only. Ground deformation must track the road. Avoid rotating a flattened contact patch to the top with the rim. Verify contact, steering and contact shadow.
6. Solve heave, pitch, roll and relative hub travel together for ground contact and clearance. Increase resistance smoothly near limits. Check rebound and opposite-side unloading. Front and rear reach the same kerb at different times. Recheck splitter, floor and exhaust. If contact and clearance conflict, revisit tire shape, pivots, kerb and available travel. Save failed poses for review.

## What does 16K mean at the wheel?

Define leverage ratio as `L = vertical wheel travel / spring travel`. For a locally constant ratio the spring contribution at one wheel is `k_wheel = k_spring / L²`. With the reciprocal convention `r = spring travel / wheel travel`, use `k_wheel = k_spring × r²`. A measured travel ratio already includes installation angle. Avoid a second cosine factor. See [OptimumG's motion ratio explanation](https://optimumg.com/wp-content/uploads/2021/10/racecar-2020_11.pdf).

The owner confirmed 16K main springs front and rear, interpreted as `16 kgf/mm × 9.80665 = 156.91 N/mm`. The [HKS GR Supra development sheet](https://www.hks-power.co.jp/product_search/product/download/4647/ja_en/80300-AT023.pdf#page=46) and [product specifications](https://www.hks-power.co.jp/en/product_db/hipermax/db/31743) list rear spring and damper positions separately. We assume the modified car retains the original damper pivots. HKS supplies the ratios. The rates below are calculated here.

| Same 16K main spring | Leverage L | Wheel rate N/mm | Wheel travel for an added 1 kN |
|---|---:|---:|---:|
| Front strut | 1.18 | 112.7 | 8.87 mm |
| True rear coilover at damper | 1.20 | 109.0 | 9.18 mm |
| Separate rear spring position for comparison | 1.69 | 54.9 | 18.20 mm |

This small-displacement, quasi-static estimate includes the main spring alone. Preload, helper spring coil bind, changing leverage, anti-roll bars, tires and stops also matter. Dynamic replay requires damping, mass, velocity and road input. **16K alone cannot establish maximum travel** or the actual load in one frame. List manufacturer values, owner confirmation, calculations and visual fits separately.

## Run a check in Blender

[check_sweep.py](../scripts/check_sweep.py) reads animated poses using Blender's [dependency graph](https://docs.blender.org/api/current/bpy.types.Depsgraph.html) and [BVH triangle queries](https://docs.blender.org/api/current/mathutils.bvhtree.html). The first exercise needs no vehicle model. Run from the skill root with new output files. Replace `blender` with a local executable path as needed.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_sweep.py -- --demo --substeps 1 --output integer.json
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_sweep.py -- --demo --substeps 4 --output quarter.json
```

A fictional ring misses the thin plate overhead at frames 1 and 2. The first command samples 2 poses and reports 0 intersections. The second samples 5 and finds one at **frame 1.5**. Denser sampling reveals the event. The analytic fixture contains no No. 159 geometry or vehicle data.

Replace the names below with **actual mesh names**. For intersection checks alone, omit `--body` and `--hub`. Repeat for the other side and remaining wheels.

```sh
blender -b --factory-startup --disable-autoexec car-copy.blend --python-exit-code 1 -P scripts/check_sweep.py -- --wheel "Tire FR" --obstacle "Fender FR" --obstacle "Vent underside FR" --body "Sprung frame" --hub "Upright FR" --start 80 --end 90 --substeps 4 --output front-right.json
```

- **Select objects.** Use the real tread and shoulder mesh. Repeat obstacle arguments for the outer arch, inner return, louver backs, fitted liners, spring seats and lines. Read decorative film and structural parts separately. Duplicate names, hidden objects and objects without triangles raise errors. On a copy, realize instances and convert curves, collection instances and geometry node instances to evaluable meshes. Check viewport and render modifier differences. Have a trusted author bake rigs that require automatic script execution.
- **Read the report.** `sample_count` includes both ends. `first_hit / last_hit` mark the first and last positive samples and may enclose gaps. For each sample `rows` gives `frame`, optional `hub_body_mm` and per-part `triangle_pairs`. Counts depend on mesh density. Use them for localization. By default at most 256 vertices per mesh probe the opposing surface. `sampled_distance_mm` can overestimate minimum clearance, especially between long edges. Disable probes with `--probes 0`. With `--strict` an intersection raises an error after report writing. Combine with `--python-exit-code 1` for a pre-render check.
- **Units and scope.** Verify scale with a known wheelbase. The script uses `1 BU = 1000 × scale_length mm` even for unitless scenes. The body reference needs unit scale and right-handed orthonormal axes. The script leaves the project unsaved and restores the frame on exit. Keep reports with local object names and optional hub records private.
- **Sampling limits.** The tool checks supplied poses. Generate suspension motion separately. Surface tests may miss containment, brief grazing and some coplanar cases. Floating-point precision affects near contact. Recheck neighboring poses and shutter intervals. Increase density by 2, 4 and 8 times until the conclusion stabilizes. For critical shots add continuous collision detection or conservative swept volumes with error bounds. Use these results for visual modeling only.

## The next time ride height changes

Keep the original straight camera and kerb frame. Record baseline height, tire revision, suspension setup, axes, tightest obstacle per wheel, event time and untested intervals. Rerun after changes to height, diameter, track, camber, spacer, steering, kerb or top mount. **Splitter clearance, a static arch gap or hiding a clash from another view** cannot establish tire clearance on its own.

Workflow and No. 159 images in this chapter © Tailai Lihe · [Credits and usage](../NOTICE.md)
