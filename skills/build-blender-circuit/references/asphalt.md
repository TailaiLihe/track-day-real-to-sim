# Where asphalt detail belongs

[Chinese edition](asphalt.zh-CN.md)

View the images at native size. In the first, fine bright flecks cover the road from near to far and break up dark tire marks. In the second you can follow an entire rubber arc and still see aggregate close up. Measure the difference before adjusting base color, reflections and wear independently.

| Laguna Seca · Old material | Same camera · Resurfaced look |
| --- | --- |
| ![Bright flecks cover the road and obscure rubber marks](../assets/case/asphalt-old.webp) | ![Local contrast remains in the dark aggregate and the rubber arc is continuous](../assets/case/asphalt-new.webp) |

## Repeat the measurement

Run the [asphalt checker](../scripts/road_check.py) from the skill root. It uses NumPy and OpenCV. If you already have `cv2`, run it directly. Otherwise install `numpy` and `opencv-python-headless` in a virtual environment. The first command reads the supplied examples. Substitute your own 8-bit display images in the second.

```sh
python3 scripts/road_check.py
python3 scripts/road_check.py old.png new.png --roi 219 123 1569 709
```

The region uses X, Y, width and height measured from the top left of the cropped image. The example covers [219, 1788) horizontally and [123, 832) vertically, totaling 1,112,421 pixels. Omit the region to use your entire image. Both images must have the same dimensions. The program preserves their size, registration and files.

The tool reads the full image in 8-bit grayscale and converts to floating point. It subtracts a Gaussian blur with standard deviation 2.1 pixels from the original gray values, then crops to the region. Count differences strictly greater than 8 levels, or 8/255 normalized. Count only positive differences and include neighbors outside the region during filtering. Also take the 10th, 50th and 90th percentiles of the original gray values.

| Same region | Bright pixels | Bright fraction | Original gray P10 / P50 / P90 |
| --- | ---: | ---: | --- |
| Old material | 278,040 | 24.994% | 52 / 74 / 104 |
| Resurfaced look | 30,886 | 2.776% | 41 / 53 / 62 |

Both are renders with changes to material and output processing. **2.776% describes this image alone.** A pure black plane scores 0% while losing every detail. For your test lock camera, lighting, exposure, color management, denoising and dimensions. Measure grain away from lines, shadow edges and lettering, then inspect a separate patch with repairs and rubber. Lower exposure also reduces the bright fraction. Check the median and percentile spread together.

## Build a first dry patch in Blender

1. **Establish scale.** In a metric scene unwrap UVs by road arc length and lateral distance. Follow a one-meter checker through straights, hairpins and the closing seam. Watch for sudden stretching. For these Laguna 2K aggregate maps multiply metric UVs by (0.242, 0.243) for repeats about every 4.1 m. Share coordinates across color, roughness and OpenGL normals. Give the driven line its own nonrepeating UVs.
2. **Isolate color.** Read ordinary diffuse images as sRGB. Set roughness, normals and control maps to Non-Color. Feed color through RGB to BW, Map Range and Color Ramp into Principled BSDF Base Color with Metallic at zero. The example maps scene-linear luminance 0.021–0.115 to 0–1 with clamped Smoother Step. Linear RGB ramp endpoints are (0.0241, 0.0214, 0.0172) and (0.0566, 0.0522, 0.0431). This preserves aggregate variation and lets lights generate bright reflections. Remeasure luminance for each new source.
3. **Vary reflections by material.** Remap roughness 0.35–0.944 to 0.732–0.879, add 0.022 on repairs and subtract 0.015 on tire paths. Clamp before Roughness. Control broad rubber and narrow streaks separately. Check whether grazing highlights narrow only in tire paths before restoring color.
4. **Follow the crown with normals.** Feed the normal texture into Normal Map in Tangent space with the matching UV. Map Camera Data → View Distance smoothly from 1–25 m to strength 0.182–0.027. Feed the result into Bump Normal and fine-grain height into Height. Start Distance at 0.000617 m and lower Strength with distance. Feed the result into BSDF Normal. Reverse a raking side light to verify that stones read as raised. This anti-flicker setup is shot-specific. Inspect the strength transition in motion.

**Locate the source of white specks.** If the diffuse color already contains them, compress the upper aggregate values. If they move with the sun, disconnect normals temporarily and fix roughness. Restore layers singly to identify the highlight. For specks that flicker only at distance, check texture filtering, normal strength and the finest noise. Later Laguna revisions kept 70% of the original micropore color contrast while retaining millimeter bump in lighting. Change one node per test and inspect several consecutive frames.

**Find the layer short of pixels.** From one road point, step one texel along U and V separately. Project both into the final frame. The largest singular value of the matrix formed by the two screen displacements estimates pixels per texel along the limiting axis. In a 4K Laguna onboard view the 2K aggregate median was about 0.61 pixels at 5–10 m optical depth, rising to 1.78 at 2–3 m. Replace visibly repetitive or soft close-up textures with closer scans. For an entire misplaced rubber arc, check line UVs and video registration first.

## Project rubber marks back onto the pavement

Sample the registered road by distance and lateral position, retaining crown and elevation. Use per-frame pose, intrinsics and distortion to project into the source and measure relative darkness at each spot over multiple frames. Use the corrected camera for undistorted footage. Exclude other cars, hood, white lines, windshield dirt and bridge shadows. Downweight distant areas, frame edges and exposure extremes.

Use a weighted mean of nearby neutral asphalt as the reference for relative darkness. Give each frame confidence w between 0 and 1. Per cell compute effective count `(Σw)² / Σ(w²)`, total weight and variation between frames. Skip all-zero weights. Laguna counted coverage at three or more effective observations and total weight above 0.8, trusting variable cells less. Projecting 2,832 frames onto 56,960 × 384 cells gave only about 57% coverage. Fill gaps with base material and reviewed hand-drawn lines. Mix darkness into base color by confidence and save support separately for review. Avoid baking full-frame color onto the road.

**Verify in reverse.** Hide the recording, connect just the darkness layer to emission and view the apex from another camera. Two brake streaks should continue along the same asphalt. If one mark splits into parallel ghosts, inspect camera timing and lateral offsets. A black patch under a bridge may be a projected shadow mistaken for rubber. Disconnect emission and restore normal shading after the check.

## Connect fine grain and long rubber streaks at Thunderhill T4

| E017 · Earlier version in matching light | E017 · V03c |
| --- | --- |
| ![Blue and white kerb beyond the line and a broad repair before the turn](../assets/case/surface-weather.webp) | ![Tire marks fan out along the line and wear continues across blue and white paint joints](../assets/case/surface-final.webp) |

Follow the left white line toward the crest. The new foreground has longitudinal marks of varying darkness that spread into the bend. The large repair boundary stays legible. Grass slopes also changed. Cover the grass and compare the same patch of road.

- **Large-scale registration.** Pack the lap into 16 strips in an 8192² atlas, each 512 pixels wide with a 6-pixel guard on all sides. Extend sampling by original distance into the guards. Inspect every endpoint and the closing seam. R stores 21 repairs, G rubber and drags, B joint filler. Preview each independently. Estimate likely wear from the smoothed line, braking and lateral load. Use footage to correct width and darkness.
- **Local relief.** The V03c 2K grain repeats every 1.94 m in world coordinates. Apply a small slowly varying offset to the sampling position and keep the repair atlas fixed. This horizontal projection uses OpenGL red and green normal channels for `d = 0.83 × (R−0.5, G−0.5, 0)`. Remove the component along the unit road normal N to obtain `d − N·dot(N,d)`. Add that to N and normalize. Choose either this construction or the tangent setup above. Chain three Bump layers for grain, debris and joint filler with distances of 1.70, 1.39 and 4.60 mm and strengths 0.438, 0.198 and 0.400 respectively. These affect shading only.
- **Paint boundaries.** Use the white line's lateral coordinate to vary the sprayed edge and reveal asphalt where worn. On blue and white kerbs use continuous arc length to carry tire rubber across paint blocks and expose concrete where chipped. Repeated stains at the start of each block suggest wear UVs reset at every color change. Model [kerb elevation](curbs.md) in geometry.
