# 改材质前后，检查道路与相机有没有移动

[English](audit.md)

[audit_scene.py](../scripts/audit_scene.py) 在独立的 Blender 后台进程中读取一个已保存的工程，切换到指定帧检查数据，写出一份新 JSON。它不修改磁盘上的工程，不保存场景，不渲染，也不自动找回素材。只对自己信任的文件运行。禁用自动脚本会影响依赖脚本的驱动器，不能代替隔离不可信文件。

## 先用虚构弯道验证

完成[弯道练习](workshop.zh-CN.md)并保存 `work/v01/study.blend` 后，运行下面的命令。若从仓库首页的快速示例开始，把 `work/v01` 改为 `work/bend-v1`。路面名中间是实心圆点，两侧各有一个空格。

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/audit_scene.py -- --input work/v01/study.blend --out work/baseline.json --road "01 • Road" --camera Lab --evaluated --strict
```

将输出名改为 `work/recheck.json`，在命令结尾加 `--compare work/baseline.json`，用相同 Blender 版本再跑一次。未修改时应看到 `summary.errors` 和 `summary.changed_fields` 都是 0。再把相机抬高 5 cm，另存新场景并改用新输入文件、新报告文件，再和最初的基线比。此时严格模式应报告差异并返回非零退出码。打开报告看变更是否落在相机上。

## 给自己的赛道建立基线

下面的命令在本技能根目录执行。把 `blender` 换成本机 Blender 可执行文件，把示例工程名和引号内的**物体名**换成自己的。用大纲视图中物体那一行的名称，别用它下面的网格数据名。输出目录要预先存在。

```sh
blender --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python scripts/audit_scene.py -- \
  --input clay.blend --out baseline.json \
  --road "Main Road" --road "Exit Kerb" --camera "Onboard" \
  --frames 1 24 48 --evaluated --strict
```

打开 `baseline.json`，先处理 `summary.errors`，再逐项确认 `issues` 中的警告。基线里的 `changed` 为 `null`，表示尚未比较。保留已核准的白模文件。把它另存为新版本，改完材质再跑第二次。

```sh
blender --background --factory-startup --disable-autoexec --threads 2 \
  --python-exit-code 1 --python scripts/audit_scene.py -- \
  --input shaded.blend --out checks.json --compare baseline.json \
  --road "Main Road" --road "Exit Kerb" --camera "Onboard" \
  --frames 1 24 48 --evaluated --strict
```

两个命令的物体顺序、帧号和 `--evaluated` 要一致。换一组文件名即可复查。脚本拒绝覆盖已有报告。带 `--strict` 时，出现错误或比较字段变化会先写报告再返回非零退出码，纯警告仍会通过。省略它时，成功写出报告即可正常退出，须自行检查结果。参数错误、场景加载失败等情形可能没有报告。

只想快速查缺图和当前相机时，保留第一条命令到 `--out baseline.json` 即可，去掉末尾续行符。默认取保存时所在的整数帧。省略 `--camera` 时取该帧的场景相机，显式指定时只核对列出的相机，可以重复指定。省略 `--road` 会提示 `no_road_selected`，此时没有验证任何道路。只检查活动场景中的指定网格物体与相机，重名、不在当前视图层或类型不对要先处理。

## 根据字段找问题

`changed` 为 `[]` 表示选中的比较字段相同。比如 `frames/24/road_2/world` 指第 24 帧、第二个 `--road` 的世界变换。以下结果分别处理。

| 变化位置 | 先检查 |
|---|---|
| `road_1/world` | 物体位置、旋转、缩放、父级与约束 |
| `road_1/source/local_xyz` | 原始网格的局部顶点坐标和顶点顺序 |
| `road_1/source/topology` | 边的端点、面连接、绕序或索引重排，结合顶点数与面数看 |
| 只在 `road_1/viewport` 中变化 | 视口求值后的网格发生变化，查修改器、形态键与几何节点。需两次都加 `--evaluated` |
| `camera_1/world`、`lens_mm`、`sensor`、`shift`、`focus` | 相机姿态、焦距、传感器、移轴、调焦与光圈，另查 `focus_target` |
| `image`、`border`、`frame_rate`、`shutter` | 输出画幅、裁切、帧率和快门。半分辨率白模与全尺寸成片在这里出现差异属预期 |
| `id`、`scene_id`、`meters_per_unit` | 物体或场景改名、指定顺序改变、场景单位比例改变 |

## 逐项检查贴图和外链

- `resources.inventory` 标出已打包、相对工程引用和其他外部引用。外部引用存在也要随工程一起迁移，或改成可移植的路径。`missing_file`、`missing_reference` 和 `missing_tile` 指向缺文件、无效引用或缺失的 UDIM 块。工具检查已登记的外链库、图像、字体、影片、声音、体积和缓存文件。序列、部分打包的图集会标记为未完整核实。
- `check_data_color_space` 提醒检查高度、法线、粗糙度和金属度的颜色输出是否按数据读取。`image_direct_to_normal` 提醒图像直接进了法线插口。一般先把切线法线图设为 Non-Color，经 Normal Map 接 Normal。高度图接 Bump 的 Height。细节见[车辆与赛道](vehicle.zh-CN.md)。
- 报告用从零开始的索引定位，不写名称和路径。若 `collection` 为 `materials`、`index` 为 3、`node_index` 为 7，可在同一份未改动工程的 Blender Python 控制台查看 `bpy.data.materials[3].node_tree.nodes[7].name`。若为 `images` 的第 0 项，用 `bpy.data.images[0].name`。着色节点组直接用 `bpy.data.node_groups[i].nodes[j]`。不要把控制台日志随报告公开，Blender 自身可能打印本机路径。

## 哪些情况仍要看图

这项检查对坐标和矩阵作精确摘要。重排顶点、微小浮点差、不同 Blender 版本或不同求值条件都可能触发变化。使用相同版本复测，先看变化字段，再判断实际影响。报告对资源和着色器做当次检查，不会逐个比对贴图内容、UV、自定义法线、材质、灯光或合成结果。

检查覆盖已载入的数据块，连未使用材质也可能报警。节点检查只追踪图像直接接线及转接点，无法判断经通道拆分、数学节点或跨组传递的语义。刻意用彩照驱动粗糙度时需人工判断。文件存在不代表可解码，序列缺帧、外链库内部缺项和自定义插件依赖还需另查。

相机默认检查常用投影参数，不复现镜头畸变、骨骼对焦或完整快门曲线。视口网格不覆盖渲染专用细分、材质置换和未实现的实例。抽帧通过也可能漏掉两帧之间的穿插。最后仍需在同机位对看白模和彩色图，连续播放压肩、坡顶与高速过弯片段。

## 驱动器另核

报告的 `drivers.status` 固定为 `unverified`。`curves_scanned` 统计常见数据块的驱动曲线，`flagged_invalid` 和 `autoexec_blocked` 仅记录 Blender 当前报告的无效与脚本阻止信号。没有警告也不能证明每个依赖都正常。两版都缺同一驱动器时，静态摘要仍可能相等。

另在经过审查和信任的工作环境打开工程副本。选方向改变、轮胎受压、焦距变化的三个时刻，对照原工程的转角、接地点和画面边界。检查 Drivers 编辑器与缺失依赖，记录实际验证的对象和帧。未验证的动态结果单列，勿为排除警告直接启用陌生文件的脚本。
