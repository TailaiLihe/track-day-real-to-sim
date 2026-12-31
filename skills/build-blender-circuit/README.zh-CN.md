# Blender 赛道精细建模

[English](README.md)

**从一圈车载到能复查的三维赛道**　·　Tailai Lihe　·　简体中文　·　1.0

[离线图文手册](index.zh-CN.html)　[Skill 入口](SKILL.zh-CN.md)　[第一个弯](references/workshop.zh-CN.md)　[署名与图版](NOTICE.zh-CN.md)　[MIT](LICENSE)

![Sonoma 的 159 号 Supra 在赛道上，Blender 跟拍渲染](assets/case/sonoma-color.webp)

用 Laguna Seca、Sonoma Long 和 Thunderhill East Bypass 讲清楚怎么选布局、量道路、复原翻修后的地物，再用 159 号 GR Supra 检验轮胎接地、速度感和倒影。图为 Tailai Lihe 的 Blender 渲染，车辆原作署名与展示范围见[图版说明](NOTICE.zh-CN.md)。

## 选一条开始

- **先看效果。** 下载解压，双击 `index.zh-CN.html`。拖动白模和彩色图的分界线，在 Sonoma 黄肩和锥桶处调出前摄实拍。工具页有 12 项可勾选的补拍清单、照片像素计算器、锯齿和越线断面实验。调好两张断面图后可下载练习用的 JSON，用 Blender 把它们建出来。无需联网。托管网站若只显示 HTML 源码，请在本机打开。第 7、8、10、11 章有可切换分支的节点接线图，分别演示柏油、草叶、世界环境与银漆。也可直接读以下 Markdown 章节。
- **直接交给 Codex。** 按 [Skill 目录说明](https://developers.openai.com/codex/skills/)把完整的 `build-blender-circuit` 放进 `~/.agents/skills/` 或本项目的 `.agents/skills/`，只放一处。复制解压后的技能文件夹即可，不用另装单页 HTML。已使用 `$CODEX_HOME/skills/` 的环境可沿用现有位置。确保第一层有 `build-blender-circuit/SKILL.md`。新会话中用下面的请求。
- **独立练习。** 进技能根目录，用下方命令在新的 `work` 下试做虚构弯道。复制到自选工作目录时让命令中的脚本路径指向本包。没有专用 Blender 插件、车模或私有录像也能做。

```text
用 $build-blender-circuit 复建我这段翻修后的赛道。
先核对年份、布局、行驶方向和可用的底模，按车载标出还缺哪几张照片。
先做一个有坡度和路肩的代表弯，交实拍、白模、同光照修前修后和横断面。
保留原工程与摄像头，解释每个尺寸是测得的还是估计的。等我看完再扩到全圈。
```

```sh
python3 scripts/circuit.py demo --out-dir work/bend
python3 scripts/circuit.py check work/bend
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --source work/bend --out-dir work/bend-v1 --save
```

预期输出有 `clay.png`、`color.png`、`report.json` 和本地生成的 `study.blend`。如果没有 `blender` 命令，请换成可执行文件路径。只有可信的场景可用于工程检查。练习输出与真实工程分开保存。用[工程审计](references/audit.zh-CN.md)的第一条命令检查刚保存的场景。

| 白模，先数齿 | 彩色，复查漆块和白线 |
|---|---|
| ![虚构右弯的白模](assets/lab/corner-clay.webp) | ![同一虚构右弯的着色版](assets/lab/corner-color.webp) |

**只想先试审片**　从技能根目录运行 `python3 scripts/review_board.py --zh assets/review-demo.zh-CN.csv --out work/first-review.html`，用浏览器打开生成的页面。六个站位涵盖三条赛道。换成自己的图片请照[沿圈审片](references/review.zh-CN.md)操作。

## 按制作顺序查阅

| 阶段 | 做完应该能回答的问题 | 对应章节 |
|---|---|---|
| 01　查证据 | 走哪条分支，哪年重铺，远侧的牌有几像素 | [路线与公开底模](references/route.zh-CN.md) · [照片与车载](references/capture.zh-CN.md) |
| 02　定坐标 | 路缘能否回投航片，没有 GPS 时能否对齐画面 | [米制配准](references/registration.zh-CN.md) · [相机定位](references/pose.zh-CN.md) |
| 03　做白模 | 肩在白线哪侧，齿有多高，锥桶是否越线 | [练习工程](references/workshop.zh-CN.md) · [路肩与缓冲区](references/curbs.zh-CN.md) |
| 04　做环境 | 颗粒、胶痕、根部、山脊、看台和空气各缺什么 | [柏油](references/asphalt.zh-CN.md) · [山与草](references/landscape.zh-CN.md) · [建筑](references/buildings.zh-CN.md) · [天空与空气](references/air.zh-CN.md) |
| 05　拍一段 | 车漆反射到哪里，车胎贴地吗，多采样有用吗 | [车辆](references/vehicle.zh-CN.md) · [相机与成像](references/cycles.zh-CN.md) |
| 06　逐站复查 | 同一机位发生了什么，换台机器能否复现 | [审片板](references/review.zh-CN.md) · [工程审计](references/audit.zh-CN.md) · [交付与开源](references/release.zh-CN.md) |

## 工具依赖

Python 脚本以 3.10+ 为目标，主测 Python 3.11、Blender 5.2.1 LTS。本包选入两张车载截帧。原始照片、整段录像和 GPS 数据均留在私用工程。路径中含空格时请加引号，输出文件和文件夹换用未使用过的名字。

| 入口 | 用途 | 附加依赖 |
|---|---|---|
| [evidence.py](scripts/evidence.py) | 按显示时间取样、统计照片可用像素 | 数字预算无依赖，读照片用 Pillow，本地视频用 FFmpeg |
| [fit_grid.py](scripts/fit_grid.py) | 水平配准、误差、正反变换 | 标准库。真实地理投影另用 GIS |
| [solve_camera.py](scripts/solve_camera.py) | 已标定单帧相机的三维定位 | NumPy、OpenCV 4 |
| [circuit.py](scripts/circuit.py) | 按点号接断面、建路肩和检查底座 | 标准库 |
| [corner_lab.py](scripts/corner_lab.py) | 生成可编辑的短弯和 Cycles 对照 | Blender 内置 Python |
| [road_check.py](scripts/road_check.py) | 复算公开图版的亮粒比例 | NumPy、OpenCV |
| [review_board.py](scripts/review_board.py) | 自己做一圈实拍、白模、旧版、新版的对照页 | 标准库，浏览器查看 |
| [audit_scene.py](scripts/audit_scene.py) | 对比保存过的道路、相机和资源 | Blender 内置 Python |

可选图像依赖可在虚拟环境安装 `python3 -m pip install Pillow numpy opencv-python-headless`。已有可用 `cv2` 时无需重复安装。FFmpeg 由本机单独提供，可在 `--ffmpeg` 指定位置。脚本不上传资料。将 [shots](assets/templates/shots.zh-CN.csv)、[sources](assets/templates/sources.zh-CN.csv)、[stations](assets/templates/stations.zh-CN.csv)、[sections_by_id](assets/templates/sections_by_id.csv)、[renders](assets/templates/renders.zh-CN.csv)、[issues](assets/templates/issues.zh-CN.csv) 和 [review](assets/templates/review.zh-CN.csv) 模板复制到私用项目后再填。

## 维护与测试

维护者可另装 `python3 -m pip install Markdown==3.7 beautifulsoup4==4.12.3 Pillow`。按[发布清单](references/release.zh-CN.md)检查后，在干净的目录运行。第一条命令重建 `index.html` 与 `index.zh-CN.html`，同时用 `--zh` 生成中文单文件版。去掉 `--zh` 可生成英文单文件版。可选的独立单页和 ZIP 使用全新输出文件名。不要直接打包你个人常用的技能目录。

```sh
python3 -B tools/build_guide.py --zh --standalone ../build-blender-circuit.zh-CN.html
python3 -B -m unittest discover -s tests
python3 -B tools/pack.py check --standalone ../build-blender-circuit.zh-CN.html
python3 -B tools/pack.py zip ../build-blender-circuit.zip --standalone ../build-blender-circuit.zh-CN.html
```

## 许可范围

原创教程、脚本、界面、模板和虚构练习图采用 [MIT](LICENSE)。**48 张项目图及内嵌副本仅随本教程展示与分发**，使用时保留[署名与第三方资料说明](NOTICE.zh-CN.md)。本包含 2 张实拍截帧、46 张项目渲染和 7 张通用练习渲染。没有车辆或赛道模型。本文的参数、精度与车辆接触测试用于画面制作和动画检查，不替代测绘、道路设计或实地驾驶判断。
