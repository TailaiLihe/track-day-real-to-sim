# 单圈回放 · Real to Sim

[English](README.md)

把车载视频与车辆遥测对齐到同一圈，在已有车模和赛道上生成动画。先对比前摄，再换外部机位。驾驶轨迹、车轮、悬挂、刹车灯、合成音效和镜头共用时间轴。

[打开图解手册](index.zh-CN.html) · [观看虚构练习](assets/practice.mp4) · [查阅 33 段分镜](assets/shot-list.zh-CN.csv) · [Skill 入口](SKILL.zh-CN.md)

## 先试 12 秒

用浏览器打开 `index.zh-CN.html`。在「动手练习」中看转向、制动和轮胎接触如何对应镜头。要复算，把本目录作为工作目录，在新虚拟环境使用 Python 3.10+。以下命令只生成虚构输入与计算结果，`trial` 必须尚不存在。

```sh
python -m pip install numpy scipy opencv-python-headless
python scripts/demo.py trial --video
python scripts/vision.py trial --video trial/points.avi
python scripts/replay.py trial
python scripts/check.py
```

检查 `trial/frame_map.csv` 的 288 行帧映射、`trial/motion.csv` 的采样轨迹与 `trial/report.json` 的独立验证误差。点阵 AVI 仅供相机和时间测试。若系统缺少 MJPG，去掉两处 `--video` 和后面的 AVI 路径。

接下来按[第 01 章](references/01-run.zh-CN.md)生成 Blender 工程、轮胎接触表、前摄、导演版和合成声轨。第 09 章说明如何输出视频。不安装 Blender 也能看随包短片。

## 换用自己的车载数据

将整个 `replay-track-lap` 放入支持 Skill 的个人目录，并把真实素材留在独立工作区。可以这样开始。

> 请用 $replay-track-lap 盘点我的前摄、圈速记录、车辆和赛道工程。先确认最快有效圈、传感器单位和时钟偏移，列出能测量与只能估计的量。用一段普通弯和一段重刹做前摄白模，给出独立验证结果后再做外景。

| 环节 | 阅读顺序 |
| --- | --- |
| 输入与空间 | [01 运行](references/01-run.zh-CN.md) → [02 时钟](references/02-time.zh-CN.md) → [03 轨迹](references/03-path.zh-CN.md) |
| 车辆与声音 | [04 姿态](references/04-dynamics.zh-CN.md) → [05 绑定](references/05-rig.zh-CN.md) → [06 合成](references/06-audio.zh-CN.md) |
| 验收与出片 | [07 检查](references/07-review.zh-CN.md) → [08 Sonoma](references/08-case.zh-CN.md) → [09 导演](references/09-director.zh-CN.md) → [10 迁移](references/10-reuse.zh-CN.md) |

Sonoma 案例给出 39 张白模静帧与镜头选择依据。无真实车模、赛道工程、完整遥测或实车视频。© 2026 Tailai Lihe。原创代码与教程采用 [MIT](LICENSE)，[案例图署名和使用范围](NOTICE.zh-CN.md)单列。
