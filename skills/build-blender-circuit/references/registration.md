# From a reference road network to a metric Blender scene

[Chinese edition](registration.zh-CN.md)

Start with a repeatable test. Place three or more fixed road landmarks on a map, then see whether unused bridge footings, walls and forks land in the right places. Check direction, scale, branches and elevation around the lap before rebuilding resurfaced sections and kerbs.

The [registration tool](../scripts/fit_grid.py) computes a **horizontal, orientation-preserving similarity transform** with uniform scale, rotation and translation. It leaves geographic databases, longitude and latitude conversion, vertical datums and mesh construction to other tools. Use GIS first to express reference truth in easting E and northing N on one projected metric grid. The tool uses only the standard library on Python 3.10 or newer.

## Run a five-minute example

From the skill directory run the commands below. All demo data is fictional. Use new directories or filenames for each output. Existing files are protected.

```sh
python3 scripts/fit_grid.py demo --out-dir demo-grid
python3 scripts/fit_grid.py fit demo-grid/controls.csv --origin 10000 20000 --crs FICTIONAL_GRID_M --source-unit unit --max-error-m 0.12 --out-dir fitted
python3 scripts/fit_grid.py apply fitted/transform.json demo-grid/points.csv --out local.csv
python3 scripts/fit_grid.py apply fitted/transform.json local.csv --inverse --out roundtrip.csv
```

Open `fitted/transform.json` first. One source unit becomes 1.3 m. Positive source X rotates about 22.62° counterclockwise from grid east. The source point (0, 0) maps to local (35, −12) m. Adding the project origin gives projected (10035, 19988) m. Three holdouts have deliberate small offsets. Errors on the four fit points are near zero. Holdout median is 0.05 m and maximum 0.10 m at K2. In `roundtrip.csv` verify recovered x and y against the source road points within floating-point precision.

Change `--max-error-m` in the second command to `0.08` and set the output directory to `rejected`. The tool keeps diagnostics, returns exit code 3 and blocks batch use of this out-of-tolerance transform. This exposes the blind spot in inspecting fit errors alone. The 0.12 m and 0.08 m limits are examples. Set project tolerances from image resolution, positioning uncertainty and purpose before picking points.

## Prepare real data

### Choose layout and map datum

- A circuit can have several closed routes. Check forks, bridges, hairpins, pit entries and exits, and merges against the session onboard. Overlay the trace by section. Inspect the worst section as well as average distance. Drivers cut corners and their line can be shorter than the geometric centerline. Keep the map scale independent of lap length.
- List orthophotos, boundaries, DEMs, point clouds, onboards, traces and old models by acquisition date. Older point clouds can establish ridges and subgrade yet predate new pavement. Separate bridge deck and lower road so identical XY coordinates resolve to the correct layer.
- For every source save horizontal coordinate system, native units, axis order, capture date, datum epoch, vertical datum and transform history. Select a projection in meters covering the entire venue. Check whether GNSS coordinates put longitude or latitude first. In pyproj, explicitly set `always_xy=True` per the [transformer documentation](https://pyproj4.github.io/pyproj/stable/api/transformer.html) and verify a known point. This sets conventional GIS axis order for input and output. Datum conversion is a separate step.
- In Blender use one unit per meter with X grid east, Y grid north and Z up. Select a nearby whole-meter origin and share it across projects. Grid and true north can differ. Log meridian convergence and sign convention for solar azimuth or true headings. Center road, landscape and vehicle together.

### Check for a half-pixel shift

For orthophoto coordinates establish whether an interface returns corners or centers. Under the [GDAL affine convention](https://gdal.org/en/stable/tutorials/geotransforms_tut.html), the upper-left corner of the first pixel is (0, 0) and its center is (0.5, 0.5). Use the following for zero-based integer column c and row r.

```text
u = c + 0.5
v = r + 0.5
E = GT[0] + u × GT[1] + v × GT[2]
N = GT[3] + u × GT[4] + v × GT[5]
```

A typical north-up raster has negative `GT[5]`. At 0.6 m resolution, confusing corners and centers shifts each axis by 0.3 m. Skip the half-pixel addition if the interface already returns centers. Keep cross terms for rotated rasters. To sample DEM values, invert to continuous row and column coordinates and interpolate with the API's center convention. Flag no-data pixels as gaps. Treating them as zero elevation creates false terrain.

## Choose controls and fit

Use UTF-8 comma-separated text with column names in the first row. The sample shows fields only. Generate the full teaching table with `demo`.

```csv
id,role,x,y,e_m,n_m
A,fit,0,0,10035,19988
B,fit,180,10,10246,20090
C,fit,160,110,10172,20200
D,fit,0,100,9985,20108
K1,check,70,15,10111.53,20041.04
```

| Field or option | Convention |
| --- | --- |
| `id` | Unique, stable station ID. Keep evidence photos and field notes separately and identify the precise side of the ground corner or column base |
| `role` | `fit` participates in least squares. `check` contributes residuals only after fitting |
| `x,y` | Same-scale coordinates in a common source plane. Meters, feet or any consistent model unit are acceptable |
| `e_m,n_m` | Full target grid easting and northing in meters before origin subtraction |
| `--origin` | Full target grid coordinates in meters, E₀ followed by N₀ |
| `--crs`, `--source-unit` | Metadata only. The tool catches a few common longitude/latitude labels but cannot validate arbitrary CRSs or convert units automatically |

Pick stable ground corners identifiable in both sources. Parallax separates a roof corner from its base. Avoid movable cones, billboard edges, driven paths and event-specific timing lines. Use at least three noncollinear fit points and one holdout. Cover the perimeter, high and low points, turns of different orientations and disputed branches. Withholding an entire region reveals local deformation better than adjacent points on one wall. Where both datasets derive from one survey, the test measures internal consistency.

```text
X = a × x − b × y + tx
Y = b × x + a × y + ty
E = X + E₀
N = Y + N₀
```

The script centers the fit sets separately, solves a common scale and rotation, then computes local translations tx and ty. Scale is `sqrt(a²+b²)` and angle is `atan2(b,a)`. The determinant stays positive. Duplicate stations, missing or nonfinite values, near-collinear controls and a better mirrored fit cause errors. For downward pixel rows, XZ model planes or different handedness, inspect source definitions first. Document any justified flips or swaps and apply the same preprocessing to controls and network. Avoid trial flips chosen only to reduce residuals.

### Interpret residuals and reuse the transform

In `residuals.csv`, `de_m` and `dn_m` are predictions minus targets. `error_m` is their Euclidean norm. Plot residual arrows on the map and inspect by turn. Reports give component means, planar RMSE, median, nearest-rank P95, maximum and point ID separately for fit and check. With few points P95 can equal the maximum. Focus on checks because solving translation drives fit component means toward zero.

| Residual pattern or symptom | Inspect first |
| --- | --- |
| One corner far worse than its neighbors | Mismatched pair, eave selected or feature changed during renovation. Verify individually, save a new control table and retain prior results |
| Error grows toward one end | Controls clustered on the straight, inconsistent units or nonuniform image scaling. A near-zero `fit_spread_ratio` indicates a long, thin distribution |
| Only certain corners deviate | Branch, local deformation of an old model or resurfacing date. Rebuild affected boundaries while retaining the verified global transform |
| Road fits but car is offset throughout | GNSS antenna-to-camera offset, clock drift, true versus grid north or double origin subtraction |

When a limit is set, any point in either set beyond it produces `fail`, allowing for floating-point rounding. Without a limit, `unrated` allows review transforms without certifying the fit. The tool drops no points automatically. If tuning repeatedly against holdouts, select unseen points for a final check.

For batches supply `id,x,y` in driving order, with distinct IDs for coincident endpoints. Output is `id,x,y,local_x_m,local_y_m,e_m,n_m`. Use local columns for modeling and the final pair for GIS overlays. Inverse conversion accepts forward output directly or just `id,local_x_m,local_y_m`. It recovers source-plane coordinates. Reversing projection or preprocessing requires those steps to have been recorded.

Use three points to verify handedness. For successive chords u and v in driving order, compute `u.x × v.y − u.y × v.x`. Looking down on the east-north plane with north up, positive is left and negative right. In the demo P0→P1→P2 turns left and P1→P2→P3 turns right. An orientation-preserving transform retains each sign. If it flips, check point order and axes. Use a clear apex when the value approaches zero on a straight.

## Add elevation and crossfall

1. **Distinguish height types.** Check metadata for each DEM tile and point cloud. The [USGS DEM overview](https://www.usgs.gov/faqs/what-projection-horizontal-datum-vertical-datum-and-resolution-a-usgs-digital-elevation-model) covers projection, resolution and vertical datum by product. Ellipsoidal height h, orthometric height H and compatible geoid undulation Nᵍ satisfy H = h − Nᵍ only for compatible datums, epochs and height models. Keep uncertain onboard heights separate from ground fitting. Once orthometric heights agree, use Z = H − H₀ and archive H₀ with the horizontal origin.
2. **Recover the roadbed.** Choose 3D or planar arc length for station spacing and record which one. Start with planar stations about 0.5–1 m apart, adding density at tight turns and crests. Use a DEM for broad grade. Bin LiDAR points into narrow strips per station. Check ground classification and exclude vehicles, overpasses and off-road slopes. Shorten windows near crests to preserve vertical curves during linear fits.
3. **Calculate crossfall.** For a unit tangent (tx, ty), left is (−ty, tx). Lateral distance d is positive left and increment ds is positive forward. Fit `H = Hc + g × ds + q × d` to reliable pavement points at each station to separate grade g and crossfall q. On a single transverse plane estimate q from left minus right elevation divided by horizontal width. With the left edge 0.24 m higher over 12 m, q is +2%. Fit opposite crown slopes separately and retain the ridge. Exclude kerbs, drains and gravel from the asphalt fit.
4. **Accept by section.** Plot raw points, fit and both edges at crests, valleys, apexes and grade transitions. Check longitudinal gradient, crossfall sign, outliers and closing seam. Report median and P95 height errors and worst station on reserved ground points. Note whether ground points and DEM share a source. Meter-scale elevation grids cannot resolve centimeter-scale teeth. Follow [kerbs and white lines](curbs.md) for these. Reopen the saved scene and project three fixed features back to the grid before adding a vehicle path.

Run `python3 tests/test_fit_grid.py` from the skill directory to check forward and inverse transforms, turn direction, limit enforcement, mirror rejection, malformed inputs and file protection.

## Turn registered points into buildable sections

`fit_grid.py apply` produces a point table in `local.csv`. A road also needs width, elevation, crossfall and crown at those same stations. Check that points follow travel order and represent the centerline. Prepare a [measurement table keyed by point ID](../assets/templates/sections_by_id.csv). Continue the fictional example above.

```sh
python3 scripts/circuit.py join local.csv assets/templates/sections_by_id.csv --h0 150 --out-dir work/joined
python3 scripts/circuit.py check work/joined
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --source work/joined --out-dir work/outline --view plan --verge 0 --save
```

The tool matches strictly by `id` and preserves `local.csv` order. It stops on duplicates or gaps. P0 has `local_x_m,local_y_m` of 35 and −12 and orthometric `h_m` of 150.25 m. Subtract `--h0 150` for local Z of 0.25 m. Set left and right half-widths to 3.8 and 3.9 m, slope +0.015 to `bank_pct=1.5` and crown drop to 0.02 m. The first data row in `sections.csv` is `35,-12,0.25,3.8,3.9,1.5,0.02`. The four points span 39 m in plan. By default `layout.json` adds no kerbs or cones. Supply `--closed` only for an actual loop.

These four points verify table handoff only. They lack vertical and horizontal transition curves. For a real road, densify first, measure both boundaries along normals and index kerb endpoints by centerline XY distance. For data already on one metric grid, subtract the shared origin and write `sections.csv` directly in the [section format](workshop.md). Retain an ID lookup separately. No second planar fit is needed.
