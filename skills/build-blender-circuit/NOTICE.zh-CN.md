# 来源、署名与案例图使用范围

[English](NOTICE.md)

工作流、文字、原创脚本、界面与案例制作 © 2026 **Tailai Lihe**。版本 1.0。

## 随教程展示时的署名

> Tailai Lihe《Blender 赛道精细建模》 · build-blender-circuit。赛道复建、159 号 Supra 案例、车载与渲染图 © Tailai Lihe。案例图仅随教程展示和分发。车辆底模由 Rtag63 / 3dmodels.cars 提供，CC BY 4.0。场景和地理资料的作者、许可及修改说明见本页。

## 两类许可

- **代码、教程与通用实验**。原创技能说明、脚本、文字、网页界面、表格模板和 `assets/lab/` 的虚构弯道插图按 [MIT](LICENSE) 发布。分发副本或实质部分时须保留 Tailai Lihe 的版权及完整许可声明。
- **案例图**。`assets/case/` 中 48 张图片及其在 README、图文手册、单文件版和其他文档中的副本不在上述 MIT 授权内。仅许可随本教程展示，以及为此随教程一并分发。展示时在图旁或清晰可达的署名页注明 **Tailai Lihe**，保留本页相关来源、改动说明与链接。未另行授权独立转载、拆图用于其他项目、另作素材包或其他用途。需要独立使用时请另获许可。
- 以上图片条件只适用于 Tailai Lihe 有权许可的新增创作。第三方作品、数据、商标和活动标识继续适用各自权利和许可。本说明不限制其他权利人已授予的权利，也不代表任何品牌、赛事或赛道为本教程背书。
- 公开的是方法与工具。包中没有车辆或赛道模型、原始车载、完整原照、比赛遥测、真实路线或控制点文件、提取的游戏资产、贴图包、点云、HDRI 或工程缓存。演示脚本在读者本地生成独立的虚构弯道。另行发布自己的项目时请逐项核对来源。

## 案例图索引

文件名省略 `.webp`。只有 `yellow-ref`、`cones-ref` 是车载实拍截帧。其余 46 张是 Blender 项目不同阶段的二维渲染，含审查用白模、表面特写和正交或高位机位。部分画面裁切或等比缩小，图中旧版错误与临时布置均有教学用途。不要将图版当成当日驾驶指引或现状测绘图。

| 文件 | 项目与阶段 | 适合观察 |
|---|---|---|
| `laguna-clay`、`laguna-color` | Laguna，159 H1，F1853 | 同机位迎面跟拍、轮下投影 |
| `hood-clay`、`hood-color` | Laguna，159 H3，F1986 | 机盖和坡顶的相对位置 |
| `contact-clay`、`contact-color` | Laguna，159 H4，F2048 | 高位看车轮与路肩 |
| `sonoma-clay`、`sonoma-color` | Sonoma，159 A，F40 | 侧前方追拍、银漆反射 |
| `sun-front`、`sun-side`、`sun-clean` | Sonoma，159 F28，V25 | 改光位后再关磨耗 |
| `air-old`、`air-new` | Sonoma，159 E，F234，V32 与 V33 | 散射和建筑同有变化。锥桶看另组 |
| `yellow-ref`、`yellow-old`、`yellow-new`、`yellow-low` | Sonoma T5，前摄 F7907、修改前后和低视角 | 黄肩、路缘基准与白线关系 |
| `cones-ref`、`cones-old`、`cones-new` | Sonoma T11，前摄 F9478 和两次布置 | 锥桶通道与底座越线 |
| `track-clay`、`track-old`、`track-new` | Sonoma SO17 | 白模、早期晴天与 Photo v08 |
| `hill-old`、`hill-new`、`island-old`、`island-new` | Sonoma SO06、SO40 | 丘陵与右岛的整体迭代 |
| `pit-old`、`pit-new`、`stand-old`、`stand-new` | Sonoma SO03、SO39 | 房檐、看台、山坡和树 |
| `teeth-laguna`、`teeth-sonoma`、`line-taper` | Laguna T8A、Sonoma T10、Laguna T11 | 低角度数齿、白带收尖 |
| `asphalt-old`、`asphalt-new` | Laguna 16 号机位，裁去上缘 132 px | 无损 WebP，能复算测区 |
| `fork-wide`、`fork`、`crest`、`roadside` | Thunderhill East A02、E018、E020、E052 | 岔路、坡顶、桥下细节 |
| `ridge-before`、`ridge-after` | Thunderhill E037，V03 与 V03b | 航片帮助辨别浅沟 |
| `ridge-grey`、`ridge-sun` | Thunderhill E037，V03c | 同一地形的阴晴试光 |
| `grass-old`、`grass-new` | Thunderhill E009，V03b 与 V03c | 返青与土痕 |
| `surface-weather`、`surface-final` | Thunderhill E017 | 同一光照条件下换地面 |

`assets/lab/` 的 `corner-clay`、`corner-color`、`tooth`、`multi`、`wide` 五图用本包 [corner_lab.py](scripts/corner_lab.py) 与 [circuit.py](scripts/circuit.py) 从公式生成。未使用案例模型、私有路线数据或外来贴图。

## 第三方资料与项目改动

- **车辆**。基础作品 [Toyota GR Supra](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca) 的原始作者字段为 [Rtag63](https://sketchfab.com/Rtag63)，作品页名为 [3dmodels.cars](https://sketchfab.com/3dcarsmodels)，许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。项目调整车身、车轮、内饰、空气动力学部件、涂装与绑定，制作镜头和渲染。这里没有转授底模。
- **赛道**。参考资料包括 Bernd Schmidt 的 [Laguna Seca 0.6](https://www.overtake.gg/downloads/laguna-seca.10675/)，原作及其适用改编部分沿用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本地工程做过配准、高程调整、分段替换、重新着色和标线重建。原说明另列 NightEye、Black Wagtail、heavyweight1413、Lilski、Mothers、Linolafett、Snoopy、Nyowa225、Nobby76、Rigel、agf81 等贡献，agf81 相关资料另见 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)。本教程以自行制作的路面和路肩局部解释方法。Sonoma 项目比对过 rt_sonoma v1.1 的候选布局，Thunderhill 项目比对过 Thunderhill Raceway Park 0.91 的分支。没有随教程提供这些第三方模型或其中的材质、地图、相机和标识文件。
- **地理**。159 早期 Laguna 位置参考 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。数字高程及点云来自 [USGS 3DEP](https://www.usgs.gov/3d-elevation-program)，航片来自 [USDA NAIP](https://www.usgs.gov/media/images/tnmcorps-naip-imagery-layer)。资料经过投影、采样、分类、平滑和手动校正。部分远景与季相使用 [Sentinel-2 L2A](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html)。Contains modified Copernicus Sentinel data 2025, 2026. [数据使用说明](https://documentation.dataspace.copernicus.eu/FAQ.html)。
- **光照、植被与 PBR 参考**。采用 [Poly Haven 的 CC0 素材](https://polyhaven.com/license)，包括 [Sunflowers Pure Sky](https://polyhaven.com/a/sunflowers_puresky)、[Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)、阴天环境、柏油、混凝土、裸土、树木和灌木。对材质节点、植株分布、颜色和照明作了修改。
- **学习材料**。可核对 Blender 手册中的 [Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html)、[Normal Map](https://docs.blender.org/manual/en/5.2/render/shader_nodes/displacement/normal_map.html)、[色彩管理](https://docs.blender.org/manual/en/4.5/render/color_management.html)和[运动模糊](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/motion_blur.html)。项目地物取证还参考了 [Thunderhill 官方图](https://www.thunderhill.com/track-info/track-maps)、[现场天桥照片](https://competitionmotorsport.com/blogs/news/competition-motorsport-allies-with-thunderhill-raceway-park)与[围场照片](https://www.speedsf.com/blog/2019/7/28/speedsf-challenge-may-31-2019-round5thunderhill5mile)。外部资料请到各自的原始页面查看。

文中位置、帧号与数值来自 Tailai Lihe 的项目制作与复核记录。原始工程保留在本地。能够在公开包独立复算的项目包括弯道和锥桶实验、平面配准演示、照片像素预算以及柏油图的亮点统计。其余数字用于说明方法和条件，不应声称已经从本包独立重跑整条赛道。
