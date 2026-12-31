# Sources, credits and use of case images

[Chinese edition](NOTICE.zh-CN.md)

Workflow, writing, original scripts, interface and case production © 2026 **Tailai Lihe**. Version 1.0.

## Credit for tutorial display

> Tailai Lihe, *Build a Race Circuit in Blender* · build-blender-circuit. Circuit reconstruction, No. 159 Supra case, onboard stills and renders © Tailai Lihe. Case plates may be displayed and distributed only with the tutorial. Base car by Rtag63 / 3dmodels.cars, CC BY 4.0. Scene and geographic sources, licenses and changes are listed on this page.

## Two licensing scopes

- **Code, tutorial and general exercises.** Original skill instructions, scripts, writing, web interface, table templates and fictional corner illustrations in `assets/lab/` are released under [MIT](LICENSE). Retain Tailai Lihe's copyright and the complete license notice in all copies or substantial portions.
- **Case plates.** The 48 images in `assets/case/` and copies embedded in the README, illustrated guide, standalone edition and other documentation are excluded from that MIT grant. Permission covers display within this tutorial and distribution with it for that purpose only. Credit **Tailai Lihe** beside the images or on a clearly accessible attribution page. Retain the relevant sources, modification notes and links below. Independent republication, extraction for other projects, asset packs and other uses require separate permission.
- These image conditions apply only to new contributions that Tailai Lihe has the right to license. Third-party works, data, trademarks and event marks retain their own rights and licenses. This notice leaves rights already granted by others intact and implies no endorsement by any brand, event or circuit.
- This release covers methods and tools. It excludes vehicle and track models, original onboards, full photos, race telemetry, real routes or control points, extracted game assets, texture packs, point clouds, HDRIs and project caches. The demo builds an independent fictional corner locally. Check each source before releasing your own project.

## Case image index

Filenames omit `.webp`. Only `yellow-ref` and `cones-ref` are recorded onboard frames. The remaining 46 images are 2D renders from several Blender project stages, including review clay, surface close-ups, orthographic and high-angle views. Some are cropped or scaled proportionally. Old errors and temporary placements serve teaching purposes. These images provide neither current survey data nor driving instructions.

| Files | Project and stage | What to inspect |
|---|---|---|
| `laguna-clay`, `laguna-color` | Laguna, 159 H1, F1853 | Matched front tracking view and shadows under tires |
| `hood-clay`, `hood-color` | Laguna, 159 H3, F1986 | Hood relative to the crest |
| `contact-clay`, `contact-color` | Laguna, 159 H4, F2048 | Tire and kerb from above |
| `sonoma-clay`, `sonoma-color` | Sonoma, 159 A, F40 | Front three-quarter chase and silver reflections |
| `sun-front`, `sun-side`, `sun-clean` | Sonoma, 159 F28, V25 | Move the light, then disable wear |
| `air-old`, `air-new` | Sonoma, 159 E, F234, V32 and V33 | Scattering and buildings both change. See the separate cone set |
| `yellow-ref`, `yellow-old`, `yellow-new`, `yellow-low` | Sonoma T5, onboard F7907, before, after and low angle | Yellow kerb, road-edge datum and white line |
| `cones-ref`, `cones-old`, `cones-new` | Sonoma T11, onboard F9478 and two layouts | Cone corridor and bases crossing a line |
| `track-clay`, `track-old`, `track-new` | Sonoma SO17 | Clay, early sun and Photo v08 |
| `hill-old`, `hill-new`, `island-old`, `island-new` | Sonoma SO06, SO40 | Hills and right-side island revisions |
| `pit-old`, `pit-new`, `stand-old`, `stand-new` | Sonoma SO03, SO39 | Eaves, stands, slopes and trees |
| `teeth-laguna`, `teeth-sonoma`, `line-taper` | Laguna T8A, Sonoma T10, Laguna T11 | Count teeth from low down and inspect the white taper |
| `asphalt-old`, `asphalt-new` | Laguna camera 16, top 132 px cropped | Lossless WebP for repeating the region measurement |
| `fork-wide`, `fork`, `crest`, `roadside` | Thunderhill East A02, E018, E020, E052 | Fork, crest and under-bridge detail |
| `ridge-before`, `ridge-after` | Thunderhill E037, V03 and V03b | Shallow swale identified in aerial imagery |
| `ridge-grey`, `ridge-sun` | Thunderhill E037, V03c | Overcast and sun on identical terrain |
| `grass-old`, `grass-new` | Thunderhill E009, V03b and V03c | Regrowth and exposed soil |
| `surface-weather`, `surface-final` | Thunderhill E017 | Ground change in identical light |

The five images `corner-clay`, `corner-color`, `tooth`, `multi` and `wide` in `assets/lab/` come from formulas in [corner_lab.py](scripts/corner_lab.py) and [circuit.py](scripts/circuit.py). They use no case models, private route data or external textures.

## Third-party sources and project changes

- **Vehicle.** The base [Toyota GR Supra](https://sketchfab.com/3d-models/toyota-gr-supra-86f609515557438e93bd3c6145ef99ca) lists [Rtag63](https://sketchfab.com/Rtag63) as original author and [3dmodels.cars](https://sketchfab.com/3dcarsmodels) on the work page, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project modified body, wheels, interior, aerodynamic parts, livery and rig and produced the shots and renders. This package does not sublicense the base model.
- **Circuits.** References include Bernd Schmidt's [Laguna Seca 0.6](https://www.overtake.gg/downloads/laguna-seca.10675/). The original and applicable adapted portions retain [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Local changes included registration, height adjustment, segment replacement, reshading and rebuilt markings. The original credits also name NightEye, Black Wagtail, heavyweight1413, Lilski, Mothers, Linolafett, Snoopy, Nyowa225, Nobby76, Rigel and agf81, among others. See [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) for relevant agf81 materials. The tutorial explains the method with independently made road and kerb studies. Sonoma compared candidate layouts from rt_sonoma v1.1. Thunderhill compared branches of Thunderhill Raceway Park 0.91. No third-party models, materials, maps, cameras or sign files are supplied.
- **Geography.** Early Laguna positioning for No. 159 used © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Elevation and point clouds came from [USGS 3DEP](https://www.usgs.gov/3d-elevation-program), aerial photographs from [USDA NAIP](https://www.usgs.gov/media/images/tnmcorps-naip-imagery-layer). Processing included projection, sampling, classification, smoothing and manual correction. Some distant and seasonal references used [Sentinel-2 L2A](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html). Contains modified Copernicus Sentinel data 2025, 2026. [Data use terms](https://documentation.dataspace.copernicus.eu/FAQ.html).
- **Light, vegetation and PBR.** [Poly Haven CC0 assets](https://polyhaven.com/license) included [Sunflowers Pure Sky](https://polyhaven.com/a/sunflowers_puresky), [Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), overcast environments, asphalt, concrete, bare soil, trees and shrubs. The project modified shader nodes, plant distribution, color and lighting.
- **Further reading.** See the Blender manual for [Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html), [Normal Map](https://docs.blender.org/manual/en/5.2/render/shader_nodes/displacement/normal_map.html), [color management](https://docs.blender.org/manual/en/4.5/render/color_management.html) and [motion blur](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/motion_blur.html). Research on site features also used the [official Thunderhill map](https://www.thunderhill.com/track-info/track-maps), [bridge photo](https://competitionmotorsport.com/blogs/news/competition-motorsport-allies-with-thunderhill-raceway-park) and [paddock photo](https://www.speedsf.com/blog/2019/7/28/speedsf-challenge-may-31-2019-round5thunderhill5mile). Consult the original pages for external references.

Positions, frame numbers and values come from Tailai Lihe's production and review records. Original projects stay local. Reproducible items include the bend and cone exercises, planar registration, photo pixel budget and asphalt highlight counts. Other numbers describe methods and conditions. This package cannot be used to independently rerun the entire original circuit.
