# Find the photograph that answers your question

[Chinese edition](evidence.zh-CN.md)

**Give each photo a job.** A wide garage view shows where a wing attaches. Its profile calls for a square view of the endplate. Mount spacing also needs a known dimension in the same plane. Write down the decision first. Is the black patch behind the front wheel recessed or flat vinyl? A grazing view along the shelf can resolve what a stack of sharp head-on views leaves ambiguous.

## Choose a car worth refining

Check the owner's files, licenses and modification list. For an external base, start with the [Sketchfab vehicle index](https://sketchfab.com/tags/toyota-gr-supra), creator portfolios and libraries with clear terms. Search by chassis code and year, then by English part name. Replace A90 with the target code in these queries.

| Target | Search terms | Evidence to check |
|---|---|---|
| Stock base | `Toyota GR Supra A90 stock exterior interior GLB creator license` | Original author, license, stock or wide body, cabin behind glass |
| Vehicle dimensions | `2021 GR Supra 3.0 press kit side profile specs US` | Market, track widths, wheelbase and tires |
| Engine bay | `A90 B58 airbox diagonal brace strut tower cover installed` | Which part hides the tower with covers installed? |
| Aftermarket part | `A90 vented fender installed rear opening detail` | Depth, step and seam after installation. Find an underside view too |
| Hidden assembly | `A90 underbody rear heat shield diffuser removed` | Boundaries, adjacent mounts and removed covers |

Start a [source register](../assets/templates/sources.csv) and remove the fictional rows. Save title, original creator, source page, access date, download version, license URL and a record of the terms. Check modification, display of renders, distribution of the source model and bundled textures separately. Replace unverified reposts, ripped game assets and unclear sources with traceable ones. Observe images where permitted. Obtain separate clearance for public illustrations. The [credits](../NOTICE.md) list sources and changes for No. 159.

**Import a test copy before choosing.** Capture side, front, low front three-quarter and long reflection views for each candidate. Apply one uniform scale and compare hubs, glass openings, A-pillar bases, arch crowns and lamp tips. If the hubs and cabin outline agree, individual bumper and wheel differences can usually be handled as swaps. If proportions are off, glass and interior are welded together or vents exist only in textures, estimate the visible area to rebuild before deciding to switch bases or resurface it. High polygon counts increase cost without guaranteeing accuracy.

Without a suitable base, place four tire proxies from the wheelbase. Use a side view for overhangs, beltline and roof, front and rear views for width and shoulder lines, then connect the curves with several cross sections. Mirror the main volume temporarily. Keep asymmetries such as fuel door, wipers, steering side and lettering. Validate a separate oblique view before cutting panel gaps, lights and vents.

## A reference search from start to finish

1. Use [Toyota's US gallery](https://pressroom.toyota.com/album/2021-toyota-supra/) to separate 2.0, 3.0 and special editions. Open full-resolution originals for details. Verify republication rights separately from press download access.
2. Compare [Hagerty's assembled engine bay](https://www.hagerty.com/media/new-car-reviews/review-2021-toyota-supra-3-0-and-2-0/) with [The Autopian's close-up](https://www.theautopian.com/the-2023-manual-toyota-gr-supra-is-now-the-car-it-shouldve-been/). Check both sides, airbox clearance and trim layers. Use only common parts from the latter manual car.
3. Check airbox edges in a [detached part photo](https://www.supramkv.com/threads/fs-oem-air-intake-box-filter-heat-shield.30220/). Use the [brace product page](https://www.forgemotorsport.com/Toyota_Supra_A90_Mk5_Strut_Braces--product--1984.html) for attachment points and verify the stock section separately. Installed views establish visibility. Detached views explain underlying shape.
4. Use clear video to resolve occlusion order and record source and time. Consecutive frames can share compression, rolling shutter and camera correction errors. Prefer original stills for dimensions. If you cannot inspect an image, mark it as a candidate only.
5. Ask the owner last, for unique cuts, wraps, wheel revisions or current configuration. If a photo was supplied only for the wheel arch, use other clear sources for the engine bay.

## Request only the missing views

Download the [16-shot list](../assets/templates/shots.csv) and select visible, unresolved parts. For an initial whole-car pass, try front, rear, both profiles and front and rear three-quarter views. Reserve another height for acceptance. A locating medium view and one close-up often suffice to start a single part.

| View | Framing and focus | Errors to avoid |
|---|---|---|
| Both profiles, front and rear | Level ground, same load, wheels straight, camera level. Step back to include complete tires and roof. Avoid close ultra-wide shots | Mistaking perspective stretch, grade or suspension droop on a lift for ride height |
| Front, rear and ground-level obliques | Include hubs, door gaps, steps, undersides and a little environmental context | Treating a cut fender as black vinyl or a thick splitter as a knife edge |
| Wing and mounts | One view square to the endplate, one showing both mounts and wing back. Align reference and measured edge in plane and direction | Inferring distant mount spacing from the near chord |
| Wheels and brakes | Face the wheel for spoke roots, then go oblique for concavity. Use existing wheel-off records and flag spacer state | Mixing up rotor hat, spacer and hub |
| Engine bay and floor | Include both end bolts where possible and add an oblique. Cover front, middle and rear underside with overlapping holes or beams | Guessing installed visibility from transparent diagrams or detached parts |
| Cabin and trunk | Driver eye level, open-door oblique, seat front and back. Use existing records of quick-release parts fitted and removed | Removing fixed paddles with the wheel or mixing two build stages |
| Paint and fabric | Diffuse skylight for hue, a continuous window reflection and a focused weave close-up | Reading a white highlight as white paint or a shadow as a material boundary |

Use normally accessible views of a stationary car. Prefer existing service photos, parts drawings or professional records for hidden parts. No need to crawl underneath or dismantle anything. Mask plates and private details while preserving native pixels around the subject, frame size and crop notes.

## Inspect edges at 100% before counting pixels

Orient the original. Select two **repeatable** endpoints on the part and measure straight-line distance `s = √(Δx² + Δy²)` in oriented native coordinates. Record the projected span `t` in the deliverable. Compare `s/t` across similar angles and configurations. Below 1, the output enlarges the detail. Seek a closer view. Above 1, still check focus, blown edges, sharpening halos, repeating patterns, occlusion and lens distortion.

| Fictional image | Full width | Wing chord | 640 px target | Use |
|---|---:|---:|---:|---|
| A1 | 6048 px | 212 px | 0.33× | Installation position |
| A2 | 2400 px | 1440 px | 2.25× | Same revision, sharp and complete. Trace this one |
| A3 | 3000 px | 732 px | Other view | Reserve for validation. Exclude from fitting |

In A2 an adjacent 80 mm ruler spans 480 px, about 6 px/mm locally. With 2 px uncertainty at either end, picking alone gives a worst-case span error of about 4 ÷ 6 = 0.67 mm. Add perspective, ruler plane and lens uncertainty. Try the [photo tool and sample inventory](photo-tool.md).

**The No. 159 wing.** In a 4032 × 3024 profile, two endpoints differ by about 2895 and 358 px, giving a span of about 2917 px. At a nominal 324 mm that gives roughly 9 px/mm locally, valid for tracing this plane alone. The RMS error of 63 fitted points fell from about 74.60 to 1.48 px. That establishes agreement in one photo. Check chord direction, endplate and mounts from the rear three-quarter view.

## Write an actionable photo request

> We can see the opening behind the wheel. We still need to identify which face carries the gold strip at its upper edge. Please send an original level with the trailing edge of the front wheel and one looking down onto the triangular shelf. Include part of the tire and door gap in both and focus on the turn in the vinyl. Existing photos are fine.

For areas that remain hidden, leave estimated dimensions adjustable and describe their influence. Keep interpolated pixels, retouching and single-view reflections out of measurement tables.

Workflow by Tailai Lihe · [Credits and usage](../NOTICE.md)
