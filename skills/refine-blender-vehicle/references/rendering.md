# Why the silver paint looks real at seven seconds

[Chinese edition](rendering.zh-CN.md)

A small patch below the screen-right headlamp gives the most useful clue. **Find out what the paint reflects before changing the material.** Four things change together between the two circuits, including reflection direction, image scale, light position and relative motion during exposure.

![Laguna Seca clay rehearsal at seven seconds](../assets/case/laguna-clay.png)
![Laguna Seca color render at seven seconds](../assets/case/laguna.png)

*Laguna Seca · H1 · F1853 · 7.000 s in the edit. The 640 × 360 rehearsal and 1280 × 720 Cycles frame share framing. Environment, materials and motion effects vary by stage.*

![Same car from another camera at Sonoma](../assets/case/sonoma.png)

*Sonoma · A · F40. Both use a 55 mm camera looking back from ahead. The nose angle and size in frame change.*

## Rule out revision differences

We compared 1436 vehicle meshes individually. Original vertices, topology, corner normals, UVs, smoothing and face material assignments agreed. Of 258 materials, 257 matched. Animated taillights account for the difference. Steering and tire deformation can differ in the shot. Sonoma F40 comes from the V32 sequence. The project verification used the retained V33. A later static fender uses a separate weave. Match object names, frames, configurations and material outputs before judging images.

## Trace a reflection on the same paint

Sample a 5 × 5 grid at 4 px spacing below the H1 lamp, using the top left as origin. Reproject the sampled vehicle-local points into the second view. Count a point only if the first object matches and the 3D hits are less than 2 mm apart. Trace one ideal mirror reflection per point using smooth corner normals. Try a single point with the [reflection probe](probe-tool.md) in a light inspection scene.

| Metric | Laguna H1 | Sonoma A |
|---|---:|---:|
| Center pixel of matched patch | (722.5, 449.5) | (934.7, 400.9) |
| Reflection elevation above horizontal | +40.62° | −3.62° |
| Next intersection | Clear upward for 1800 m | Ground beside road at 7.72 m |
| Clear skyward rays / verifiable points this frame | 25 / 25 | 0 / 12, 8 tree hits and 4 ground hits |
| Total including four frames on either side | 225 / 225 | 0 / 115 |

A ray missing every mesh within range cannot tell us sky brightness. These fractions describe paths and occlusion only. Reflectance needs separate measurement. The left lamp sees sky in both shots and still looks different. Check scale and image motion next.

## Which point is the camera following?

| Shared 36 mm horizontal sensor, 55 mm lens | H1 | Sonoma A |
|---|---:|---:|
| Horizontal angle from straight ahead | +4.41° | −44.97° |
| Distance to car center | 8.45 m | 10.72 m |
| Aperture / focus distance | f/3.6 · 8.391 m | f/3.2 · 9.784 m |
| Camera to sun angle at car center | 100.85° | 48.16° |
| Image separation of matched points under lamps | 344.53 px | 136.39 px |
| Exposure path below right lamp | **1.65 px** | **9.55 px** |
| Badge path during exposure | 2.85 px | 11.87 px |
| Windshield path during exposure | 4.63 px | 4.66 px |

Both shots run at 24 fps with a centered 0.96-frame shutter. `exposure seconds = shutter frames / fps = 0.04 s`. Sample 9 equally spaced subframes in this interval. Project the same surface point into the 1280 × 720 frame and sum consecutive distances. In H1 a nearby road point moved 84.04 px while the patch under the right lamp moved only 1.65 px. Tracking the nose keeps the road fast. Surface motion alone cannot predict a moving highlight, especially while steering. See [Blender motion blur](https://docs.blender.org/manual/en/5.0/render/cycles/render_settings/motion_blur.html).

Choose an identifying detail and constrain the chase camera to a body reference clear of spinning tires. Focus at the depth of the detail. Disable depth of field and motion blur for material checks, then restore them individually. Improve tracking before shortening an excessive shutter. Doubling output width approximately doubles image displacement at the same framing and phase. More samples still render the same motion path.

## Lock the camera for a controlled lighting test

Use F28 from the earlier Sonoma V25. From A to B rotate the sun and update its associated shadows and sunlight depth map. Keep view, sky, paint and road fixed. From B to C keep side light and disable only local wear. Compare adjacent pairs. A and C differ in two variables.

| Matched region, median display gray | [A · front-biased](../assets/case/sun-front.png) | [B · side](../assets/case/sun-side.png) | [C · side, wear off](../assets/case/sun-clean.png) |
|---|---:|---:|---:|
| Stripe below badge | 221.4 | 152.6 | 152.6 |
| Nose | 175.8 | 147.0 | 147.0 |
| Bumper below lamp | 194.1 | 177.9 | 177.9 |
| Door recess | 83.4 | 138.2 | 138.2 |
| Rim | 62.1 | 113.3 | 113.3 |
| Splitter endplate | 35.1 | 70.5 | 36.5 |

Side light dims the badge stripe and lifts the door. Lowering exposure globally cannot do both. With wear disabled, the endplate darkens and all other medians move less than 0.04. Set lighting first and add wear where it helps. Reproduce all 18 readings from the supplied 16-bit PNGs using the [lighting script](light-tool.md). Display gray on a 0–255 scale cannot measure linear illumination or recover paint roughness.

## Build lighting you can explain

1. Place a long bright edge and a dark region around clean bodywork. Rotate the camera to catch their boundary. Look for curvature under the light, the door scoop and hood ridge. Check contact shadow under each wheel and consistent directional shadows near and far. Rotate sky and sun before changing materials and exposure.
2. H1 and Sonoma mix two 4K HDR skies, [Sunflowers Pure Sky](https://polyhaven.com/a/sunflowers_puresky) and [Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), at 0.25 with World Strength 2.01. Sun elevation 29°, Strength 5.97, linear color (1, 0.863, 0.732) and angular diameter 0.62°. Measured from +X toward +Y, azimuth is 207° for H1 and 259° for Sonoma. Match the relative camera and sun directions before copying world angles. Check for a strong existing sun in the HDRI.
3. Inspect what bodywork sees outside the camera. Offscreen road, barriers, trees and crests shape paint reflections. In studio work, bright cards and dark flags can locate missing reflections quickly. When changing environments, check the world map, sun projections and directional masks together to prevent conflicting suns.
4. Use a common depth basis for the car, road, buildings and distance in compositing. H1 used linear Mist from 0–560 m. The first 6.1 m stayed clear. The effect grew gradually beyond about 186 m with a custom distance coefficient near 1.63/km. Re-estimate these artistic settings for the distances and visibility of a new project.

## Cycles settings

H1 used Blender 5.2.1 LTS. The final script sampled on GPU and ran OIDN on CPU with High Quality Normals and Persistent Data enabled. Pixel filter width comes from `cycles.filter_width`. CPU is sufficient for generic coupons. Test small keyframe crops first, then raise bounce limits individually while watching shadows and transmission.

| Setting | Laguna H1 | Sonoma A |
|---|---|---|
| Sampling | Adaptive, min 24, max 96, threshold 0.011, fixed seed 159 | Same |
| Bounces, total / glossy / transmission / diffuse / transparent | 20 / 10 / 15 / 6 / 32 | 24 / 12 / 18 / 8 / 32 |
| Gloss and denoising | Filter Glossy 0.073, OpenImageDenoise High, Accurate, color + albedo + normal, follow reflections | Same |
| Pixel filter and clamp | Blackman-Harris, width about 0.974, direct 0, indirect 21 | Check this shot separately |
| Color | AgX · Medium High Contrast, exposure +0.264, Gamma 1 | Same transform, exposure +0.278 |
| Master frames | 1280 × 720, 24 fps, RGB 16-bit PNG | Same |

Compare fine lines in an undenoised crop and the result. If transparent parts turn black, check path depth, normals, thickness and stacked layers. Adjust path Filter Glossy separately from material roughness. For later grading retain scene-linear EXR and document the display transform. Avoid applying AgX twice to display-encoded PNGs. See [Cycles sampling](https://docs.blender.org/manual/en/5.0/render/cycles/render_settings/sampling.html) and [Blender color management](https://docs.blender.org/manual/en/5.0/render/color_management/displays_views.html).

Workflow, No. 159 tests and records © Tailai Lihe · [Credits, base and environment sources](../NOTICE.md)
