# Is the photo close enough?

[Chinese edition](photo-tool.zh-CN.md)

## Measure on the image

Open the [offline handbook](../index.html) and expand “Measure two points” in chapter one. The example hubs on the No. 159 profile are about 700 px apart. Click “Pick again” and select both rim centers. Switch to 100% or 200% to check. Measurements always use original image coordinates. The hubs differ in perspective, so this pair demonstrates pixel span only.

1. Choose a clear local JPG, PNG or WebP up to 35 MB. HEIC and HEIF work in supporting browsers. If decoding fails, save a same-size PNG locally. The current page decodes the image locally. Check displayed dimensions against the oriented original. Browsers may downsample large images. Verify mismatches in an original-size viewer. Upsampling adds no detail.
2. Pick both ends of a feature, click “Use feature span” and enter the planned output span between the same points. For a parallel, adjacent reference in the same plane, measure its ends, click “Use ruler span” and enter millimeters. Avoid mixing depths or photos.
3. Log results in the observation table. Loading another image resets estimates. Click “Restore No. 159” to finish local viewing. For crops record original dimensions and offsets.

## Filter by observations

Run in the skill directory with Python 3.9 or later. The tool reads only a manually annotated CSV. No extra dependencies, images or connection required.

```sh
python3 scripts/photo_evidence.py assets/templates/observations.csv
python3 scripts/photo_evidence.py assets/templates/observations.csv --require-scale --out review.txt
```

The first command prints a report. The second flags fit views needing a scale and writes a fresh file. Existing filenames stop the run. Missing views are valid results. Invalid format or values return exit code 2.

**Start with the fictional example.** A1 is 6048 pixels wide but the chord occupies only 212 pixels. A2 is 2400 pixels wide with 1440 pixels across the closer subject. For a 640-pixel output A2 gives 2.25× linear coverage. Trace A2 first. A nearby 80 mm ruler spans 480 pixels, or about 6 px/mm locally. Hold out A3. Despite B1 to B3 close-ups, a matching overhead view with both holes clearly visible is still missing.

For just the wing, filter by exact `part` value. The entire table is validated before displaying only selected features.

```sh
python3 scripts/photo_evidence.py assets/templates/observations.csv --part wing-chord --part mount-holes --require-scale
```

**Two independent examples.** The [camera example](camera-tool.md) uses a 1600 × 1000 fixture unrelated to the 2400 × 1600 A2. Do not apply its camera matrix or focal length directly to A2. Use the [camera log](../assets/templates/cameras.csv) to associate source ID, frame, undistortion and crop.

## Supply your own references

Copy the [inventory](../assets/templates/observations.csv), keep its header and replace the sample rows. Use UTF-8 and comma separation. Each row describes one straight segment on one original. Check edges at 100%. Crops share the original ID and native pixel coordinates. Give distinct names to oblique and square views and different assembly states.

| Column | Value |
| --- | --- |
| `photo` | Give the source an anonymous ID. Cropping, mirroring and recompression do not add independent views. |
| `part`, `view` | Specify endpoints and viewpoint. Compare the same feature at similar perspectives and identical assembly states within each group. |
| `role` | `fit` for fitting, `check` for independent validation, `context` for background. For a missing shot use `need` and enter only role, feature, view and optional target span. |
| `stage` | `same` for target setup, `other` for another stage or configuration, `unknown` for unverified. |
| `clarity`, `visibility` | Rate local detail as `sharp`, `soft` or `blur`. Set visibility to `full`, `partial` or `hidden`. |
| `width_px`, `height_px` | Native width and height in whole pixels. |
| `span_px`, `target_px` | Native endpoint distance may be fractional. Leave blank when incomplete. Target is the shared integer output span for the group. Leave blank if unknown. |
| `scale`, `ruler_px`, `ruler_mm` | Use `local` with ruler span in pixels and mm only for adjacent, coplanar, parallel references with negligible perspective change. Use `other` for incomparable scales and optionally omit both values. For `none` leave both blank. |

Only sharp, complete same-state fit photos qualify. Holdouts are separate. Reusing a photo ID in validation and development causes an error. The script flags missing views by name and cannot detect duplicate images with new IDs. Pick a new holdout after using one to edit.

Span ratio = native span ÷ target span. Below 1 seek a closer original. Keep the wider shot for orientation. Without a target compare only native pixels. Even dense coverage needs perspective, glare, occlusion and focus checks. Local pixel density alone cannot establish accuracy, transfer to a different depth or grow through interpolation.

© 2026 Tailai Lihe · MIT
