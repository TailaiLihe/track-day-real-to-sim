# 09 · Directing a lap replay

[Chinese edition](09-director.zh-CN.md)

For a first edit, keep the sequence simple. **Establish a reference, show the action, then show what changed.** This chapter breaks down a steering correction, a long turn and two kinds of kerb contact. Disable depth of field and motion blur while framing. Viewers should be able to tell where the wheels point, where the body points and where the car travels.

![The left front crosses a serrated kerb on entry. Sonoma clay F1808, 25 mm, about 75.292 seconds.](../assets/stills/f1808.jpg)

The nose has left the frame, yet you can still see the contact patch, fender and kerb. This composition answers which wheel made contact and how far it crossed. To read the whole line through the turn, pull back.

[Browse 33 intervals](../index.html) · [Download the shot list](../assets/shot-list.csv) · [Open the runnable practice plan](../assets/try-shots.json) · [Play the practice film](../assets/practice.mp4)

## Two sets of material

| Item | Sonoma clay case | Reproducible fictional exercise |
|---|---|---|
| Images | 37 director frames and 2 onboard frames | Blender builds geometry, car, lights and cameras from scratch |
| Timing | 98.980 s, 24 fps, F0001–2376, 33 intervals | 12 s, 24 fps, F0001–0288, 7 intervals |
| Output | 1280×720 director frames, active 1280×640 image and 40 px bars above and below | Full 1280×720, front-camera demo at 640×360 |
| Use | `shot-list.csv` records framing and editorial intent for the completed shots | Pass `try-shots.json` directly to `director.py` |

The Sonoma director stills come from the real-time clay preview. Metal drew simplified materials with multiple exposure subsamples for motion. The camera plan was shared with Blender. The f-numbers are camera settings. The stills alone cannot confirm optical depth of field. Two hood views came from an earlier camera check, so avoid pixel-level comparisons across revisions. The practice film uses Blender Cycles with four samples, depth of field, motion blur and fully synthesized audio. Use it to check sequence and angles. For your own replay supply vehicle and circuit models.

## Edit against a single motion timeline

Keep `motion.csv`, `report.json` and `contacts.csv` together. Mark event onset, peak and end first. Give each shot a primary question. These four questions often call for different viewpoints.

| What should viewers see? | Camera | Include in frame | First adjustment |
|---|---|---|---|
| Which line leads into braking? | High, fixed orientation | Approach, apex and exit | Raise the camera and leave room ahead |
| When does braking start? | Rear three-quarter | Road, tail lamps and body attitude | Cut in before pressure rises |
| Did the driver countersteer? | Right front fender | Rim edge, fender edge and moving ground | Check mount and steering axis |
| Which tire crossed which surface? | Low oblique side, then a wide view | Contact patch, both kerb edges and the other wheel | Check tread coverage and occlusion |

Every frame has a physical time. For `t=(F−1)/fps`, integer `in` and `out` are inclusive and duration is `(out−in+1)/fps`. To cut only after an event begins use `1+ceil(t·fps)`. Use the nearest integer frame to inspect a peak. Preserve actual integer cuts already in a production sheet. The last Sonoma `stop_s` ends at the timing boundary of 98.980 s, with only about 21.67 ms of driving in the last frame.

The case sheet numbers intervals by row. Rows 14 and 16 are two visible stretches of the same high chase around an insert. Rows 18 and 19 share a continuous descent. **33 visible intervals can share camera moves.** Vehicle keys and engine phase continue throughout. Each cut changes only viewpoint, framing, exposure and listener.

## Camera coordinate frames

Use meters and vehicle axes +X forward, +Y left and +Z up. `eye` is the optical center and `aim` the target. Their difference determines the optical axis. Focal length determines coverage. Frame a stationary car first, then drive it. Without the fender as a reference, a tire filling the screen makes it hard to distinguish steering from spin.

| Mode | Position reference | Why it works |
|---|---|---|
| `mount` on the body | Sprung local space. Eye and target share pitch and roll | The mount moves with the body while the wheel steers against the fender |
| `track` chase | Current vehicle origin and horizontal heading with world up | The camera follows while body movement remains visible |
| `pass` trackside | Freeze origin and heading at the anchor frame. Slide the eye along this fixed rail while the target follows | Scenery gives a speed reference. Use identical eye endpoints for a stationary pan |
| `top` overhead | Fixed −Z axis and world-space screen up. Derive the eye from screen position and relative height | The car rotates in view and the turn keeps its shape |
| `flight` high chase | Combine travel direction with a partly fixed heading. Smooth camera motion separately | Show a long arc. Use span to keep the main shot moving behind a wheel insert |

The camera looks along local −Z with +Y up on screen. For forward f and up hint h, right is `r=normalize(f×h)`, up is `u=r×f` and the rotation matrix has columns `[r,u,−f]`. Directly overhead, f is parallel to world Z, so choose a horizontal h. If neighboring quaternions have a negative dot product, negate the second to interpolate along the shorter arc. Preserve unwrapped wheel phase for Euler spin.

### Try two frames to choose an angle

![Telephoto pan at the crest, F0230. Keep both wheels and the kerb on the same line of sight.](../assets/stills/f0230.jpg)

**Trackside pan.** For T2, F0194–0268 uses 77 mm, f/4.5 and a 0.43-frame shutter. Anchor the rail to the passing pose at t=9.54 s, roughly 18–19 m to the right. Move the camera about 10.2 m along the circuit. At the pass the view runs almost across the road, revealing tire contact on the flat kerb. Check the nose entering and the tail leaving frame too.

![Rear chase before T4, F0535. The grade in the braking zone stays visible as the lamps light.](../assets/stills/f0535.jpg)

**Follow braking.** For F0498–0577 use 53 mm, f/3.8 and a 0.63-frame shutter. Approach from rear left toward rear right while descending. F0535 is 22.250 s with brake pressure near 12.85 bar. Watch the lamps illuminate, then check nose dive, pressure release and lights out. The case uses pressure hysteresis to drive lamps. For new data prefer a measured switch when available. Visual dive follows longitudinal acceleration and a separate sound gate drives squeal. All three may occur at different times.

## T6 · Show 0.42 seconds of countersteer

![F0985, 41.000 seconds. A 37 mm high chase establishes the left turn and road edge.](../assets/stills/f0985.jpg)

Give viewers time to recognize the left turn. Cut to the right front at F0998 and stay through F1038 for 41 frames, about 1.71 s. The opposite-sign condition lasts only about 0.42 s, roughly 10 frames at 24 fps. Use the extra time to establish normal steering and show recovery.

![F1009, 42.000 seconds. Handwheel still about 67.4° left. Note the rim relative to the fender.](../assets/stills/f1009.jpg)

![F1024, 42.625 seconds. Closest frame to the logged peak at 42.620 seconds. Handwheel about −103°, body still yawing left about 9.6°/s.](../assets/stills/f1024.jpg)

![F1036, 43.125 seconds. Steering almost centered again. Read the tire outline against the fender and ignore spoke trails.](../assets/stills/f1036.jpg)

Mount the insert on Sprung behind the right front wheel looking forward. **Keep it off Hub and Spin.** A camera that turns with the wheel cancels the relative steering you want to show. The local offsets below use the case reference point as origin. For a different car, measure the right front wheel first and place the eye behind, outboard and slightly above its center.

```json
{
  "in": 998, "out": 1038, "mode": "mount",
  "mm": 24, "fstop": 6.3, "shutter": 0.48,
  "eye": [[0.32,-1.36,0.57],[0.32,-1.36,0.57]],
  "aim": [[1.40,-0.91,0.33],[1.40,-0.91,0.33]],
  "focus_offset_m": -0.095
}
```

The case divides handwheel angle by 13 and limits the road wheels to ±15°. At −103° the front wheels point about 7.9° right. This is an assumed effective ratio for animation. The exercise uses 14. Recalibrate for your car. Eye to target is about 1.194 m. Moving focus 95 mm toward the camera places the focal plane near 1.10 m. Exposure is about 20 ms at 24 fps. Check for wheel-arch intersection at the correction with depth of field and blur disabled, then restore them. If steering becomes unreadable, shorten the shutter and preserve event magnitude and timing. The JSON snippet is one entry. A full plan must cover F0001 through the final frame.

![F1063, 44.250 seconds. Rejoin the original high chase and check whether the tail settles relative to the edge line.](../assets/stills/f1063.jpg)

Build a continuous high chase from F0972 through F1079 first. The second camera covers F0998–1038. If recreating the return as a separate shot, sample position, orientation and velocity at F1039 on the original curve. Copying F0997 to F1039 jumps backward. See [Chapter 08](08-case.md) for the handwheel, yaw and speed evidence.

### Rejoin the high chase after an insert

[Two cameras at the same frame](../index.html#insertLab) · [Download the insert exercise plan](../assets/flight-insert.json)

**Build a high chase that plays through on its own.** For Sonoma, the start, middle and end offsets in forward, left and up coordinates are approximately (−7.80, −5.70, 6.38), (−7.45, −3.55, 6.50) and (−8.78, −1.86, 4.10) m. Keep the tail and kerb in frame together. The entire move should feel smooth with the insert removed.

**Show the second camera only while it explains the action best.** The exercise applies the same offsets to a fictional car and a 12-second timeline. Generate `trial/replay.blend` in Chapter 01 and run these commands from the practice root. This alternative lives in trial-c and preserves the original seven-shot edit.

```sh
mkdir trial-c
cp trial/replay.json trial/replay.blend trial/motion.csv trial/contacts.csv trial-c/
blender -b --factory-startup --disable-autoexec trial-c/replay.blend --python-exit-code 16 --python scripts/director.py -- trial-c --plan assets/flight-insert.json --blur --dof
blender -b --factory-startup --disable-autoexec trial-c/director.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial-c assets/flight-insert.json
blender -b --factory-startup --disable-autoexec trial-c/director.blend -o "//stills/frame_####" -F JPEG -f 143,155,167
```

| Visible frames | On screen | High chase motion |
|---|---|---|
| 1–143 | Tail and full road | Moves from right rear toward the tail centerline |
| 144–166 | Right front steering with the fender staying on the same side | Continues along the original curve while hidden |
| 167–288 | Return to the same chase, now closer to the colored pads | Descends from the frame 167 position |

**Inspect a hidden frame.** In a temporary copy, clear camera markers and set the active camera to `Lap | 01 | flight`. The command below changes only the in-memory scene and outputs one image without rewriting the blend file. Compare it with `frame_0155.jpg` at the same instant. The car pose and time should match.

```sh
blender -b --factory-startup --disable-autoexec trial-c/director.blend --python-exit-code 16 --python-expr "import bpy; s=bpy.context.scene; s.timeline_markers.clear(); s.camera=s.objects['Lap | 01 | flight']" -o "//stills/hidden_####" -F JPEG -f 155
```

`span=[1,288]` defines the time range shared by both visible parts of the chase. `in/out` selects when each appears on screen. Copy eye, aim, ease_s and hold across both entries. The script bakes the same full curve into both cameras. The checker reopens the file and compares their positions and directions frame by frame. Omit span deliberately and each interval plays the whole move in its own time, causing the return to jump higher and back to the right. `top` can also continue a framing curve with span.

`ease_s=0.24` smooths the camera reference over the entire path with a Gaussian standard deviation of 0.24 s extending about three standard deviations each way. Take the horizontal tangent, unwrap across ±180° and use `hold=0.085` to mix in 8.5% of the heading at the interval midpoint. Higher hold stabilizes the heading used for the offset. The target still follows the car. Only the camera changes. Body vibration, wheel speed and audio timing remain intact. The real case also accounts for grade, banking and framing offsets. The exercise uses a simplified horizontal frame. If a hairpin cuts too far inside, reduce ease_s and check for barrier crossings.

## T7 · Read the whole turn from above

![F1201, 50.000 seconds. The car sits at lower right with the full approach to the island ahead.](../assets/stills/f1201.jpg)

**Set coverage first.** This move runs from F1192 through F1365 for 174 frames or 7.25 s. Lock a 25 mm lens on a 36 mm horizontal gate and point straight down. Fix screen up to a world direction. Here it is 64° counterclockwise from local +X. At another circuit choose the angle that lets entry and exit fit together.

![F1268, 52.792 seconds. The last frame of braking. The camera continues on the same path through the next frame.](../assets/stills/f1268.jpg)

![F1321, 55.000 seconds. At the apex the whole island and its boundaries still provide orientation.](../assets/stills/f1321.jpg)

![F1359, 56.583 seconds. The car exits toward the top as the descent nears its end.](../assets/stills/f1359.jpg)

In the table, h is the vertical separation between optical center and vehicle reference. Horizontal and vertical fractions start from the top left of the active image and exclude black bars. F1269 serves only to check continuity. Values are rounded.

| Frame | t (s) | h (m) | Horizontal | Vertical |
|---|---:|---:|---:|---:|
| F1201 | 50.000 | 172.35 | 76.3% | 72.2% |
| F1268 | 52.792 | 125.70 | 49.1% | 81.2% |
| F1269 | 52.833 | 124.79 | 48.8% | 81.3% |
| F1321 | 55.000 | 80.71 | 40.5% | 53.3% |
| F1359 | 56.583 | 64.32 | 50.9% | 31.5% |

1. Place a perspective camera over the circuit and align its optical axis with gravity. At the height of the vehicle reference the visible width is `W=h×36/mm` and height is `H=W×active_height/active_width`. At 50 seconds the view covers about 248.2 m × 124.1 m. If the car is too small, reconsider whether the entire turn needs to fit.
2. For a desired screen position (x,y), screen right R, screen up U and car reference P, the camera center is `P + Z·h + R·(0.5−x)W + U·(y−0.5)H`. Keep R and U fixed as the car turns. This is the exercise's `top` calculation.
3. For independent flight in the case, place six composition keys with that formula at 49.625, 51.100, 52.840, 54.400, 55.800 and 56.875 seconds. Fit a natural cubic spline to camera XY only. For world Z use `z=z_start−103·u²(3−2u)` where u is normalized shot time. Since the road changes elevation, the camera descends 103 m in world space and the change in separation from the car can exceed 103 m.
4. From F1268 to F1269 the car's projected position moves only about 0.3 and 0.1 percentage points. Aperture stays at f/7.1 and focal length stays fixed. Shutter changes from 0.61 to 0.50 frames. Keep the flight continuous. Start with a single `top` and switch to an independent spline to isolate small body movements.

## T10 · Cut kerb contact and sound together

![F1778, 74.042 seconds. A 49 mm front three-quarter view looks back at the car's position before turn-in.](../assets/stills/f1778.jpg)

Show the approach first. The review window for the loud serrated kerb begins at 74.90 s, about 0.10 s before the F1801 cut at 75.00 s. Let sound lead the cut. Keep tire contact at its recorded time.

![F1808, 75.292 seconds. A low view of the left front and splitter. Paint alone cannot establish tooth height or direction.](../assets/stills/f1808.jpg)

F1801–1839 gives the left front tire 39 frames. Eye `(2.72, 2.14, 0.45) → (2.22, 2.00, 0.45)` m, target `(1.02, 0.72, 0.42) → (1.34, 0.78, 0.38)` m, 25 mm, f/4.8 and a 0.51-frame shutter, about 21.25 ms. The case mixes roughly 34% body up and 66% world up before orthogonalization. Some horizon stability makes the body vibration readable. The exercise's `mount` follows the body completely.

Camera views show whether contact looks plausible. For full-tread coverage, sweep the tire width and footprint as in [Chapter 05](05-rig.md). Check front left, then rear left. A wheel center on the paint can leave half the tire on asphalt. If the nose intersects the kerb, check height and path first. Jagged edges on the clay lip can also come from a preview mesh or depth conflict. Remeasure on a section through the real mesh.

![F1881, 78.333 seconds. A distant 97 mm pan keeps both axles visible. The raised right kerb gives just a soft landing sound.](../assets/stills/f1881.jpg)

F1840–1909 switches to a distant pan at 97 mm, f/6.3 and a 0.42-frame shutter. The right crest lifts the wheel visibly and produces a soft sound only at departure. The louder event is the preceding serrated kerb. Compare `kerb_FL` and `kerb_RL` there, then solo the right pair. Keep acoustic levels independent of camera proximity and visible shake. See [Chapter 08](08-case.md) for measured ratios.

## In Blender, build your own seven-shot exercise

Run the offline exercise and both camera commands in [Chapter 01](01-run.md) to get `trial/replay.blend`, `trial/front.blend` and `trial/director.blend`. The script builds the car in the player. Two pads stand in for a serrated kerb and a raised crest so you can test contact classification and sound separately.

| Practice frames | Mode and lens | Check |
|---|---|---|
| 1–55 | track · 36 mm | Look back from ahead as the eye moves closer |
| 56–120 | track · 40 mm | Follow behind. Lamps on at frame 82 and off at 119 |
| 121–143 | pass · 45 mm | Fix the camera 14 m right of F0132. Check that the background stays stable |
| 144–166 | mount · 24 mm | Watch the right front. Peak correction at 6.52 s falls between F0157 and F0158 |
| 167–190 | mount · 25 mm | Watch the left front. The front axle reaches the first pad at 7.18 s and the rear follows |
| 191–244 | top · 25 mm | Descend from 46 to 24 m. Look for the second pad around 9.3 seconds |
| 245–288 | track · 37 mm | Pull away behind and hear the engine recede |

**Change one variable.** Copy `assets/try-shots.json`, change only shot 3 from 45 to 70 and inspect F0132. At equal distance the width of coverage falls to 45/70 and the car appears about 1.56 times larger. If the frame feels tight, change the −14 in both eye endpoints to about −21.78 for a fixed view. Recheck occlusion and framing. Zooming and moving back have different effects on the relative sizes of foreground and background.

```sh
mkdir trial-b
cp trial/replay.json trial/replay.blend trial/motion.csv trial/contacts.csv trial-b/
cp assets/try-shots.json trial-b/shots.json
```

![Practice F0132 · 45 mm, 14 m lateral offset. Check the margins at the nose and tail.](../assets/optics/45-near.jpg)

![Practice F0132 · 70 mm, still 14 m away. Zooming in place enlarges the car.](../assets/optics/70-near.jpg)

![Practice F0132 · 70 mm, now at 21.78 m. Car size is close to the first image. Compare the projected dashes and roof.](../assets/optics/70-far.jpg)

These are independent renders of one fictional action with blur and depth of field off. Distance is the lateral offset from the fixed rail. The plan records focal length and offset separately.

Run after editing. Start from a project with no timeline markers bound to old cameras. In a copy, the script disables the sequencer, compositing and border renders for a clean view. It preserves the original file. Before relocating a scene with external textures, confirm relative asset paths will resolve.

```sh
blender -b --factory-startup --disable-autoexec trial-b/replay.blend --python-exit-code 16 --python scripts/director.py -- trial-b --plan trial-b/shots.json
blender -b --factory-startup --disable-autoexec trial-b/director.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial-b trial-b/shots.json
blender -b --factory-startup --disable-autoexec trial-b/director.blend -o "//stills/frame_####" -F PNG -f 121,132,143
```

### Write the shot plan

```json
[
  {"in":1,"out":144,"mode":"pass","anchor":108,"mm":45,"fstop":6.3,"shutter":0.38,
   "eye":[[0,-28,4],[0,-28,4]],"aim":[[0.5,0,0.7],[0.5,0,0.7]]},
  {"in":145,"out":288,"mode":"top","mm":25,"fstop":7.1,"shutter":0.5,
   "screen":[[0.67,0.72,72],[0.47,0.42,48]],"up_deg":54}
]
```

- Start at in=1. Each next in equals the previous out+1 and the last out equals the final scene frame. `camera_check.csv` records camera, focal length, aperture and shutter at the start, middle and end of each interval. Check `focus_m` for focus distance. Keep this table private on real projects because it contains world coordinates.
- `eye` and `aim` each accept start and end triplets with an optional middle control. Three points use a natural cubic spline with equal time spacing. `anchor` applies only to pass and defaults to the earlier middle integer frame. Each `screen` entry is [fraction across, fraction from top, meters above vehicle reference]. Measure `up_deg` counterclockwise from world +X to screen up. Enter angles in degrees.
- Across span or the default visible interval, the script uses `g(u)=u−0.355·sin(2πu)/(2π)` to preserve motion at both ends. Each shot gets a camera and up to two extra frames on either side of its full motion curve to avoid interpolation across cuts. There is no extra vehicle motion beyond the project boundaries. Check subframes at higher speeds and increase camera sampling if necessary.
- Focus distance equals eye-to-target distance plus `focus_offset_m`. Enable depth of field with `--dof`. Use `--blur` for centered exposure, setting shutter as a fraction of the frame period with stepped changes in the scene. Keep it above 0 and below 1. Place brake switches between adjoining exposures. Exposure in milliseconds is `1000 × shutter/fps`. Check renderer support first. For existing scene-level animation, preview a clean copy without blur or handle shutter manually in the original scene.

### Set up cameras by hand

1. Compose a still first. Add a perspective Camera with Sensor Fit set to Horizontal and Sensor Width to 36 mm. Set height, distance and background before adjusting focal length. Check Near Clip against the closest splitter and wheel arch and set Far Clip beyond the farthest hill.
2. For a body mount parent Camera to Sprung. If you need a target, add an Empty in the same frame and use Track To with −Z aiming at it and Y up. For a trackside shot leave the eye independent and have only the target follow the car. Set screen up explicitly in a vertical shot to prevent tracking flips.
3. Go to the first frame of the new shot, add a marker, select the camera and use Bind Camera to Markers in the timeline. Key each camera's position, rotation, focal length and focus distance independently. Inspect the previous, current and following frames in camera view. If the view flies across the circuit at the cut, check whether both sets of keys landed on one camera.
4. For a quick preview, use Solid mode with material colors and overlays disabled. Watch a viewport animation for rhythm. Leave final lighting to the renderer. Render 3–5 stills to check scale, occlusion and exposure before testing motion blur on a half-second sequence.

## Sample frames first, then assemble the film

Continue with `trial/director.blend` from Chapter 01. Render only key actions first to check cuts and brake lamps. `//` is relative to the current blend directory. The exterior audition replaces the exercise listener with `cut_listener.csv` and recomputes stems. For private work use another directory to preserve an earlier mix and listener.

```sh
blender -b --factory-startup --disable-autoexec trial/director.blend -o "//proof/frame_####" -F PNG -f 55,56,96,132,144,157,158,176,191,216,244,245,288
cp trial/cut_listener.csv trial/listener.csv
python scripts/sound.py trial
python scripts/check.py trial
```

After approval render the full exercise at the default 1280×720. For real projects use low samples to check timing, then test shadows, reflections, blur and VRAM on the most demanding angle. Run one continuous animation render to keep Blender open. Low-sample renders can differ slightly in noise. Compare camera transforms, projection and composition when verifying angles. The exercise should produce 288 consecutive PNGs starting at 0001.

```sh
blender -b --factory-startup --disable-autoexec trial/director.blend -o "//frames/frame_####" -F PNG -a
ffmpeg -n -framerate 24 -start_number 1 -i trial/frames/frame_%04d.png -i trial/audio/mix.wav -map_metadata -1 -map 0:v -map 1:a -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart trial/practice.mp4
```

With PyAV installed pass the shot plan to the checker. Expect 288 frames and 576000 valid samples per stereo channel. Replace `trial/practice.mp4` below with `assets/practice.mp4` from the full package to verify the procedure first. The practice source download from the page supplies scripts and configuration. Use your own MP4 for that version. Choose a fresh report path each time.

```sh
python -m pip install av
python scripts/audit_movie.py trial trial/practice.mp4 --plan assets/try-shots.json --size 1280 720 --out trial/movie.json
```

`check_cameras.py` reopens the file to inspect active camera, focal length, following behavior, overhead projection and orientation, listener distance and shutter frame by frame. It cannot judge composition. For the last pass, mute the sound and see whether the line is clear, close your eyes and listen to braking and shifts, then restore normal speed and check the timing together. The entire exercise runs without original audio, a real vehicle model or circuit assets.
