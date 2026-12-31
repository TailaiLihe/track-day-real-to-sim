# Join kerbs, white lines and runoff

[Chinese edition](curbs.zh-CN.md)

Both the left entry and the right apex at Sonoma T10 have red and white paint. On the left, successive teeth rise and fall along the direction of travel. On the right, a ridge rises across the width. Modeling both as a rounded arch may look convincing in color from afar. Near the ground, the first loses its tooth shadows and the second peaks in the wrong place.

Trace the pavement boundary first. Along it record sections through the white line, kerb and verge. **Establish paint length, tooth pitch and transverse shape independently.** Dimensions here come from owner feedback, front-camera fitting and remeasurements of the model. They are estimates for visualization and animation review without an on-site dimensional survey.

## Find errors around the lap

1. Define left and right by travel direction. For each segment record turn, entry/apex/exit, start and end distances, first and last colors, outside material, evidence frames and confidence. Review a station every two or three seconds, then step through the footage in both directions for the exact endpoints. If the hood hides the apex, look at the approach or the previous lap.
2. Keep the matched Blender camera and make a review copy. Use wall corners and fixed roadside objects to check the view. If wall, line and kerb all miss on the same side, inspect timing, roll and lens distortion first. If wall and line match but only the yellow kerb crosses the line, inspect its lateral placement.
3. Cast camera rays through paint joints, endpoints and cone base corners in undistorted images onto the local road. Compare intersections from adjacent frames. Use actual triangles at crests. Distant rays almost parallel to the road are highly sensitive to pitch errors. Favor frames where the same target is closer. Projecting a raised peak onto flat ground gives a misleading width.
4. Produce three views of one section. In plan show the main-road polygon, both white-line edges and the kerb footprint. Use a low view along the road to read successive teeth. Label edge, trough, peak and grass elevations on a cross section. Finally check the order of white-line tapers and breaks from the driver's seat.

## Choose a profile for each corner

All rows below are Sonoma Long. Width is measured on the main part of each modeled strip. Ends may be narrower. On the reopened mesh subtract support height at the same XY along world vertical and take the maximum. Millimeter rounding describes model precision only. The next section uses a separate datum for the yellow T5 kerb.

| Location | Profile and change along the road | Width | Model peak |
| --- | --- | --- | --- |
| T2 right apex | Very wide, nearly flat, heavily worn. Build left entry and exit separately | 1.51 m | 11 mm |
| T3a right apex | Peak toward grass. Narrows to 0.14 m over about 5.6 m and lowers over the last 2.8 m | 0.86 m | 80 mm |
| T4 left entry and exit | Both serrated, pitches about 0.22 and 0.23 m | 0.95 and 0.91 m | 44 and 43 mm |
| T4 right apex | Continuous low ridge | 0.92 m | 69 mm |
| T6 right exit | Serrated, tire tracks across several paint blocks | 0.96 m | 45 mm |
| T7 first right apex and island | Two ridges. Model the island tip and opposite divider separately | 0.96 and about 0.95 m | 81 and 104 mm |
| T8a left and T9 right apexes | High crests in successive turns with individual tapers | 0.86 and about 0.98 m | 87 and 90 mm |
| T10 left entry, right apex, left exit | Serrations, crest, serrations | 0.99, 1.01 and about 0.94 m | 43, 95 and 43 mm |

**Log tooth height and total height separately.** A complete tooth at T4 left entry rises about 36 mm from trough to peak. Add a 4 mm base and 4.3 mm strip offset above support for a total of about 44.3 mm. The T2 flat has only 4 mm of relief and still reaches about 11 mm including its base and offset. Specify whether a measurement is peak-to-trough, above pavement or above the edge.

| Laguna Seca · T8A right | Sonoma · T10 left entry |
| --- | --- |
| ![One tooth per red or white paint block at the Laguna apex](../assets/case/teeth-laguna.webp) | ![Multiple short teeth within a single block in a low Sonoma view](../assets/case/teeth-sonoma.webp) |

### How many teeth fit in one paint block?

**Five Laguna Seca examples use one tooth per color.** Measure 3D edge-strip arc length L about 0.36 m from the road edge. Estimate integer count n by rounding L/p for expected pitch p. Check odd or even parity against end colors. Recalculate actual pitch as L/n to avoid a partial tooth. B1 right, T7 right, T8A right, T10 left and T11 right entry used 101, 86, 33, 67 and 103 teeth respectively. Pitch was about 0.77–0.80 m and relief parameters about 43–52 mm. Model adjacent yellow bumps separately.

Normalize distance along a tooth to 0–1. Leave the trough at 0, reach the peak near 0.10 and descend gradually to the next trough at 1. Use 12 columns across, lower at the lane and higher outside. Sample actual ground elevation per column before adding base and relief. Multiply relief by transverse weights and end tapers, allowing about 0.69 m of transition at each end.

**Serrated sections at Sonoma have about five teeth per color.** At T10 left entry 83 paint blocks contain 415 teeth at about 0.22 m pitch. The short rise occupies around 17% of the pitch. Add samples at toe and peak and split smoothing normals between steep and gentle faces. Switch paint per block and model each tooth in geometry. Use continuous metric UVs for rubber across colors and joints. With textures disabled, raking light should still reveal short rises, long descents and troughs.

## Repair the yellow kerb on the right of Sonoma T5

| Onboard | Before | After |
| --- | --- | --- |
| ![The yellow kerb sits on the grass side of a continuous white line](../assets/case/yellow-ref.webp) | ![The old yellow strip crosses into the road and the white line doubles back](../assets/case/yellow-old.webp) | ![The revised kerb sits toward the grass and the white line follows the edge continuously](../assets/case/yellow-new.webp) |

In the illustrated guide toggle “Revised section” and “Simulate intrusion.” Set the right edge to 0 and positive toward grass. The outer white edge is at −85 mm. Yellow begins at +9 mm for a gap of 94 mm. Drag the start to −40 mm. A 45 mm gap remains to the line even though the kerb now intrudes 40 mm into the main road. Checking only whether paint is visible misses this. Use these simulated values for practice. Step 5 reports actual intrusion in the old model. To use the diagrams in Blender download the fictional bend settings and follow the [exercise](workshop.md).

1. **Lock the base.** Save a copy, lock the main road, geographic anchors and camera. Hide the old yellow strip, detouring line and doubled-back joint. Leave pavement, grass and the two correct white segments on either side. The recording places yellow on the grass side of the right line. The owner estimated a height near 10 cm. Keep the old model's 1.16 m width here.
2. **Build a local ruler.** At each station take right edge R and section center C. Normalize the horizontal part of R minus C to get unit vector D toward grass. The planar point at offset d is `R.xy + d × D`. Draw D on at least three sections and confirm positive points outward. Densify tight bends so adjacent sections do not cross.
3. **Join the white line first.** Here d = −0.15 m at center and the width is 0.13 m, so the edges are −0.215 and −0.085 m. Snap each point to actual asphalt with a minimal visible paint offset to prevent flicker. Transition over about 2 m per end and match the endpoint vertices exactly. Check tangent and width as well as the welds.
4. **Start the rise beyond the edge.** The inner yellow edge begins at d = +0.009 m over about 52 m. At 7%, 32%, 60% and 85% across the width, start with heights of about 13, 63, 100 and 80 mm above the corresponding right edge. Subdivide bevels and bury skirts on both sides. Sample edge Z again for every section. A uniform 10 cm above grass would let the crest sink into low areas.
5. **Taper and remeasure.** Use 1.55 m per end. Divide distance to the nearest end by 1.55 m and clamp to 0–1 for t. Scale height by `t² × (3 − 2t)` and bury the ends slightly. Reopen and intersect the projected yellow mesh with the road. The old maximum intrusion was about 1.11 m across about 55.61 m². The revision had zero overlap and a nearest gap around 9 mm. White-line joints turned by about 0.13° and 0.12°. These measurements are specific to this case. Set new dimensions and tolerances for other circuits.

![Low-angle check of the yellow rise and peak, referenced to the right road edge at the same station.](../assets/case/yellow-low.webp)

### Remeasure in Blender

Keep the new kerb and white line in separate objects. Switch to orthographic top view, enable wireframe overlay and snap the Measure tool to vertices. Check the easily missed ends, narrowest part and crest first. In Solid view enable Face Orientation. If part of the upper surface faces down, inspect winding on each side and look for crossing rows near tapers.

For batch checks read evaluated meshes after modifiers and transform all coordinates to world space. Triangulate faces, union their planar projections and intersect with the main-road polygon. Vertex-only checks miss large faces straddling a boundary. Check height separately. Build a BVH containing only the reference road and cast vertically from above to avoid hitting the kerb or overpass. At T5 use the right asphalt edge at the same section as the target. List misses, reversed faces, overlaps, tiny areas and unusual peak heights with station distances and close-ups. Fix open seams before materials.

## Why Sonoma T11 cones need a separate test

| Onboard | Old layout | Revision |
| --- | --- | --- |
| ![Guide lines and cone groups left of pit entry](../assets/case/cones-ref.webp) | ![Old cone bases fall inside the main-road outline](../assets/case/cones-old.webp) | ![Eight cones moved into the corridor by the left wall](../assets/case/cones-new.webp) |

The corrected vehicle path missed every old cone, yet all six bases intruded into the main road. Register three clear adjacent views against the wall end, double white lines and first cone with a white band. As the car approaches, distant cones separate into the event's 1 + 1 + 2 + 2 + 2 arrangement. Put both lines and the eight cones in their own event collection so they can change independently next time.

Check in two passes. Transform all base corners to world space, compute each plan-view convex hull and test full containment in the corridor and intersection with the main road. After correction the nearest base was about 0.30 m clear. Then replay raw GPS and corrected paths separately. Interpolate position and attitude and test a slightly enlarged body box for intersections. On the raw path the number of cones touched fell from six to zero. Interpolation checks more instants without improving source position accuracy.

## Keep runoff and white paint continuous into the distance

![Laguna Seca T11 from above. The white strip tapers after the last red block.](../assets/case/line-taper.webp)

At Laguna Seca T11 drivers use the narrowing right white strip as a turn-in cue. Locate the last red block and trace both edges section by section. In this case 97 sections narrowed from about 1.09 m to 0.154 m. Check the physical width change in a locked overhead view, then play the driver's view to distinguish it from perspective. Verify occlusion of the red exit marker too. It goes on the end of the short tire wall nearer the lane. The long wall behind stays black.

The pale gray resurfaced runoff right of Laguna Seca T5 begins before corner exit and narrows gradually beyond the B4 bridge in the onboard. Trace it in early, middle and late views. Match main-road asphalt grain size, reduce rubber outside and add light dust. Choosing concrete from brightness alone or switching back to gravel at the bridge creates a break missing from the recording. Finish with a continuous driver-height pass to verify the sequence of paint, kerbs and runoff.

Case imagery and owner feedback by Tailai Lihe. See [credits and image permissions](../NOTICE.md).
