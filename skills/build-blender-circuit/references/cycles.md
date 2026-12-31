# Reproduce the shot before increasing samples

[Chinese edition](cycles.zh-CN.md)

| Laguna Seca · Camera check | Same view · Color and reflections |
|---|---|
| ![Clay onboard showing hood height, crest and kerb](../assets/case/hood-clay.webp) | ![Onboard render with sky reflected in the hood and barriers streaking along the direction of motion](../assets/case/hood-color.webp) |

Both images come from Blender. Judge the camera by the hood's upper edge, kerb and crest relative to one another. Compare the same image area against the recording. A crop change can look like a road-width error. See [vehicle checks](vehicle.md) for panels, paint and clearcoat normals.

## Place the onboard camera in 3D

Without telemetry, start by [solving pose with calibration and 3D landmarks](pose.md). Mark a video-only reconstruction as relative when no scale is known.

1. **Set timing.** Keep each PTS and the original time base with the [frame index](capture.md). Find shared events such as a bridge shadow crossing a fixed part of the car, a kerb strike or a steering peak. Spread these over the beginning, middle and end to fit `t_telemetry = a × t_video + b`. Count frame errors on unused events. With one sync point solve only offset. Fit separate pieces across edits, GPS pauses or source changes. At 30 fps a car at 45 m/s moves 1.5 m in one frame. Choosing the wrong frame moves apparent cone and sign locations.
2. **Set intrinsics.** Calibrate at the same resolution. Record focal lengths fx and fy in pixels, principal point, distortion model and stabilization state. For square pixels and horizontal fit use `lens_mm = fx × sensor_width_mm / image_width_px`. A crop changes principal point and field of view. With an unknown camera estimate from long straight lines and measured rectangles. Follow the [tracking manual](https://docs.blender.org/manual/en/5.0/movie_clip/tracking/clip/editing/track.html) to pick stationary textured features. Exclude highlights, clouds, windshield dirt, hood and cars ahead.
3. **Set extrinsics.** Rotate the fixed antenna-to-camera offset by body orientation into world space and add it to antenna position. Base the pose on the road and keep body pitch, roll and steering independent. A Blender camera looks along local −Z with +Y up. Verify 3D landmarks against corresponding pixels at several depths and across all four image corners. For coplanar controls constrain height and focal length and document the degeneracy. Initialize each new frame from the previous pose. Reserve poles, bridges and wall corners from the fit.
4. **Choose a distortion pipeline.** Compare rectified video with an ideal camera or distort the ideal render once. Match dimensions, crop and black-bar convention. A focal length adjustment alone cannot handle ultrawide edges. Laguna used B3 for lens tests and B4 as a straight-line holdout. Edge error fell from about 16–26 px to 0.8–2.4 px. Optional lens coefficients apply only to that camera and model. The cinematic output leaves this layer off by default.
5. **Grade the evidence.** Mark near, middle or far distance, visibility, pixel error and camera translation and rotation adjustments for each observation. At Sonoma the median difference between telemetry and fitted camera was about 1.85 m, P95 about 6.29 m. This combines mounting offset, position and timing effects. It cannot measure one device's error. Keep raw and corrected camera paths available for comparison and record every adjustment.

## Give each render a purpose

| Question | Starting settings | Inspect |
|---|---|---|
| Layout, walls, kerbs and intersections | 640×360, Cycles 4 spp or Solid, fixed camera, depth of field and blur off | Shape, contact, sight distance and endpoints |
| Material and color temperature | About 1056×594, 12 spp, retain an undenoised image | Major material faults. A small image can hide wire patterns |
| Matched-light review | 1920×1080, fixed 24 spp, adaptive off, same seed, denoising and bounces | Compare revisions first, then the recording |
| Short animation | Thunderhill example at 1280×720, 30 fps, 8 spp, denoising, per-frame seed and 0.18-frame shutter | Mesh jumps, grass flicker, reflection drift and motion direction |
| Final output | Native-size crop of the hardest area. Try 24, 48 and 96 spp with different seeds | Choose full-sequence settings after noise and temporal stability meet project limits |

spp means samples per pixel. For [adaptive sampling](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/sampling.html), identify caps and record noise threshold and actual duration. These starting points span different project stages. Distant trees and wire, reflective glass and fine shadows may need more. Log tests in [renders.csv](../assets/templates/renders.csv). Preserve pavement detail with linear floating-point OpenEXR and lossless PNG with the display transform. Keep normals, depth and masks as data outside the display curve.

**A repeatable first test.** Select Cycles under Render Properties. Keep a baseline of the objects and World. Start with 4 total, 2 diffuse, 2 glossy and 4 transmission bounces. Test transparent bounces separately for leaves and layered fences, increasing until the background stops darkening. Start unclamped to locate noise. After clamping inspect sun reflections and paint for lost intensity. In Render Layers keep Combined, noisy color, Denoising Albedo/Normal, Mist, Z and necessary material masks. Use the same device and denoiser for comparisons. Log actual settings separately from these suggestions.

**Display management.** Use the same [OpenColorIO display pipeline](https://docs.blender.org/manual/en/4.5/render/color_management.html) for both revisions. Read Base Color in the source color space and Normal, Roughness, Height and weights as Non-Color. Fix AgX and one Look. Check gray card, white line and saturated red paint before adapting lighting. Thunderhill sun used AgX, Medium High Contrast and −0.432 EV. A Laguna sun study used +0.957 EV with heading-dependent metering. Their world lighting differed. Applying AgX again to a tone-mapped onboard JPEG invalidates the comparison.

## Why 96 samples can still look like a game

We compared caps of 24 and 96 samples on 24 Laguna road regions. In each region we took the absolute difference between median display luminances. The median of those 24 differences was about **0.43/255**. More samples were unlikely to correct the overall road brightness, though noise and aliasing could still differ. After material, lighting and imaging changes the mean absolute error of regional medians against footage fell from about 29.00 to 4.67, with two regressions. These views informed tuning. Validate on another lap or untouched scenes.

| T8A · Fixed road region, 8-bit display | Median | P90 − P10 |
|---|---:|---:|
| Recording | 116.78 | 15.28 |
| Revision 6 | 116.91 | 28.63 |
| Revision 7 | 113.77 | 20.86 |

Revision 6 almost matched middle gray but had excessive contrast. Revision 7 reduced local rubber contrast, bringing dark marks closer while moving middle gray several levels away. Inspect spatial distribution beyond the histogram. Subtract Gaussian blurs at σ=2.5 px and 7.5 px, split into 16×16 px tiles and compare the median within-tile standard deviation. If fine flecks fall but medium blotches remain, inspect rubber and overlap weights in projection. Repeat a different check in the [asphalt example](asphalt.md).

## Add lens effects one at a time, last

- **Motion blur.** [Cycles measures shutter in frames](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/motion_blur.html). Exposure seconds equal shutter divided by actual fps. At 30 fps, 0.18 gives about 1/167 s. To try 1/640 s at 30 fps enter 0.046875. Check direction on brake boards, grass and rims. A body-mounted view should show different streak lengths on the nose and background. Camera and objects must have evaluable motion across exposure subframes.
- **Sharpness and glass.** Use absolute differences in neighboring grayscale pixels at the same display size to check bridge lettering. Laguna B3 measured 0.874 in the recording, 0.861 in unsoftened motion and 0.724 after softening. The original motion was already close. Disable extra blur during sharpness checks. For subtle windshield grime attach the mask to the camera and modulate by light incidence. Keep the layer off the road.
- **Grain.** In linear color before the display transform try `Y = max(0, luminance)`. Multiply a zero-mean monochrome random value by `0.00197 × sqrt(Y) + 0.000105` on a bypassable layer to avoid independent color speckles. These coefficients describe one lens test. Inspect shadows, sky and edge lines separately. Fix the seed for still comparisons and vary it per frame for film. Rule out sampling fireflies, waxy denoising and incorrect texture frequencies first.
- **Memory.** Measure peak usage during a short real move. One uncompressed 8192² half-float RGBA image takes about 512 MiB before mipmaps, acceleration structures, geometry and render buffers. Prioritize near pavement, signs and objects occupying large reflections before adding distant instances. VRAM headroom helps fit a larger scene. Verify speed and clarity on the intended shots.
