# 局部网格复核

[English](audit-tool.md)

在技能目录运行 [audit_mesh.py](../scripts/audit_mesh.py)。用 Blender 自带的 Python 和 NumPy，只读当前场景，不保存工程。以下命令在 Blender 5.2.1 LTS 后台验证过。将 `blender` 换成可执行文件的实际位置。

## 先跑默认立方体

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_mesh.py -- --object Cube --output cube.json
```

核对 `meshes.Cube.original` 和 `viewport`。两者各有 8 个顶点、12 条边、6 个面、24 个面角。再次运行要换输出名。脚本只在已有目录中新建 JSON，输出中保留所选物体名，分享前仍要检查私人标识。

## 只改机盖，保护前挡

下面的 `before.blend`、`after.blend`、`Hood`、`Glass` 是示例名。用自己的两个工程副本和精确对象名替换。两个工程在同一场景、视图层、帧、子帧、单位设置和 Blender 版本下比较。

```sh
blender -b --factory-startup --disable-autoexec before.blend --python-exit-code 1 -P scripts/audit_mesh.py -- --object Hood --object Glass --output before.json
blender -b --factory-startup --disable-autoexec after.blend --python-exit-code 1 -P scripts/audit_mesh.py -- --object Hood --object Glass --baseline before.json --protect Glass --output after.json
```

- `--collection "Front assembly"` 可替代整组 `--object`，包含子集合内的网格。不展开集合实例。物体需在活动视图层内可求值。退出编辑模式后再跑。
- `--baseline` 和 `--protect` 要一起使用。若只想查两个网格的异同，没有保护对象，分别导出两个报告，逐项比较对应的摘要。
- `--protect` 可重复，每个名称都要在两份结果中。变化写入 `protected_changes`，随后返回非零状态。只指定机盖并不会自动保护其他零件。
- `review` 列出待看项目，单有提示不会导致失败。只有确认该零件所有单面边缘均为设计开边，才加 `--allow-boundary Hood`。该标记保留计数和对比，只略去开边提示。勿用它跳过新孔检查。
- 每次限 1 至 256 件。默认上限 500 万条记录，原始和视口求值阶段各累计顶点、边、面、面角与每层 UV 的面角数。可用 `--budget` 调至 1 至 1000 万。优先缩小对象范围。上限只约束扫描量，Blender 加载文件和求值修改器仍会占用内存。

## 根据报告决定下一步

| 发现 | 接下来做什么 |
|---|---|
| `boundary_edges` 仅一张面使用的边 | 薄板和通风开口可能需要保留。打开线框对照原有边界，看变化是否仅在开槽范围 |
| `loose_edges` 无面、`overfull_edges` 超过两个面、`inconsistent_winding_edges` 两面沿共边同向 | 局部查孤边、重合面及面朝向。整壳同时反转时，相邻绕序仍可能一致 |
| `zero_area_faces`、`zero_length_edges`、`nonfinite_*` | 在数据局部坐标中定位坍塌面、重合端点和无效数字。近零狭长面仍须看截面 |
| `mirrored`、`non_uniform`、`singular` | 逐级看父级变换、镜像方向、世界轴长度和奇异矩阵，再决定是否修正。保留绑定副本 |
| `normal_hash`、`shading_hash`、`uv_hash` 变化 | 分别核对面角法线、平滑与锐边、UV 图层和方向。只在 `viewport` 变化时先看修改器和形变 |

摘要对顺序和浮点值敏感。字节变化需要解释，不能直接推断视觉变化。报告不输出顶点、UV 坐标或法线数组。材质检查仅含槽名序列和面索引。请另查着色节点、贴图、渲染级细分、实例、穿插、自交、顶点扇区、开口连通及遮挡。禁用自动执行可能影响依赖自定义脚本的驱动。对比结束再看两组同机位光泽素面图。

来源为 Tailai Lihe 的车辆精修工作流。Copyright (c) 2026 Tailai Lihe · MIT
