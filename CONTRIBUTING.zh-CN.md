# 参与维护

[English](CONTRIBUTING.md) · [项目说明](README.zh-CN.md) · [发布步骤](docs/publishing.zh-CN.md) · [署名要求](NOTICE.zh-CN.md)

欢迎补充数据源适配、可复算的实验和勘误。修改前先用随包的虚构练习复现。提交问题时注明系统、Python 和 Blender 版本、最短复现命令、预期结果与实际差异。要展示异常，请尽量使用能重现同一现象的虚构输入。

不要提交私有工程、真实行驶日志、个人路径、访问配置、未经许可的原图或模型。如果新增教学图，请先记录作者、来源、许可、改动和预期展示范围。不要改变现有案例图的许可。新贡献的原创代码和教程沿用 [MIT](LICENSE)。

## 本地验证

从根目录开始，建议使用 Python 3.11 的独立环境。安装依赖后用该环境的 `python`。`requirements-dev.txt` 还包括构建文档与检查视频帧时间的依赖。已有 OpenCV 环境可沿用自己的 `cv2`，不要同时装多个发行版。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python tools/release.py
python tools/build_demo_data.py --check
python tools/try_demo.py --out ../test-python
python tools/try_demo.py --out ../test-blender --blender blender
```

最后一行是含 Blender 的完整检查，运行时间较长。可把最后一个参数换成可执行文件路径。输出目录须在仓库外、此前不存在。若只能运行前几项，请在提交时注明跳过的部分。Windows 可从 PowerShell 直接运行 `.\.venv\Scripts\python.exe`。

在对应 Skill 目录执行更小的检查。

| 目录 | 命令 | 内容 |
| --- | --- | --- |
| `skills/build-blender-circuit` | `python -B -m unittest discover -s tests -v` 和 `python -B tools/pack.py check` | 路面、相机、审片与分发边界。视频测试依赖 FFmpeg，缺少依赖会跳过 |
| `skills/refine-blender-vehicle` | `python -B tools/check_examples.py --blender blender` 和 `python -B tools/release.py --check` | 相机、反射、网格保护与子帧干涉，使用临时工程 |
| `skills/replay-track-lap` | `python -B scripts/check.py` | 虚构遥测、视觉时钟和留出点隔离。提供已生成的练习目录参数可检查混音 |
| 仓库根目录 | `python -B -m unittest discover -s tests -v` | 安装预览、同名拒绝、篡改检测、练习时间轴与内嵌源码 |

## 改手册或练习

以各目录下的 Markdown、网页模板和脚本为源。不要只编辑手册中生成出来的 HTML。根据改动选择对应的重建命令。

```sh
python -B skills/replay-track-lap/scripts/build_guide.py
python -B skills/refine-blender-vehicle/tools/build_guide.py
python -B skills/build-blender-circuit/tools/build_guide.py
python -B tools/build_demo_data.py
python -B tools/build_gallery.py
python -B tools/build_docs.py
```

修改根目录或 docs 中的说明后，执行最后一条命令更新两种语言的文档与原有英文入口，可用 `--check` 比对。

如果改过回放脚本，网页里下载的练习 ZIP 也需要重建。若更改帧率、动作或相机计划，请同步更新影片、练习表、分轨、图注、首页事件帧和测试。先对比控制点数值、事件帧、音轨时长和峰值。不同版本的浮点计算和视频编码不保证逐字节一致。

双语测试会核对章节层级、插图路径、网页锚点、机位时序、声音事件和 CSV 字段。英文使用原路径，中文在扩展名前加 `.zh-CN`。代码读取的标识符和文件名保持一致。每套 Skill 的默认 `SKILL.md` 和 `agents/openai.yaml` 使用英文，中文文件放在同一目录，因此安装时每套只会注册一次。

## 维护镜头图集

编辑 [`web/shots.json`](web/shots.json) 的机位、焦距与中英文图注，然后运行 `python -B tools/build_gallery.py` 和 `python -B tools/build_docs.py`。两条命令都支持 `--check`。生成器只替换中英文首页的 `gallery:start` 和 `gallery:end` 注释之间的内容，并重建中英文 Markdown 图集与旧入口。首页和 README 的精选段落与数量需要一并核对。

一条记录表示一条赛道的一个时刻。`ls` 与 `so` 代表两条赛道，四位帧号从 1 开始。每条记录用一张 `-real.webp` 前摄图，搭配一对 `-front-clay.webp`、`-front-render.webp` 或一对 `-rig-clay.webp`、`-rig-render.webp`。同一时刻最多各一对。机位组可选 `front`、`air`、`chase`、`pan`、`close`、`head`。先核对实拍时钟和虚拟镜头的帧号，再确认白模与渲染使用同一机位。保留图像比例和画面中的差异，不要把模拟画面标成实拍。

公开展示的静帧单独放在 `web/stills/`。去除位置等元数据，逐张检查隐私与许可，维护 [署名](NOTICE.zh-CN.md) 和清单。禁止把输入录像、日志和模型复制到此目录。

两段同步对照使用 `web/motion/vp.mp4` 和 `web/motion/carousel.mp4`。它们是授权的教学合成片。不要用单路原片覆盖。每段只有一路 H.264 图像，1920 × 720，24 fps，共 168 帧，时长 7 秒，无音轨和位置元数据。画面内各格宽 640、高 320。上排实拍、白模和渲染的左上角坐标依次是 (0, 40)、(640, 40)、(1280, 40)。下排车外白模与渲染的起点分别是 (640, 400) 和 (1280, 400)。网页播放器 `web/sync.js` 以同一帧为源截取三格。切换角度不应改变实拍和帧号。修改剪辑时同步核对起始帧、切点、暂停点、目录中的来源页、影片白名单和测试。推荐装好开发依赖后运行仓库测试，逐帧解码两段合成片。

分别打开根目录的 `index.html` 和 `index.zh-CN.html`，在窄屏和桌面宽度测试赛道与机位筛选、双机位切换、大图、拉帘、原有四组对照、短片播放、五个事件、提示词复制、导航和三个子手册。断网或禁用 JavaScript 后，所有对照图仍应可见。

## 文件清单

`MANIFEST.sha256` 是发布边界。每行由 SHA-256、小写十六进制摘要后的两个空格和相对路径组成，清单不列自身。提交前请把清单和已审查的文件一并更新。

1. 先读源文件改动和生成文件差异，核对图像来源、元数据、隐私与嵌入资源。
2. 对新文件先明确审查，再手工把它的摘要和相对路径加入清单。路径使用正斜杠。删除文件时同步删除对应行。确认没有无关的暂存文件。
3. 从根目录运行 `python tools/release.py --refresh`，仅更新已列入的文件。再运行 `python tools/release.py`。不要把计算新摘要代替内容审查。
4. 如果改动了车辆或赛道图例，还要按各自的 [车辆说明](skills/refine-blender-vehicle/README.zh-CN.md)或[赛道说明](skills/build-blender-circuit/README.zh-CN.md)核对各自的资源清单。

欢迎在提交中写明复现方法、执行过的检查和剩余限制。
