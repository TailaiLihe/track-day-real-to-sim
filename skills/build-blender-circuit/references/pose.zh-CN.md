# 没有遥测，怎样找回这一帧的机位

[English](pose.md)

先找一帧能同时看见近处墙脚、远处桥角和高处标牌的画面。假如知道这些点在赛道上的三维位置，也知道这帧的镜头内参，就可以拿它们在图里的位置反求相机。比如先用墙角和标牌定位，再问「没参加定位的桥脚，按这个机位渲染，会落在实拍的哪一边？」

这一步解出一个时刻的光心和朝向。相机装在车顶还是挡风玻璃后面，车轴在哪里，不能从这组结果直接推出。没有标定或米制地标时，先看本页末尾的做法。

## 先用合成数据试一次

在技能根目录运行 [solve_camera.py](../scripts/solve_camera.py)。用独立 Python 环境，装有 NumPy 和带 `solvePnPRefineLM` 的 OpenCV 即可。若环境里已有 `cv2`，无需再装另一种 OpenCV 包。

```bash
python3 -m pip install numpy opencv-python-headless
python3 scripts/solve_camera.py demo --out-dir work/camera
python3 scripts/solve_camera.py fit work/camera/controls.csv \
  --size 1920 1080 --intrinsics 1280 1280 943.5 527.5 \
  --max-check-px 3 --out-dir work/camera-fit
```

演示会生成一份合成点表和一份解算结果。第二条脚本命令从点表独立复算。每次都要给一个**不存在的输出目录**。复算后打开 `work/camera-fit/pose.json` 和 `residuals.csv`。

| 核查项 | 本例应看到的结果 |
|---|---|
| 光心和朝向 | `matrix_world` 最右列前三项约为 (2, −3, 1.6) m，镜头朝世界 +Y |
| 镜头 | 虚拟传感器宽 36 mm，焦距 24 mm，水平位移约 0.008333，垂直位移 −0.00625 |
| 参与定位的点 | 13 个候选点里，M 故意标偏 100 px，被剔除。其余 12 点接近零误差 |
| 事先留出的点 | P1、P2、P3 分别偏约 0.5、1.25、2.5 px，均方根约 1.64 px |

试把 `--max-check-px` 调到 2，换个输出目录再跑一次。相机不动，P3 超出要求，脚本仍写出两份诊断并以状态码 3 退出。这样可以区分「能求出机位」和「这个机位能否满足镜头要求」。

## 把自己的车载帧做成点表

1. **固定一帧。** 记下[显示时间戳](capture.zh-CN.md)、分辨率、裁切和防抖设置。用同一成像模式的标定数据去畸变，记录校正后图像的像素宽高及新内参 `fx fy cx cy`，依次为两个方向的焦距和主点横纵坐标，全部以像素为单位。脚本只读点表，无需上传原片。不要把原始鱼眼图的标记混进来。
2. **统一像素。** 工具限定零斜切、方像素的理想透视投影，要求 `fx = fy`。两者不同时，在[去畸变和重映射](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html)时指定等焦距的新相机矩阵，用输出图重新取点。只改两个数字会改变光线方向。裁掉左边 80 px、上边 20 px，主点和标记也都要减去 (80, 20)。电子防抖逐帧改裁切时，要逐帧确认内参。
3. **量三维位置。** 沿用[局部米制坐标](registration.zh-CN.md)和统一高程，Blender 中 1 个场景单位对应 1 m。平面配准只能给出 X、Y。桥栏顶部、墙角和路面高度另测。选角点时说清哪一面、哪一端，避开反光、影子、前车、机盖和可能移动的锥桶。
4. **先划分，再求解。** 争取标 10 到 20 个 `fit`，再把近、中、远至少各一处留作 `check`。两侧都有点，地面之外也有点。比如把桥梁整组留出，比把同一根柱子的相邻像素拆到两组更有说服力。用桥脚调整过模型或镜头后，另找一组没用过的点复查。

复制演示的 `controls.csv` 作模板，换掉所有数据。每行一个可见的固定点。下例只展示格式。

```csv
id,role,x_m,y_m,z_m,u_px,v_px
A,fit,-3,5,0,143.5,783.5
P3,check,9,47,2,1124.7,518.76
```

左上角第一个像素的**中心**为 (0, 0)，向右是 u，向下是 v。编号、三维位置和像素位置都不能重复。完整表至少有 6 个分散且不共面的定位点，另有 1 个独立留出点。把命令中的点表路径、尺寸、四个内参和输出目录换成自己的。3 px 只是这道练习的限值。实际应按成片分辨率、点选重复性和允许的轮廓偏移定。

## 读懂误差再导入

[OpenCV 的 PnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html)把世界坐标变换到相机坐标。脚本先用 `solvePnPRansac` 找彼此一致的定位点，再用 `solvePnPRefineLM` 精调位姿。精调后超过 `--ransac-px` 的点会被移出并重算，默认 3 px。留出点始终不参与这两步。

- `fit` 统计所有候选点，`inliers` 只统计最终采用的点，`check` 统计所有留出点。各组都报数量、均方根、中位数、P95、最大误差和最差点编号。小样本的 P95 常常就是最大值。
- `residuals.csv` 用预测像素减去实测像素。正的 `du_px` 表示预测偏右，正的 `dv_px` 表示偏下。`depth_m` 是沿光轴的深度。留出点接近边缘才偏得明显，先复查畸变。近点比远点偏得多，先复查光心平移和近点的位置。
- `--max-check-px` 只评判留出组的**最大**误差。未指定时标 `unrated`。即使是 `pass` 也要逐个查 `rejected_fit_ids`。如果一侧护墙全被剔除，回看墙面几何、点位对应关系和拍摄年份。像素误差不能直接当成车身定位的米制精度。

若初始点或保留下来的定位点少于 6 个、接近共面、在画面中挤成一团或一线，工具会拒绝解算。具体用中心化三维点最小与最大奇异值之比 0.001，以及按宽高归一化后图像点沿短主轴的均方根跨度 0.02 作下限。这是本练习的筛选条件。遇到这种画面，往前后选帧，补拍更高或更近的固定物，不要给地面点虚构高差。若有点落到相机背后，也要回查坐标轴、点号和帧号。

## 在 Blender 里建一台新相机

在工程副本里先核对坐标原点。下面假设副本和 `work` 文件夹位于同一目录。也可把第二行的文件路径换成自己的绝对路径。读过报告、核对留出点后，在 Blender 的 Python 控制台逐行执行。它会新建相机、切换场景的活动相机、设置输出画幅并关闭区域渲染。原相机保留，文件不会自动保存。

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

矩阵按行读取，已经把 OpenCV 的右、下、前转成 Blender 的右、上、后。相机沿局部 −Z 看，无需再转 180°。采用[水平传感器适配](https://docs.blender.org/manual/en/latest/render/cameras.html)，两方向位移都除以图像宽度 W。令图高为 H，则 `shift_x = ((W−1)/2 − cx) / W`，`shift_y = (cy − (H−1)/2) / W`。默认的 36 mm 是虚拟传感器宽度。改用 `--sensor-width-mm` 时焦距随之按比例改变，投影保持一致。

按小键盘 0 看相机视图，检查近远裁切面。把同一张去畸变帧作为背景，或用无运动模糊的白模按原尺寸叠看。要逐点复核时，用 [world_to_camera_view](https://docs.blender.org/api/5.2/bpy_extras.object_utils.html) 得到归一化坐标 (x, y)，转回 `u = W × x − 0.5`、`v = H × (1 − y) − 0.5`，与表中的预测列比较。

## 没有标定或已知三维点时

只有一张单目照片，先标消失方向、路缘转折和遮挡顺序。可以试几档视场做构图对照，把焦距、机高和尺度记为假设。仅有地面矩形时，平面上对得齐也不能证明桥高和远处坡度正确。

有一段视频时，找有明显视差的两帧，沿静止地物做 [Blender 相机运动跟踪](https://docs.blender.org/manual/en/5.0/movie_clip/tracking/clip/editing/track.html)。排掉车身和移动物上的轨迹。用两个已知间距的地标[固定尺度](https://docs.blender.org/manual/en/5.0/movie_clip/tracking/clip/editing/reconstruction.html)，用第二段实测距离交叉检查。原点、竖直方向和朝向另用有坐标的地标或实测基准确定。缺少实测尺度时，只交相对轨迹。若画面基本只有旋转，补一段有横向视差的素材。

最后固定模型，在关键帧前后各独立解一帧，检查留出点是否连续、相机高度和朝向是否突跳。若误差随画面行高变化，检查滚动快门和防抖。再换一圈，在同一地标附近按当圈的走线和机位复测。相同墙角若在不同角度都偏向同一侧，再决定是否改几何。机位站得住后，再做[车载渲染与成像检查](cycles.zh-CN.md)。
