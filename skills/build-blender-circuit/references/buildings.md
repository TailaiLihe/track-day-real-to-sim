# Reconstruct bridges, buildings and fences from the driver's view

[Chinese edition](buildings.zh-CN.md)

A distant building may show only its roof. Passing close to the wall reveals sky under the eaves, recessed glass and light through railings. Pause at first appearance, full side view and occlusion by the next building. These three frames tell you where thickness matters and where a texture will do.

## Break down the complex along the straight

| Sonoma T1 · Early SO03 | Same camera after revision |
| --- | --- |
| ![The glass building on the left stops just beyond the rounded canopy](../assets/case/pit-old.webp) | ![Red shed roofs appear in sequence on the left and a small canopy sits under the scoring tower on the right](../assets/case/pit-new.webp) |

1. **Lay out the plan.** Mark footprints, retaining walls, roads and footbridges on orthophotos. Project wall bases, stair landings and column feet onto local terrain. Where a base is hidden, mark an estimated range. Projected eaves can extend beyond walls. Check occlusion in a frame reserved from positioning.
2. **Drive past plain volumes.** Before this corner there are four staggered single-slope roofs behind the main hall and round hall on the left. Place separate volumes and extend the red eaves. From a distance the descending roofline appears first. Gaps between smaller buildings emerge closer in. Keep the right tower anchored, remove the pale cap unsupported by footage and add the lower shelter and ramp rails.
3. **Build depth into shadows.** Recess the hall glass. Make platforms, metal rails and steps separate. Array a folded blade vertically for the horizontal louvers below the glass. Try side backlight and check whether dark gaps change with the angle. For an uncertain setback, lock the camera and change depth alone. Compare frame occlusion in two adjacent views. If tower, bridge and roof all miss left, investigate framing and distortion before shifting individual buildings.

## Terminate the stands along the slope

| Sonoma T7 · Early SO39 | Same camera after revision |
| --- | --- |
| ![The left stand ends early and exposes a large slope](../assets/case/stand-old.webp) | ![Rows shorten to the right and the white wall meets a black tire wall at the foot of the slope](../assets/case/stand-new.webp) |

Measure top, bottom and end of the stand in the image and find the corner in an orthophoto. Build a repeated unit of tread, bench and post. Extend each row to the boundary and trim progressively. Keep seats level and extend posts down to the hillside. Shrinkwrapping the entire stand would warp the seats.

The example removed four old storage blocks absent from onboard and overhead references and added a white wall, black tires and a small booth. In one check the right end of the stand was about 42% across the frame versus 45% in the recording. Retain such residuals to separate camera and structure errors in the next pass. The paired views also change lighting, road and terrain, so use them for shape and occlusion.

## Check the sign face and underside of a bridge

| Thunderhill · E052 |
| --- |
| ![The shadow crosses the road. Brake boards recede on the left, with tires, posts and angled fencing visible on the right.](../assets/case/roadside.webp) |

Use approach, underneath and departure views to separate deck, main girder, bracing, piers and side panels. Check near frames for light boxes, brackets, rails and fasteners affecting the silhouette. In Laguna Seca close-ups a 4 mm bevel with two segments caught highlights on light-box edges. If the underside is black, check normals, overlapping bottom plates, road bounce and shadows with plain materials before restoring weathering. This example tested at least 6 total and 4 diffuse Cycles bounces at fixed exposure. Raise limits only if the change reaches the dark areas.

**Document signs as independent planes.** Find a large front view of the same period and layout. Compare individual character height, stroke width and smearing. Two 1920 × 1080 frames can contain very different usable detail depending on the sign's size. Rebuild a variant if subtitles, logo order or margins differ. Without a clear reference leave a placeholder and list faces, directions and obstructions for another shoot.

1. Correct lens distortion first. Use four coplanar corners to compute a homography and rectify to physical proportions. Separate backing, returns and adjacent plates. If lettering still bows, inspect the curves of the upper and lower edges and the panel's actual curvature before subdividing UVs. Keep light-box and railing shadows out of lettering.
2. Crop graphics to the active area with bleed for filtering. Give close signs dedicated materials. Check baseline and spacing before adding ink fade and dirt at joints. Highlights on the substrate should slide over the letters as the camera moves. Check image and mark permissions separately before public display.
3. From the closest delivery camera, check projected screen pixels per texel along both axes. At Laguna Seca B4 in 4K, the edge maximum fell from 4.026 to 1.886 and then 0.376 pixels per texel. First we switched to a clearer matching sign and resampled along both edges with a 48 × 40 UV grid. Then we laid out a dedicated 4608 × 1440 map for the near panel. This ratio measures magnification pressure. Enlarging the original cannot restore absent strokes.

## Finish wall bases, tires and fence wire

Lower only floating bottom edges of concrete barriers. Keep top, XY, fence and signs fixed. Parts of Laguna Seca needed about 79 mm of burial to remove light leaks. Drive soil stains over the lower 0.36 m by height above ground. Separate horizontal formwork grain from vertical rain streaks. The material used roughness 0.676–0.956, pinhole Bump strength 0.34 and distance 0.00123 m. Sample terrain on both sides of a tire wall's bottom course. Adjust only that course on slopes, retaining round upper tires. Stagger with a fixed seed and slight orientation and gap variation.

Two fence sections on the Thunderhill back straight follow the ground with post spacing about 4.13 m and 3.38 m. Check the top overhang direction in profile. Between each pair clip two opposing sets of diagonal wires about 4.2 mm apart along the fence normal. At driving distance use four-sided profiles with circumradius about 2.78 mm. These are visual parameters for this model. Step through several frames. For shimmering distant fences check duplicate faces, projected wire width and pixel filtering before thickening wire into a dark wall.

Check protrusions against the wall in plan, cast upward along road sections for clearance and inspect post bases from low down for light leaks. List deliberate step and platform joints separately and check other objects for intrusion into the driving surface. Plates by Tailai Lihe. See [credits and scope](../NOTICE.md).
