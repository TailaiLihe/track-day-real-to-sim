---
name: replay-track-lap
description: Reconstruct a recorded lap in Blender from onboard footage, GNSS and vehicle telemetry. Use for video alignment, line correction, steering, G loads, braking, chassis vibration, slip review and procedural vehicle sound, clay preview and multi-camera direction with existing car and track models. 用于车载视频与车辆遥测的赛道复盘、白模对照、导演运镜与声画同步。
license: MIT for original code and tutorial. See NOTICE.md for case materials.
---

# Real to Sim

[English](SKILL.md)

*From Track Telemetry and Video to Simulation*

把一次真实驾驶重建到已有的车模和赛道中。先做可解释的前摄复盘，再做外景运镜。使用者自备模型，也可以取得公开可用的模型并核对授权范围。读者可以直接打开 [离线图解与 33 段分镜](index.zh-CN.html)。先看 T6 反打、T7 俯拍、T10 压肩，再按第 01、09 章复做 [12 秒练习短片](assets/practice.mp4)。案例只提供经选取的白模静帧、镜头表和少量事件读数。练习中的车、路、数据和声音均由公开代码构造。

## 先确认输入

1. 盘点原始前摄、可选仪表成片、GNSS、车载 CAN、惯性测量单元 IMU、计时边界、车型及模型坐标。用户说“遥感数据”时，先按列名辨别。经纬度、速度、制动、角速度等是车辆遥测。正射影像和高程栅格可用于地理配准，不能据此推断方向盘或油门。
2. 报告能直接读取、能估计、缺乏证据的项目。先查文件，再向用户索取会改变结果的关键信息。确认目标是指定圈、最快有效圈或其他片段。保持原始输入只读，派生物写新目录。默认离线工作。
3. 一份时间轴供画面、姿态、灯光与声音共用。保留原始通道和修正量。分开记录原始读数、校准信号、几何推算、艺术设计四级来源。没有独立证据时不声称厘米级复原或真实擦地、甩尾角度与声音。

## 按任务读对应章节

| 阶段 | 操作和交付 |
|---|---|
| 第一次接入 | 读 [运行指南与数据契约](references/01-run.zh-CN.md)。跑通虚构例子，再换数据，交付单位、轴向、采样率和缺失表。 |
| 原片同步 | 读 [三套时钟与视频标定](references/02-time.zh-CN.md)。用原片 PTS、独立锚点和留出窗核对。前摄有稳定远景时用 `optical_clock.py` 对照横摆积分，`vision.py --map-only` 可先只生成帧表。输出时钟变换、残差及叠点图。 |
| 空间重建 | 读 [GPS、道路与视频约束](references/03-path.zh-CN.md)。保留原始和校正路径、修正量、留出误差。已有可靠地图和视频航向时另跑 `road_fit`，用 `validate_windows.py` 隔离连续弯段，保持最后的测试集封存。 |
| 动态和滑移 | 读 [G 值、转向、刹车与反打](references/04-dynamics.zh-CN.md) 和 [振动、四轮与 Blender 绑定](references/05-rig.zh-CN.md)。分离车头和速度方向，导出轮迹、事件和关键帧。 |
| 合成声音 | 读 [数据驱动的车辆声音](references/06-audio.zh-CN.md)。引擎、刹车、轮胎、压肩、车身、风路噪独立控制。先听分轨，再按听点合成。 |
| 交付 | 读 [白模、成片及检查表](references/07-review.zh-CN.md)。用 `clay.py` 另存白模，`pair.py --verify-pts` 检查前摄与原片时间。复核切镜前后，用 `audit_movie.py` 解码终片核对声画长度。 |
| 想看实战例子 | 读 [Sonoma 单圈案例](references/08-case.zh-CN.md)。这里的时间、车型参数和误差仅属于该次复盘。不要把案例参数代入新项目。 |
| 导演与渲染 | 读 [从白模到导演剪辑](references/09-director.zh-CN.md)。用 `director.py --front` 做同机位检查。按事件写分镜计划，另存 `director.blend`，验证切点、听点和焦距，再输出 PNG 序列。 |
| 更换实车或发现偏差 | 读 [换数据与排错](references/10-reuse.zh-CN.md)。验证最后一个采样间隔、挡位时序和刹车灯开关。对照视觉航向和刚性前摄，严格区分车辆姿态与相机振动。 |

## 运行边界

`scripts/` 是最小可执行示例。它接受人工标注的三维地标对应点或已校核的空间锚点。它不自动理解任意视频、猜车型、生成赛道、重建完整悬架或检测所有滑移。项目级的光流校正、分段多约束优化与混音方法见各章节，按输入适配。若没有标定或车模，先交付可验证的子集，列明尚未解决的问题。

## 完成判断

- 视频帧、传感器样点、Blender 帧和音频采样都能双向定位，覆盖首、中、末及至少一次急变。
- 报告原始与拟合后相同留出集的中位数、P95、最差片段及失败原因。约束内得分与留出得分分开。
- 车轮有落点。刹车灯在第一帧直接切换，检查上一帧、这一帧及快门两端。开关和压力分别保留。反打时能看见轮向与横摆的相对关系。常规转弯和直道无伪事件。
- 提供可重跑配置、白模或关键帧、分轨、误差表及未验证事项。按用户要求决定是否出全片。不要自行上传原片、模型、私人信息或启动付费渲染。
