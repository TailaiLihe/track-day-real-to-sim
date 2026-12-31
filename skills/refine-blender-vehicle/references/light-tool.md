<!-- Copyright (c) 2026 Tailai Lihe | SPDX-License-Identifier: MIT -->
# Where does the car get brighter when the light moves?

[Chinese edition](light-tool.zh-CN.md)

Run [measure_light.py](../scripts/measure_light.py) from the skill root with Python 3, `numpy` and `opencv-python-headless`. Blender can stay closed. The script reads PNGs and prints CSV.

```sh
python3 scripts/measure_light.py
```

## Start with two comparisons

The three matched renders are [front-biased light](../assets/case/sun-front.png), [side light](../assets/case/sun-side.png) and [side light with local wear off](../assets/case/sun-clean.png). Values are the median display gray within each region, from 0–255.

*No. 159 tests © Tailai Lihe, for display with this tutorial only. [Sources and terms](../NOTICE.md)*

| Region | Left, top, right, bottom (px) | Front | Side | Side, wear off |
|---|---|---:|---:|---:|
| lip · stripe below badge | 827, 394, 883, 405 | 221.43028 | 152.56117 | 152.56712 |
| nose · upper nose | 865, 366, 900, 382 | 175.82809 | 147.03146 | 147.02914 |
| bumper · below lamp | 725, 409, 778, 419 | 194.05702 | 177.94055 | 177.93985 |
| door · recess | 436, 364, 456, 392 | 83.38496 | 138.23885 | 138.20879 |
| rim · wheel | 544, 397, 567, 472 | 62.07708 | 113.34167 | 113.33759 |
| winglet · splitter endplate | 582, 490, 597, 509 | 35.09960 | 70.50801 | 36.48608 |

Compare the first two readings. Side light drops the badge stripe by about 69 and lifts the door recess by 55. To preserve door form, check light direction before paint. Compare the last two. Turning off local wear drops the endplate by about 34. All other changes are below 0.04. For a bright endplate, check the wear mask first.

## Use your own tests

Lock camera, pose, exposure, color management and sampling. Vary one thing and pass images in comparison order. Choose the same surface patch in each original. Avoid silhouettes that include the background.

```sh
python3 scripts/measure_light.py before.png after.png \
  --roi door 436 364 456 392 --roi winglet 582 490 597 509
```

- Supply 16-bit-per-channel RGB PNGs without alpha. Default regions require 1280 × 720. Specifying `--roi` replaces all six defaults and allows another resolution. Match dimensions within a batch. The tool never registers or resizes inputs.
- After each `--roi` enter a unique name and four integers. Coordinates grow right and down from (0, 0). Include the upper left and exclude the lower right. The door example spans 20 × 28 pixels. Empty or out-of-bounds rectangles and invalid images stop the whole run.
- Divide each RGB channel by 257 without rounding. Compute `0.299 R + 0.587 G + 0.114 B` for each pixel, then take the region median. Channel values and successive sums use single precision. Five decimals support script checks. Consider render noise before interpreting tiny differences. The result cannot recover illuminance or paint reflectance.
