# Metallic flakes and clearcoat reflections

[Chinese edition](finishes.zh-CN.md)

Aim a long white strip at a curved panel. The clearcoat controls the sharp edge of the reflection. The base controls the broader silver tones around it. Give each layer its own normal to keep flakes visible beneath a readable window frame. Complete the [plain-surface check](surfaces.md) first. Paint noise can hide a crease.

## Trace back from the output

In the Shader Editor, find the Material Output used by the active renderer. Follow Surface back through Mix Shader, the two Principled BSDFs and their inputs. Inspect groups, texture color spaces, masks, drivers and shader displacement. A wired socket usually bypasses its displayed default. Preserve an original branch and isolate a copy for the test object only.

This approximates **clean areas** of the No. 159 Laguna H1 shell and front bumper from live `Porcelain` and `Pearl fascia` nodes. The project also uses regional wear and masks. These are creative settings. They do not measure optical constants or paint thickness. Rebuild the main path without a car using [Principled BSDF](https://docs.blender.org/manual/en/5.0/render/shader_nodes/shader/principled.html) and the [silver paint lab](paint-tool.md).

## Build a silver paint sample

1. Set 1 BU = 1 m, unit scale and **Object** coordinates. For continuity across parts, use one coordinate reference that moves with the car. Keep texture fixed to bodywork in motion. Enter linear RGB once and avoid reinterpreting those numbers as sRGB.
2. Create Principled A and B with the table below. Feed Geometry Normal into Coat Normal for a smooth start. Inspect light strips, reflected objects and silhouette. Enable base flakes, then add low, middle and fine coat frequencies in order.
3. Connect A to the first and B to the second Mix Shader input. Use Fac **0.515** and connect to Material Output Surface. Each branch has its own base with identical coat inputs. One coat per branch is sufficient.

| Input | A · narrow silver reflection | B · broad flake reflection |
|---|---:|---:|
| Base Color, linear RGB | (0.417, 0.454, 0.512) | Same as A |
| Metallic | 0.774 | 0.597 |
| Roughness center | 0.157 | 0.409 |
| Roughness range | 0.141928–0.172072 | 0.378–0.440 |
| IOR / Specular IOR Level | 1.48 / 0.206 | Same as A |
| Height for Normal | 3D Voronoi F1 Color, Scale 951 | 3D Noise Fac, Scale 191, Detail 2.5, Roughness 0.589 |
| Bump Distance / Strength | 89 µm / 0.047 | 105 µm / 0.021 |
| Coat Weight / IOR | 0.91 / 1.497 | Same as A |
| Coat Roughness | 0.0172656–0.02178 | Same as A |

**Roughness wiring.** Feed the fine Noise Fac below into Value on two Map Range nodes. Map 0.255–0.751 to the respective base ranges above with Clamp. Map middle Noise Fac from 0.214–0.776 into the shared Coat Roughness range. Keep raw 0–1 noise out of the coat roughness input.

**Separate coat chain.** Create three normalized 3D Noise nodes. Feed each Fac into its corresponding Bump Height. Chain each Bump Normal output into the next Normal input. Connect the last output to **Coat Normal** on both A and B. Each flake pattern drives only its own base **Normal**.

| Layer | Scale | Detail | Noise Roughness | Bump Distance | Strength |
|---|---:|---:|---:|---:|---:|
| Low | 4.31 | 2.16 | 0.570 | 179 µm | 0.25745 |
| Middle | 104 | 2.664 | 0.540 | 12.8 µm | 0.17497 |
| Fine | 1034 | 1.716 | 0.582 | 3.5 µm | 0.14685 |

`1 µm = 0.000001 m`, so 179 µm uses Distance `0.000179` here. Units, object scale and coordinate source affect the result. Noise Scale does not directly measure flake diameter. Feed external height textures as Non-Color into [Bump](https://docs.blender.org/manual/en/5.0/render/shader_nodes/displacement/bump.html) Height. Decode tangent normals as Non-Color with [Normal Map](https://docs.blender.org/manual/en/5.0/render/shader_nodes/displacement/normal_map.html). Verify UV and green channel convention. Use a dedicated height input for height maps.

## Which layer fails in this view?

| Symptom | Change just this | Interpretation |
|---|---|---|
| Highlight breaks at one point | Sweep a long reflection over plain gloss | If the break stays put, check sections, normals and duplicate faces |
| Silver appears flat | Keep the material, rotate camera or environment boundary | If curvature returns, preserve the material. See [same car, different shots](rendering.md) |
| Flakes show but coat looks sandy | Feed clean surface normals into Coat Normal | Once sharp, restore perturbations layer by layer while keeping the base |
| Soft only in motion | Lock the frame, disable shutter blur, then test depth of field separately | If static detail holds, measure exposure displacement and check denoising on fine lines |
| Gray partway through the pipeline | Test the same linear input with both ends' View Transform, Look, exposure and display encoding | Rule out double tone mapping before editing the base |

## Carbon fiber, glass and rubber

**Woven carbon.** Count repeats in a measured close-up. Give 2×2 twill its own UVs. Check physical size and diagonal with a grid. Offset interlocking warp and weft by two cells. Use tangent reflections and shallow height for bundle variation. Map graphics separately. Match scale and complete boundaries across hood and fender materials, orienting by actual cut panels. Distinguish forged chips from weave. Reduce crisp polished reflections under the splitter while keeping the weave. Keep gold strips flat.

H1 Wrap used coat roughness near 0.036 and IOR 1.501. The later 07 static fender used a separate material with Coat Weight / IOR / Roughness near 0.893 / 1.472 / 0.057. Log both versions separately. When a repeat falls to one or two pixels, attenuate fine bundle gloss and normals before the main weave frequency. Preserve average values and reflection. H1's custom nodes used a pixel angle correction of `1.04 × 36 / (1280 × 55) ≈ 0.0005318` from sensor width, pixel width and focal length. That empirical factor belongs to these nodes. Retest projected distance and angle when changing cameras.

**Windshield.** Separate glass, black ceramic border, wipers, reflective decals and cabin. Check for coincident panes and reversed faces. H1 used Fresnel IOR 1.516 between glossy reflection and refraction with roughness near 0.009 and 0.0068 respectively. Refraction linear color was about (0.797, 0.857, 0.868). Transparent shadow rays were an artistic choice. Recalibrate for a real double interface with thickness or another renderer. At normal and grazing angles look for sky reflections and faint dash and seat detail.

**Tires.** Separate sidewall and tread. Example values are metallic 0, coat weight 0 and IOR 1.46. The sidewall uses Specular IOR Level 0.247, roughness about 0.600–0.753 and Bump 55 µm / 0.194. Tread uses 0.139, 0.674–0.827 and 95 µm / 0.275. Keep shoulder curvature and contact flattening. Avoid bright plastic lettering. Place wear where contact, heat or dust support it. Disable the wear mask during diagnosis and vary roughness by material.

Workflow and settings © Tailai Lihe · [Credits and usage](../NOTICE.md)
