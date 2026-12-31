# Match a photo from 3D anchors

[Chinese edition](camera-tool.zh-CN.md)

Pick points unaffected by the edit. For a nose revision, use hubs, windshield corners, mirror bases and mounting bolts. Exclude lamp tips and hood seams that will change. Cover the image edges and different depths. Reserve another photograph for a contour check and independent points in this one.

## Try a fictional fixture

Run [fit_camera.py](../scripts/fit_camera.py) from the skill root with NumPy and OpenCV in system Python, for example `numpy` and `opencv-python-headless`. Blender needs no extra packages. The script reads numbers from [anchors.csv](../assets/templates/anchors.csv) and needs no photo or 3D file.

```sh
python3 scripts/fit_camera.py assets/templates/anchors.csv --width 1600 --height 1000 --unit mm --sensor 36 --lens 35 50 70 --check-mm P01 P02 1440 1 --out camera.json
```

The fictional fixture has small picking errors, 9 fit points, 3 reserved checks and 1 occlusion. At the selected 50 mm, fit and holdout RMS reprojection errors are about **0.36 px** and **1.43 px**. Reprojecting the 12 points with Blender 5.2.1 `world_to_camera_view` agreed within 0.001 px. That last figure tests projection conventions only. Reports require a new file. Omit `--out` for terminal output.

**One camera per photo.** This fixture is independent of A1, A2 and A3 in the [photo example](photo-tool.md). Use the [camera log](../assets/templates/cameras.csv) to record the source ID, orientation, undistortion and crop for each anchor table. The camera matches that processed frame. Update intrinsics and points if you crop again.

## Use your own anchors

| Column or argument | How to fill it |
|---|---|
| `id,role,visible` | Assign unique anonymous IDs. Use `fit` for solving and `holdout` for validation. Mark visible points `1`. Mark excluded rows `0` and optionally leave pixels blank. |
| `x,y,z` | Use world coordinates after parenting and modifiers at a shared pose and frame. Choose `--unit mm`, `cm` or `m`. The output transform uses meters. |
| `u,v` | Use native pixels of the oriented undistorted photo, increasing right and down from the upper-left outer corner. First pixel center is (0.5, 0.5). If your tool uses integer centers, add 0.5 to both axes. Keep preview and native coordinates separate. |
| `--sensor` and `--lens` | Supply sensor width and focal length in mm for the same horizontal frame. For a known lens supply one number such as `--lens 50`. For a known horizontal angle use `focal length = width / (2 × tan(horizontal FOV / 2))`. Avoid pairing phone equivalent focal length with physical sensor width. |
| `--check-mm` | Optionally give two visible fit IDs, an independent straight-line 3D distance and tolerance, both in mm. This checks input scale. Scaling all coordinates and camera position together can leave a single projection unchanged. |

This tool assumes a centered principal point, square pixels and no distortion. Rectify off-center crops, wide-angle distortion and stitches first or use a solver with calibrated intrinsics. Iterative OpenCV PnP needs at least 6 visible noncoplanar fit points and 1 visible holdout. Nearly coplanar sets are sensitive to pick jitter. As `fit_3d_min_max_singular_ratio` approaches zero, inspect depth distribution closely.

## Check in Blender

Run the snippet below in the scripting editor of a **project copy** with 1 m per Blender unit. Put the report beside the saved project. The snippet adds an unparented camera and changes active camera and frame dimensions without saving or rendering.

```python
import bpy, json
from pathlib import Path
from mathutils import Matrix

p = Path(bpy.path.abspath("//camera.json"))
c = json.loads(p.read_text(encoding="utf-8"))["camera"]
s = bpy.context.scene
d = bpy.data.cameras.new("Reference")
cam = bpy.data.objects.new("Reference", d)
s.collection.objects.link(cam)
d.type = "PERSP"
d.sensor_fit = "HORIZONTAL"
d.sensor_width, d.lens = c["sensor_width_mm"], c["lens_mm"]
d.shift_x = d.shift_y = 0
cam.matrix_world = Matrix(c["matrix_world"])
s.camera = cam
s.render.resolution_x, s.render.resolution_y = c["width"], c["height"]
s.render.resolution_percentage = 100
s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1
s.render.use_border = False
bpy.context.view_layer.update()
```

`camera.matrix_world` is a row-stored camera-to-world matrix with local +X right, +Y up and −Z forward. Assign it directly without another inverse or flip. If each unit is 0.001 m, divide the first three translation entries by 0.001 and leave rotation alone. Check for camera clipping and bound timeline markers.

Compare observations and predictions in `fit.points` and `holdout.points` individually. Only fit errors rank lenses. Close scores leave ambiguity. The tool keeps outliers. For one large error check point ID and occlusion, for edge drift check crop and distortion, for opposing foreground and background errors check depth and focal length. After using validation points to edit, choose a new independent photo for final approval. Report residuals in pixels. Physical dimensions require independent evidence.

Workflow and sample code © 2026 Tailai Lihe · MIT
