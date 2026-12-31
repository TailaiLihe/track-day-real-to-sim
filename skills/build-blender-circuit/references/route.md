# Choose the correct route first

[Chinese edition](route.zh-CN.md)

At Thunderhill East, two drivers describing Turn 5 may mean different roads. An older map laid over an onboard lap can put every crest, braking point and exit in the wrong place simply because you picked the other branch. Establish direction with one turn before texturing a lap.

| A02 · Both branches | E018 · Follow the cones | E020 · Beyond the crest |
|---|---|---|
| ![Overhead view of the right fork with yellow cones across the split](../assets/case/fork-wide.webp) | ![Rubber marks ahead and yellow cones blocking the right branch](../assets/case/fork.webp) | ![The valley gradually appears to the driver over the crest](../assets/case/crest.webp) |

All three are Blender renders of Thunderhill East Bypass. Check the [official route map](https://www.thunderhill.com/track-info/track-maps), then find one continuous approach, crest and exit in the session footage. The car takes the left branch, yet the Cyclone on the right must remain visible on entry. Keep that road until it naturally leaves sight. Mark which routes serve only as background.

## Scope the build on one page

Use a separate workspace per route. Keep a read-only source index, replaceable references, versioned projects and outputs, and a final acceptance record. Separate reference and delivery directories. Give concurrent Blender processes distinct `//textures` and `//frames` paths.

| Lock down | Strongest evidence | Rule out early |
|---|---|---|
| Venue, configuration, direction | Official map, event notes, uninterrupted onboard, trace through the fork | Choosing by map title or published lap length alone |
| Date and permanent facilities | Aerials from that year, before/after onboards, official work records | Treating old ads, temporary brake boards and historical runoff as permanent |
| Coordinates, grade, crossfall | Projected aerial imagery, ground-classified points, surveyed control with stated datum | Using rooftop GNSS altitude for road Z or measuring tooth height from aerials |
| Surface, landscape and light | Seasonal footage, measured close-ups, environment from several directions | Baking post-rain color, window tint or shadows into albedo |
| Delivery | Closest distance, maximum resolution, onboard or telephoto, weather, brand clearance | Giving every object maximum subdivision and 8K maps |

**Identifying Sonoma Long.** First check whether T6 follows the Carousel, then inspect T7, the original T9 and T11. Match GPS against each candidate by section in one metric system. Lock direction and branch sequence. The largest separation was about 8 m for Long versus about 52, 56, 74 and 162 m for the other four. A single bad point can dominate a maximum. Review the largest continuous discrepancy before choosing. The driven line was about 3,978 m and the 3D geometric centerline about 4,045 m. These measure different paths in different ways. Scaling the whole model would also move bridges and walls. Check resurfacing against the [circuit records](https://www.sonomaraceway.com/fans/repave/).

**Choosing Laguna Seca references.** Compare the [venue material](https://weathertechraceway.com/pages/track-information) with the 2025 front camera. The 2018 ground laser data helped check ridges and major slopes, while 0.6 m aerial imagery from 2024 helped position edges. Recheck gravel, advertising and kerbs from older maps. After the owner clarified and we reviewed nearby frames, the gray area outside T5 proved to be asphalt continuing under the bridge. Log light gray as an observation and material as a hypothesis to test.

## When a public model exists

1. **Find the creator.** Look for a source with version history, real photographs and license files, such as [Laguna Seca on OverTake](https://www.overtake.gg/downloads/laguna-seca.10675/) and its [version history](https://www.overtake.gg/downloads/laguna-seca.10675/history). Some pages require sign-in. Record the author, original URL, date, archive version, notes, asset provenance and permitted use. A mirror link alone loses this context. Give photos, footage and models separate entries in [sources.csv](../assets/templates/sources.csv).
2. **Decide how to use it.** If the license covers the intended edits, work in a separate copy and preserve credits and changes as required. When access is view-only, origin is uncertain or no readable interchange file exists, study shapes, object relationships and route candidates in a permitted viewer and reconstruct from independent material. If no useful model is available, go straight to the next section while other references are pending.
3. **Isolate the import.** For a trusted .blend, use File → Append to bring in selected collections or Link to keep following the original library. Review [local copies and links](https://docs.blender.org/manual/en/5.0/files/linked_libraries/link_append.html). For trusted interchange formats use the matching importer. Disable automatic scripts first and preserve the original. Sort road, kerbs, terrain, vegetation, structures, racing line, colliders and detail levels separately. Remove overlapping proxies, baked sign-shadow planes and duplicate pavement from the working view. For protected or unsupported formats use an open export provided by the creator or compare visually.
4. **Start with one transform.** Use a root Empty for source axes, scale and translation. Record units, forward, up, handedness and pivot. Check an independent length and at least three widely spaced landmarks. Use an asymmetric feature to rule out mirroring and a side view to verify elevation. Preserve hierarchy, instances and UVs before applying the root transform to an editable copy. Check face orientation and tangents after axis flips or negative scales. At every transfer compare landmarks and rubber direction before and after import.
5. **Replace in layers.** View the reference as wireframe from a fixed orthographic camera. Check against orthophotos and footage section by section. Color-code items to keep, rebuild, date-check or verify. Prioritize near pavement, driver cues and ridge silhouettes. Before delivery hide and remove unused links, reference collections and unauthorized data. Keep old files archived locally.

## Starting from scratch

In GIS bring aerial imagery, elevation and route into one projection. Trace the actual road edges, placing controls at apexes, forks and tapers. Preserve correspondence between left and right. Intersect each side with centerline normals and verify each section crosses the target road once. Split islands and pit entries separately. Where a hairpin folds back, narrow the search interval before fitting. Suppress jaggedness below measurement noise while preserving meaningful changes of width and grade. Record center height, half-widths, crossfall and crown per section and verify by [registration](registration.md).

## Decide the next step with clay

| SO17 · Structure | Early sun | After several revisions |
|---|---|---|
| ![Sonoma T4 clay showing the left wall, stand and kerb end](../assets/case/track-clay.webp) | ![Earlier uniform grass, tidy kerb and smooth distant slopes](../assets/case/track-old.webp) | ![Revised bare soil, serrated kerb, fencing, trees and distant slopes](../assets/case/track-new.webp) |

The SO17 clay keeps edge lines and paint blocks as cues. Check the left wall, fence break, kerb end and opposite valley floor. Inspect neighboring frames from the same camera. Describe one discrepancy precisely, such as the left white line appearing before the entry kerb ends. Fix one issue before changing render mode. The two color revisions change geometry, vegetation, lighting and materials together. They show the combined result. Isolate data density with a separate matched-light comparison.

For the first pass deliver an overhead locator, one section, same-time recording and clay, a material comparison and a short motion test with an issue ID. Prioritize the cockpit when reviewing line or road edges. Add a telephoto chase when reviewing paint.
