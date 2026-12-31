# Check a circuit with a car

[Chinese edition](vehicle.zh-CN.md)

Choose a corner where the tires cross a kerb and the body can reflect a barrier. Stop as a front wheel reaches the kerb. Look for tire penetration, identify the outside scenery in the door and follow the nose highlight around the panel. These checks help separate terrain, camera and material issues.

All images below are Blender renders from [Tailai Lihe's No. 159 Supra case](../NOTICE.md). Two circuits illustrate camera work. Older scene details are unsuitable as current survey evidence.

## 1 · Decide where to spend detail with clay

In a separate scene copy put car and track in one metric system. Measure wheelbase, tire diameter and a known road width to catch import scale errors. Retain the rig's suspension and wheel hierarchy. Check the driver eye point, real camera mount and virtual camera. Match footage to the recorded lens position.

**First operation.** Select Cycles in Render Properties. In View Layer Properties → Overrides → Material Override assign a neutral gray Principled BSDF. Press Numpad 0 for camera view and F12 to render. A global override makes windows and alpha-cut foliage opaque. Save another version preserving glass and alpha silhouettes to check occlusion. Look for intersections with blur off before restoring shutter for motion.

| Clay preview | Color render |
|---|---|
| ![Laguna front chase in clay, showing the lower splitter edge](../assets/case/laguna-clay.webp) | ![Laguna silver reflections and lateral shadow](../assets/case/laguna-color.webp) |
| ![Sonoma front three-quarter clay with shutter retained](../assets/case/sonoma-clay.webp) | ![Door, tire and pavement on the No. 159 at Sonoma](../assets/case/sonoma-color.webp) |

**Read across each row.** Laguna clay is 640×360 and color is 1280×720. At equal display width compare nose outline, narrow tire shadows and long far-side shadows. Fine texture sharpness is not comparable. Both Sonoma images are 1280×720. The rim and stands show motion while the door number stays legible. Multiple changes in materials, light and detail separate clay and color. Use the pair to check framing and action continuity. Save camera transform, sensor width, crop, lens, focus, shutter and vehicle pose for the same frame to inspect individually.

**Switch to onboard.** The Laguna crest used a 20.7 mm wide lens at f/4 focused at 11 m. Match the hood edge and vanishing point near the crest to the reference, then check the near width of the striped kerb. If distant detail matches and the foreground misses to one side, inspect lateral mount offset, height and distortion. Confirm in nearby frames that the error follows the same road patch before changing width. Convert focal length with sensor dimensions and crop.

## 2 · Measure each tire separately on the kerb

| High clay view for the line | Color for the tire and paint boundary |
|---|---|
| ![Laguna high clay view with the car close to the inside](../assets/case/contact-clay.webp) | ![Same frame in color as the car rides the kerb](../assets/case/contact-color.webp) |

This 101 mm high-angle pair uses 640×360 clay and 1280×720 color. One centimeter of penetration is almost invisible at that distance. Move to axle height, inspect tire shoulders from ahead and behind, then measure as follows.

1. Build a BVH from load-bearing asphalt and kerb triangles. Exclude paint decals, shadow cards, rails and vehicle. At crossings select the correct road level. Serrations in a normal map alone give a flat ray hit. Build the supporting geometry first.
2. At each frame transform the evaluated tire mesh to world space. Sample the inner shoulder, center and outer shoulder across the tread and both ends of the contact patch. Cast rays from above each sample and the local road along world −Z. Flag misses by position and inspect the mesh. Mark a missed ray as having no contact measurement.
3. For coordinates in meters use `gap_mm = 1000 × (tread_Z − road_Z_at_same_XY)`. Negative means penetration and positive means air. This is vertical separation. Measure surface-normal distance separately on banks. Record minimum by wheel, outer shoulder gap, tread width near the road and lowest splitter point. One touching vertex can leave the remaining tread floating.
4. Verify kerb side, line, path and wheel-center height first. Use a lattice for broad tire compression and Geometry Nodes Raycast and Set Position for local corrections. With Object Info in Relative mode transform the road and knuckle reference to tire local space. Let U be knuckle up and P a tread point in that frame. Cast from P + hU along −U. Choose h larger than expected penetration and ray length long enough to span the expected gap. Move only the contact region with hits on the target road layer along U by dot(Hit Position − P, U) plus desired clearance. Hit Distance is unsigned from the raised origin. Using it directly would lift the tire away. This case fades deformation weights over about 5 cm at the tire base while preserving roll and camber. Airborne wheels and blocks spanning grooves can have a gap.

**Measured result.** At the pictured instant the right front minimum vertical gap went from −11.963 mm to +0.092 mm. Revised splitter clearance was 61.829 mm. These values come from two mesh measurement passes. The paired pictures show rendering stages. The deepest penetration in the 69-frame shot actually involved the right rear ten frames later. Check quarter-frame increments around the strike for a rear tire cutting into a peak after a successful front pass. This verifies animation geometry and cannot estimate real suspension load.

## 3 · Reflect off-camera scenery in the paint

Temporarily assign smooth plain paint. Sweep a rail edge or long bright strip across the door. If a break remains attached to a mesh edge, check duplicate faces, sharp edges, mirror seams and custom normals. If the reflection disappears with camera movement, look for scenery in the reflected direction first. Before removing off-camera trees inspect Glossy and Shadow under Object Properties → Visibility → Ray Visibility.

For diagnosis mark a fixed point P in body-local coordinates below a lamp. Transform it to world each frame. Verify that the first intersection from camera to P lies on the intended panel. Use unit view vector V toward the camera and world-space unit smooth normal N. With nonuniform scale, transform normals by the inverse transpose of the linear transform and renormalize.

```text
V = normalize(camera_position − P)
R = 2 × dot(N, V) × N − V
ray_origin = P + ε × N
```

Find the first hit along R. Choose a small positive ε to avoid the starting face, below the gap to adjacent parts. Record the hit object, distance and search limit.

**Across scenes.** Both color images in the first pair of rows use a 36 mm sensor width, 55 mm lens and 1/25 s shutter. At the same silver point below the image-right lamp, Laguna reflected at about +40.6° elevation with no hit within 1,800 m. Sonoma reflected at −3.6° and hit roadside ground just 7.72 m away. Framing, light position and scenery all differ. A single ray explains the central direction only. Rough reflection brightness and reflectivity require shading.

## 4 · Rotate the sun before adding wear

| A · Front-biased light | B · Side light | C · Side light, local wear off |
|---|---|---|
| ![Front lighting produces a pale band below the badge](../assets/case/sun-front.webp) | ![Side light brightens the door and rim](../assets/case/sun-side.webp) | ![Check the splitter endplate with local wear off in side light](../assets/case/sun-clean.webp) |

In another matched Sonoma test, **A and B** keep sky, camera, paint and road fixed. Only the sun rotates, with corresponding shading and shadows. Median display gray below the badge fell from 221.4 to 152.6. The door recess rose from 83.4 to 138.2. A global exposure reduction cannot produce both changes. **B and C** retain side light and switch off only local wear. The splitter endplate went from 70.5 to 36.5 while the door stayed at 138.2. A and C change two factors together, so isolate them before attribution.

Values come from fixed boxes in original 16-bit images scaled to 0–255. Web images have been transcoded. Lock display transform and exposure, select regions on your originals and compare trends without chasing these exact levels.

## 5 · Separate flake and clearcoat normals

In Shading → Shader Editor build clean base color first and restore textures in layers. These are reference node settings for the silver car in a scene with 1 unit per meter.

| Layer | Case settings | Inspect close up |
|---|---|---|
| Silver base | Linear RGB (0.417, 0.454, 0.512). Two Principled branches with Metallic 0.774 and 0.597, base Roughness 0.157 and 0.409 and Mix Shader factor about 0.515 | Blue-silver transition in door midtones, with grain confined to each base Normal |
| Clearcoat | Both branches use Coat Weight 0.91, Coat IOR 1.497 and Coat Roughness about 0.0173–0.0218, with separate Coat Normal | Long barrier lines reflect continuously across grain |
| Woven carbon hood and windshield | Hood coat roughness about 0.036. Glass Fresnel IOR 1.516 and reflection roughness about 0.009 | Check weave direction, sky at grazing angles and cabin through frontal glass |

**Inspect A and B separately.** Clean Laguna H1 silver uses two Principled branches with IOR 1.48 and Specular IOR Level 0.206. In A drive Bump Height with 3D Voronoi F1 Color at Scale 951, Distance 89 µm and Strength 0.047. In B use 3D Noise Fac at Scale 191, Detail 2.5, Roughness 0.589, Distance 105 µm and Strength 0.021. Feed each Bump into its own Normal. Test Mix Shader at 0, 1 and 0.515 with environment and exposure locked. If grain breaks reflected window frames in the clearcoat, check for a misplaced Coat Normal connection.

Set tangent textures to Non-Color and feed Normal Map. Set grayscale height to Non-Color and feed Bump Height. Feed Normal Map into Bump Normal and the result into base paint Normal. For inverted relief check UVs, green-channel convention and height direction. Use object coordinates attached to the car or UVs to keep flakes fixed through turns.

Start clearcoat with smooth normals. For subtle unevenness this case chains three Bumps from coarse to fine with distances about 179, 12.8 and 3.5 µm and strengths 0.257, 0.175 and 0.147. The three normalized 3D Noise nodes use Scale 4.31, 104 and 1034, Detail 2.16, 2.664 and 1.716 and Roughness 0.570, 0.540 and 0.582. Each Fac drives its Bump Height. Chain Normal outputs to subsequent Normal inputs. Feed the final result into both Coat Normal sockets. 1 µm equals 0.000001 m. These distances are node parameters without a direct physical paint thickness interpretation. Toggle each scale while inspecting reflection edges, then review consecutive frames. If distant weave shrinks to one or two pixels and flickers, filter the finest relief first.

## 6 · Return to motion for acceptance

In Render Properties → Motion Blur set a centered shutter. The case uses 24 fps with 0.96 frame of exposure, `0.96 ÷ 24 = 0.04 s`. Sample nine evenly spaced instants across the exposure, project one point at each and add the adjacent pixel distances. In the Laguna tracking view the cabin center moved about 4.65 px and a nearby road point about 84.04 px. Uniform screen blur would erase this depth difference.

Try one frame capped at 24 samples. Both front tracking color shots used Cycles adaptive sampling with minimum 24, maximum 96, noise threshold 0.011 and AgX Medium High Contrast. Lock the seed and inspect thin tire shadows and gold stripes before and after denoising. Review the central frame and four on each side for tire jumps, detached shadows and reflection continuity before releasing the shot.
