# 06 · One timeline, nine independent stems

[Chinese edition](06-audio.zh-CN.md)

The goal is to hear the lift, downshift, kerb strike, steering correction and return to power in order with your eyes closed. Cut a straight and a corner first. Mute and solo each layer against slow-motion footage. The final mix uses only synthesized effects. The example reads no onboard audio and needs no sample library.

## Identify events in a recording and synthesize fresh audio

If the original recording is available, use it privately to verify timing. Convert audio time to lap seconds as in Chapter 02. Run a short-time Fourier transform on a mono copy. Start with a 40 ms Hann window and a 10 ms hop, or 1920 and 480 samples at 48 kHz. Check whether time stamps refer to the window center or its left edge. Keep an uncompressed analysis copy. Automatic gain and noise reduction can erase transients.

1. Plot engine orders on the spectrogram. Allow a guard band around each order and widen it for rapid RPM changes or uncertain delays. Treat narrow bands that track RPM as likely powertrain sounds. Estimate the steady broadband floor on a nearby straight.
2. Inspect the residual for low-frequency impacts, rapid spectral changes, broadband friction in the mids and highs, and narrow squeals. Flag outliers using a local median and median absolute deviation (MAD) per band. Keep full windows before and after each threshold crossing. Inspect the spectrogram first, then the other channels and video. Log conflicting evidence.
3. Match event windows with a tolerance that accounts for the video frame period, sensor sample period, clock residual and uncertainty in the window center. Check that wheel contact on a kerb, vertical G and a cabin rattle coincide. If a peak sweeps with RPM under braking, rule out a downshift first. Tag passing cars separately.
4. Use a negative control at similar speed and RPM without the target action. Mic clipping, camera mounts, wind and cabin resonance all produce false positives. Spectral masks often leak other sounds into an isolated track. Keep those recordings out of a fully synthetic mix.

Log `start,end,channel,evidence,conflict,confidence,design_only,review`. For example, the car was moving under brake pressure with no audible squeal, so an added brake cue gets `design_only=1`. Set brake lights, braking load and squeal independently.

## Hear the layers in a single maneuver

Open the [stem listening lab](../index.html#earLab). Each excerpt comes from the public exercise's 48 kHz stems and has 8 ms fades at both ends. Solo playback uses the fixed multiplier on the page. Switch to the mix to hear the same window at the relative levels in the video. Each waveform shows the absolute peaks of both channels in 200 bins, normalized to its own peak. Compare the unamplified dBFS readings at the top right or measure the original WAVs for absolute levels.

| Exercise time | Solo first | Check the picture |
|---|---|---|
| 4.04 s | brake | Look up brake pressure while the tail lamps are lit. Verify the light and sound gates separately. |
| 6.52 s | tire | The driver corrects right while yaw is still left. Distinguish the peak from the full possible-slip window. |
| 7.00–7.80 s | body, kerb_FL, kerb_RL | Compare the same interval. The front left enters at 7.18 s and the rear left at 7.28 s. Body impacts follow their own envelope. |
| 8.40 s | engine | Listen for the shift from third to fourth in the overhead shot. Watch RPM fall and the gear change. |
| 9.44 s | kerb_FL, raised section | Listen for a short thump as the front tire drops off the crest. Compare duration and level with the earlier serrated section, both at 4× gain. |

To reproduce this lesson, follow Chapter 09 to copy `cut_listener.csv` to `listener.csv` and rerun `sound.py`. From the package root run `python scripts/lesson.py trial trial/lesson`. Use a new `trial/lesson/` directory. Compare `ear/` and `practice-signals.csv` with the public assets. This script is for the fictional exercise only. Keep real session files out of public directories.

## How the shared code works

`python scripts/sound.py work` reads replay.json, motion.csv and contacts.csv. Exterior shots can include listener.csv. With final boundary T, N=round(T·Fs) and sample n at n/Fs, the interval is [0,T). Interpolate continuous values linearly and generate envelopes from the original switch times. Keep the controls at their native rate before rendering at 24 fps. The example fixes the noise seed and synthesizes the full sequence offline. When processing long sessions in blocks, carry phase, filter states, noise generator state, window tails and unfinished front and rear contact events across blocks.

| Output | Inputs | Check |
|---|---|---|
| engine | rpm, cylinders, gas, gear | Pitch movement, torque cut during shifts and RPM after engagement |
| brake | brake, squeal_on/off, speed | Onset, release tail and low-speed attenuation |
| tire | tire, ay, speed | Can you tell mild scrub from a strong correction? |
| body | az_high | Cabin impacts and vibration, including seams away from kerbs |
| road | speed | Continuous wind and road bed through each shift |
| kerb_FL, FR, RL, RR | Surface, distance and tooth pitch at each wheel | Correct side, staggered axles and silence on flat paint |

### Engine and shifts

For an even-firing four-stroke, start at the mean firing frequency `f = rpm × cylinders / 120`. A six-cylinder engine at 6000 rpm gives 300 Hz. Accumulate `φ[n]=φ[n−1]+2π f[n]/Fs` at each sample. Writing `sin(2π f(t) t)` directly introduces the rate of change of RPM into the instantaneous pitch. The example combines the fundamental with the second and third harmonics and a subharmonic at half frequency. Throttle raises level and band-passed intake noise. Soft saturation manages peaks. The upshift dip is about 48% at its center with a Gaussian width parameter of 32 ms. Follow the measured rise in RPM on downshifts so an existing throttle blip only happens once.

For more detail, integrate crank angle separately as `θ=∫2π rpm/60 dt`, with a cycle every 4π. Give each cylinder its actual firing phase and a small fixed amplitude variation. Excite intake and exhaust resonances with band-limited pulses. RPM sets the period. Load sets intensity, harmonic balance, turbo inertia and lift-off decay. Mark unknown turbo speed as sound design. Fade higher harmonics before Nyquist. Calibrate on steady RPM, full throttle, lift-off and a shift. Preserve measured RPM regardless of the number of shifts.

### Brake squeal and tire scrub

- Use a high pressure threshold for onset and a lower one for release. The example uses 4/2 bar with a 36 ms attack and a 132 ms release. `clip(v/7,0,1)` attenuates the sound near a stop. Start with a narrow band around 2750 + 3v Hz, slight random drift and a resonance at 1.63 times that frequency. Use v in m/s. The example uses a pressure gate. For finer control multiply by `sqrt(clamp((P−Poff)/(P95−Poff),0,1))` and disable that factor for nonpositive denominators. Resume smoothly from the current envelope when the driver briefly releases and reapplies the brakes.
- To match a brake timbre you own, isolate an authorized recording, avoid engine harmonics and measure peak frequencies, relative amplitudes, bandwidths and decay over several stable windows. Store narrow-band oscillator parameters in the configuration. Pressure and speed control excitation. Multiply pitch by `2^(cents/1200)` and level by `10^(dB/20)`. For a longer stop extend only the control curve. This package ships independent demo oscillators.
- The tire value comes from Chapter 04. The example multiplies driven-wheel overspeed, lateral G and throttle. A sustained possible countersteer also activates an emphasis gate. It modulates frequency above roughly 635 Hz and adds nearby inharmonic tones and 670–3650 Hz noise. Lateral G drives an additional light scrub. Normal corrections can look like countersteer. Review each candidate and reduce or disable false triggers before final delivery. Give lockup, wheelspin and lateral slip separate triggers.
- The body layer uses absolute vertical residuals to excite bass impacts and interior rattles. For creaks, excite two or three damped oscillators with short envelopes from roll rate, load reversal and vertical impulse. Set the baseline with a quiet corner so every lateral G peak doesn't trigger a creak. Keep unsupported detail on an optional sound-design layer.

### How kerb geometry drives sound

`contacts.csv` uses a shared time grid for all four wheels. Group consecutive contacts of the same class into [a,b) and keep one row on either side. The main surface and wide painted flats generate no separate kerb cue. A raised crest produces one light thump on the way down. The example uses 78 Hz with a 45 ms exponential time constant. If contact continues past the end of the clip, omit the unobserved drop.

For serrated teeth and the loudness reference, drive phase from each wheel's travel, `φ = 2π (s_wheel(t)−s_wheel(a))/pitch`. The example uses sine plus periodically gated noise with 7/20 ms attack and release. At 40 m/s and 0.20 m per tooth, the rate is about 200 Hz. With a 2.6 m wheelbase the same-side wheels arrive about 65 ms apart. Use the actual contact times. A 50 Hz vertical channel cannot recover a 200 Hz waveform. The example rebuilds the rhythm from contact type and distance. The proxy strips have no individual teeth.

For greater precision project travel onto the local strip tangent and retain a spatial phase origin for the teeth. A steep crossing angle lowers the rate. Limit level by tire width in contact, duration and estimated load. Guard against repeat triggers from a single mislabeled sample and inspect the swept geometry before merging events. A full tire on the kerb can sound very different from a graze. Check for excessive bass when the body stem has its own impact.

Set relative levels per project. To keep other kerbs below half the reference, use the same listener and measure both absolute sample peak and maximum 50 ms RMS on the isolated sum of the kerb stems. For RMS take the square root of the mean square in each sliding window. Both ratios must be below 0.5, a difference of about −6.02 dB or lower in amplitude. You cannot compute the ratio if the reference is silent. The script supplies gain controls with defaults of 0.09 / 0.025 / 0.007. Measure each event to confirm.

![A rear chase view shows both tail lamps and the descent. Check the pressure threshold frame, then solo the brake stem.](../assets/stills/f0535.jpg)

## Listener, camera and output

Set `view` to `inside` or `outside`. The default is exterior. The cabin mix centers the body sound with a small pan toward each wheel on contact. Outside, multiply body, tire and kerb levels by 0.17, 1.65 and 1.2 respectively. As the camera pulls away, record distance to the car and its horizontal position in frame. In the optional file below, t increases monotonically and pan runs from negative on the left to positive on the right. Cover the entire interval.

```csv
t,distance_m,pan
0,18,-0.35
1,10,0.00
2,22,0.50
```

The exterior audition curve is `(1+d/12)^−0.65`. Multiply left and right by √(1−pan) and √(1+pan) for constant combined energy. Place a listener key on each side of a cut. Process shots individually and crossfade briefly. `director.py` exports `cut_listener.csv` per frame. For an audition copy it to `listener.csv`. The audio script interpolates linearly from the last frame of one shot to the first of the next. On-car wheel close-ups stay centered. Other views estimate pan from the car center on screen, capped at ±0.8. This uses one interior or exterior mix setting throughout. Crossfading between two mixes, occlusion, propagation delay and Doppler are outside the demo. For a physical trackside listener solve `t_receive=t_emit+distance(t_emit)/sound_speed` for emission time and resample once. A chase camera or edited sequence may keep sound locked to action. Document the choice.

Stems are floating-point WAVs before bus fades and limiting. To rebuild the mix reapply the 25/55 ms head and tail fades and the gain in mix.json. The master is 16-bit stereo with a sample peak of at most 0.85. Before delivery check for nonfinite values, clipping, mono cancellation, true peaks after lossy encoding and correct start and end times. If a sustained squeal hurts, lower narrow-band treble gain and recheck the event duration. Keep every step that needs the original recording separate from the final audio.
