# 01　从零跑通和替换数据

[English](01-run.md)

第一次使用，先看 [虚构练习成片](../assets/practice.mp4)，再运行下方命令生成相同动作。只想查看镜头的读者可直接打开 [图解](../index.zh-CN.html) 或 [第 09 章](09-director.zh-CN.md)。Sonoma 的图用来讲机位，练习项目用简单几何展示车身、车轮、相机与声音的连接关系。

## 使用方式

如果手上只有网页，在 [动手练习](../index.zh-CN.html#practice) 点「练习源码 ZIP」。解压后在 `replay-lab` 目录开终端，它含本教程使用的运行和检查脚本、两份分镜计划和一份白模配色表。网页保留在旁边查步骤。第一次可以完全不带自己的模型、视频或日志。

如果拿到完整 Skill 包，将解压得到的整个 `replay-track-lap` 文件夹放入使用者的 Codex skills 目录，保持 SKILL.md 与 scripts、references、assets、agents、index.html 同级。也可以把本目录作为普通工具包，直接运行命令。用真实素材时另设私有工作目录。示例命令的 trial、work 和输入文件路径都可以换成绝对路径。

调用示例

> 请用 $replay-track-lap 检查我的前摄和遥测。模型已准备好，先核实有效圈、时钟、坐标与通道，给我一份可测量和只能估算的清单。挑一个普通弯和一个疑似滑动弯，做同机位白模和误差报告。所有音效用合成，原声只用于定位。先不提交全片渲染。

## 一次离线练习

在上面选定的目录运行，先确认能看到 `scripts/demo.py` 和 `assets/try-shots.json`。普通 Python 负责采样、拟合和声音。Blender 自带 Python 只负责场景。本版图解练习在 Python 3.11、NumPy 1.26.4、SciPy 1.15.1、OpenCV 4.10 和 Blender 5.2.1 上验证。其他组合请跑回归测试。脚本之间用 CSV、JSON、WAV 交接，可替换任意一个环节。需要 Python 3.10+、NumPy、SciPy、OpenCV，Blender 建议先用 5.2 系列。示例中 Blender 命令可替换成本地可执行文件的完整路径。第 09 章合成 MP4 需要可运行的 FFmpeg，解析真实视频时间戳可选 ffprobe 或 PyAV。精确核对原片 PTS、光流估时和成片审计使用可选的 PyAV。没有空间地标时，可先做第 02 章的 `vision.py --map-only`。若系统已有 OpenCV，避免同时安装几个发行版。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "numpy>=1.26" "scipy>=1.11" "opencv-python-headless>=4.9"
python scripts/demo.py trial --video
python scripts/vision.py trial --video trial/points.avi
python scripts/replay.py trial
blender -b --factory-startup --disable-autoexec --python-exit-code 16 --python scripts/blender_lap.py -- trial --demo
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/check_blender.py -- trial
python scripts/sound.py trial
python scripts/check.py trial
```

在 macOS 上，找不到 `blender` 时可以把命令开头的 `blender` 换成 `"/Applications/Blender.app/Contents/MacOS/Blender"`。命令的 `--` 后面是传给脚本的参数。系统 Python 和 Blender 内置 Python 分开使用。第一次安装依赖需要本地轮子或联网，之后可离线运行。

Windows 可使用 `.venv\Scripts\python.exe` 代替激活后的 python。命令应在空的输出位置执行。demo 要求目录尚不存在，Blender 拒绝覆盖 replay.blend。其余步骤会刷新同名派生表，保留需要比对的版本时先复制运行目录。若系统不支持 MJPG，去掉前两条脚本命令中 `--video` 和相应视频路径，点对仍能计算。

测试片段为 12 秒、601 个控制点，包含终点。画面 24 fps 共 288 帧，声音 48 kHz 共 576000 样本。点阵短片只用来验证寻帧、标点和投影。虚构车辆由简单几何组成，测试垫块只用于检验接触分类。请勿用示例结果宣称真实动捕精度。

| 产物 | 应看到什么 |
|---|---|
| vision.json、check_*.jpg | 估计比例约 1.0004、截距约 1 s。实标空心圈与重投影点应接近。 |
| frame_map.csv | 288 行映射。第 1 帧取源帧 30，第 288 帧取源帧 389。时间量化误差最大约 16.63 ms。 |
| anchors.csv | t,x,y,sigma,test。14 个训练点、5 个留出点。最后列 1 只评分。 |
| motion.csv、report.json | 6.52 s 附近的反打候选。理想合成点对的留出中位数约从 2.06 m 降至 0.10 m。 |
| replay.blend、contacts.csv | 车身与轮子分开运动，每个采样时刻四行接触。4 秒附近灯亮。示例相机跟车。 |
| audio/*.wav、mix.json | 分轨为 32 位浮点立体声，mix 为 16 位 PCM。声道增益写入 mix.json，音轨单独生成，未写回场景。 |

`check.py` 还会把留出点故意移动 90 m。motion.csv 必须逐字节不变，评分应恶化。时间重复必须被拒绝。`check_blender.py` 会重新读盘验证 6 个时刻的车位、灯、轮向、自转和垂向。两者仅针对 demo。真实数据应重新定义测试。

## 再生成前摄与导演机位

第 09 章给出变化机位的办法。下面四行可以紧接上面的练习运行。输出的是两个独立场景，使用同一辆车和同一份关键帧。前摄不开景深或模糊，导演版这里演示开启两项的情况。

```sh
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/director.py -- trial --front
blender -b --factory-startup --disable-autoexec trial/replay.blend --python-exit-code 16 --python scripts/director.py -- trial --plan assets/try-shots.json --blur --dof
blender -b --factory-startup --disable-autoexec trial/front.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial
blender -b --factory-startup --disable-autoexec trial/director.blend --python-exit-code 16 --python scripts/check_cameras.py -- trial assets/try-shots.json
```

应看到 `PASS 1 camera sections` 与 `PASS 7 camera sections`，各检查 288 帧。打开 `trial/director.blend`，在相机视角播放。F0096 看刹车灯，F0157 看右前轮，F0176 看第一块测试垫，F0216 看固定朝向的俯拍。想听到距离随镜头改变，请继续第 09 章的混音与导出。若点位看起来过远、车辆遮住画面或相机在切点飞走，先看第 09 章的机位坐标，再调焦距。

## 换成实车

先整理一个短片段。准备一段直行、一个制动弯和可辨认的固定地标，另留一段用来检验。把车模与赛道装配成 `my-copy.blend`。用全圈时，先确认计时门、方向与有效性。把所有私有输出放在发布目录之外。下方的 `work` 指代这个私有工作目录，壳命令路径都可改成绝对路径。

| 谁准备 | 文件 | 给哪一步用 |
|---|---|---|
| 使用者 | `session.csv` 和 `adapter.json`，也可直接提供 `lap.csv` | 导出标准通道，读本章下方的单位和轴向 |
| 使用者 | `onboard.mp4`、`work/pts.csv`、`clock.csv`、`camera.json`、`marks.csv` | 后四份表与配置全放 work 中。按 [第 02 章](02-time.zh-CN.md) 取时间并手工配地标 |
| 使用者 | `work/replay.json` | 从虚构例子复制结构，重填轴距、轮距、方向比、时钟和比例等 |
| 使用者 | `my-copy.blend`、`work/surfaces.json` | 按 [第 05 章](05-rig.zh-CN.md) 组织可写控制器并标道路类别 |
| 可选道路数据 | `work/road.csv`、vision 输出的 `bearings.csv` | 先设置相机航向，再按 [第 03 章](03-path.zh-CN.md) 使用 `road_fit`。分窗验证单独输出 `windows.json`。 |
| vision → replay | `anchors.csv`、`frame_map.csv` → `motion.csv`、`report.json` | 检查留出误差，先排除时钟和坐标问题 |
| Blender → sound | `replay.blend`、`contacts.csv` → `audio/` | 接触事件与音轨 |
| 导演 | `work/shots.json` | 取代 288 帧的练习表，使用本次总帧数。输出和验证见 [第 09 章](09-director.zh-CN.md) |

先建目录、列出候选段。这里用第 2 段举例。

```sh
mkdir work
cp trial/replay.json work/replay.json
python scripts/aim.py session.csv --list
```

核实输出，写好 `adapter.json` 和上述手工输入后再执行。`--list` 只按 Time 回退切段，首尾可以是残段。`span` 是末样点减首样点。计时门若落在样点之间，要先插算两端并保留实际圈长。求解以最后时间点为结束边界。计时门落在两个等间隔样点之间时，保留这一小段，避免移动整圈时钟。时长正好落在整帧处时，最后的控制点不会多生成一帧。

```sh
python scripts/aim.py session.csv adapter.json work/lap.csv --lap 2
python scripts/vision.py work --video onboard.mp4
python scripts/replay.py work
blender -b --factory-startup --disable-autoexec my-copy.blend --python-exit-code 16 --python scripts/blender_lap.py -- work
blender -b --factory-startup --disable-autoexec work/replay.blend --python-exit-code 16 --python scripts/director.py -- work --front
python scripts/sound.py work
```

已有规范 CSV 可略过 aim。已有人工校核的锚点可略过 vision，但此时不能假定有帧映射或已验证前摄。`anchors.csv` 按 `t,x,y,sigma,test` 排列，米制平面坐标，sigma 为正，test 为 0 的拟合行至少两行，test 为 1 的行只评分。真实项目不要附加 `--demo`，它会在内存里切到示例空场景。保留贴图、库和控制器的可解析路径。

## 通道字典

`lap.csv` 使用 UTF-8，逗号分隔，单行表头，数值列无单位后缀。使用者负责预先完成方向与时间校准。各速度列必须分别确认轮径比例。

```csv
t,x,y,speed,rpm,gear,gas,brake,ax,ay,az,yaw,rr,pr,steer,FL,FR,RL,RR
```

| 字段 | 意义与单位 | 自检 |
|---|---|---|
| t | 圈内秒，首行 0，最后一行是结束边界 | 独立检查采样间隔分布、重复值和最大空洞 |
| x,y | 车体参考点原始平面米制坐标，和模型同系 | 识别天线位置，先补杠杆臂。需要保留校正前副本 |
| speed | 车载车速 m/s | mph × 0.44704，km/h ÷ 3.6 |
| rpm,gear | 曲轴 rpm，导出挡位显示值 | 保留导出的过渡小数。由求解器生成离散挡位 |
| gas,brake | 踏板 0–1，制动压力 bar | 踏板和节气门不可随意互换 |
| brake_status（可选） | 数值开关或已解码状态 | 已核实接通码和断开码时才配置灯光阈值 |
| ax,ay,az | g，前、左、上正 | 水平静止的竖向读数可能约 +1，示例只取高频 |
| yaw,rr,pr | 度/秒，车头向左、左侧抬升、车头抬升为正 | pr 对应局部负 Y 旋转。yaw 是角速度 |
| steer | 方向盘绝对角度 °，向左为正 | 检查零位与可用转角范围 |
| FL,FR,RL,RR | 左前、右前、左后、右后轮等效线速 m/s | 确认轮序和左右，缺单轮时不能假造独立轮速 |

示例求解器需要上表必填列、至少 20 Hz、至少 60 个样点、前行速度至少 3 m/s 和累计一秒以上的直行轻加速样本。相邻间隔必须为正，相对中位数偏差不超过 5%，仅最后一段允许更短。遇到重复值或中途空洞，按[第 10 章](10-reuse.zh-CN.md)先检查输入。它用于行进中的飞驰圈。缺通道可按第 04 章缩减算法。不要把空值当 0，尤其是压力、挡位、GNSS 与角速度。内插只可桥接已量化的短缺口，长缺口分段并在报告标注。避免重复行造成虚假的高频信息。

## AiM 适配

先用导出软件生成逗号分隔的 CSV。不要将 xlsx 改后缀。表头必须同一行含 `Time`、`GPS_Latitude`、`Speed`，Time 单位为 s 或 sec。其他圈空转速不影响所选段，时间列仍需全文件可读。所选圈的缺值会报列名和源行号。编码为 UTF-8 带 BOM 时用 `--list --encoding utf-8-sig`，转换时将相同值写进配置。

脚本匹配双表头、独立单位行和圈内时间清零的这一类导出，按通道名读列。它输出每段时长。连续会话计时要另外读取计时门并截取。写入 adapter.json 的符号必须来自你的安装方向，下面只是虚构示例。

```json
{
  "encoding": "latin1",
  "origin_lat_lon": [0.0, 0.0],
  "enu_to_model_deg": 0,
  "model_origin_xy_m": [0, 0],
  "sign": {"ax":1, "ay":1, "az":1, "yaw":1, "rr":1, "pr":1, "steer":1}
}
```

默认字段另有 `GPS_Longitude, RPM, Gear Display, Pedal Pos, Brake P F, Long Acc, Lat Acc, VerticalAcc, Yaw Rate, RollRate, PitchRate, Steering Angle, Wheel Speed FL/FR/RL/RR`。最后一项代表四个独立字段。若转速列名是 Engine RPM，可在 JSON 根层新增 `"columns": {"RPM": "Engine RPM"}`。别名采用“适配器字段 → 本文件字段”，发现表头用的三个名称仍须保留。速度单位接受 mph、km/h、kmh、m/s，压力接受 bar、kPa、psi，加速度接受 g、m/s2，踏板用 %，转角用 deg 或 °，角速度用 deg/s 或 °/s，挡位用 gear，转速用 rpm。

origin_lat_lon 是模型对应真实原点的纬度、经度，不能把 [0,0] 当自动定位。model_origin_xy_m 表示该原点在模型里的坐标。enu_to_model_deg 是从东、北到模型 X、Y 的平面逆时针旋转量。适配器用 WGS84 椭球转局部切平面，忽略海拔。若赛道带投影坐标系，必须按同一 CRS、网格北和原点重投影或重新配准。若模型在小范围内可由局部相似变换近似，可给 adapter.json 加正的 `grid_scale`，先缩放和旋转局部东、北，再加平移。默认 1。适配器没有杠杆臂和三轴混合矩阵求解。Gear Display 保留导出精度。可选驱动轴和制动状态配置见[第 10 章](10-reuse.zh-CN.md)。遇到不同表头、单位、数据片段或空列，先扩展映射再输出。

## 参数治理

把 replay.json 连同每次改动理由一同存档。roll_scale 是速度到位移的比例。knot_s 控制漂移样条的时间尺度。gps_sigma_m、drift_mps、drift_mps2 是正则权重的尺度。steering_ratio、radius_m、wheelbase_m、track_m 是车辆先验，演示的轮距前后相同。roll_per_g 与 pitch_per_g 用度/g，heave_limit_m 用米。音频参数见第 06 章。改变轮径、计时器、镜头、机位、传感器固定或模型比例后，明确列出哪些参数需要重估。
