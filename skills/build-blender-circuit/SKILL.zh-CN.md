---
name: build-blender-circuit
description: "Reconstruct or refine a real race circuit in Blender and verify it against dated onboards, orthophotos, elevation, photographs and telemetry. Use for 赛道建模、Assetto Corsa 赛道参考、GPS 配准、车载对照、路肩几何、柏油与胶痕、山草建筑、车漆反射、白模、Cycles 写实渲染和分段验收. Includes a fictional corner lab and review tools. Use for the environment and vehicle contact, not lap-time prediction."
---

# 按实拍复建赛道

[English](SKILL.md)

在用户要求的年份和布局下，做一条能从驾驶位辨认、能承载车辆、能从相邻视角查证的赛道。优先给出工作文件与检查图。用户只需要研究方案或局部修正时，缩到对应步骤。以本文件所在目录为技能根，下面的链接和命令均相对此目录。输出放到用户项目的新版本文件夹。

## 选择起点

| 任务 | 先读 | 先给用户看的结果 |
|---|---|---|
| 只有赛道名、公开文件、视频或几张图 | [布局与底模](references/route.zh-CN.md) · [取证](references/capture.zh-CN.md) | 同期路线、分岔图、参考清单与缺口 |
| 有模型但位置或形状不对 | [米制配准](references/registration.zh-CN.md) · [单帧相机](references/pose.zh-CN.md) · [路肩](references/curbs.zh-CN.md) | 留出点误差、白模、横切和俯视 |
| 需要从零做出第一段 | [弯道实验](references/workshop.zh-CN.md) | 一个可复开的短弯、基准相机、两张检查图 |
| 画面像游戏 | [柏油](references/asphalt.zh-CN.md) · [地景](references/landscape.zh-CN.md) · [建筑](references/buildings.zh-CN.md) · [空气](references/air.zh-CN.md) | 最明显问题的同光照对照，优先近地和剪影 |
| 车、镜头、贴地、渲染 | [车辆](references/vehicle.zh-CN.md) · [相机与 Cycles](references/cycles.zh-CN.md) | 接触检查、反射与动态小样 |
| 交付、迭代、换机器 | [审片](references/review.zh-CN.md) · [复开检查](references/audit.zh-CN.md) | 可追溯的对照板、检查报告和复开说明 |

第一次只读与当前任务相关的章节。完整教学入口见 [图文手册](index.zh-CN.html)，开源范围见 [署名与许可](NOTICE.zh-CN.md)。

## 一次生产循环

1. **固定范围。** 查本地工程、用户修正和现有素材。写明赛道、年份、布局、方向、季节、目标镜位、交付清晰度和要保留的对象。任何已有成品、遥测、已验收相机和原片都保留。另存带版本号的副本，独立输出目录，修改前留检查基线。多会话并行时禁止共用可写的贴图、缓存或渲染路径。
2. **先查证据。** 如需外部资料且用户允许，查官方布局与翻修时间、作者的原始模型页、同期车载和高分照片。核对下载、修改、发布各自条款。旧模型可作参考，能修改时另存修订。来历不清的网格、整张航片、未经许可的图片和标识留在参考区。把来源和用途填入 [sources.csv](assets/templates/sources.zh-CN.csv)。用[补拍表](assets/templates/shots.zh-CN.csv)划掉已有证据。发现具体缺口时，再一次性向用户索取能解决问题的近照、原片或拍摄资料。等待期间继续可独立完成的部分。
3. **建立一圈索引。** 以显示时间戳取样，先每 2–3 秒一站，在坡顶、分岔、制动牌、桥、路肩首尾和岛尖加密。匹配原片、俯视地物、机位和里程，用 [stations.csv](assets/templates/stations.zh-CN.csv) 登记。保留相邻帧和另一圈作检查。无遥测时可用相机重建和地物匹配，标注误差与未观测区，别编造 GPS、挡位或圈速。
4. **锁定地理坐标。** 先统一投影与高程基准，再平移到局部米制东、北、上。记录平面和高度正逆变换、留出点、时间偏移和天线到镜头的外参。校验方向、单位、道路宽度、坡顶和变坡。网格接缝、计时线、车辆行驶轨迹分别保存。没有基准时保持本地相对坐标，写明缺口。
5. **做一个困难的代表弯。** 选有明显坡度、两类路肩和远景参照的路段。先实际建主路横断面、路缘、线宽、缓冲区与坡形，再建环境。白模用实拍相机、侧低机位与俯视三查。检验每一段的齿距、横坡、锥桶底座、墙内外、净空、轮胎与地面。先排除机位或时间误差再挪几何。错在一处时只修该段。
6. **逐层加材质。** 在目标构图估算每物体需要的纹素。底色、粗糙度、切线法线、高度和带置信度的磨耗分开。只把可重复出现且贴地的相对信号投回网格。给山区分前后坡、树高、土草和季节。检查玻璃退距、桥底、边缘接触阴影、太阳方向和车漆反射。保留可关掉的天气、镜头和颗粒层。
7. **比较再推广。** 保留同机位白模、旧版和新版。先对实拍查形状，用同一灯光、相机、分辨率、曝光、随机种子和降噪比较单项改动。再切目标天气，看另一弯和短动画。用 [issues.csv](assets/templates/issues.zh-CN.csv) 登记失败与修复。得到可重复的改进再复制到全圈或第二条赛道。复制检查方法，每条赛道的坡形、路肩、季相和贴花另取证。若用户要求先审一段，交到此处等待审定。
8. **复开交付。** 新进程读保存后的文件，检查道路、坐标、相机、缺图、驱动与外链。输出复查用低成本全圈板、少量全分辨率图、实际采样设置、版本差异和未证实清单。明确区分实拍、渲染、估算和演示。未跑过的项目不写成通过。需要公开时依 [发布清单](references/release.zh-CN.md) 单独整理，默认不附用户模型、原片、坐标、遥测或工程缓存。

## 随附工具

- `scripts/evidence.py` 整理本地车载的显示时间轴和取样图，估算照片像素预算。
- `scripts/fit_grid.py` 做平面相似变换和独立留出点检查。地理投影另做。
- `scripts/solve_camera.py` 利用已知内参和测量地标反求无遥测画面的机位。
- `scripts/circuit.py` 和 `scripts/corner_lab.py` 把局部米制断面表转为短弯，检验锥桶足迹，用 Blender 生成白模和材质图。
- `scripts/road_check.py` 复算同一块柏油的亮点占比与灰度分位数。
- `scripts/review_board.py` 制作仅含选定图片的离线审片页。
- `scripts/audit_scene.py` 在单独进程检查可信工程，无需覆盖原文件。

教学样例可在空工作区运行。用户目标是真实赛道时，使用实际站点、当期证据和对应机位。练习弯道、本页图例以及复核数据都不具备工程设计、驾驶安全或测绘认证用途。
