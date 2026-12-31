# Review a lap on an offline board

[Chinese edition](review.zh-CN.md)

A kerb that looks like a line in the distance reveals its profile only near the car. Save one station each on approach, contact and exit. Stepping through them in travel order helps distinguish an early end from lateral camera error or insufficient wear.

## Try six stations

Run the commands below in the extracted skill root with the Python standard library. The standalone guide shows the same images under Plates. Building a full board requires the extracted `assets` directory.

```sh
python3 scripts/review_board.py assets/review-demo.csv --out work/first-review.html
```

Open `work/first-review.html`. At Sonoma Long F7907 compare the white line and yellow kerb in the onboard and revision. Switch the left image to the previous version and compare models. At F9478 inspect the nearest cone base. At Thunderhill E037 use W to compare weather. These six stations span three circuits and show what happens when some stages lack images. Keep project images within the tutorial and retain the [credits page](../NOTICE.md). Do not publish this board independently.

## Build a private comparison page

Prepare a separate review directory containing only copies of images intended for embedding. Copy the [review.csv template](../assets/templates/review.csv) to `rows.csv` and create `frames` beside it. Replace placeholder filenames with actual stills. Leave unavailable stages empty but retain the commas. Use UTF-8. Navigation follows CSV order. Station IDs must be unique within each route.

| Column | Contents |
|---|---|
| `station`, `title` | Required. Give each location a stable ID and describe the observation in the title |
| `time` | Optional minutes and seconds or hours, minutes and seconds, e.g. `04:17.095`. A locator only, with no automatic synchronization |
| `real`, `clay`, `old`, `new` | Recording, clay, previous render and revised render. At least one image per row with paths relative to the CSV, e.g. `frames/t4-new.webp` |
| `note` | Current question, status, open issue or method of retesting. Notes are saved in the HTML |
| `route` | Entire column optional. Give bypass and full layout distinct names and select a route before stepping through it |

Use Python 3.10 or newer in the skill root containing `scripts`. These commands assume the worksheet is in the current directory. Adjust CSV and output paths if working elsewhere. No installation or server is needed.

```sh
python3 scripts/review_board.py rows.csv --out work/index.html
```

Open the HTML directly in a browser. Images and interactive scripts are embedded and work offline. Give each pass a new name such as `work/pass-02.html`. The tool creates missing parent folders and refuses overwrites. A named but missing image produces a row and column diagnostic.

## Review procedure

1. **Follow one route.** Select a route at the top and use the numbered station controls below. Left and right arrows step through stations. Home and End go to the first and last. Tab out of a selector or slider before using arrows to navigate. The board preserves the comparison pair when possible and selects available images when one is missing. Read labels first. With only one image it shows that image alone.
2. **Compare onboard and clay side by side.** Inspect apex, wall corner and horizon. If all shift together, check time and camera. If only the near white line misses, use neighboring stations to see whether the discrepancy follows the same feature. Log differences in car position or distortion before attempting alignment.
3. **Wipe between revisions.** With matched camera, crop and exposure press W for a wipe. Drag the image or lower slider. X exchanges sides and Esc returns to paired views. Different aspect ratios disable the wipe. Different resolutions with matching aspect ratios allow shape comparisons only. Use native size and scroll to inspect each image's pixels. Narrow screens stack the pair vertically.
4. **Return to recording and revision.** Write results to `note` in the CSV and rebuild for the next round. The page is read-only and writes nothing back to disk. A station without footage can establish only revision differences. Mark it as awaiting evidence.

### Write a failure someone else can reproduce

Keep a separate issue sheet with one problem per entry. Here are three examples.

| Station and stage | Observation | Repair and retest | Decision |
|---|---|---|---|
| S002, recorded vs revised | A sharp kink in the lower-right white line and a yellow kerb entering black pavement | Lock the view and check the inner edge against the white line. After repair revisit the adjacent stations and inspect the overhead mesh | Return to geometry |
| S003, clay vs revised | A tree crown beyond the crest appears early in color | Check both cameras, root elevation and sight distance. Add an onboard frame from the period | Awaiting evidence |
| S004, previous vs revised | A dark wall stain repeats in two distant locations | Change only the grime mask. Inspect repeats and adjacent frames and record the revision | Passed retest |

## File limits and privacy

- CSV limit 1 MiB and 240 stations. Each compressed image may be up to 12 MiB, with a total of 64 MiB across distinct paths. Each image is limited to 36 million pixels and 16384 pixels per side. Embedding increases file size. Split the worksheet by sector for memory-limited phones.
- Use ordinary grayscale or three-channel JPEG, non-interlaced PNG or static WebP. Paths must use forward slashes. Exclude parent directories, hidden paths, absolute addresses, symlinks and hard links. Inspect unfamiliar CSVs first. The tool checks container structure and size without fully decoding JPEG or WebP. Some damage appears only in the browser.
- Bake orientation into pixels and convert to sRGB first. The tool strips common metadata and color profiles. It requests re-export when EXIF requires rotation. Use the board for position and appearance. Judge exact color in the color-managed original.
- **The HTML contains recoverable images and text.** Even unselected images remain in the file. Automated processing cannot identify visible plates, faces, location overlays, reflections or names in notes. Use authorized copies and inspect each image, metadata and redistribution scope before sharing. Keep private boards, source media and projects out of public repositories.
