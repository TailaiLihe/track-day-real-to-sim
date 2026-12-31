# 用一个椭球练银漆

[English](paint-tool.md)

[paint_lab.py](../scripts/paint_lab.py) 从空白场景生成一个通用椭球和五张反射卡。没有车模、外部纹理或网络依赖。用 Blender 5.2.1 LTS 的 Cycles CPU 测试，4 个线程、24 样本、832 × 480。实验相机是 71 mm，目的是让不同法线的影响容易辨认。

## 第一步，生成试片

从本包根目录运行。将 `blender` 换成 Blender 可执行文件的实际位置，输出目录必须尚不存在。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/paint_lab.py -- --out paint-study --save-lab
```

**故意接错。** 观察第二条细白线。为了让初学者直观看清问题，将 Scale 104 的起伏以 1300 µm、强度 0.62 喂给清漆。这是夸张的错误示例。

![错误示例里细灯带被打散](../assets/lab/wrong.png)

**干净表面的基线。** 用 Geometry 的 Normal 明确提供未扰动的着色法线。底层颗粒仍然开启。

![基线细灯带清楚，检查光源与对焦](../assets/lab/smooth.png)

**清漆与底层分开。** 恢复[三档轻微起伏](finishes.zh-CN.md)，区别应当细微。放大细灯带边缘看连续性。若小图里后两张很接近，这恰好说明清漆的起伏足够克制。

![独立清漆，保留连续的条状反光](../assets/lab/separate.png)

省略 `--save-lab` 只出三张 PNG。保留此参数可打开本机生成的 `paint-study/paint-lab.blend`。选中 `Coating sample`，在 Shader Editor 比较同名的三个材质后缀。也可在自己的工程副本里用 File → Append → 该实验文件 → Material → `Silver study / separate`，再按实际单位、灯光和目标照片校正。这支只含洁净银漆，不包含车辆、污渍和部位蒙版。

## 第二步，预测反射会落在哪里

有上一步保存的试片才运行。命令仍从包根目录执行。

```sh
blender -b --factory-startup --disable-autoexec paint-study/paint-lab.blend --python-exit-code 1 -P scripts/reflection_probe.py -- --object "Coating sample" --expect-next "Thin strip" --pixel 300 223 --pixel 300 200 --reach 5 --out study-probe.json
```

在 832 × 480 原图上选点。`(300,223)` 的一次理想反射仰角约 55.09°，走约 0.819 BU 命中 Thin strip，`matches_next` 为真。向上移动 23 px 到 `(300,200)` 时仰角约 49.11°，在 5 BU 内没有击中另一张网格。在保存的试片里选中 `Thin strip`，只将世界坐标 Y 由 0.360 m 改成 0.518 m。按 F12 看细灯带能否向上移动，再另存 `paint-study/paint-moved.blend`。在上一条命令中换用该文件和新的输出名 `moved-probe.json`。此时第一个点应未命中，第二个点改为命中细灯卡，距离约 0.879 BU。整个过程没有改一项车漆参数。

![只移动细灯卡，细白线向上移](../assets/lab/moved.png)

在本次试片的第 300 列，局部峰值由第 223 行移到第 200 行，正好上移 23 px。探针里的 `next_backface` 仅说明命中面的朝向。使用单面卡时特别要检查这一项。探针计算理想方向，不计算微表面、照度、散射或降噪。详情见[反射工具](probe-tool.zh-CN.md)。

## 第三步，用同一个测试件走一遍交付

```sh
blender -b --factory-startup --disable-autoexec paint-study/paint-lab.blend --python-exit-code 1 -P scripts/audit_mesh.py -- --object "Coating sample" --output study-mesh.json
blender -b --factory-startup --disable-autoexec paint-study/paint-lab.blend --python-exit-code 1 -P scripts/review_passes.py -- --object "Coating sample" --samples 24 --out study-passes
```

检查网格摘要、`clay.png`、`gloss.png`、`color.png` 和 `report.json`。小样默认 640 × 369，关闭景深、模糊、降噪和合成。请在完整尺寸的原始试片上运行第二步的探针。复查时，白模应给出同一轮廓，光泽素面保留宽反射，原材质的细灯带更清晰。每次运行使用新输出位置。

通用实验与脚本 © 2026 Tailai Lihe · MIT
