# Blender 车辆精细建模

[English](README.md)

**Tailai Lihe** · 中文实操教程与 Codex Skill · 159 号 Toyota GR Supra

决定一块银漆像不像真的，有时只要先看它映到了什么。拉古纳塞卡第七秒，右灯下这块漆的反射线朝上 40.62°，曝光时只移动 1.65 像素。换到 Sonoma，同一块漆映到了路面，移动了 9.55 像素。该先换漆、调相机，还是修面？这套工作流把每个判断变成一次可检查的对照。

| 白模排演 · H1 F1853 | Cycles 底片 · 同帧 |
|---|---|
| ![白模，含环境占位](assets/case/laguna-clay.png) | ![银色 159 正面回拍](assets/case/laguna.png) |

*159 白模与渲染 © Tailai Lihe，仅随教程展示。[原底模与环境来源、完整署名](NOTICE.zh-CN.md)*

## 选一个入口

- **直接看图**。下载解压，双击 [index.zh-CN.html](index.zh-CN.html)，可以拖动分界线对照白模和成片，在自己的照片上量两点的像素距离，也能切换拆装状态、比较同机位的六个测区。代码托管网站若显示 HTML 源码，请下载到本地打开。
- **交给 Codex**。按 [Codex 技能目录说明](https://developers.openai.com/codex/skills/)将整个 `refine-blender-vehicle` 文件夹放到 `~/.agents/skills/`，只在本仓库使用可选 `.agents/skills/`。已有技能统一放在 `$CODEX_HOME/skills/` 或 `~/.codex/skills/` 的环境可沿用已有目录。只装一处，确保 [SKILL.md](SKILL.zh-CN.md) 直接位于 `refine-blender-vehicle/` 下。打开新会话试用下方请求，未显示时重启 Codex。
- **做实验**。没有车辆模型也能跑。先试照片表、两块独立的 Blender 试片或轮胎子帧检查。技能不需要专用 Blender 插件或 MCP 服务。

```text
用 $refine-blender-vehicle 检查我的车。先核对年款、改装阶段和底模授权。
我只要修机盖孔旁的折光，保留现有翼子板、文字和贴纸。
用一个独立角度复查，给我改前后、白模、光泽素面和成片对照。
```

## 七步实操

| 步骤 | 这一步要解决的问题 | 动手用的资料 |
|---|---|---|
| 01 [选底模与实拍](references/evidence.zh-CN.md) | 哪张原片真的能描边，什么时候找车主补拍 | [拍摄清单](assets/templates/shots.zh-CN.csv) · [来源与授权](assets/templates/sources.zh-CN.csv) · [照片表](references/photo-tool.zh-CN.md) |
| 02 [尺度与对机位](references/registration.zh-CN.md) | 如何把轮心、姿态与相机分开校正 | [相机拟合](references/camera-tool.zh-CN.md) · [机位表](assets/templates/cameras.zh-CN.csv) |
| 03 [修面与法线](references/surfaces.zh-CN.md) | 通风槽周围为什么像被捏皱 | [法线实验](references/normal-lab.zh-CN.md) · [同机位三图](references/passes-tool.zh-CN.md) |
| 04 [真实装配](references/assemblies.zh-CN.md) | 如何分辨切口、遮挡、薄膜和可拆件 | [网格审计](references/audit-tool.zh-CN.md) |
| 04b [轮胎与悬挂行程](references/suspension.zh-CN.md) | 压肩时，胎肩为什么吃掉轮眉金线 | [逐帧与子帧检查](scripts/check_sweep.py) |
| 05 [材质与节点](references/finishes.zh-CN.md) | 怎样让底层有颗粒、清漆仍能读出窗框 | [银漆实验](references/paint-tool.zh-CN.md) |
| 06 [灯光与渲染](references/rendering.zh-CN.md) | 同一台车，为什么换个机位就显得真实 | [反射探针](references/probe-tool.zh-CN.md) · [复算 18 个测区读数](references/light-tool.zh-CN.md) |
| 07 [验收与交付](references/delivery.zh-CN.md) | 怎样防止修一处、坏三处 | [单次改动记录](assets/templates/revision.zh-CN.md) |

## 从轮胎穿模学会查子帧

| 压肩时胎肩遮断金线 | 修正悬挂和车身响应后 |
|---|---|
| ![旧轨迹的右前轮](assets/case/jounce-before.webp) | ![同帧同机位复核](assets/case/jounce-after.webp) |

*Sonoma F1622 · 33 mm。159 案例 © Tailai Lihe，仅随教程展示。[完整来源](NOTICE.zh-CN.md)*

先看贴在轮眉上的金线，再看轮胎有没有离开路肩。参照[装配补充课](references/suspension.zh-CN.md)计算轮端刚度，识别重复外倾和错误行程。试件没有用到车辆模型，改动 `--substeps` 就能复现只查整数帧的漏检。图册第四章还可拖动对照、切换弹簧安装位并试算轮端刚度。

## 先试一块曲面

请在可写的练习副本里运行示例，别把个人项目和生成文件放进准备公开的副本。下列命令都从本文件所在目录运行。`blender` 代表本机 Blender 可执行文件，脚本在 Blender 5.2.1 LTS 后台实测。macOS 安装在应用程序目录时可将它替换为 `/Applications/Blender.app/Contents/MacOS/Blender`。示例里的输出目录名须尚未使用。

```sh
python3 scripts/photo_evidence.py assets/templates/observations.zh-CN.csv --part 翼端前后缘 --part 翼座两孔
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/normal_lab.py -- --out normal-study --save-lab
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/paint_lab.py -- --out paint-study --save-lab
```

第一条只读虚构示例表，Python 3.9+ 无其他依赖。后两条各自从空场景生成一块通用试片。去掉 `--save-lab` 只保留输出图片。两套试片均不含任何车辆数据。

| 孔边自动法线 | 恢复完整曲面的法线 |
|---|---|
| ![孔缘亮带扭曲](assets/lab/automatic.png) | ![同一几何恢复反光](assets/lab/restored.png) |

只有相机拟合和 16 位光位复算需要普通 Python 的 NumPy、OpenCV。已有 `cv2` 可直接用。需要隔离环境时，可用下面的命令。Windows 可将 `.venv/bin/python` 换成 `.venv\Scripts\python.exe`。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy opencv-python-headless
.venv/bin/python scripts/fit_camera.py assets/templates/anchors.csv --width 1600 --height 1000 --unit mm --sensor 36 --lens 35 50 70 --check-mm P01 P02 1440 1 --out camera.json
.venv/bin/python scripts/measure_light.py
```

照片表和标定架是两个独立的虚构样例。只有光位复算直接读取随包的三张 159 PNG。相机拟合输出矩阵以米计，不能套到另一张照片。对自己的工程，先阅读各脚本的约束并另存工作副本。

## 维护图册与安全打包

看图和安装技能无需构建。维护者可在新的解压副本里运行下列命令。修改章节后请从 Markdown 重新生成 `index.html` 和 `index.zh-CN.html`。此命令会覆盖两种语言的首页，源码在 `tools/guide.html.in`、`assets/guide/` 和各章 Markdown 中。单文件阅读版和 ZIP 都要求使用新文件名。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Markdown==3.7 beautifulsoup4==4.12.3 numpy opencv-python-headless
.venv/bin/python -B tools/check_examples.py
.venv/bin/python -B tools/build_guide.py
.venv/bin/python -B tools/build_guide.py --check
.venv/bin/python -B tools/release.py --check
.venv/bin/python -B tools/build_guide.py --zh --portable ../vehicle-guide.zh-CN.html
.venv/bin/python -B tools/release.py --zip ../refine-blender-vehicle.zip
```

- 以上用 Python 3.11 实测。运行 `.venv/bin/python -B tools/check_examples.py --blender blender` 还会在临时目录用 CPU 渲染两个试片，验证反射、网格保护和三图输出。可将末尾的 `blender` 换成可执行文件的完整路径。只想检查子帧穿模、严格模式和文件保护时，运行 `.venv/bin/python -B tools/check_examples.py --blender blender --sweep-only`，不触发渲染。
- 图册构建和打包只依赖 Markdown 和 Beautiful Soup。系统有 `cwebp` 时，单文件版会将 PNG 编成较小的阅读图。精确复算始终用 ZIP 中的 16 位原图。
- 打包只读取清单内的文件，并比对 `tools/images.sha256`、本地首页和许可。外部文件、缓存和新工程不会自动进入 ZIP。清单能发现图像变化，无法判断改动是否获准。替换图例时先人工检查版权、署名、画面和元数据，再更新清单与出处。发布前另查文本和模板有没有填入私人资料。

## 作者与许可

工作流来源为 **Tailai Lihe《Blender 车辆精细建模》**。代码、教程文字、模板和通用试片采用 [MIT](LICENSE)。分发副本或实质部分须保留版权和许可声明。159 案例图片只可随教程展示并署名，含网页内的副本。[署名、改动说明与案例图使用范围](NOTICE.zh-CN.md)列出了底模、环境与赛道来源。

基础模型 [Toyota GR Supra](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca) 由 Rtag63 / 3dmodels.cars 制作，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 改造车身、轮组、气动、内装、涂装及绑定。本包仅提供工作流和获准展示的二维案例。**不含 159 模型、工程、原始照片或可还原车辆的几何数据。**
