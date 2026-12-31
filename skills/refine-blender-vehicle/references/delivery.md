# Preserve earlier work through each revision

[Chinese edition](delivery.zh-CN.md)

Write a test that can fail. For example, remove the reflection kink below both hood vents while keeping both openings. The fender and windshield are approved and locked. The crease must disappear in the original camera, a low oblique and a moving strip reflection. Copy the [revision log](../assets/templates/revision.md) into your workspace. Fill just the relevant rows for small changes.

## Test one hypothesis at a time

| Round | Fixed | Allowed to change | Pass condition |
|---|---|---|---|
| Registration | Variant and control points | Camera, focal candidates, pose | Main anchors align, holdouts show no systematic drift and absolute scale has independent support |
| Shape | View, light, clay material | Local sections and assembly | Silhouette, contact, openings and side occlusion hold from another angle |
| Plain gloss | Shape and reflection environment | Local smoothing, sharp edges, corner normals | One highlight crosses the opening smoothly while design creases remain crisp |
| Original materials | Photography and shape | One layer, film or mask | Weave, silver flakes and clearcoat match photos across continuous panels |
| Light and motion | Approved vehicle | One lighting or camera variable | Key detail reads up close and contact and highlights stay stable over time |

Changing cameras or lights between revisions only shows that the result looks different. Show unregistered pictures side by side. Use a wipe only for matched camera, crop and assembly state. Reproject or reselect regions after moving the car or camera.

## Let reviewers find problems independently

Provide one sharp same-state reference and one model image. Specify the target and protected area. Try this prompt.

> First describe the visible contours, occlusions, adjacent fasteners and reflections in each image independently. For each difference give its position, direction, approximate pixel magnitude, an alternative explanation and one discriminating test. Separate geometric issues from changes in lens, lighting or assembly. Mark obscured areas as inconclusive. Lead with the three issues that most affect the final shot.

For parallel work divide by object collection and agree on frame, units and baseline. Have one person merge. Reviewers should return reproducible images and measurements. A percentage impression is insufficient. Keep private material off unauthorized services.

## Combine technical checks and visual inspection

1. **Inspect source and evaluated meshes separately.** Check flipped faces, zero area, loose edges, unintended boundaries, edges shared by many faces, UVs and normals. List designed openings by part, including sheet edges, vents and detachable seams. Keep air passages open even if an audit counts them.
2. **Measure offsets and interference.** Section film, grille, both glass layers, wipers, wing mounts, diffuser, straps, tires and liners. Check triangle crossings. Separate contact, allowed overlap and unintended penetration. Revisit side light leaks from below and from the other side.
3. **Protect approved work.** Compare source and viewport summaries using the [local mesh audit](audit-tool.md). Check shader output, shared maps, render modifiers, constraints, cameras and frame separately. No. 159 cabin V10.2 excluded six edited collections and checked selected fields on 10839 other objects at the same frame. That project check included curves and text. The distributed utility covers selected meshes only.
4. **Export matched evidence.** Show reference, before and after at the same scale. Include a whole-car thumbnail and native-size crop. After the [three passes](passes-tool.md) agree, inspect keyframes with production focus, motion blur, color and compositing. Check that camera frustum culling preserves objects needed in reflections.
5. **Check time for animation.** Start with four frames either side of the center and both sides of cuts. Look frame by frame for floating tires, abrupt brake pitch, clearcoat sparkles, shifting decals, moiré and glass transmission changes. Watch at normal speed and then slowly. After height, wheel or suspension changes, check [wheel travel and subframes](suspension.md). Report tire to road, tire to inner and outer arch, and splitter to road separately, with any untested conditions. Skip unrelated animation for static work.
6. **Sign off.** Supply new file locations, inspected views, tool results, visual differences, unmeasured dimensions and a rollback version. Document missing runs or images. A successful check alone cannot establish a match to the physical car.

## What can go public?

- **Private workspace.** Keep original photos, imports, staged projects, license snapshots and full audits separate from the release directory.
- **Start the release in an empty folder.** Copy only cleared text, generic scripts, sanitized tables and authorized 2D images. Review embedded HTML media, relative URLs, image metadata, names and faces in screens or reflections, plates, workspace paths and font licenses. Ignore rules cannot erase files from existing history.
- Specify rights separately for code, tutorial, raw material and case images. Display creator, work URL, license, modifications and environment sources prominently. See this skill's [full credits](../NOTICE.md). The No. 159 pictures are for attributed display with this tutorial only. They are unavailable as an independent gallery. The model is excluded.
- Extract into an empty directory before release. Open the handbook and run an example offline without the original project. Inspect source links and confirm outputs cannot overwrite the source. Make public pages readable on their own and handle model delivery separately according to owner and asset permissions.

© 2026 Tailai Lihe · [MIT](../LICENSE)
