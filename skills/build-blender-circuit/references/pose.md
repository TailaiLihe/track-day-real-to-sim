# Recover a camera pose without telemetry

[Chinese edition](pose.zh-CN.md)

Find a frame showing a near wall base, a distant bridge corner and an elevated sign together. If you know their 3D positions and the camera intrinsics, use the image positions to solve for the camera. For example, fit with wall corners and signs, then ask where an unused bridge footing projects relative to the recording.

This recovers optical center and orientation at one instant. It cannot tell you where the axle is or whether the camera sits on the roof or behind the windshield. For unknown calibration or metric landmarks, see the end of this chapter.

## Try synthetic data first

Run [solve_camera.py](../scripts/solve_camera.py) from the skill root in a separate Python environment with NumPy and an OpenCV build that includes `solvePnPRefineLM`. A working `cv2` installation is sufficient.

```bash
python3 -m pip install numpy opencv-python-headless
python3 scripts/solve_camera.py demo --out-dir work/camera
python3 scripts/solve_camera.py fit work/camera/controls.csv \
  --size 1920 1080 --intrinsics 1280 1280 943.5 527.5 \
  --max-check-px 3 --out-dir work/camera-fit
```

The demo generates synthetic controls and a pose solution. The second script command recomputes the solution independently from the table. Choose a **new output directory** every time. Inspect `work/camera-fit/pose.json` and `residuals.csv` after the rerun.

| Check | Expected in this example |
|---|---|
| Center and orientation | First three entries of the last column of `matrix_world` near (2, −3, 1.6) m, looking along world +Y |
| Lens | Virtual sensor width 36 mm, focal length 24 mm, horizontal shift about 0.008333 and vertical shift −0.00625 |
| Fit points | Of 13 candidates, M has a deliberate 100 px error and is rejected. The remaining 12 have near-zero errors |
| Reserved points | P1, P2 and P3 differ by about 0.5, 1.25 and 2.5 px respectively with RMS about 1.64 px |

Set `--max-check-px` to 2 and run again in a new directory. The pose stays the same but P3 exceeds the limit. The script still writes both diagnostics and exits with code 3. A solvable pose can fail a shot's accuracy requirement.

## Build a control table from your frame

1. **Fix a frame.** Log [presentation time](capture.md), resolution, crop and stabilization. Undistort with calibration for that imaging mode. Record the corrected pixel dimensions and new intrinsics `fx fy cx cy`, the two focal lengths and principal point coordinates in pixels. The script reads only the table, so footage stays local. Keep raw fisheye annotations separate.
2. **Unify pixel conventions.** The tool assumes ideal perspective with zero skew, square pixels and `fx = fy`. If these differ, set a new equal-focal-length camera matrix during [undistortion and remapping](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html) and mark the resulting image again. Simply changing numbers changes rays. Cropping 80 px from the left and 20 from the top requires subtracting (80, 20) from the principal point and marks. For dynamic stabilization crops check intrinsics per frame.
3. **Measure 3D points.** Keep the [local metric coordinates](registration.md) and common height datum, with 1 Blender unit per meter. Planar registration supplies X and Y only. Measure bridge rail tops, wall corners and pavement heights separately. Specify face and end for each corner. Avoid reflections, shadows, cars ahead, the hood and movable cones.
4. **Split before solving.** Aim for 10–20 `fit` points. Reserve at least one near, intermediate and distant point each as `check`. Include both sides and points above ground. Withholding a whole bridge is a stronger check than splitting adjacent pixels of one column. After tuning the model or lens against a bridge footing, choose fresh points to verify it.

Copy the demo `controls.csv` as a template and replace every record. Give each visible fixed point one row. The excerpt below shows format only.

```csv
id,role,x_m,y_m,z_m,u_px,v_px
A,fit,-3,5,0,143.5,783.5
P3,check,9,47,2,1124.7,518.76
```

The **center** of the first pixel at top left is (0, 0), with u right and v down. IDs, 3D positions and image positions must all be unique. A complete table needs at least six spread-out noncoplanar fit points and one independent check. Substitute your table path, image dimensions, four intrinsics and output directory. The 3 px limit is for the exercise. Choose your own by delivery resolution, annotation repeatability and acceptable silhouette error.

## Read errors before import

[OpenCV PnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html) maps world to camera coordinates. The script uses `solvePnPRansac` to find consistent correspondences and `solvePnPRefineLM` to refine pose. It removes points over `--ransac-px` after refinement and recomputes. The default is 3 px. Holdouts stay outside both steps.

- `fit` covers all candidates, `inliers` the points ultimately used and `check` the reserved set. Each reports count, RMS, median, P95, maximum and worst point ID. On small samples P95 often equals the maximum.
- `residuals.csv` subtracts measured from predicted pixels. Positive `du_px` means the prediction lies right and positive `dv_px` means down. `depth_m` is depth along the optical axis. For holdout errors concentrated at the edges recheck distortion. If near points miss more than distant ones, check translation of the optical center and the near landmarks.
- `--max-check-px` evaluates only the **maximum** holdout error. Without a limit the status is `unrated`. Even for `pass` inspect every entry in `rejected_fit_ids`. If all points on one wall are rejected, check geometry, correspondence and capture year. Pixel error alone cannot give metric vehicle-position accuracy.

The tool rejects fewer than six initial or retained controls, near-coplanar geometry and image points clustered together or along one line. The exercise sets lower bounds of 0.001 on the smallest-to-largest singular value ratio of centered 3D points and 0.02 on RMS spread along the minor image axis after normalizing by width and height. Choose nearby frames or add higher or closer fixed objects. Preserve measured ground elevations. For any point behind the camera, recheck axes, point IDs and frame number.

## Create a new camera in Blender

Verify the origin in a project copy. The example assumes that copy and `work` share a parent directory. Alternatively, replace the path on the second line with your absolute path. After reviewing the report and holdouts run each line in Blender's Python console. This creates and activates a camera, sets output size and disables border render. It keeps the old camera and leaves saving to you.

```python
import bpy, json, pathlib, mathutils
path = pathlib.Path(bpy.path.abspath("//work/camera-fit/pose.json"))
p = json.loads(path.read_text(encoding="utf-8"))
s, c = bpy.context.scene, p["camera"]
d = bpy.data.cameras.new("Frame check")
d.sensor_fit, d.sensor_width, d.lens = c["sensor_fit"], c["sensor_width"], c["lens"]
d.shift_x, d.shift_y = c["shift_x"], c["shift_y"]
obj = bpy.data.objects.new("Frame check", d)
s.collection.objects.link(obj)
obj.matrix_world = mathutils.Matrix(p["matrix_world"])
s.camera = obj
r = s.render
r.resolution_x, r.resolution_y = p["size_px"]
r.resolution_percentage = 100
r.pixel_aspect_x = r.pixel_aspect_y = 1
r.use_border = False
```

Read the matrix by rows. OpenCV right, down and forward have already become Blender right, up and back. The camera looks along local −Z, so skip any extra 180° rotation. With [horizontal sensor fit](https://docs.blender.org/manual/en/latest/render/cameras.html) divide both shifts by image width W. For height H use `shift_x = ((W−1)/2 − cx) / W` and `shift_y = (cy − (H−1)/2) / W`. The default virtual sensor width is 36 mm. Changing `--sensor-width-mm` scales focal length proportionally and preserves projection.

Press Numpad 0 for camera view and check near and far clipping. Load the same undistorted frame as background or overlay native-size clay without motion blur. To verify individual points, call [world_to_camera_view](https://docs.blender.org/api/5.2/bpy_extras.object_utils.html) for normalized (x, y), convert to `u = W × x − 0.5` and `v = H × (1 − y) − 0.5` and compare with the predicted columns.

## Without calibration or known 3D points

For a single monocular photo mark vanishing directions, breaks in the road edge and occlusion order. Try several fields of view and mark focal length, height and scale as assumptions. A matching ground rectangle alone cannot verify bridge height or distant grade.

For video, find two frames with visible parallax and use [Blender camera tracking](https://docs.blender.org/manual/en/5.0/movie_clip/tracking/clip/editing/track.html) on fixed scenery. Reject tracks on the body and moving objects. [Set scale](https://docs.blender.org/manual/en/5.0/movie_clip/tracking/clip/editing/reconstruction.html) with two landmarks a known distance apart and check it against a second measured distance. Establish origin, vertical and heading separately using known coordinates or measured references. Deliver only relative paths without measured scale. For mostly rotational footage, add material with lateral parallax.

Finally lock the model and solve a frame on either side of the key frame independently. Check that holdouts remain consistent and camera height or direction does not jump. Row-dependent errors suggest rolling shutter or stabilization. Repeat near the same landmark on another lap with that lap's line and camera. If the same wall corner misses to the same side from different angles, consider a geometry change. Once pose is credible continue with [onboard rendering and imaging checks](cycles.md).
