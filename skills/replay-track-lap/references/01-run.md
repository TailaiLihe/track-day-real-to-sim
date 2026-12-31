# 01 · Run the exercise and replace the inputs

[Chinese edition](01-run.zh-CN.md)

Watch the [fictional practice film](../assets/practice.mp4) first, then reproduce the motion with the commands below. To explore just the cameras, open the [illustrated guide](../index.html) or [chapter 09](09-director.md). The Sonoma stills teach shot choice. The simple geometry in the exercise shows how body, wheels, cameras and sound connect.

## How to use this guide

If you have only the webpage, open [Practice](../index.html#practice) and select “Lab source ZIP”. Extract it and open a terminal in `replay-lab`. It contains the runtime and check scripts, two shot plans and one clay palette. Keep the page beside you. The first run needs no model, recording or log of your own.

With the full skill package, place the extracted `replay-track-lap` folder in your Codex skills directory. Keep SKILL.md alongside scripts, references, assets, agents and index.html. You can also run commands directly as a standalone toolkit. Create a separate private workspace for real assets. Replace trial, work and input locations in these examples with absolute paths if needed.

Example request

> Use $replay-track-lap to inspect my front camera and telemetry. The models are ready. Check valid laps, clocks, coordinates and channels first. List measurable and estimated quantities. Select one ordinary corner and one possible slide. Deliver matched front-camera clay and an error report. Synthesize all effects and use the recording only to locate events. Hold off on a full render.

## Offline exercise

Check that `scripts/demo.py` and `assets/try-shots.json` are visible from the chosen directory. System Python handles sampling, fitting and sound. Blender's Python handles the scene. This edition was tested on Python 3.11, NumPy 1.26.4, SciPy 1.15.1, OpenCV 4.10 and Blender 5.2.1. Run regression tests on other combinations. CSV, JSON and WAV interfaces let you replace individual stages. Use Python 3.10+, NumPy, SciPy and OpenCV. Start with Blender 5.2 if possible. You can substitute a full Blender executable path. Chapter 09 uses FFmpeg to export MP4. Read real video timestamps with ffprobe or PyAV. Optional PyAV enables exact source PTS checks, optical timing and movie audits. Without spatial landmarks start with `vision.py --map-only` in chapter 02. Avoid installing multiple OpenCV distributions together.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "numpy>=1.26" "scipy>=1.11" "opencv-python-headless>=4.9"
python scripts/demo.py trial --video
python scripts/vision.py trial --video trial/points.avi
python scripts/replay.py trial
blender -b --factory-startup --disable-autoexec --python-exit-code 16 --python scripts/blender_lap.py -- trial --demo
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/check_blender.py -- trial
python scripts/sound.py trial
python scripts/check.py trial
```

On macOS, if `blender` is unavailable, replace the initial `blender` with `"/Applications/Blender.app/Contents/MacOS/Blender"`. Arguments after `--` go to the script. Keep system Python separate from Blender's Python. Initial installation needs local wheels or a connection. You can work offline afterward.

Windows users can run `.venv\Scripts\python.exe` in place of the activated python. Start with an empty output location. The demo requires a new directory. Blender refuses to replace replay.blend. Other stages refresh derived tables by name. Copy the run directory first to compare versions. Without MJPG support, remove `--video` and the associated path from the first two script commands. Point pairs still work.

The 12-second fixture has 601 control points including the endpoint, 288 frames at 24 fps and 576000 samples at 48 kHz. The dot video tests seeking, points and projection only. The fictional car uses simple geometry. Test pads exercise contact classification. These results cannot establish motion capture accuracy on a real car.

| Output | Expected result |
|---|---|
| vision.json, check_*.jpg | Scale near 1.0004 and intercept near 1 s. Hollow observation circles and projected points should nearly coincide. |
| frame_map.csv | 288 rows. Frame 1 selects source frame 30, frame 288 selects source frame 389. Maximum timing quantization about 16.63 ms. |
| anchors.csv | t,x,y,sigma,test. 14 training and 5 held-out points. A final 1 marks scoring only. |
| motion.csv, report.json | Countersteer candidate around 6.52 s. For ideal synthetic correspondences, holdout median falls from about 2.06 m to 0.10 m. |
| replay.blend, contacts.csv | Body and wheels move separately. Four contact rows per sample. Lights on near 4 s. The example camera follows the car. |
| audio/*.wav, mix.json | Stereo 32-bit float stems and 16-bit PCM mix. Gains are in mix.json. Audio is produced separately and stays outside the scene. |

`check.py` deliberately moves held-out points by 90 m. The bytes of motion.csv must stay identical while the score worsens. Duplicate timestamps must fail. `check_blender.py` reopens the project and verifies position, lights, steering, spin and height at 6 instants. Both checks target the demo. Define new tests for real data.

## Build the front and director cameras

Chapter 09 shows how to vary camera angles. Run the following four lines after the exercise. They produce two independent scenes with the same car and keyframes. The front view disables depth of field and blur. The directed example enables both.

```sh
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/director.py -- trial --front
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/director.py -- trial --plan assets/try-shots.json --blur --dof
blender -b --factory-startup --disable-autoexec trial/front.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial assets/try-shots.json
```

Look for `PASS 1 camera sections` and `PASS 7 camera sections` with 288 frames checked each. Open `trial/director.blend` in camera view and play. Inspect brake lights at F0096, the right front wheel at F0157, the first pad at F0176 and a fixed-heading overhead at F0216. Continue to mixing and export in chapter 09 to hear distance follow the camera. If the camera is too far away, blocked by the car or jumps at cuts, verify the camera coordinate frames before changing focal length.

## Switch to a real car

Start with a short segment containing a straight, a braking corner and recognizable static landmarks. Hold back a separate validation segment. Assemble your car and circuit in `my-copy.blend`. For a full lap verify the timing line, direction and validity. Keep private outputs outside the release. Here `work` means that private directory. Absolute paths are fine in the commands.

| Provider | Files | Purpose |
|---|---|---|
| You | `session.csv` and `adapter.json`, or supply `lap.csv` directly | Export standard channels with the units and axes below |
| You | `onboard.mp4`, `work/pts.csv`, `clock.csv`, `camera.json`, `marks.csv` | Keep the last four in work. Follow [chapter 02](02-time.md) for timestamps and manual landmarks |
| You | `work/replay.json` | Copy the example structure and specify wheelbase, track, steering ratio, clocks and scale |
| You | `my-copy.blend`, `work/surfaces.json` | Organize writable controls and label road surfaces as in [chapter 05](05-rig.md) |
| Optional road data | `work/road.csv` and `bearings.csv` from vision | Set camera heading before `road_fit` in [chapter 03](03-path.md). Window validation writes `windows.json` separately. |
| vision → replay | `anchors.csv`, `frame_map.csv` → `motion.csv`, `report.json` | Inspect holdout errors and rule out clock or coordinate issues |
| Blender → sound | `replay.blend`, `contacts.csv` → `audio/` | Contacts and sound stems |
| Director | `work/shots.json` | Replace the 288-frame practice plan with your actual frame count. See [chapter 09](09-director.md) for output and verification |

Create the directory and list candidate segments. This example uses segment 2.

```sh
mkdir work
cp trial/replay.json work/replay.json
python scripts/aim.py session.csv --list
```

Verify the output and prepare `adapter.json` and the manual inputs above before proceeding. `--list` splits only when Time decreases. First and last segments may be partial. `span` is last minus first sample time. If timing gates fall between samples, interpolate both boundaries and retain actual lap duration. The last timestamp defines the solve end. Keep any short interval between regular samples and the gate to avoid shifting the whole lap. An exact frame-aligned endpoint adds no extra output frame.

```sh
python scripts/aim.py session.csv adapter.json work/lap.csv --lap 2
python scripts/vision.py work --video onboard.mp4
python scripts/replay.py work
blender -b --factory-startup --disable-autoexec my-copy.blend --python-exit-code 16 --python scripts/blender_lap.py -- work
blender -b --factory-startup --disable-autoexec work/replay.blend --python-exit-code 16 --python scripts/director.py -- work --front
python scripts/sound.py work
```

Skip aim for a normalized CSV. Skip vision if anchors were independently verified, but do not assume you then have a frame map or validated front view. Use `anchors.csv` with `t,x,y,sigma,test`, planar meters and positive sigma. At least two rows need test 0 for fitting. Test 1 rows score only. Leave `--demo` off real runs because it switches to an empty demo scene in memory. Keep textures, libraries and controllers resolvable.

## Channel dictionary

Use UTF-8, comma separation, one header row and numeric values without unit suffixes for `lap.csv`. Calibrate axis signs and time beforehand. Verify wheel size scaling per speed channel.

```csv
t,x,y,speed,rpm,gear,gas,brake,ax,ay,az,yaw,rr,pr,steer,FL,FR,RL,RR
```

| Field | Meaning and unit | Check |
|---|---|---|
| t | Lap seconds starting at 0 and ending at the finish boundary | Check sample interval distribution, duplicates and largest gap |
| x,y | Raw vehicle reference position in planar meters in model space | Locate the antenna and compensate for lever arm. Keep a pre-correction copy |
| speed | Vehicle speed in m/s | mph × 0.44704, km/h ÷ 3.6 |
| rpm,gear | Crankshaft rpm and exported gear display | Retain fractional transitions. The solver derives discrete gears |
| gas,brake | Pedal 0–1 and pressure in bar | Distinguish accelerator position from throttle plate |
| brake_status (optional) | Numeric switch or decoded state | Set lamp threshold only after confirming on and off codes |
| ax,ay,az | g, positive forward, left and up | At rest vertical may read about +1. This example uses high frequencies only |
| yaw,rr,pr | Degrees/s, positive left yaw, left side rising and nose rising | pr rotates around local negative Y. yaw is angular rate |
| steer | Absolute steering wheel angle in degrees, positive left | Verify center and usable range |
| FL,FR,RL,RR | Front left, front right, rear left and rear right equivalent linear speeds in m/s | Verify wheel order and sides. Never invent independent speeds for missing wheels |

The example solver requires all mandatory columns, at least 20 Hz, 60 samples, forward speed of at least 3 m/s and a second or more of straight mild acceleration in total. Intervals must be positive and within 5% of their median. Only the final interval may be shorter. For duplicates or interior gaps check [chapter 10](10-reuse.md) first. The solver targets flying laps. Adapt the algorithm in chapter 04 if channels are missing. Preserve missing values, especially pressure, gear, GNSS and rates. Interpolate only short quantified gaps. Split at long gaps and record them. Repeating samples can create false high-frequency information.

## AiM adapter

Export comma-separated CSV from the logger software. Renaming an xlsx file cannot convert it. Put `Time`, `GPS_Latitude` and `Speed` on one header row and use s or sec for Time. Missing RPM on other laps is fine. The entire time column must be readable. Missing values on the selected lap report the source line and column. For UTF-8 with BOM use `--list --encoding utf-8-sig` and set the same encoding in the configuration.

The script matches this family of exports with paired headers, a separate units row and a lap time reset. It reads columns by name and prints segment durations. For a continuous session clock, read timing gates separately and slice the data. Derive signs in adapter.json from your sensor mounting. The example is fictional.

```json
{
  "encoding": "latin1",
  "origin_lat_lon": [0.0, 0.0],
  "enu_to_model_deg": 0,
  "model_origin_xy_m": [0, 0],
  "sign": {"ax":1, "ay":1, "az":1, "yaw":1, "rr":1, "pr":1, "steer":1}
}
```

Other defaults are `GPS_Longitude, RPM, Gear Display, Pedal Pos, Brake P F, Long Acc, Lat Acc, VerticalAcc, Yaw Rate, RollRate, PitchRate, Steering Angle, Wheel Speed FL/FR/RL/RR`. The last denotes four fields. To read Engine RPM, add `"columns": {"RPM": "Engine RPM"}` at the JSON root. Aliases go from adapter field to file field. Preserve the three original header discovery names. Accepted units include mph, km/h, kmh or m/s for speed, bar, kPa or psi for pressure, g or m/s2 for acceleration, % for pedal, deg or ° for angle, deg/s or °/s for rates, gear and rpm.

origin_lat_lon is the actual latitude and longitude of the model origin. [0,0] cannot locate it automatically. model_origin_xy_m gives that point's model coordinates. enu_to_model_deg is the counterclockwise planar rotation from east and north into model X and Y. The adapter converts the WGS84 ellipsoid to a local tangent plane and ignores altitude. For projected tracks reproject or register using the same CRS, grid north and origin. If a local similarity transform is sufficient, set positive `grid_scale` in adapter.json. Scale and rotate east and north before adding translation. Default 1. The adapter cannot solve lever arm or a three-axis mixing matrix. Gear Display keeps exported precision. For drive axle and brake state options see [chapter 10](10-reuse.md). Extend mappings first for other headers, units, segments or empty columns.

## Track parameter decisions

Archive replay.json with reasons for every change. roll_scale converts speed to displacement. knot_s sets drift spline timescale. gps_sigma_m, drift_mps and drift_mps2 scale regularization. steering_ratio, radius_m, wheelbase_m and track_m are vehicle priors. The demo uses equal front and rear track. roll_per_g and pitch_per_g are degrees/g. heave_limit_m is in meters. See chapter 06 for audio. After changes to diameter, logger, lens, camera position, sensor mounting or model scale, list the parameters to re-estimate.
