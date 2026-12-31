<!-- Copyright (c) 2026 Tailai Lihe | SPDX-License-Identifier: MIT -->

# 开孔后，亮带为什么拐弯？

[English](normal-lab.md)

先看孔口正上方和正下方。两张图的网格、机位、材质和灯光完全相同。试片由脚本生成，孔边刻意用了较宽的一圈四边面，便于看清差异。

**自动法线。** 孔缘少了内侧相邻面，平滑着色用来估算法线的面只剩一侧。两条亮带都向孔口挤，像是板面被压出了一圈折痕。

![自动法线下，两条反射带在孔缘弯折并变宽](../assets/lab/automatic.png)

**恢复母面法线。** 两条亮带顺着板面延伸，和孔缘之间重新露出蓝色间隙。孔壁仍有自己的反射，孔口保留硬边。

![恢复外表面面角法线后，亮带平顺地从孔口两侧经过](../assets/lab/restored.png)

## 自己试一次

在包根目录运行，给 `--out` 指定一个尚不存在的目录。已用 Blender 5.2.1 LTS、Cycles CPU 四线程测试。

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/normal_lab.py -- --out ./normal-study --save-lab
```

打开 `normal-study/normal-lab.blend`，选中试片，在**物体数据属性**顶部的网格下拉框切换 `01 Automatic` 和 `02 Restored`，各按一次 F12。去掉 `--save-lab` 则只输出两张 PNG。脚本拒绝载入已有工程后运行，也拒绝已有输出目录。

## 只改外表面

试片来自曲面 `z = −0.36x² − 0.86y²`。脚本将 `(0.72x, 1.72y, 1)` 归一化，赋给外表面的每个面角。孔口同一个顶点在外板和孔壁各有独立的面角。调用 `normals_split_custom_set` 时，孔壁传入零向量，让 Blender 沿用自动法线。

脚本核对顶点、边、面和硬边。此次实测中，外表面法线相对母面的最大偏角从 2.470° 降到 0.031°，孔壁 768 个面角的法线全部未变。

在其他模型上，先对照开孔前的备份检查轮廓与截面。**如果截面真的凹了，先修几何。** 只有形状正确时，才从未开孔的母面取样法线，限制到外板，避开孔壁、倒角和设计折线。
