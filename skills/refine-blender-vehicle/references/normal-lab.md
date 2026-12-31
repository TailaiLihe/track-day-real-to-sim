<!-- Copyright (c) 2026 Tailai Lihe | SPDX-License-Identifier: MIT -->

# Why does a reflection bend around a hole?

[Chinese edition](normal-lab.zh-CN.md)

Look directly above and below the opening. Both pictures share the same mesh, camera, material and lights. The scripted coupon deliberately uses a broad ring of quads around the opening to make the difference easy to see.

**Automatic normals.** Removing neighbors on one side leaves only the outer faces to estimate a smooth normal. Both highlights squeeze toward the cut as if the panel had a pressed crease around it.

![Automatic normals bend and broaden both reflection bands at the rim](../assets/lab/automatic.png)

**Restored parent normals.** Both highlights follow the panel. A blue gap returns between the bands and the opening. The wall still has its own reflection and the rim retains a hard edge.

![Restored outer corner normals let highlights travel smoothly past the opening](../assets/lab/restored.png)

## Try it

Run from the skill root. Give `--out` an unused directory. Tested with Blender 5.2.1 LTS and four Cycles CPU threads.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/normal_lab.py -- --out ./normal-study --save-lab
```

Open `normal-study/normal-lab.blend`, select the sample and switch between `01 Automatic` and `02 Restored` in the mesh selector at the top of **Object Data Properties**. Press F12 for each. Omit `--save-lab` for just two PNGs. The script refuses loaded projects and existing output directories.

## Change only the exterior

The coupon comes from `z = −0.36x² − 0.86y²`. The script normalizes `(0.72x, 1.72y, 1)` and assigns it to each exterior corner. At a shared rim vertex the skin and wall have independent face corners. In `normals_split_custom_set` the script supplies zero vectors for wall corners so Blender retains automatic normals there.

The script checks vertices, edges, faces and hard edges. In this run maximum exterior normal deviation from the parent fell from 2.470° to 0.031°. All 768 wall corner normals stayed unchanged.

For other models, compare silhouette and sections to the pre-cut backup first. **If the section is dented, repair geometry first.** Once shape is right, sample the uncut parent only for the outer panel. Exclude walls, bevels and designed creases.
