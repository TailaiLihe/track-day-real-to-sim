# 同一机位看三种表面

[English](passes-tool.md)

[review_passes.py](../scripts/review_passes.py) 在 Blender 后台用同一帧、同一镜头和原有灯光拍三张局部检查图。每张都保留周边装配，便于发现车壳与灯罩、玻璃、饰条之间的断光。运行前另存工作副本，设好活动相机，让一条亮暗交界落在要查的曲面上。

## 先试默认立方体

进入技能目录，按需将 `blender` 换成本机可执行文件。用 Blender 5.2.1 LTS 验证过下面的用法。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/review_passes.py -- --object Cube --out checks
```

输出目录必须全新，父目录已存在。默认画幅为工厂场景的 640 × 360。看到 `report.json` 后再按同一比例并排打开三张 PNG。

| 输出 | 材质 | 看哪里 |
|---|---|---|
| `clay.png` | 线性 RGB 各 0.305，粗糙 0.43，金属 0 | 轮廓、开孔、贴合、遮挡 |
| `gloss.png` | 线性 RGB 各 0.21，粗糙 0.205，金属 0.42 | 长条高光是否在孔端打结，横跨折边是否跳变 |
| `color.png` | 原有材质，同样关闭景深、运动模糊、降噪、合成与序列器 | 素面连续而彩色断裂时，查 UV、贴图、底层与清漆法线 |

## 换自己的工程

将 `review.blend`、`Hood`、`Fender` 和 `Paint` 换成实际文件与精确名称。必须把 `--disable-autoexec` 放在工程名之前。示例仅覆盖两件物体中原来分配了 `Paint` 的面，保留格网与其他材质。省略 `--material` 会覆盖指定物体的所有材质槽。想单独看机盖，可去掉 `--object Fender`。

```sh
blender -b --factory-startup --disable-autoexec review.blend --python-exit-code 1 -P scripts/review_passes.py -- --object Hood --object Fender --material Paint --width 960 --samples 24 --seconds 40 --out pass-01
```

- 脚本先拍原材质，再临时把指定槽改成对象级链接，替换为新的 Principled BSDF，最后恢复原槽。不重写共享网格、材质节点或贴图，不保存工程。小样沿用场景色彩变换、曝光与背景，使用 Cycles CPU、4 线程、固定种子 159，默认每张最多 12 样本和 30 秒采样时间。
- 可选宽 64 至 1600 px，高度按原比例取整，限制 32 至 1600 px 且总量不超 160 万像素。每张 1 至 64 样本、1 至 120 秒采样上限。加载、求值、场景同步和存盘另计。三个小样都要计算全场景。超大场景先手动准备轻量副本，保留会映入漆面的物体。
- 只接收单场景、单视图层、当前帧的活动透视或正交相机。多相机工程仅用活动相机，有绑定切镜、立体多视图、渲染区域或视图层材质与世界覆盖时停下。使用本地普通网格及 sRGB 显示设备，先检查缺纹理、贴图色彩空间和光源。禁用自动执行可能影响脚本驱动。
- 只用在目标材质已分配给基础网格的情况。着色器位移、Alpha 镂空、发光材质会随覆盖一起消失。实例、几何节点和修改器可改写最终分配。先检查目标确实入镜，多个对象并不会逐件判断是否被挡住。若两种检查图字节完全相同，脚本会拒绝交付。图像有差异仍需人眼核对。
- 仅生成 8 位小样与无路径参数报告。PNG 去掉文字和 EXIF 元数据，画面里仍可能有车牌、人名、屏幕或倒影。公开前单独检查。确认后用原工程的正式画幅、焦点、快门和合成复验。

来源为 Tailai Lihe 的车辆精修工作流。Copyright (c) 2026 Tailai Lihe · MIT
