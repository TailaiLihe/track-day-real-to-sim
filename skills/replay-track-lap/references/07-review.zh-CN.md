# 07　如何证明回放可信，再做导演镜头

[English](07-review.md)

## 先规定哪些地方能调整

在看渲染之前，由一人标实拍的结构与时刻，另一人复核。同一人也可先封存标注、后打开模型投影。划分连续时间窗，分训练、调参、最终留出。相隔一帧的同一处路沿不宜分属训练和留出。没有足够数据时报告交叉验证和样本数。看过并用于改车线的点转为调参集，不能重复当盲测。

分三次验收。第一次只核实时钟、方位、标点和模型比例。第二次看同机位白模与四轮接触。第三次再审镜头、听点、色彩、材质和运动模糊。前一轮失败时回到对应环节，不要靠取景剪掉错误。

## 白模对照

1. 把车和道路的渲染网格换成简化代理，保留同一坐标原点、轴距、离地间隙、路肩截面、桥和墙体。赛道深灰、路肩低饱和、车身白、玻璃与轮胎深灰。刹车灯保留红色。让轮辋有一条非对称标记便于检查自转。对照阶段关闭运动模糊、景深和镜头抖动特效。
2. 固定虚拟前摄在 Sprung 下，标定焦距、主点、裁切、畸变、安装位置、俯仰、横滚。分别输出有引擎盖和遮掉引擎盖的版本。前者检查取景，后者方便量路缘。运动相机若有电子防抖，单独留一层镜架校正，保留物理车身运动。
3. 逐输出帧计算 `t=(frame−1)/fps`。在已解码的 PTS 列表中查最接近 `a·t+b` 的源帧，记录源帧号、实际 PTS 和差值。把同一 t 下的实拍、修正白模并排。需要诊断时，第三列改用原始 XY，保持相同的相机姿态、标定、垂向逻辑和视口。原始路径落出模型的帧标记失败，保留在分母里。
4. 前两列在统一分辨率下叠加标记。每 2–3 秒设一个巡检点。进弯、最近墙距、换挡、压肩、反打、制动起止前后再看至少半秒，逐帧比较近缘、远景、水平线和车头。页面播放时用同一主时钟，或离线拼成一条同步对比视频，避免两个播放器分别计时。
5. 对明显错误先问是哪类证据互相矛盾。一个镜头中近侧护栏偏远，远侧塔楼正确，优先复测墙脚、镜头横向偏置、道路宽度与车位。若两侧同时张开，先查焦距。只在某次翻新后改变的边界，先更新道路代理和版本号，再重算接触与声轨。

![起点前摄白模。先看右墙脚与近端白线，再看远处塔楼。近处偏而远处准时，优先检查横向位置和安装偏置。](../assets/stills/onboard-start.jpg)

在 [离线手册的读图练习](../index.zh-CN.html#study) 里，可以点墙脚、轮胎和前铲，比较三个机位各自能检查的部分。

### 从彩色工程导出白模副本

**先确定这次看什么。** 对切点和轮向，先用 Workbench 看遮挡、轮辐和车身运动。核对刹车灯发光、地面阴影和接触关系，再用 Cycles 低采样。下面两张 F0096 都在 3.958 秒，分辨率、机位、车位相同。两个引擎的照明不同，阴影深浅不用于量离地间隙。

![Workbench 的 F0096。车身轮廓、轮胎和尾灯状态清楚，使用材质视口色。](../assets/render/workbench.jpg)

![Cycles 的 F0096。4 采样，关闭景深和动态模糊，尾灯保留原有发光节点。](../assets/render/cycles.jpg)

完成第 01 章的导演机位后运行。`clay.py` 只另存新文件，源工程保持原样。`--inventory` 会生成本地对象与材质名清单。练习可直接用 [附带的配色映射](../assets/clay-map.json)，自己的工程要先改映射。

```sh
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/clay.py -- --inventory trial/meshes.json
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/clay.py -- --map assets/clay-map.json --out trial/clay-fast.blend --workbench
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/clay.py -- --map assets/clay-map.json --out trial/clay-cycles.blend --samples 4
blender -b --factory-startup --disable-autoexec trial/clay-fast.blend -f 72,96,157,176
blender -b --factory-startup --disable-autoexec trial/clay-cycles.blend -f 72,96,157,176
```

文件会落在 `trial/proof_clay-fast` 和 `trial/proof_clay-cycles` 下。F0072 灯暗、F0096 灯亮。F0157 核转向，F0176 核压肩。命令中换成 `front.blend` 可做前摄白模。前摄要保留原始分辨率与投影。要比对时把下面并排工具的渲染目录改为相应的 proof 目录。

**替换成自己的素材。** 在清单中找到实际的材质名和对象名。按下例改写本地 JSON。删除清单里没有的名字，保存至私有目录后改命令中的 `--map` 路径。通用色名有 `clay`、`grey`、`road`、`rubber`、`trim`、`glass`、`land`、`red`、`white`，`keep` 保留已有材质。

```json
{
  "default": "grey",
  "materials": {
    "BodyPaint": "clay",
    "TireSidewall": "rubber",
    "Tarmac": "road",
    "CurbRed": "red",
    "CurbWhite": "white",
    "BrakeEmission": "keep"
  },
  "objects": {"WingBlade": "clay", "Windshield": "keep"}
}
```

- 对象名优先于材质名，再取默认色。灯和车身共用一个对象时只映射各自的材质，避免把灯一起盖白。结果写进同名 `.slots.csv` 供检查。脚本处理当前场景中未设隐藏渲染的本地 Mesh，跳过非网格。先处理链接库、集合实例或在几何节点中重新指派的材质。原来依靠透明度裁切的围网和树叶换成实心材质会遮挡，应简化成代理或用 Cycles 保留其材质。
- 红白带靠一张贴图画在同一槽时，这份映射无法识别单个色块。保留原槽或先按分段赋两个材质。单一材质覆盖全场会抹掉路肩、轮胎和车灯之间的差别。
- `glass` 是不透明的深色。前摄遇到透明挡风玻璃，先试 Cycles 下的 `keep`，或在预演副本中隐藏独立玻璃网格。Workbench 读取视口色。只有 Emission 动画时它不会显示发光变化，需像示例一样给材质 `diffuse_color` 同步打阶梯关键帧。
- 两个副本都关闭景深、运动模糊、合成器、序列编辑器与局部渲染，保留原相机、帧率和几何。需要测试运动模糊时回到导演工程。已有快门和相机驱动的场景需回读确认。Workbench 依赖可用的图形上下文。无图形后端时选择 Cycles。
- **白模副本仍含全部模型。** 预演材质不等于脱敏。`.blend`、`meshes.json` 和 `.slots.csv` 只放在私有目录。发布前单独挑选静帧并核对元数据。

### 直接生成并排图

先按 [第 01 章](01-run.zh-CN.md) 做出 `front.blend`。渲染的 PNG 必须与解码视频尺寸、畸变和裁切一致。以下命令取 8 个时间点。输出在一个全新目录里，左边原片，右边虚拟前摄，`pairs.csv` 保存每一对的来源。练习中的左图只在标定帧有点，其他帧为暗底，F0006 左侧应有 12 个白点。练习用来核对帧与投影的接线，外观一致性要用自己的同场景录像来检查。

```sh
blender -b --factory-startup --disable-autoexec trial/front.blend -o "//front_frames/frame_####" -F PNG -f 1,6,72,157,158,177,231,288
python scripts/pair.py trial trial/points.avi trial/front_frames trial/pairs --frames 1 6 72 157 158 177 231 288 --max-error-ms 17
```

换实车时渲染整圈，再去掉 `--frames`。脚本按显示顺序前进到每个源帧编号，核对索引、时间与尺寸。约 17 ms 只适用于这个 30 fps 练习。原片不规则采样或曝光偏移时自行设门限。默认使用 OpenCV，按编号读取图像。处理实拍建议运行下面的严格检查。安装 `av` 后加 `--verify-pts`，会从文件开头依次解码至选中的最后一帧，逐帧检查显示时间与 `pts.csv` 是否相差超过 1 微秒，跳过的帧也查。选到同一原帧两次时复用对应图像。非首路视频加 `--stream N`，N 与 `source_pts.py` 一致。解码不自动应用旋转或矫正镜头。若源视频有旋转标志，先统一方向再标定。时钟相同的不同影片仍可能通过，另存原片校验和并目视检查地标。只有完整通过后才会写出 `pairs.csv`。检查输出目录有足够空间。不对真实片段应用静默补帧。

```sh
blender -b --factory-startup --disable-autoexec work/front.blend -o "//front_frames/frame_####" -F PNG -a
python -m pip install av
python scripts/pair.py work onboard.mp4 work/front_frames work/pairs --verify-pts
ffmpeg -n -framerate 24 -start_number 1 -i work/pairs/pair_%04d.png -an -c:v libx264 -crf 19 -pix_fmt yuv420p work/private-review.mp4
```

这里假定输出为 24 fps，其他项目换成 `replay.json` 的 fps。抽帧图编号不连续时，不能用上面的整段编码命令。比较目录含原始画面，仅在私有工作区查看。

## 评分和回归

| 检查项 | 统计方式 | 失败后先查 |
|---|---|---|
| 时钟 | 留出事件有符号毫秒、中位绝对值、绝对 P95、最大值与趋势 | 固定截距、线性漂移、跳剪、音画各自起点 |
| 标点 | 同帧同类可见线段距离，先逐点再逐帧汇总，列出退化帧 | 分辨率、同名结构、遮挡、投影畸变 |
| 空间 | 原始与拟合对独立位置锚的 XY 欧氏距离、沿程与横向误差 | 原点、杆臂、参考点、地图配准 |
| 速度 | 三维差分速度与校准车速残差，分直线、弯道、滑移窗报告 | 轮径、同一速度是否被重复缩放、样条过拟合 |
| 姿态 | 积分横摆与固定景物流向、角度峰值及发生时刻 | 符号、传感器延迟、横坡、重复叠加 |
| 接地 | 每轮高度跳变、压肩面积、路肩类别、穿透量、最小墙距 | 边界错误、立交选层、网格尺度、单点漏检 |
| 动作 | 反打前后方向盘、前轮角、横摆、油门与轮速差同图 | 角度单位、方向盘传动比、换向、打滑假阳性 |
| 声音 | 分轨首个明显起音与触发的时差、峰值、50 ms RMS、尾长 | 采样时间、包络、重复前后轮、编码器延迟 |

先约定分辨率和允许误差，可按重复标点离散程度设定。例示目标为可靠同步脉冲落在一个源帧以内，怠速或噪声过大的事件单列。空间条件按实测不确定度设定。如果估计的轮迹误差大于胎宽，就不能只靠轨迹证明整胎压肩。统计时同时报告覆盖率和失败区段。像素、米、角度和响度分别报告。没有留出锚时 `null` 表示未知。

在相同输入上每次只改一组参数。保存 baseline、candidate 和差图。用同一组窗口分别做去掉视频约束、禁用姿态残差、关闭路肩和关闭镜头抖动的对照。对尖峰看拉齐后的原始值与滤波值。若结果只在一个极窄参数区成立，标注为待查。

## 从前摄改成多机位

按 [第 09 章](09-director.zh-CN.md) 搭建和验证相机。制作阶段的策划表可按 `id,t_in,t_out,camera,target,lens,listener,motive` 保存，相邻区间首尾一致。当要求新镜头不早于事件时，离散帧边界取 `ceil(t·fps)` 再加 1，用后一个切点减前一个确定片长。若选择离事件最近的帧，可用 round，必须整条时间线按同一规则处理。随包镜头表保存了实际切点，直接读整数 in/out。切换只影响相机和听点，车辆和音轨全程不断开。

- 大弯用接近垂直的固定俯视，看弧线和横向位移。镜头覆盖入弯与出弯，避免每帧跟着车头旋转。用车长验画面尺度。
- 反打先给车外参照。低位追车沿平滑后的行进方向跟随，能看到车尾摆动与道路的关系。若补翼子板近景，让镜头同时看到前轮、翼子板和地面运动。将这个近景机位固定在簧上层，不能挂在转向轮上。保留反打前的正常轮向和回正后的稳定段。核对运动模糊没有抹掉峰值。
- 制动用后三分之四视角关联灯与车头下沉，压肩用低位侧拍检查胎宽落点。跟拍镜头将目标定位和机位平滑分开，不能给车的世界坐标二次低通。
- 从相机导出相对距离与声像。检查穿墙、镜头近裁、焦点、隧道与坡顶遮挡。剪切处给每台相机各自的前后运动样本，避免跨机位插出模糊长线。车轮高速时用子帧验证转向，单帧轮辐倒转可能是时间混叠。

## 可选导出

在第 01 章虚构示例上，先看第 81、82、118、119 帧的刹车灯，再决定是否跑 288 帧。demo 默认 1280×720、24 fps、Cycles 4 采样，场景只有简化车块、导向虚线与测试垫。真实镜头另设画质。以下命令要求本地 Blender，合成步骤还需带相应编码器的 FFmpeg。不要覆盖之前的交付物。

```sh
mkdir -p trial/stills trial/frames
blender -b --factory-startup --disable-autoexec trial/replay.blend -o "//stills/frame_####" -F PNG -f 81,82,118,119
blender -b --factory-startup --disable-autoexec trial/replay.blend -o "//frames/frame_####" -F PNG -a
ffmpeg -n -framerate 24 -start_number 1 -i trial/frames/frame_%04d.png -i trial/audio/mix.wav -map 0:v:0 -map 1:a:0 -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart trial/review.mp4
ffprobe -v error -count_frames -show_entries stream=codec_type,start_time,duration,nb_read_frames,avg_frame_rate,sample_rate -of json trial/review.mp4
```

有 PyAV 时可再用下面的命令逐帧解码。无声的画面对照加 `--silent`，宽高改成实际成片尺寸。若没有 `ffprobe` 也可单独运行此检查。

```sh
python -m pip install av
python scripts/audit_movie.py trial trial/review.mp4 --size 1280 720 --out trial/review-check.json
```

校验器从 `motion.csv` 读取终点，检查第一帧是否从零开始，输出是否按设定帧率连续走时，以及整段解码的宽高、帧数、末帧时长、左右声道、采样率和音频时间是否连续。时长字段可用时，音轨的呈现时长与遥测差须在 2 毫秒以内。区分有效样本与 AAC 末包填充，后者允许最多一包。报告中的 `peak_dbfs` 是解码样本峰值，另用真峰值表判断重建后是否削波。

`flags` 列的是从 1 开始的帧号。对整幅缩到 160 × 90 的 8 位灰度图，平均亮度低于 6 或高于 248、相邻帧平均绝对差小于 0.01 或连续两次均亮变化反向且都超过 12，会列为复查点。导演版用第 09 章的 `--plan` 排除切镜处的静帧与闪变误报。列表为空仍要看快速转向、接触点、穿模及灯光。画面局部变化容易漏过，样本连续也不能证明制动音与踏板同步。

检查首末帧、序列缺号、解码失败、黑帧、声道、总样本数和编码后同步。真实圈若不是整帧时长，记录最后不足一帧的补齐策略，不要拉伸整圈。大场景先计时加载、首帧、连续数帧均值和峰值显存。优先单进程连续渲染，避免反复加载同一场景。用最重视角评估显存余量。仅在用户明确同意后向指定机器传送必要的私有包。

## 可复制的交付记录

```text
输入版本与授权范围 / 缺失项 / 所选有效圈与起止依据
时钟表与残差 / 轴向与单位 / 传感器实际更新率 / 车速比例
相机标定与杆臂 / 训练窗 / 留出窗 / 地图版本 / 车模绑定版本
原始与校正偏差表 / 失败数与最差时刻 / 所有局部修改和原因
反打、压肩、刹车、冲击事件 / 每项支持与反证 / 可关闭的设计项
验证过的镜头与音轨 / 未验证片段 / 重跑命令 / 软件版本与随机种子
```

公开仓库用单独的干净目录。只复制确认过的文字、通用源代码、虚构练习和测试。本包另含经过挑选的 39 张白模静帧和剪辑说明。三幅焦段实验图、两幅渲染器对照图、四幅插镜图、八张开关相邻帧、七段合成分轨试听和 12 秒短片均由虚构练习生成。Blender 导出的 PNG 等文件可能内嵌工程路径，关闭文件名标记并检查最终图像元数据。其他项目把图片单独列入授权及脱敏检查清单，核查反射、车窗和贴图。排除真实三维模型、抽出的碰撞网格、完整坐标轨迹、GPS 原点、原始标点、实拍视频与原声、其余渲染帧、车牌、序列号、个人路径、连接配置和版本库历史。重新解压待发包，在无私人资产的环境跑 demo。项目原作者决定代码与文档的许可证，使用者自行准备模型并核对各自的授权。不要把可下载推定为可再分发。


## 修改图文版后如何重建

普通读者可直接打开中文版 `index.zh-CN.html` 或英文版 `index.html`。维护者在独立的发布目录里编辑 `references/` 下的章节、`assets/guide-source/` 中的页面和 `assets/shot-list.csv` 的分镜。构建器将 Markdown 和本地脚本直接放入页面，只在审核过的源码上运行。请勿把私人工作目录接入发布目录。

```sh
python -m pip install Markdown==3.7
python scripts/build_guide.py
python scripts/build_guide.py --inline --output ../replay-track-lap.html
```

第一条构建命令生成中英文两份网页，需保留同目录的 assets。第二条生成英文离线单文件。加上 `--zh` 并换一个输出文件名可生成中文单文件。包含的练习表和图像可被读取，单文件版与压缩包使用同样的发布检查。改动过虚构动作或相机时，同步更新练习数据、时间跳转点、图注和影片。网页中的练习源码 ZIP 只嵌入 `build_guide.py` 明列的运行与检查脚本、3 份配置及 MIT 许可。检查时同时解开内嵌 ZIP，确认内容与已审核的源码一致。要修改手册本身、重新构建网页或安装 Skill，使用完整包。
