# Track Day Real to SIM · 来源与使用范围

[English](NOTICE.md)

© 2026 **Tailai Lihe**。原创 Skill 指令、脚本、说明文字、网站、通用模板及虚构练习按 [MIT](LICENSE) 发布。分发相关副本或实质部分时保留版权与完整许可声明。

本项目由 CyberBrain 赞助。`web/` 中的黑白两版 [CyberBrain 官方标志](https://pages.cyberbrain.us/design-policy#brand) 均保留原样，用于赞助署名。项目的 MIT 许可不涵盖这两款标志。

## 图像与声音

| 部分 | 本包内容 | 使用范围 |
| --- | --- | --- |
| [车辆手册的署名](skills/refine-blender-vehicle/NOTICE.zh-CN.md) | `skills/refine-blender-vehicle/assets/case/` 内 28 张图，另有通用实验图 | 159 案例图随教程展示与分发，通用实验按 MIT |
| [赛道手册的署名](skills/build-blender-circuit/NOTICE.zh-CN.md) | `skills/build-blender-circuit/assets/case/` 内 48 张图，含两张车载截帧与 46 张渲染 | 案例图随教程展示与分发，虚构弯道实验按 MIT |
| [单圈回放的署名](skills/replay-track-lap/NOTICE.zh-CN.md) | `skills/replay-track-lap/assets/stills/` 内 39 张白模图 | 仅随教程展示与分发 |
| [两条赛道的镜头图集](docs/gallery.zh-CN.md) | `web/stills/` 下 66 张 WebP，18 张车载实拍、24 张白模预演、24 张渲染 | 作者新增创作仅随教程展示和分发，第三方原有许可照常适用 |
| [Laguna Seca](web/motion/vp.mp4) 和 [Sonoma](web/motion/carousel.mp4) 的同步短片 | 两段 7 秒的五画面合成，实拍为裁切缩小的前摄片段，其余为白模和着色渲染，无音轨 | 同镜头图集，保留下方作者与第三方署名 |
| 通用练习 | 12 秒短片、首帧、练习控制表、合成分轨、虚构试片和实验图 | 本项目原创部分采用 MIT |

各手册的案例图、网站及 README 的同图和两段同步短片单独授权。请保留图旁或清晰可达的 **Tailai Lihe** 署名、每套手册的来源页、改动说明及第三方许可链接。将案例图或同步短片从教程中单独取用、用于其他项目或另做素材包需要另行获得授权。以上条件仅涉及作者有权许可的新增创作，第三方原有权利保持不变。

159 号车使用的基础作品为 [Toyota GR Supra](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca)，作者 [Rtag63](https://sketchfab.com/Rtag63) / [3dmodels.cars](https://sketchfab.com/3dcarsmodels)，许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。项目调整车身、轮组、外观套件、内饰、材质和绑定，制作了教学动画与渲染。赛道参考、地理数据、第三方作者及各自的修改说明见上表三份完整来源页。Contains modified Copernicus Sentinel data (2025, 2026).

12 秒练习短片和七段试听由虚构练习生成。项目内没有可提取的实车原声、真实车辆及赛道工程、完整实车日志或原始视频。商标、涂装和活动标志的权利仍属相关权利人。

## 镜头图集和同步短片的制作与署名

[中文图集](docs/gallery.zh-CN.md)和[英文图集](docs/gallery.md)共用同一套图片，首页和 README 也引用这套文件。两条赛道的车载录像及案例制作 © 2026 **Tailai Lihe**。`ls` 表示 Laguna Seca，`so` 表示 Sonoma。文件名中的四位数字为 24 fps 回放帧号，`real` 为实际前摄静帧，`front` 和 `rig` 分别对应虚拟前摄和车外机位。`clay` 使用简化几何和预演材质，保留部分路缘颜色，`render` 来自 Blender Cycles。部分白模使用原机位重新预演。静帧经等比缩放或转码，网页排列时可能裁切上下边缘，点开原图可查看完整构图。车辆动作、遮挡和镜头位置包含推断。

两段同步短片各 168 帧，24 fps。Laguna Seca 使用 F1014–F1181，Sonoma 使用 F0913–F1080。上排左侧为同一圈内时刻最近的实拍帧，中间与右侧分别是前摄白模和渲染。下排对应车外机位。实际录像和两幅模拟前摄居中裁至 2∶1，五个画面各 640 × 320，添加了机位标签、帧号与署名，只编码画面。网页在同一视频帧上选择前摄或车外区域显示。

Laguna Seca 场景参考了 Bernd Schmidt 的 [Laguna Seca 0.6](https://www.overtake.gg/downloads/laguna-seca.10675/)。部分建筑、桥梁、护栏、轮胎墙与材质经过配准、移动、形状调整或重新着色。相应原作和适用的改编部分沿用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。保留[原作署名说明](docs/laguna-credits.txt)。地理参考包括 [Probe Sim](https://github.com/hartmanc/probe_sim/tree/main/public/tracks/laguna_seca)、USGS 3DEP、USDA NAIP、© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 和 Copernicus Sentinel。部分环境素材来自 [Poly Haven](https://polyhaven.com/license)，使用 CC0。其他作者、许可和改动见[赛道手册来源页](skills/build-blender-circuit/NOTICE.zh-CN.md)。

Case images and the two silent comparison videos © 2026 Tailai Lihe. The onboard stills and the upper-left panels in the videos are cropped or scaled from onboard recordings. The clay previews and Cycles renders use reconstructed poses and cameras. The author's original contributions to these images and videos are distributed for use with the tutorials. Existing third-party terms remain in force, including CC BY 4.0 for the vehicle source and CC BY-NC-SA 4.0 for applicable adapted elements of Bernd Schmidt's Laguna Seca v0.6. Keep the credits, source links and change descriptions above.
