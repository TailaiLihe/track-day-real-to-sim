# 来源、署名与案例图使用范围

[English](NOTICE.md)

工作流、文字、脚本与案例制作 © 2026 **Tailai Lihe**。版本 1.1。

## 署名可直接复制

> 工作流来源为 Tailai Lihe《Blender 车辆精细建模》 · refine-blender-vehicle。
>
> 159 号 GR Supra 白模与渲染 © Tailai Lihe，仅随本教程展示。基础模型 [Toyota GR Supra](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca) 由 [Rtag63](https://sketchfab.com/Rtag63) / [3dmodels.cars](https://sketchfab.com/3dcarsmodels) 制作，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目修改车身、轮组、气动件、涂装、内装与绑定，并制作动画和渲染。环境素材来自 [Poly Haven](https://polyhaven.com/license)（CC0）。拉古纳塞卡与 Sonoma 路网 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)（[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)），地形来自 [USGS 3DEP](https://www.sciencebase.gov/catalog/item/60d16fc1d34e86b938ac0e49)。Sonoma 包含 USDA NAIP 参考和处理过的卫星数据。Contains modified Copernicus Sentinel data (2026).

## 两类许可

- **代码和教程**。本包原创技能说明、代码、文字、网页界面、表格模板及 `assets/lab/` 通用实验插图按 [MIT](LICENSE) 发布。分发副本或实质部分时须保留 Tailai Lihe 的版权声明和完整许可声明。引用本工作流请注明上述来源。需要纯 MIT 素材时可只取这些内容，换用自己的车辆图例。
- **159 案例图**。`assets/case/` 的全部图片及其在网页、文档或单文件版中的副本均不在上述 MIT 授权内。仅许可随本教程展示和为此随教程一并分发。展示时须在图旁或清晰可达的署名页标明 **Tailai Lihe**，保留本页相关来源、改动说明与链接。未另行授权拆图使用、独立转载、另作素材包或其他用途。要将图用于独立项目，请先另获许可。
- 案例图的展示条件针对 Tailai Lihe 有权许可的新增创作。第三方原有作品、资料、商标和标识仍依各自权利及许可。本包不限制原作者已给出的权利，也不代表品牌或原作者背书。
- 此处没有车辆模型、车辆几何、工程压缩包、扫描、车主原照、第三方照片或 HDRI 文件。运行教学实验可在自己的电脑上生成独立的测试件。通用脚本没有 159 的建模数据。

## 图版索引

以下文件均为 159 项目在 Blender 中制作的二维画面。不同批次展示当时的状态，适合学习判断过程。早期图中个别尺寸和零件已在后续修订。

| 文件名，不含扩展名 | 制作记录 | 可作什么判断 |
|---|---|---|
| `laguna-clay`、`laguna` | Laguna Seca，H1，F1853 | 同镜位白模排演与彩色底片，分辨率和环境细节不同 |
| `sonoma` | Sonoma，A，F40 | 同一块银漆换了机位和环境 |
| `jounce-before`、`jounce-after` | Sonoma · F1622 · 33 mm，旧轨迹与修正试算 | 同一车身相对机位，检查压肩时轮眉、百叶与轮胎的遮挡 |
| `sun-front`、`sun-side`、`sun-clean` | Sonoma V25，F28 | 太阳和配套阴影变化，随后关闭局部磨耗 |
| `hood-crease`、`hood-survey`、`hood-before`、`hood-after` | 机盖双槽 V3 → V4 | 同一区域的素面与编织材质 |
| `arch-before`、`arch-clay`、`arch-weave` | 前翼子板，16 号检查位 | 旧轮廓、内凹平台、贴膜 |
| `ride-before`、`ride-after` | C1 与 J2 侧视 | 轮组和车高阶段不同 |
| `brake-clay`、`brake-off`、`brake-on` | 拆轮 E2，F958 | 白模、裸盘帽、加 10 mm 垫片 |
| `floor-before`、`floor-after` | U01 与 U02，B10 | 底盘隔热件补全 |
| `tower-dressed`、`tower-open` | 机舱 V7 | 同机位盖板装上与移开，两张均为渲染 |
| `steering-on`、`steering-off`、`seat`、`cargo` | 159 座舱复核，V10.2 | 快拆盘、桶椅与拆空尾箱 |

## 参考与复核

- **基础模型**的原始 GLB 在作者字段记录 Rtag63，许可为 CC BY 4.0。作品页现显示 3dmodels.cars。本页保留两种署名，指向同一件作品。获取底模时请自行打开[原作品页](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca)复查当次条款、作者与下载状态。案例没有转授模型。
- **环境**用到 Poly Haven 的 [Sunflowers Pure Sky](https://polyhaven.com/a/sunflowers_puresky)、[Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) 及部分地面纹理，按其 [CC0 说明](https://polyhaven.com/license)。拉古纳塞卡按 [OSM 道路示例](https://www.openstreetmap.org/way/1315957503) 对齐平面，采样和平滑 [USGS 地形](https://www.sciencebase.gov/catalog/item/60d16fc1d34e86b938ac0e49)。此处仅展示画面，不含地理数据库。
- **Sonoma 压肩图**使用 Tailai Lihe 的 Sonoma Long 场景及修订的动画。地理资料包括 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)（[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)）、[USGS 3DEP](https://www.usgs.gov/3d-elevation-program)、[USDA NAIP](https://www.fsa.usda.gov/Internet/FSA_File/naip_info_sheet_2015.pdf#page=1) 及经处理的 Copernicus 数据。Contains modified Copernicus Sentinel data (2026). 仅提供静态二维图，不含地理数据、遥测、录音或场景。悬挂结构参考 [Toyota](https://newsroom.toyota.eu/2020-toyota-gr-supra-20-dpl/)，杠杆比参考 [HKS](https://www.hks-power.co.jp/en/product_db/hipermax/db/31743)，换算见[行程示例](references/suspension.zh-CN.md)。
- **外部照片仅作观察**。机舱整装视图可查 [Hagerty](https://www.hagerty.com/media/new-car-reviews/review-2021-toyota-supra-3-0-and-2-0/) 与 [The Autopian](https://www.theautopian.com/the-2023-manual-toyota-gr-supra-is-now-the-car-it-shouldve-been/)，另可比较 [原装空滤盒拆件](https://www.supramkv.com/threads/fs-oem-air-intake-box-filter-heat-shield.30220/) 和 [Forge 撑杆产品图](https://www.forgemotorsport.com/Toyota_Supra_A90_Mk5_Strut_Braces--product--1984.html)。手动挡、自动挡和改件可能有差异，取用可比的局部。
- **数值出处**为 Tailai Lihe 的 159 项目，含 H1 与 Sonoma A 成片镜头的参数回读、V25 光位复算、局部网格检测与拟合记录。每章注明使用的帧、条件及局限。未公开的三维工程不随教程分发。F28 的全部 18 个像区读数可用随附 [脚本](scripts/measure_light.py) 直接复算。虚构的标定架、照片表和通用试片用于教学。
- **许可正文**见 [MIT 本地副本](LICENSE) 和 [OSI 的 MIT 文本](https://opensource.org/license/mit)。新项目宜另存一份[素材来源表](assets/templates/sources.zh-CN.csv)，逐项核对授权与署名后再发布。
