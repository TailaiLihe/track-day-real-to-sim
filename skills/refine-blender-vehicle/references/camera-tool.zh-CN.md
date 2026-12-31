# 从 3D 锚点对齐一张照片

[English](camera-tool.md)

先锁住一组不会随本次修形变化的点。修车鼻时可用前后轮心、风挡转角、侧镜根部和固定螺栓，避开将改动的灯尖与机盖缝。分布要覆盖画面四周和不同深度。优先留出另一张照片反查轮廓，同张照片也留几个独立点。

## 跑一次虚构例子

在技能根目录运行 [fit_camera.py](../scripts/fit_camera.py)。只需普通 Python 环境中的 NumPy 与 OpenCV，例如 `numpy` 和 `opencv-python-headless`。无需往 Blender 安装依赖。脚本只读 [anchors.csv](../assets/templates/anchors.csv) 中的数值，无需照片或三维文件。

```sh
python3 scripts/fit_camera.py assets/templates/anchors.csv --width 1600 --height 1000 --unit mm --sensor 36 --lens 35 50 70 --check-mm P01 P02 1440 1 --out camera.json
```

示例是人为加入少量标点误差的虚构标定架。9 点参与解算，3 点留出，1 点遮挡。选中 50 mm 时，拟合与留出重投影均方根误差分别约为 **0.36 px** 和 **1.43 px**。用 Blender 5.2.1 的 `world_to_camera_view` 复投这 12 个点，与工具预测相差不到 0.001 px。后一个数字只检验两套投影约定。报告只写新文件，省略 `--out` 可打印到终端。

**相机与照片一一对应。** 本例与[照片示例](photo-tool.zh-CN.md)的 A1、A2、A3 互相独立。每份锚点表按[机位表](../assets/templates/cameras.zh-CN.csv)标明原片编号、转正、去畸变及裁切。相机只匹配这张处理后画幅，再裁切就要同步修改内参和标点。

## 换成自己的锚点

| 列或参数 | 怎么填 |
|---|---|
| `id,role,visible` | 用不含隐私的唯一编号。`fit` 参与解算，`holdout` 仅验证。`1` 表示清晰可见。`0` 整行不参与计算，像素可留空。 |
| `x,y,z` | 取同一姿态、同一帧下应用父级与修改器后的世界坐标。按 `--unit mm`、`cm` 或 `m` 换算，输出变换以米为单位。 |
| `u,v` | 用去畸变且已转正的照片原始像素，左上外角为零，向右、向下增加。首个像素中心是 (0.5, 0.5)。软件如用整数表示像素中心，两轴各加 0.5。不要混用预览宽度和原图坐标。 |
| `--sensor` 与 `--lens` | 同一水平画幅的感光宽与焦距，单位 mm。已知镜头只传一个数，如 `--lens 50`。已知水平视场角时用 `焦距 = 宽度 / (2 × tan(水平视场角 / 2))`。手机等效焦距与真实传感器宽混用会失准。 |
| `--check-mm` | 可选两个可见 fit 点编号、独立已知的两点空间直线距离和容差，后两项都用 mm。它检查输入的绝对尺度。单张照片中把所有坐标及相机位置一起放大，投影仍可一样。 |

本工具固定主点在图像中心、像素为正方形、镜头无畸变。偏心裁切、广角畸变和多张拼接需要先校正或另用带标定内参的解算器。工具采用 OpenCV 的迭代 PnP，需要至少 6 个可见且非共面的拟合点和 1 个可见留出点。近共面也会使解对标点抖动敏感。报告的 `fit_3d_min_max_singular_ratio` 越接近零，越要检查深度分布。

## 在 Blender 核对

以下片段在**工程副本**的脚本编辑器中运行，假定每个 Blender 单位为 1 m。把报告放在已保存工程旁。片段添加一台无父级的相机，切换当前场景相机与画幅，不会保存或发起渲染。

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

`camera.matrix_world` 已是按行存储的相机到世界矩阵，局部 +X 向右、+Y 向上、−Z 向前。直接赋值，不再求逆或翻转。若工程每个单位对应 0.001 m，将矩阵的平移列前三项除以 0.001，旋转保持不动。检查镜头裁切和相机绑定标记是否改变了当前视图。

逐个看 `fit.points` 和 `holdout.points` 的原始像素与预测位置。候选焦距仅按拟合点的误差排序，相近分数不能证明唯一焦距。工具不会自动剔除离群点。单点飞出先查同名点和遮挡，边缘成片偏移先查裁切与畸变，前后景相反方向偏移再查焦距与深度。若为调参反复查看了留出结果，请另选独立照片做最终验证。照片残差只以像素报告，实车尺寸还需独立证据。

工作流来源与示例代码 © 2026 Tailai Lihe · MIT
