# Start at the hubs and match the camera

[Chinese edition](registration.zh-CN.md)

Compare **the same physical quantity** on both sides. Nominal tire diameter, unloaded outside diameter, loaded hub height and rolling radius serve different purposes. Until camera and ride height are settled, an apparently short nose could simply be a camera position issue.

## The first ten minutes after import

1. Keep a read-only original. For external Blender files check provenance, disable automatic execution and look for scripted drivers, linked libraries, missing textures and fonts. See [Blender script security](https://docs.blender.org/manual/en/5.0/advanced/scripting/security.html). Record the current frame, camera, color transform and visibility in the working copy.
2. Choose a convention. Here we use metric units, 1 BU = 1 m and +Z up. Record the forward axis and whether left and right refer to the driver or the screen. Measure both axle centers in **world space**. Divide known by imported wheelbase for a uniform scale, then check against front or rear track width or a known part. Start with a common parent. Check negative or nonuniform scales, constraints and normals. Avoid applying transforms twice through a rig hierarchy.
3. Give stock and modified states separate rows. Track tires, rims, track width, camber, clearance, splitter, wing, lights, steering wheel, seats and decals by revision. If an old photo only verifies twin exhausts, retain the target wing. Organize collections by vehicle root → body and suspension → independent wheels, and current vs. previous configuration. Check users of shared data before independent edits.
4. Inspect wireframe, face orientation and textures. Log open boundaries, scale, material slots, corner normals, UV layers, mirrors and evaluated shape. Save a side view, front oblique and local close-up. The [mesh audit](audit-tool.md) can summarize geometry. Record visibility and lighting separately since the audit cannot cover shader graphs, animation and every instance.

## Establish ground contact

| Measurement on one wheel assembly | No. 159 example | Use |
|---|---:|---|
| 19-inch nominal bead seat | 482.6 mm | 19 × 25.4 applies to this circle alone |
| Outer rim lip in model | About 530 mm | Verify the outermost visible metal independently |
| Unloaded tire diameter | 668.02 mm | Undeformed profile |
| Static hub height | 323 mm | Level-ground contact check |
| Effective rolling radius | 329 mm | Distance traveled to wheel phase |

The last three values apply to this model. Recheck for each vehicle, load and pressure. Project each contact point onto the local road normal and inspect signed gaps individually. When lowering, hold all four patches in place. Check body pose against wheel centers using the arch gaps and splitter clearance. Establish how much lowering the project already includes.

![Stock profile](../assets/case/ride-before.webp)
![New wheels and lower ride height](../assets/case/ride-after.webp)

*Tailai Lihe's C1 and J2, fixed 72 mm side view. Both wheels and stance changed. The estimated 32 mm drop was a styling choice at that stage. Springs alone cannot explain all differences.*

## Match a camera by hand

- **Orient and frame.** Keep the original. Log flips, undistortion and cropping. Match output dimensions and pixel aspect to the processed image. Add the photo as a translucent camera background and keep an uncropped version for checks.
- **Choose stable points.** Use only hubs, glass corners, mirror bases, hinges or bracket holes that will stay fixed. Span the front, rear, near and far sides and reach toward the edges of the frame. For a nose edit exclude the badge, lamp tips, slots and front hood edge. Assign stable point IDs.
- **Frame first, then refine focal length.** Use horizon and verticals for roll, relative visible areas for yaw and height. Roughly align the two wheel centers and middle of the body. Vary focal length and distance together to keep subject size constant. Reject solutions using relative wheel sizes, rim ellipticity and projected overhangs. Focal length alone changes framing.
- **Measure each residual.** Record `e = √((u_pred−u_obs)² + (v_pred−v_obs)²)` per point. Report RMS, worst point and direction separately for fit and holdout. For contours, measure perpendicular to the target edge. Tangential drift of densely sampled points can exaggerate error.
- **Cross-check.** Lock this solution, then independently calibrate another angle with the same geometry. On an 8 px feature a 3 px error is substantial. Set acceptance limits by local span, blur, repeated pick scatter and delivery resolution. Tailor the tolerance to each part.

## Repeatable fitting with 3D anchors

Run the fictional calibration fixture in the [camera guide](camera-tool.md) before replacing it with your own points. The tool uses [OpenCV PnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html). Correct a shifted principal point or distortion first. Pair horizontal focal information with the appropriate sensor width. Keep native frame, equivalent focal length and physical lens conventions consistent.

- `fit` and `holdout` divide anchors in one photo. The example has 9 fit points, 3 checks and 1 occluded point. It selects 50 mm from 35, 50 and 70 mm with errors near 0.36 and 1.43 px. Candidate ranking ignores holdout error.
- The inventory's `check` reserves **an entire second photograph**. Once used for an edit, that picture becomes development material. Reserve a fresh one for acceptance.
- Check whether parts hide each target. A point on the far side still projects into pixels. Verify the first visible surface separately. Single-view scale and distance are coupled, so supply an independent dimension.

| Residual pattern | Check first |
|---|---|
| Everything shifts together | Orientation, center crop, lens shift and image origin |
| Center fits, edges bend together | Distortion, panoramic stitching, digital stabilization and asymmetric crop |
| Opposing near and far size errors | Focal length and distance pair, depth distribution |
| Upper body fits, arch misses tread | Ground contact, tire outside diameter, suspension height and revision |
| Fixed references fit, same component fails in another view | Freeze the camera and repair that component's geometry |

**The No. 159 nose.** One fit improved from about 5.66 to 0.67 px while a local upper edge still missed by about 6 px. For a second camera, we excluded the nose contour scheduled for editing. The same local span measured about 12 px in the photo and 11.2 px in the model. Save a crop of the worst residual. A mean can conceal the most obvious defect.

Workflow and No. 159 images © Tailai Lihe · [Credits and usage](../NOTICE.md)
