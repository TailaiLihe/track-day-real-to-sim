# Layer hills and ground the grass

[Chinese edition](landscape.zh-CN.md)

Shrink the view to phone width. If ridges still read as smooth waves, check crests, saddles, gaps and canopies first. For issues visible only at full size inspect blade normals, texture density and contact shadows. Two passes can save an expensive round of subdivision with little visible return.

| Sonoma SO06 · Early | SO06 · Updated terrain and light |
|---|---|
| ![Uniform pale slope on the right and a soft transition into the near hill](../assets/case/hill-old.webp) | ![New tree clusters, occlusion, breaks in slope and shadows on the near hill](../assets/case/hill-new.webp) |

## Align the silhouette first

1. Pick three driver stations before the crest, on it and down the other side. Add a distant side view of the ridge. Align the horizon and fixed bridge columns. Lock focal length, roll and camera height. Render silhouettes of terrain alone, terrain with trees and the complete environment. Use the same rectified reference if the windshield distorts the view.
2. At matching columns sample the ridge y coordinate in each image. Mask the hood, light poles, stands and clouds. Mark shoulders, notches and high points. Record errors in pixels and fractions of image height. If the whole frame tilts, check the camera. Hide trees where large canopies distort the contour. If the far valley opens too early over a crest, measure near-slope height and grade before touching the distant peaks.
3. Build the first ring from the original DEM. Preserve breaklines for drainage channels, terrace edges, cuts and ditches on near hills. Join road and terrain with a shared edge or constrained transition. Fix pavement and drainage boundaries first and fit the outer slope separately. Flag low-confidence gaps under bridges, trees or sparse ground returns. Fill from adjoining sections and label them. Global smoothing can erase the most important grade breaks.
4. Use coarser elevation for rings two and three. Unify horizontal grid and vertical datum, then sample the inner edge of each outer ring onto the adjacent boundary. Stitch vertex by vertex or interpolate in a narrow constrained band. Check upward normals, backlit gaps, duplicate-face flicker and discontinuous shadows. For missing distant hills check camera Clip End, viewport clipping and fog depth. Reduce far geometry by screen error where its visual contribution is small. Preserve contours and breaks in ridges.

Sonoma joined 1,314 boundary points of a 1 m near terrain to a far mesh at about one arcsecond, extending roughly 33 km with a 35 km far clip. Of 72 views, 51 gained more than 2 px of hill silhouette at 1080p. This establishes visibility only. The main peaks in SO06 and SO63 were already inside the near mesh. Recheck foreground slope and tree groups there.

## Use aerials for position and seasonal photos for color

| Thunderhill E037 · Original surface | Same light · Near and middle aerial variation |
|---|---|
| ![Original ridge with a gentle slope behind the red roadside post](../assets/case/ridge-before.webp) | ![Shallow channel behind the red post and tonal detail on the distant left slope](../assets/case/ridge-after.webp) |

The change is subtle. Enlarge the area above and left of the red post, the vanishing road and the area behind the left building. This layer cannot correct ridge height.

- **Prepare the rasters.** In one projection crop visible color, near-infrared, slope, aspect and drainage lines. Retain tile boundaries, valid pixels, date and pixel spacing. Use nearest-neighbor sampling for classes and suitable continuous interpolation for elevation and color. Mask invalid data separately. Share sampling borders at joins. Identify display color versus measured values before choosing color space. Treat classes, weights and heights as Non-Color.
- **Choose scale by task.** Thunderhill used [near terrain and point clouds](https://usgs-lidar-public.s3.amazonaws.com/CA_NorthCoastRanges_1_B23/ept.json) with regional elevation for three landscape rings reaching about 27–49 km. An 8192² near-to-middle control map sampled at 0.6 m retained channels, exposed soil and shrub positions from [local NAIP aerials](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/ca_m_3912230_sw_10_060_20240712). Summer tones can bias November scenes. Choose two [Sentinel-2 L2A](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html) dates bracketing capture. Mask cloud, cloud shadow and invalid pixels, then estimate broad regrowth from relative red and near-infrared differences. Use same-day onboard footage to adjust local color. Coarse vegetation data cannot locate individual blades.
- **Separate position and color.** Project UVs by geographic bounds and use land zones to control material mixing. Blend vegetation and dry soil first, then add rock and compacted strips. Check assumptions such as moisture at the foot of slopes and greater growth in shade against photos. Correct low-frequency color and exclude old tree shadows, cloud shadows and vehicles. Laguna dry grass uses ochre, gray soil and a little olive. Sonoma favors yellow-green. Keep landforms stable when changing season.
- **Implement in Blender.** In Geometry Nodes read geographic UVs with Named Attribute and use them as Image Texture coordinates. Feed a weight channel into Map Range clamped to 0–1. Break up boundaries with two low-frequency noises based on local Position, keeping shifts below recognizable feature errors. Store the weight on sufficiently dense terrain points with Store Named Attribute. Branch to Distribute Points on Faces density and the retained ground mesh. Read the same float with an Attribute node in the surface shader. Material nodes do not automatically write back to geometry. Multiply by masks for distance to road, verge, stand bases and water. Use fixed seeds to keep roots in place.

## What to inspect in trees and grass

### Set tree height before shaping crowns

Subtract ground elevation from the canopy surface in the same datum. At Sonoma we inspected the 96.5th percentile of height difference over a 9×9 neighborhood on a 0.6 m grid. Cross-check with near-infrared and side views and remove isolated spikes and light poles. Two SO63 shrub clumps previously drawn as 11 m trees had point-cloud support for only about 3.18 m and 2.6 m. Locate trees correctly before changing crown spread, first branch height, gaps and density.

Cast downward from above each candidate base. Once the ray meets the intended terrain, embed roots in the soil. Exclude roads, stands, roofs and walls. Trunks stay nearly vertical on slopes while crowns can lean with light and wind. Use near trees with real branches, gaps and backlighting. For distant groups use lightweight meshes or cards with angle variants and shadows. Check that whole clusters do not turn toward the camera at cuts. Preserve tree-line silhouettes, gaps, dark understory and reflections in paint.

### Inspect roots, blades and soil separately near the camera

| Sonoma T7 · Smooth island | Added soil variation, blade height and worn edges |
|---|---|
| ![Bright right island with little variation in turf or soil](../assets/case/island-old.webp) | ![Mottled grass roots, worn soil and raised kerb on the right island](../assets/case/island-new.webp) |

1. **Make the ground work first.** Start with low turf and a few patches of bare soil, drainage and tire marks. Try blending 5–12% toward gray of equal luminance. One Sonoma pass mixed 10.5% into just four grass materials. HSV saturation in the SO17 region dropped from 43.62% to 38.95% with road and sky unchanged. If the entire image fades, check that the operation precedes soil mixing.
2. **Cluster the blades.** Start from small tufts with root weights. Use three to five rows of edges per blade, a short root, slight bend and tapered tip. Drive height, density, regrowth and seed heads with independent fields. Use visible folds and veins in ground close-ups and transition to base color at distance. Abrupt per-frame culling flickers. Allow a margin for camera motion and account for grass visible in reflections or casting shadows from off screen.
3. **Check backlighting for dark dots.** Project blade centers into a 1080p test and compare approximate display luma `0.213R + 0.715G + 0.072B` with the local 5×5 median. Use points offset a few pixels as controls. Across 535 samples from SO08 and SO15, the initial version had 94 points more than 25 levels darker than the background, 90 on backlit faces. This spot check retained possible occlusions but identified the shader branch to inspect first.
4. **Separate transmission and reflection normals.** Mix Geometry Normal with world up, normalize and connect only to Principled Normal. Feed leaf color to a Translucent BSDF and retain the original normal there. Mix the branches with Mix Shader, starting near 0.25 translucency. Rotate the sun to either side. A first try at 0.319 translucency and 0.48 up blend reduced bright dots from 27 to 0 but raised dark dots from 94 to 98. A better mix used 0.266 translucency and 0.715 up blend with lower specular and adjusted ground and blade colors, leaving 15 dark and 2 bright dots. That version also used weak emission compensation of 0.043. Disable it first in new scenes to avoid glowing shadows. Keep failed comparisons alongside successful ones.

| Thunderhill T2 · Before regrowth | Seasonal grass and two earth tracks |
|---|---|
| ![Sparse original turf along the left edge of the road](../assets/case/grass-old.webp) | ![Flattened low grass exposes darker soil along tire tracks](../assets/case/grass-new.webp) |

From 835 Thunderhill onboard frames we used 27,884 of 42,293 candidate locations for relative greenness estimates. Evaluate each side separately. For windshield glare, leading cars or invalid areas fall back to neighboring sections and seasonal remote sensing. Another 18 frames located the two T2 tracks. Flattening about 96,000 blades exposed the soil. Simply tinting grass brown leaves tall blades visible from low angles. Review the same stretch low along the road and render one backlit and one overcast frame.
