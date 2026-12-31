# Sky, natural light and atmospheric perspective

[Chinese edition](air.zh-CN.md)

Choose a crest with near pavement, buildings in the middle distance and layered hills. Lock lens, camera and ground material. Render overcast and clear views. Cover the sky and identify the weather from post shadows, grass slopes and distant contrast. If only the sky turns blue, check whether it contributes to lighting and reflections.

| Thunderhill T9 · E037 overcast | Same crest in sun |
| --- | --- |
| ![Asphalt, reflective posts and distant hills under overcast light](../assets/case/ridge-grey.webp) | ![Cumulus sky, short shadow on the right, backlit buildings on the left and layers in the distant hills](../assets/case/ridge-sun.webp) |

Both are renders. The overcast version follows the recorded day. The sunny version is an alternate shoot. Values below reproduce this experiment. Recalibrate with a gray sphere, mirror sphere and vertical pole after changing environment, solar elevation or color management.

## Separate direct light, fill and reflections

Thunderhill V03c uses the 4K [Poly Haven Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) HDR environment for sun. Build two World branches sharing the same direction coordinates. Rotate the direction 0.71 radians about Z before Environment Texture. This rotates the **sampling direction**. Determine the sun's azimuth separately.

1. **Isolate the Sun.** Set a vertical pole on level ground to read direction and altitude from its shadow. Scene X is east, Y north and Z up. The sun as seen from the ground is about 165° clockwise from grid north and 47.7° above the horizon. Aim the Sun's local +Z toward it. Light travels along local −Z. Use Strength 6.44 and Angle 0.018 radians, about 1.03°. Confirm that the shadow points away and inspect softness at tree-shadow edges.
2. **Add fill.** Clamp each scene-linear HDR channel to a maximum of 6, then multiply by (1.008, 0.983, 0.964) componentwise. This limits the bright solar disc on the lighting branch. Set World Background strength to 0.948, AgX with Medium High Contrast and base exposure −0.432 EV. Disable the Sun and inspect the environment alone. For a second hard shadow, suppress or remove the direct spot in the map. Alternatively, use the original HDRI for direct light and disable the added Sun.
3. **Route the sky to the camera and reflections.** The other branch generates visible blue sky and clouds. In Light Path weight camera rays at 1 and glossy rays at 0.416. Sum and clamp to 0–1 for a Mix from fill to visible sky. The camera sees full clouds while paint and glass pick up part of the cloud pattern. If the bright sky and the primary mirror-ball highlight sit on opposite sides, align their directions first.

## Connect clouds to the landscape

Use deeper blue at the zenith and lighten toward the horizon. This scene takes the linear ratio `R / max(B, 0.001)` from the environment and subtracts a clear-sky baseline that varies with elevation and sun alignment. Map the residual to 0–1 for a cloud mask. Preserve green-channel variation for cloud volume. Warm the sunward side slightly and cool the back. The base mix is capped at 0.582. Open the mask gradually as the unit ray's vertical component rises from 0.057 to 0.251 to avoid a white wall above the ridge. This red-blue ratio depends on the map. Resample for a sunset.

To reconstruct the base cloud layer, clamp z, the up component of the world-space unit ray, to 0–1. Let μ be the dot product between that ray and the unit vector toward the sun. In the formulas M is a linear Map Range with Clamp enabled, and mix interpolates by weight. This simplified version omits thinning local cloud bands.

```text
M(x,a,b) = clamp((x−a)/(b−a), 0, 1)
clear_sky = (0.014,0.074,0.234) + (0.054,0.203,0.526) × exp(−3.94z)
          + (0.537,0.714,0.916) × exp(−13.2z)
          + (0.088,0.138,0.192) × M(μ,−0.22,0.978)²
          + (2.93,2.71,2.57) × clamp(μ,0,1)^31
base = 0.309 + 0.445 × exp(−6.85z) + 0.05 × M(μ,0.12,0.96)
width = mix(0.295, 0.48, M(z,0.03,0.31))
raw = (R / max(B,0.001) − base) / width
alpha = 0.582 × M(raw,0.025,1.14) × M(z,0.057,0.251)
value = 0.157 + 3.95 × min(G,2.4)^0.903
cloud = value × mix((0.864,0.973,1.134), (1.031,1.019,0.986), M(μ,−0.62,0.937))
sky = mix(clear_sky, cloud, alpha)
```

For cloud shadows add a transparent filter plane above the venue. Here local Z is about 1044 m. Enable only shadow-ray visibility, disabling camera, diffuse, glossy and transmission. Use the direction from venue origin to the sample point on the plane with the same environment and rotation. By cloud coverage mix Transparent BSDF color from white to (0.549, 0.570, 0.639) and fade the edges. Toggle the plane to inspect road and canopy shadows. Cloud patches should stay independent of camera motion. This is an artistic height estimate without measured cloud-base data.

## When the car and garage feel disconnected

| Sonoma shot E · Frame 234 V32 | Same frame V33 |
| --- | --- |
| ![The old tail looks washed out while the distant garage stays solid](../assets/case/air-old.webp) | ![Garage and hills recede in layers with visible depth to the window frames on the left](../assets/case/air-new.webp) |

The early Mist pass saturated at 171 m. To preserve the skyline, a path multiplier fell to 0.42 over 135–171 m. This left distant buildings less affected by haze than the nearer car. V33 applied one distance curve to vehicle, ground and buildings. It also added glazing, frames and recessed shadows. This early local shot cannot establish the current circuit layout.

Enable Mist with Start 0, Depth 560 m and Linear Falloff. Multiply the pass by 560 to recover distance d. Build the following compositing weights with Math and Map Range nodes. Mix the original scene toward sun-dependent air color by weight w.

```text
x = max(0, min(d, 560) − 6.4)
p = min(x, 186) + 115 × (1 − exp(−max(0, x − 186) / 115))
u = clamp((p − 11.1) / (38.61 − 11.1), 0, 1)
g = u³ × (u × (6u − 15) + 10)
w = 1 − exp(−0.00088 × p × (0.065 + 0.935 × g))
```

| Camera ray hit | Distance | Old scatter weight | New scatter weight |
| --- | --- | --- | --- |
| Near asphalt | 24.91 m | 0.45% | 0.30% |
| Railing | 101.18 m | 11.93% | 8.00% |
| Tail | 129.30 m | 15.18% | 10.25% |
| Garage | 225.83 m | 8.85% | 17.24% |
| Far slope | 464.96 m | 8.06% | 22.54% |

These are pre-composite weights. They cannot be read directly from output brightness. Checking 5601 samples at 0.1 m steps over 0–560 m showed no depth inversions on the new curve. For kilometer-scale landscapes set depth and falloff to the actual visible range and inspect sky, fine fencing and car edges separately. Add spatial density variation for local fog or low clouds. Case plates by Tailai Lihe. See [credits and scope](../NOTICE.md).
