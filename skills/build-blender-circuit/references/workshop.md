# Build your first corner

[Chinese edition](workshop.zh-CN.md)

No onboard recording is required. This chapter builds a **fictional 80 m right turn** from a table of centerline sections. Identify the outer white-line edge, then inspect tooth peaks, long ramps and cone placement. Deliberately change a parameter and see which problems the script detects. All geometry is generated locally.

| Inspect tooth shadows in clay under raking light | Find the tooth boundaries through paint from the same camera |
|---|---|
| ![Light reveals distinct short and long slopes in the clay bend](../assets/lab/corner-clay.webp) | ![Color kerbs, white line and grass at the same turn, with a yellow crest beyond](../assets/lab/corner-color.webp) |

## First run

Use Python 3.10 or later. Run the commands from the skill root with fresh output directory names. After installing desktop Blender, substitute its executable path for `blender` if needed. On macOS this is often `/Applications/Blender.app/Contents/MacOS/Blender`. In Windows PowerShell put the call operator `&` before a quoted path containing spaces. This chapter was tested with Blender 5.2.1 LTS. Try this section first on other versions.

```sh
python3 scripts/circuit.py demo --out-dir work/bend
python3 scripts/circuit.py check work/bend --report work/geometry.json
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --source work/bend --out-dir work/v01 --width 1440 --samples 24 --save
```

1. Open `work/bend/sections.csv` and `layout.json`. The first command writes only these inputs. The first two commands and unit tests work without Blender.
2. Inspect `geometry.json`. The preset has 161 stations over about 80 m in XY and builds 8,090 top-surface quads. This count excludes kerb undersides, skirts, verges, cones and modifiers. On the right, 29 red and white blocks cover 29 teeth and the next yellow crest peaks at 0.10 m. The left flat strip is 9 mm high and the following 28 paint blocks cover 140 teeth. All four bases have zero projected overlap with the road including the white line.
3. Inspect `work/v01/clay.png`, `color.png` and `report.json`, then open `study.blend`. Both use Cycles CPU with the same view and seed. Only the first render gets a material override. Defaults are 960 px wide and 12 samples. Transparency shows the limits of the cutaway. Omit `--save` for images and a report only. Use `--save --no-render` for a project alone.
4. In Blender select `01 • Road` and press Tab for Edit Mode. Enable Face Orientation under Overlays and check the top for flipped faces. In the UV Editor, `Metres` uses signed lateral distance horizontally and planar chainage vertically. Values outside 0–1 are expected. Kerb UVs start at the road-facing edge and beginning of each segment. Inspect `01 | asphalt` in the Shader Editor. Changing the `Wear` mix should affect only rubber. The exercise uses procedural noise and two illustrative tracks. For real surfaces read [asphalt](asphalt.md).
5. Toggle camera view with Numpad 0. For free movement press F3 in the 3D viewport and search for `Fly Navigation`. Use WASD to move and Esc to cancel. Duplicate the `Lab` camera before changing views to keep the validation camera intact. Without a keypad use the View menu.

| Short rise and long descent in profile | Count teeth in one left paint block | Inspect the extent of each profile from above |
|---|---|---|
| ![A short ramp rises and the long ramp gradually returns](../assets/lab/tooth.webp) | ![Five consecutive teeth under a single red paint block](../assets/lab/multi.webp) | ![Left flat and cones, right serrations and yellow kerb, all outside the white lines](../assets/lab/wide.webp) |

In the third command, change `--out-dir` to a new directory and add `--view profile --station 13.75`, `--view detail --station 45 --side L` or `--view wide --station 14 --verge 2.5` for these three angles respectively. Use `--view plan` for a north-up orthographic view to find crossings, gaps and overlap. With custom data check that `--station` falls on a kerb. Reframe for larger terrain because the cameras target a short bend near ground level.

## Input tables and construction

`sections.csv` uses local metric coordinates. Order the sections by travel, one per row. The default is open. Set `closed` to `true` to connect the end back to the first row. An identical closing row is used only once. A duplicate with a different crossfall is rejected. Vertices are reused while UVs on the final loop extend to end distance. Check texture periodicity at the seam.

| Column | Meaning | Common error |
|---|---|---|
| `x_m, y_m, z_m` | East, north and pavement height at section center | Entering latitude/longitude or substituting the racing line for the road center |
| `left_m, right_m` | Positive half-widths to pavement boundaries including the white lines | Entering full width twice or including the grass verge |
| `bank_pct` | Crossfall percentage, positive for left high. Enter 3 for 3% | Entering degrees or 0.03 |
| `crown_m` | Extra edge drop below the crossfall plane | Adding crown again to center height that already includes it |

Normalize the mean of adjoining planar unit tangents to obtain T. The left normal is L = (−Ty, Tx). Offset u is positive left and negative right. Use the half-width w on that side. Horizontal position is center plus uL. Height is `z_m + u × bank_pct / 100 − crown_m × (u/w)²`. Edge lines occupy the outermost face strips, 0.14 m by default. Beyond them the support continues the crossfall with the crown term held at its edge value. Each main-road section divides each inner half into six equal strips and adds a white line per side. Densify twisted sections and inspect both diagonals.

In `layout.json` the `curbs` list defines kerbs. Measure `start_m/end_m` along planar centerline distance. Use L or R for `side`. Set `kind` to `flat` for broad paint, `raised` for a crest or `saw` for serrations. `width_m/height_m` specify lateral width and nominal peak above support. `taper_m` lowers the ends only. `first` selects an initial Red or White block or solid Yellow. `rise` is the short rising fraction of a tooth. Divide 3D pavement edge length by `pitch_m × teeth_per_paint`, round to whole paint blocks and recompute actual tooth pitch. On flats and crests, `pitch_m` controls paint or subdivision length. Move a loop seam outside a kerb crossing zero so two tapered ends do not meet midway.

## Three repeatable experiments

Make a separate copy of the original `bend` directory per test. After editing run `python3 scripts/circuit.py check work/bend-test` with your copy's name in place of `bend-test`. Omit `--report` initially or supply a fresh report name each time. Exit code 2 indicates an input, argument or write error. Check `marker_count` before `clear`. A count of zero means there are no bases to test.

- **The cone looks clear.** In the copy change `outside_m` on the first item of `markers` from 0.53 to 0.10. The center stays outside the road but the 0.36 m square base intrudes 8 cm. Rerun `check` for `overlap_m2 = 0.0288` and exit code 3. Restore the original value to pass. The checker clips against each section quad in plan view to measure projected base area. Practice bases extrude along world Z. For tilted, beveled or modified finished objects use evaluated world vertices, screen conservatively with the XY convex hull and verify against triangles. The check includes the white line in the road and excludes other kerbs, props, overpass levels and vehicle clearance.
- **Identical paint, different ride.** Change `pitch_m` on the first right section to 0.158 and `teeth_per_paint` to 5. Paint count stays 29 while teeth rise to 145. From a fixed low camera count the clay shadows in one block. Restore the values, then try `rise` at 0.30.
- **Separate position and material.** Change `line_m` to 0.20. The right yellow crest and outer edge should stay put while the white line broadens inward. To move the entire edge change half-width and retest cones. For darker asphalt alone keep geometry and camera fixed and recheck the [geometry baseline](audit.md).

### Three independent dimensions of the yellow kerb

To reproduce the lateral layout at [Sonoma T5](curbs.md), set `"line_m": 0.13, "inset_m": 0.085` at the top of `layout.json`, then set `"width_m": 1.16, "gap_m": 0.009, "height_m": 0.10, "height_base": "edge"` inside the right `raised` segment. The outer white edge sits 85 mm inboard, the crest starts 9 mm onto the grass side and the peak rises 100 mm above the edge at the same station. `height_base` defaults to `support`, the continued crossfall. On a bank the two bases give different peak Z. The generic crest peaks at 70% width and the T5 study near 60%. To move the peak add the following `profile` to the `raised` segment. Pairs define width fraction and height fraction. Horizontal coordinates increase strictly from 0 to 1. Start at height 0 and reach a maximum of 1. Supply 3–65 nonnegative pairs. The report's `first_peak_offset_m` gives horizontal distance from pavement edge to the first nominal peak at mid-segment, here `0.009 + 1.16 × 0.60 = 0.705 m`.

```json
{"profile": [[0,0], [0.07,0.13], [0.32,0.63], [0.6,1], [0.85,0.8], [0.96,0.32], [1,0]]}
```

Merge only the field inside the object into your crest parameters. Use a fresh output folder and add `--view detail --station 37.2` to inspect the middle. The lab applies white-line inset on both sides throughout. In a real scene model local joins, the grass-side toe and gradual changes between measured sections.

### Export an exercise from the illustrated guide

In Tools or the [kerb chapter](curbs.md), adjust the teeth and then the cross section. Select “Download exercise settings” for `guide-bend.json` and place it in the practice copy's skill root. This setup puts both illustrated profiles on the right and keeps four cones on the left. The default lab uses four kerb segments. The button is disabled at negative offset or zero height to avoid an invalid example. Expand “Build these two kerbs in Blender” under the diagram to copy the commands.

```sh
python3 scripts/circuit.py demo --layout guide-bend.json --out-dir work/guide
python3 scripts/circuit.py check work/guide
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --source work/guide --out-dir work/view-yellow --view detail --station 37.2 --save
```

`--layout` reads the entire layout without writing to an older project. Inspect `teeth`, `pitch_m`, `highest_above_reference_m` and `first_peak_offset_m` under `curbs`. The diagram shows target pitch. The actual value reflects whole paint blocks. Check tooth count and white paint at the base from a low camera. The illustration exaggerates height. Generation uses neither locally selected photos nor real road coordinates.

### Detect a floating lower edge

| Fixed thickness | Same section with a closed skirt |
| --- | --- |
| ![A dark gap under the grass-side end of the yellow kerb reveals a floating edge](../assets/lab/verge-open.webp) | ![With road and peak fixed, the extended outer edge meets the grass continuously](../assets/lab/verge-closed.webp) |

Both views show the right side of the lab at 37.2 m, 960 × 540 and 12 samples. Drag the divider over the yellow outer edge at upper left. A gap between the base and the grass slope appears there first. The empty area at upper right is the boundary of the short cutaway.

**Close the skirt along Z.** With crossfall descending right at 4.9%, the support below the far side of a 1.16 m crest with 9 mm offset lies about 57 mm below the road edge. A top only 22 mm thick leaves a gap at the toe. The lab retains each bottom point's XY and assigns Z to the lower of support and top minus 40 mm. It stitches side faces around the perimeter. Use the top for height checks and the closed mesh for projection checks. On real terrain inspect burial and occlusion along the grass edge.

Import snaps kerb endpoints within 0.01 mm of a sampling station to that station to keep tiny faces from collapsing in a single-precision mesh. This is a numerical tolerance only.

For a real circuit, start with 30–100 m of verified boundaries. The lab checks local folds and overlapping same-side intervals. It cannot rule out global self-intersection or overlaps between distant sections. Forks, overpasses, asymmetric multi-peak crowns and complex tapers need separate treatment. Verges default to 7.5 m on each side. On tight radii use `--verge 0` to isolate main-road problems, then join to measured terrain. Verge colors are structural placeholders. Build terrain and blades separately for realism and follow the route geometry checklist.
