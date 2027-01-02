# Track Day Real to SIM

<p align="center">
  <strong>本项目由 CyberBrain 赞助</strong><br><br>
  <a href="https://cyberbrain.us/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="web/cyberbrain-stacked-3-white.png">
      <img src="web/cyberbrain-stacked-3-black.png" width="420" alt="CYBERBRAIN">
    </picture>
  </a>
</p>

用车载视频和遥测数据，在 Blender 里重建一圈驾驶。三套开源 Skill 分别处理单圈回放、车辆建模和赛道建模。完成重建后，可以从车外看压路肩，也可以把相机抬到赛道正上方，看完整的过弯路线。

[English](README.md) · **简体中文** · [下载 ZIP](https://github.com/TailaiLihe/track-day-real-to-sim/archive/refs/heads/main.zip)　·　[24 组镜头图集](docs/gallery.zh-CN.md)　·　[安装到 Codex](#安装到-codex)　·　[接入自己的数据](docs/first-lap.zh-CN.md)　·　[图像署名](NOTICE.zh-CN.md)

## 从车载到车外

**看 7 秒同步回放**　[打开 Laguna Seca 过桥与压路肩](web/motion/vp.mp4)　·　[打开 Sonoma 的 Carousel](web/motion/carousel.mp4)

上排从左到右是车载实拍、前摄白模、前摄渲染。下排的两个车外机位画面跟着同一圈内时间切换。两段都是静音短片。用[网页播放器](index.zh-CN.html#sync-vp)可以暂停在过桥、弯心或压路肩的一帧，再换机位。

**Laguna Seca · VP 桥**　`44.708 s`　先用前摄核对桥洞、右侧路肩和机盖的位置。

| 车载实拍 | 白模预演 · 前摄 | 最终渲染 · 前摄 |
| :--- | :--- | :--- |
| [![Laguna Seca B4 · VP 桥 · 车载实拍](web/stills/ls-1074-real.webp)](web/stills/ls-1074-real.webp) | [![Laguna Seca B4 · VP 桥 · 白模预演 · 前摄](web/stills/ls-1074-front-clay.webp)](web/stills/ls-1074-front-clay.webp) | [![Laguna Seca B4 · VP 桥 · 最终渲染 · 前摄](web/stills/ls-1074-front-render.webp)](web/stills/ls-1074-front-render.webp) |

**仍是刚才那一帧**　`44.708 s`　实拍保持不动，把虚拟相机移到车尾，观察右轮和白线的距离。

| 车载实拍 | 白模预演 · 车尾追拍 | 最终渲染 · 车尾追拍 |
| :--- | :--- | :--- |
| [![Laguna Seca B4 · VP 桥 · 车载实拍](web/stills/ls-1074-real.webp)](web/stills/ls-1074-real.webp) | [![Laguna Seca B4 · VP 桥 · 白模预演 · 车尾追拍](web/stills/ls-1074-rig-clay.webp)](web/stills/ls-1074-rig-clay.webp) | [![Laguna Seca B4 · VP 桥 · 最终渲染 · 车尾追拍](web/stills/ls-1074-rig-render.webp)](web/stills/ls-1074-rig-render.webp) |

**Laguna Seca · T6**　`48.375 s`　路肩已被机盖挡住，左前方的低机位能看见车轮压过红白带。

| 车载实拍 | 白模预演 · 左前低机位 | 最终渲染 · 左前低机位 |
| :--- | :--- | :--- |
| [![Laguna Seca T6 · 左轮压肩 · 车载实拍](web/stills/ls-1162-real.webp)](web/stills/ls-1162-real.webp) | [![Laguna Seca T6 · 左轮压肩 · 白模预演 · 左前低机位](web/stills/ls-1162-rig-clay.webp)](web/stills/ls-1162-rig-clay.webp) | [![Laguna Seca T6 · 左轮压肩 · 最终渲染 · 左前低机位](web/stills/ls-1162-rig-render.webp)](web/stills/ls-1162-rig-render.webp) |

**Sonoma · Carousel**　`41.000 s`　从上方看车身和弯心的距离。

| 车载实拍 | 白模预演 · 高位俯跟 | 最终渲染 · 高位俯跟 |
| :--- | :--- | :--- |
| [![Sonoma T6 · Carousel 弯心 · 车载实拍](web/stills/so-0985-real.webp)](web/stills/so-0985-real.webp) | [![Sonoma T6 · Carousel 弯心 · 白模预演 · 高位俯跟](web/stills/so-0985-rig-clay.webp)](web/stills/so-0985-rig-clay.webp) | [![Sonoma T6 · Carousel 弯心 · 最终渲染 · 高位俯跟](web/stills/so-0985-rig-render.webp)](web/stills/so-0985-rig-render.webp) |

**Sonoma · Carousel**　`42.417 s`　换到车尾看出弯，路缘和后翼可以一起作参照。

| 车载实拍 | 白模预演 · 低位追车 | 最终渲染 · 低位追车 |
| :--- | :--- | :--- |
| [![Sonoma T6 · Carousel 出弯 · 车载实拍](web/stills/so-1019-real.webp)](web/stills/so-1019-real.webp) | [![Sonoma T6 · Carousel 出弯 · 白模预演 · 低位追车](web/stills/so-1019-rig-clay.webp)](web/stills/so-1019-rig-clay.webp) | [![Sonoma T6 · Carousel 出弯 · 最终渲染 · 低位追车](web/stills/so-1019-rig-render.webp)](web/stills/so-1019-rig-render.webp) |

**[浏览全部 24 组对照 →](docs/gallery.zh-CN.md)**　包括 Corkscrew 垂直俯拍、T2 轮边跟拍和 T10 长焦摇摄。车外镜头均为虚拟机位。图中实拍取自对应圈内时间最近的前摄帧，车身姿态与轮胎接触含估计值。案例图 © 2026 Tailai Lihe，详见[署名与使用范围](NOTICE.zh-CN.md)。

## 打开交互网站

完整解压后，双击根目录的 [`index.zh-CN.html`](index.zh-CN.html) 进入中文网站。默认首页 `index.html` 为英文，点击右上角「简体中文」可切换。在 GitHub 文件页可直接浏览[静态图集](docs/gallery.zh-CN.md)。交互功能可在本地或发布到 GitHub Pages 后使用。

- [镜头图集](index.zh-CN.html#gallery)包含两条赛道的 18 个时刻。其中 6 个可以在同一时刻切换前摄和车外镜头。点图放大，按 `1`、`2`、`3` 切换实拍、白模和渲染。用左右方向键换机位，`Esc` 退出。
- [拉帘对照](index.zh-CN.html#ls-1074-front)可检查前摄匹配或比较白模与渲染。选中滑杆时，方向键移动分界线。另有[四组材质对照](index.zh-CN.html#passes)。
- 在[回放练习](index.zh-CN.html#practice)中选择反打或升挡，逐帧对照方向盘、横摆、挡位和声音。可[下载 12 秒练习](skills/replay-track-lap/assets/practice.mp4)或[查看 50 Hz 控制表](skills/replay-track-lap/assets/practice-signals.csv)。
- 在[单圈手册](skills/replay-track-lap/index.zh-CN.html)查看 Sonoma 的 33 段分镜与 39 张白模图。实际赛道案例用于讲解，随包练习使用虚构数据和几何。

## 选用哪套 Skill

已有车辆和赛道模型，可以直接从单圈回放开始。也可以分别制作车辆与赛道，统一单位、轴向、轮心和道路接触面后再合并。三套工具都能脱离 Codex 单独运行。

| Skill | 需要准备 | 能得到什么 |
| --- | --- | --- |
| [单圈回放](skills/replay-track-lap/README.zh-CN.md) · [指令](skills/replay-track-lap/SKILL.zh-CN.md) | 车载原片、遥测、带绑定的车模、道路表面 | 时钟映射、轨迹与误差报告、四轮接触、车身动画、前摄和多机位回放、合成音轨 |
| [车辆建模](skills/refine-blender-vehicle/README.zh-CN.md) · [指令](skills/refine-blender-vehicle/SKILL.zh-CN.md) | 多角度照片、尺寸、可用底模或自建网格 | 相机匹配、车身和装配精修、轮胎间隙检查、同机位材质对照 |
| [赛道建模](skills/build-blender-circuit/README.zh-CN.md) · [指令](skills/build-blender-circuit/SKILL.zh-CN.md) | 赛道布局和年份、前摄、照片，有条件可补航片和高程 | 道路断面、路肩与标线、环境和材质、沿圈审片工具 |

**实际项目要自备模型和有权使用的资料。** 单个前摄看不到的区域需要补充参考或人工估计。照片尺度、镜头标定、时钟和路面接触都要检查。反打信号可以定位待复核片段，单靠它无法确定真实侧滑角。

## 安装到 Codex

在解压后的仓库根目录运行。安装器使用 Python 3.10+ 标准库，默认输出计划，指定 `--apply` 才复制。遇到已有同名目录会停止。

```sh
python3 tools/install.py
python3 tools/install.py --apply
```

只安装一套或使用其他目录时，选用下面的命令。与上面的全量安装二选一。

```sh
python3 tools/install.py --only replay-track-lap --dest ~/.agents/skills --apply
```

手动安装可将 `skills/` 下面所需的完整子目录放到 `~/.agents/skills/` 或目标项目的 `.agents/skills/` 中。确认 `replay-track-lap/SKILL.md` 直接存在，保留同级的 `scripts/`、`assets/`、`references/`、`agents/` 和其他文件。默认指令是英文，中文翻译保存在 `SKILL.zh-CN.md` 中。打开新会话后可直接用中文调用。已有个人目录时只装一处。

> 请用 $replay-track-lap 检查我的前摄、圈速记录、车模和赛道。先核实有效圈、时钟和坐标。选两个弯做同机位白模，列出可测量的量、估计值和验证误差。等我确认后再做全圈和多机位。

> 请用 $refine-blender-vehicle 根据照片和尺寸核对现有车模。先检查轴距、车高、轮胎间隙和悬挂行程，保留原文件，在副本上精修。

> 请用 $build-blender-circuit 确认布局和铺装年份。选一个有代表性的弯，先对齐驾驶位机位、坡度和路肩断面，交付白模与着色对照。

## 在本机复做练习

### 只用 Python

在仓库根目录执行。首次安装依赖可能需要联网。练习运行时不下载素材。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/try_demo.py --out ../track-day-demo
```

Windows PowerShell 可用下面三行。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools\try_demo.py --out ..\track-day-demo
```

脚本检查车辆照片选取、相机拟合和光位，生成虚构弯道断面，再用合成前摄标点与模拟遥测复算 12 秒轨迹。打开 `lap/report.json` 查看未参与拟合的点位误差。`lap/frame_map.csv` 应有 288 行帧映射。`points.avi` 是标定点阵。系统缺 MJPG 编码器时可追加 `--no-video`。

### 加上 Blender

沿用上一步的 Python 环境。需要在命令行找得到 Blender，或将最后一个 `blender` 换成带引号的可执行文件绝对路径。

```sh
.venv/bin/python tools/try_demo.py --out ../track-day-3d --blender blender
```

- `corner/study.blend` 是独立的虚构弯道，另有同机位 `clay.png`、`color.png` 和断面检查报告。
- `lap/replay.blend` 是简化车辆、道路和接触测试段。`lap/front.blend` 与 `lap/director.blend` 共用这段动作，分别检查前摄和七段导演机位。
- `lap/audio/mix.wav` 是根据镜头听点合成的立体声音轨，`lap/lesson/` 有练习表与七段独立试听。动画和音频分开保存，按[导演与导出](skills/replay-track-lap/references/09-director.zh-CN.md)合成影片。

输出必须是仓库外的新路径。练习里的车辆检查、独立弯道和回放各有测试数据。三者不共享真实赛道坐标。真实工程如何交接，见[第一圈接入说明](docs/first-lap.zh-CN.md)。

## 文件与许可

- [维护和本地测试](CONTRIBUTING.zh-CN.md) · [发布 ZIP 与 GitHub Pages](docs/publishing.zh-CN.md) · [逐文件校验清单](MANIFEST.sha256)
- 原创代码、教程和通用练习采用 [MIT](LICENSE)。署名 **Tailai Lihe**。
- **案例图和两段同步短片单独授权**，仅随教程展示和分发。保留[作者、来源和第三方许可](NOTICE.zh-CN.md)。本项目不提供实际车辆或赛道的三维资产，也不分发原始车载视频、录音、整圈轨迹与真实遥测日志。
