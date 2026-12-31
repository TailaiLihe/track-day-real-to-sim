# Keep a highlight intact across two vents

[Chinese edition](surfaces.zh-CN.md)

The original hood had a convincing ridge. All we needed were two vents that preserved that line. The first attempt pulled the surrounding sheet down with the slots. Look at the lower ends of the two openings below. The long strip light suddenly wrinkles.

![V3 plain surface with pinched highlights at both vent ends](../assets/case/hood-crease.jpg)
![V4 restores the parent surface before cutting both vents](../assets/case/hood-survey.jpg)

*No. 159, inspection view 22 · V3 and V4 · Tailai Lihe. Both have two vents. Watch the silver-gray surface around them.*

## Set up three inspection views

Copy the working scene. Lock camera, view layer, frame, exposure, light position and random seed. Place a long emitter or reflected window frame so that its light-dark boundary crosses the suspect area. Keep the defect out of featureless white highlights.

| Mode | Starting values, linear RGB | Inspect | Next check |
|---|---|---|---|
| Local clay | Neutral 0.305, Roughness 0.43, Metallic 0 | Silhouette, sections, opening depth and occlusion | Wireframe, cutaway and reverse side |
| Plain gloss | Neutral 0.21, Roughness 0.205, Metallic 0.42 | Does the long reflected line flow smoothly? | Pause UV and paint edits. Inspect form, corner normals and duplicate faces |
| Original materials | Restore connections, keep motion blur and depth of field off | Texture jumps, bright spots, lifted film edges | Maps, clearcoat, projection and decal offset |

Use the [three-pass script](passes-tool.md) to restrict changes to target objects or named material slots. Keep grilles, lights, glass and nearby occluders. To inspect the parent surface, hide separate gold vinyl in the working copy for all three passes. A whole-car clay rehearsal may simplify the environment. Here the surroundings must match. Solid mode may show only swatches. Press `Z` for Material Preview to inspect textures, then use Rendered and the production camera for actual lighting. A good render establishes one view. Inspect the mesh too.

## Distinguish a dent from a normal error

1. Draw three sections across the area, one through the slot end and two on intact sheet. Overlay each on the pre-cut backup. Compare height, tangent, silhouette and hard creases. Fix sunken vertices first. Even a position-continuous surface can kink a reflection if its tangent jumps.
2. In a copy compare flat shading, automatic smoothing and the original custom normals. Inspect Face Orientation, corner normals, winding after mirroring, adjacent triangles and modifier order. Isolate disappearing or flickering layers and check for coplanarity.
3. If the shape holds and only the rim looks wrong, restore exterior normals from the intact surface. A hole removes neighbors on one side of the average. Automatic smoothing can create a false dent. The [normals lab](normal-lab.md) isolates this change on **identical geometry**.
4. If only the material changes across a flat seam and the glossy pass stays smooth, stop editing shape. Check material boundaries, UV count and active mapping, negative scale, normal map space and decal intersections.

## Rebuild a vent in Blender

**A · Create an intact parent surface.** Keep the uncut original as a separate normal source and disable its render visibility to avoid overlap. If only a damaged mesh survives, remove the distorted patch in a copy, leaving one ring of healthy surface. Bridge continuous sections into a quad patch. Get the long reflection across the entire patch first. Inspect two orthogonal sections and an oblique. Preserve ridge and panel gap endpoints. Avoid a separate bulge around each opening.

**B · Cut a copy.** Project both planar outlines onto the same parent along the local outer normal. Use closed cutters with Boolean Difference and cleanup, or cut loops by hand and bridge the walls. Ensure cutters cross only the target layer. Add a real edge radius, an inward return and a separate grille. Look for tiny edges, skewed long triangles, narrow fans and flips. Break smoothing between the wall and outer skin. Choose resolution by projected arc error in the closest shot.

**C · Restore the reflection.** Add [Data Transfer](https://docs.blender.org/manual/en/5.0/modeling/modifiers/modify/data_transfer.html) to the working mesh. Use the aligned intact skin as source and select Custom Normals under face corner data. Topology mapping works on unchanged topology. After cutting, interpolate on nearby faces with a method such as Nearest Face Interpolated. Limit maximum distance and the exterior vertex group. Fade into healthy areas. Across narrow gaps, isolate a copy of the outer skin if sampling catches the backing panel.

**D · Change only the affected corners.** One vertex can have separate skin and wall normals. A vertex group assigns one weight per vertex and cannot fully separate shared corners. Keep sharp edges and write per corner, or isolate walls in a copy and treat them separately. For flat panels and small bevels try Keep Sharp in [Weighted Normal](https://docs.blender.org/manual/en/5.0/modeling/modifiers/normals/weighted_normal.html). Preserve reliable parent normals on sweeping surfaces. Apply treatments locally.

**E · Recheck.** Slide the strip light across the start, body and end of each vent. Restore weave, grille and gold stripe. Capture low obliques from both sides and the original view. Inspect film boundaries, face interiors, wall thickness, UV orientation and gaps. The wrinkle must stay gone as the light passes across it.

![Earlier twin vents with a break in the reflection at the end of the weave](../assets/case/hood-before.jpg)
![Revised vents with continuous crown around the weave](../assets/case/hood-after.jpg)

*Material checks of the same region. Follow the bright band beside the weave, then check that both ends of the gold strip sit flush.*

## Procedural surface repair

- **Parameterization.** In this case we fit a cubic B-spline surface to intact sections surrounding both slots on one side. Tilt the local frame to avoid overlapping steep folds in plan view. For a smooth parametric surface `P(u,v)` the normal is `normalize(∂P/∂u × ∂P/∂v)`. Check it against the original outward direction. Exclude doors, vent bottoms and inner skin from the fit.
- **Weights.** Blend position and normal independently. Follow the parent at the repair center and retain original geometry and corner data at the far edge. Inspect the gradient through the geometric transition. A weight jump can introduce a crease even at coincident endpoints.
- **After deformation.** For reliable split normals and a locally smooth invertible deformation, transform with the inverse transpose of its local Jacobian `J⁻ᵀ` and renormalize. Split singularities, foldovers and creases into regions. Inspect final triangles for area, orientation and self-intersection. Keep separate corner normals across hard edges. Averaging at the vertex erases a crease.
- **Decals.** The gold film around these vents used about 0.19 mm outward offset for a particular shot. Recalculate for your depth precision. Project onto the final evaluated skin, then lay out width along surface tangents. Use a mask or flat strip for thin vinyl. Test endpoints, centers, edges and triangle interiors. Long triangles can cross the skin at mid-face even if all vertices are outside. Check intersections and near distances, distinguishing shared edges from unwanted crossings.
- **Acceptance.** One No. 159 revision found zero crossings between nonadjacent faces when each side was checked separately. That result covers the sampled region, evaluated state and test definition only. Recheck another angle, sharp edges and visible highlights. The [mesh audit](audit-tool.md) does not test triangle self-intersection.

Workflow and No. 159 images © Tailai Lihe · [Credits and usage](../NOTICE.md)
