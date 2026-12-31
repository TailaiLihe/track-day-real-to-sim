# What evidence is missing after one onboard lap?

[Chinese edition](capture.zh-CN.md)

Start with a question the pictures can answer. Can a driver see continuous asphalt on the right from the exit of Laguna Seca T5 to the B4 bridge after resurfacing? That determines the lap, side, angle and parts of an old model worth keeping. Signs, barriers, rubber and grass color at one location change with year, event and weather.

## Search first, then request specific originals

1. **Identify route and date.** Check official plans, construction announcements, event configuration and organizer photos. Record circuit, layout, direction, capture date, target season and final cameras. Distinguish Bypass from Cyclone at Thunderhill East. For Sonoma Long, confirm the car uses the Carousel. Follow continuous footage from before the fork to after the merge. A close-up of one turn is ambiguous. Keep upload and capture dates separate.
2. **Find a geometric starting point.** Combine English place names, aliases and layouts with `track map`, `onboard`, `repave`, `3D model` and `Blender`. Look for public simulator circuit references, creator repositories and community pages such as the [creator's Laguna Seca version history](https://www.overtake.gg/downloads/laguna-seca.10675/history). Save author, version, source page, date obtained, license and purpose. Record free download, modification and distribution permissions separately. Keep observation-only sources in references. Exclude untraceable meshes from delivery collections. Without a suitable model trace both sides from projected aerial imagery and derive 3D sections from elevation and controls as in [metric registration](registration.md).
3. **Find continuous period footage.** Prefer the user's uncut front camera. Next look for a public lap of the same layout, combining the venue with `full lap`, year, turn number or event. Reserve another lap with a different line or light for validation. Record public player links and times. The tools below read authorized local files. Verify provenance and rights for each use before turning images into textures, guide illustrations or a public asset package.
4. **Ask a focused question.** Describe the evidence and request the minimum addition. “The right island paint is visible at T7, but a cone hides the nose. Could you share another uncut lap of the same layout from two seconds before entry to two seconds after exit? We need the line and cone bases. If you have a trackside profile, keep its original size.” If evidence is unavailable, mark the section estimated, keep two switchable candidate profiles and continue verified work.

## Which angles help most?

| Subject | Prioritize | Establish |
| --- | --- | --- |
| Full lap and camera | Continuous native-resolution onboard, mount photo, height and lateral offset, field of view and stabilization settings, instruments or telemetry if available | Vanishing point, hood occlusion, pitch, speed changes, dashboard timing offset |
| Kerbs and lane splits | Approach, close pass and departure, low side view along the road and near-vertical overhead with both sides of the white line | Tooth pitch, longitudinal relief versus transverse crest, endpoints, inner and outer edges, pavement transition |
| Asphalt, white paint and soil | Near-normal diffuse view, low raking light and measured mid-range view of the same patch, ideally both clean and rubbered areas | Color, grain scale, normal direction and continuous impressions. One highlight can misidentify the material |
| Walls, stairs, bridge signs, stands | Straight-on view with all four corners, obliques from each side, eaves, wall bases and unobstructed fine lettering | Perspective, depth order, ground contact, stair direction and panel ends |
| Grass slopes, ridges and trees | Silhouettes from different stations at similar focal lengths, same-month views from foot to crest and close grass roots | Slope overlap, canopy height, bare patches and seasonal zones |
| Vehicle and event layout | Same-day full profile, front-camera mount, split cones, temporary signs and adjoining laps | Ride height affects viewpoint. Wing, number and paddock configuration help date assets |

Prefer original files to enlarged social thumbnails. Keep originals and camera settings. Save crops, orientation fixes and undistorted copies separately. Include a known length in the same plane. Use a scale photo for measurement and another without the ruler for the surface. Capture close-ups only in permitted stationary areas. Use fixed cameras in motion. On the No. 159 GR Supra the driver's eyes, windshield camera and trackside telephoto all give different perspectives. Remeasure lens height after suspension or mount changes. Livery helps group references, but a race number alone cannot date a shot.

**Carry a checklist.** Copy the [reshoot checklist](../assets/templates/shots.csv) and cross off items verified from existing sources. A field sheet needs just station, turn and direction, framing and the open question. In the guide choose Tools → Reshoot checklist and copy the missing items for the photographer. Check access with the organizer before shooting. Look for evidence in existing onboard and trackside material first.

Try `"Thunderhill East" "Bypass" "onboard" 2025` or `"Sonoma Raceway" "Carousel" repave full lap` in public video players. Search for images by circuit, year, event and turn with `pit building`, `track walk`, `T7 apex`, `exit curb` or `kerb`. Record the original page and timecode. Review adjacent frames for matching pavement damage, pads, signs and season. Process photos locally only within the creator's permitted scope. Keep observation notes for other sources.

## Select frames by original presentation time

Run [evidence.py](../scripts/evidence.py) from this skill root using Python 3.10 or newer. For video, use FFmpeg with `showinfo`, `select`, `scale` and a JPEG encoder, preferably version 6 or later. If the command is missing append `--ffmpeg "/path/to/ffmpeg"` or set `FFMPEG`. No ffprobe, network or upload is required. Replace example times with your recording's interval and choose an output directory that does not yet exist.

```sh
python3 scripts/evidence.py video lap.mov work/evidence \
  --start 10 --end 80 --every 2.5 \
  --window 23 27 0.25 --window 52 54 0.1 --at 57.8 --width 1280
```

- All times are seconds from the first displayed frame. Omit start and stop to scan the entire file. A window gives start, end and step. Repeat it as needed. The tool includes both endpoints, picks the nearest frame, prefers the earlier frame in a tie and exports duplicates once. A boundary selection can be slightly early or late. Keep windows and explicit times within the sampling range. The final frame time often precedes the player's total duration.
- `frames.csv` indexes every source frame by zero-based `frame` in decoded display order. Original time is `pts × time_base` and relative seconds are `(pts − first_pts) × time_base`. Inspect `next_gap_s` for drops or variable frame rate. It is blank on the last frame. Avoid using average frame rate times seconds. Synchronize device time origins separately.
- `index.csv` records selected frames, reasons, relative image paths and checksums. Trace `frames/F000123.jpg` to display frame 123. Previews default to 1280 px maximum width without upscaling. Return to native-size frames for textures because previews undergo scaling and JPEG encoding. `summary.json` stores the source SHA-256, time base, frame count verified across two decodes, sampling settings and maximum gap.
- The tool sequentially decodes the first non-cover video stream of local MOV, MP4, M4V, MKV, WebM, AVI, TS, MTS and M2TS files twice. Pass one gets the full timetable. Pass two exports by index and rechecks each PTS. Even a short selection reads the full file. PTS reflects FFmpeg filter presentation time and cannot prove hardware exposure time. Duplicate or reversed times, frame-size changes or mismatched passes stop the run. Check segmentation, device clocks and decode logs before editing the timeline. For HDR, anamorphic or stabilized footage inspect color, pixel aspect and dynamic crop separately.

**Move from browsing to measurement.** A 2.5-second interval works for a lap overview. At 144 km/h that spans 100 m and can skip a short kerb entirely. Review the lap, increase density at bridge footings, crests, apexes and forks, then inspect critical transitions frame by frame in the original. A Laguna review retained 84 views after merging and deduplication, with a maximum gap of 2.5031 seconds. Compare several distributed landmarks to check instrument offsets and drift. Keep original GPS. Resolve a sync issue in the review camera or time mapping before moving the road.

## Count usable pixels on the object

In the target camera's final output measure the screen width and height of the object at its closest. Measure the corresponding object in the source photo. Extra background contributes no detail. Fine lines suffer if either dimension is short.

```sh
python3 scripts/evidence.py budget --source 1317 256 --target 1920 360 --size-m 18 3.5
```

This example assumes a front-facing sign 18 m wide and 3.5 m high. Each source pixel covers about 13.67 mm horizontally versus about 9.38 mm in the target. Target-to-source width is 1.46 and height 1.41, giving `max_stretch` about 1.46 on the limiting axis. Look for a closer original. The default multiplies both target dimensions by 1.25 for cropping and rectification, recommending at least 2400 × 450 **pixels on the object**. Set `--margin 1` to omit the allowance or omit `--size-m` without a credible size. For oblique, curved or occluded surfaces calculate the narrowest area and edge lettering separately. A bounding box gives only an estimate.

**Bridge sign example.** For Laguna B4 we took lettering from a clearer recording of the same design elsewhere, rectified it to the panel proportions and reset close-up glyphs separately. For the same composition in 4K, screen pixels per texel at the limiting edge fell from 4.03 to 1.89 and then 0.38. This projection check includes end caps. Inspect the visible area in the finished frame. Interpolating the same soft source also improves the number but recovers no missing strokes.

Install Pillow to inspect a region directly. In the supplied Sonoma onboard preview, you can tell which two lines flank the nearest left cone base. For a close-up texture of its reflective bands, find a closer original.

![Follow the cone bases along the white divider and ignore hood reflections.](../assets/case/cones-ref.webp)

```sh
python3 scripts/evidence.py budget --photo assets/case/cones-ref.webp \
  --roi 458 485 52 71 --target 72 96
```

In the offline guide select “Measure the onboard cone” to reproduce the selection. Or choose a local photo and drag a rectangle. The tool uses browser-decoded, orientation-corrected pixels for source width and height. Recheck very large images with the command above if the browser downscales them. Only the current selection is measured. Select the image again after changing pages.

After correcting EXIF orientation, measure X, Y, width and height from the top left. Omit the region to use the entire photo. The example covers 52 × 71 pixels including background, so the cone is smaller still. Common 8-bit JPEG, PNG, WebP, TIFF and BMP files are supported. Export a same-size local 8-bit RGB copy of HEIC or high-bit-depth sources and retain the original.

Inspect `near_black_pct` and `near_white_pct`. A share of 5% or more in the 0–5 or 250–255 bands of 8-bit grayscale prompts review. Then check `delta_1px` and `delta_4px`, the mean absolute grayscale differences horizontally and vertically at separations of one and four pixels. A first value below 35% of the second prompts a focus check. White paint, smooth sky, sharpening and compression noise can all confound these screening thresholds. Compare nearby views of the same object at similar scale and inspect letter edges and wear at native resolution before deciding.

## Hand off to the modeler

Record a single verifiable finding per entry. “The light-gray area to the right of T5 continues under B4. The paved edge can be followed in three views. The owner confirms asphalt. Exact width remains unmeasured.” Include layout, capture date, evidence frames, position and side, supporting and conflicting evidence, estimates, review camera and permitted use in that entry. Continue with [section checks](curbs.md) for kerbs and [vehicle checks](vehicle.md) for car and lens. Share only cleared diagrams and results. Keep originals, previews, traces and owner information private.
