"""Procedural SFX, no source audio. Every layer follows the lap clock."""

import csv, json, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io.wavfile import write
from replay import brake_gate, runs


def mix(folder):
    folder = Path(folder)
    cfg = json.loads((folder / "replay.json").read_text())
    d = np.genfromtxt(folder / "motion.csv", delimiter=",", names=True)
    sr = cfg["sample_rate"]
    t = d["t"]
    if sr < 32000:
        raise ValueError("Use 48 kHz")
    time = np.arange(round(t[-1] * sr)) / sr

    def up(x):
        return np.interp(time, t, x)

    def phase(hz):
        return 2 * np.pi * np.cumsum(hz) / sr

    def env(x, ms):
        return sosfilt(butter(1, 1000 / (2 * np.pi * ms), fs=sr, output="sos"), x)

    noise = np.random.default_rng(112)

    def band(lo, hi):
        u = sosfilt(
            butter(2, [lo, hi], fs=sr, output="sos", btype="bandpass"),
            noise.standard_normal(len(time)),
        )
        return u / (np.std(u) + 1e-8)

    def clip(x):
        return np.clip(x, 0, 1)

    target = folder / "audio"
    target.mkdir(exist_ok=True)
    mix = np.zeros((len(time), 2))
    view = cfg.get("view", "outside")
    if view not in ("inside", "outside"):
        raise ValueError(view)
    outside = view == "outside"
    pan = np.zeros_like(time)
    gain = 1
    if (folder / "listener.csv").exists() and outside:
        c = np.genfromtxt(folder / "listener.csv", delimiter=",", names=True)
        if (
            c.ndim == 0
            or not all(np.isfinite(c[k]).all() for k in ("t", "pan", "distance_m"))
            or np.any(np.diff(c["t"]) <= 0)
        ):
            raise ValueError("listener clock")
        pan = np.clip(np.interp(time, c["t"], c["pan"]), -0.8, 0.8)
        gain = (1 + np.maximum(0, np.interp(time, c["t"], c["distance_m"])) / 12) ** (
            -0.65
        )

    def stem(key, signal, relative=1, side=0):
        p = np.clip(pan + side, -0.9, 0.9)
        stereo = (
            np.column_stack((np.sqrt(1 - p), np.sqrt(1 + p)))
            * (gain * signal * (relative if outside else 1))[:, None]
        )
        mix[:] += stereo
        write(target / (key + ".wav"), sr, stereo.astype("f"))

    gas = up(d["gas"])
    v = up(d["speed"])
    rpm = up(d["rpm"])
    ph = phase(rpm * cfg["cylinders"] / 120)
    cut = np.ones_like(time)
    for j in 1 + np.flatnonzero(np.diff(d["gear"])):
        if d["gear"][j] > d["gear"][j - 1]:
            cut *= 1 - 0.48 * np.exp(-0.5 * ((time - t[j]) / 0.032) ** 2)
    engine = (
        np.sin(ph)
        + 0.4 * np.sin(2 * ph + 0.37)
        + 0.18 * np.sin(3 * ph + 0.48)
        + 0.12 * np.sin(ph / 2)
    )
    stem(
        "engine",
        cut * (0.14 + 0.17 * gas) * np.tanh(engine + 0.06 * gas * band(480, 2800)),
    )
    gate = brake_gate(d["brake"], cfg["squeal_on"], cfg["squeal_off"])
    brake = np.zeros_like(time)
    for i, j in runs(gate):
        a = t[i]
        b = t[min(j, len(t) - 1)]
        brake += clip((time - a) / 0.036) * clip(1 - (time - b) / 0.132)
    br = phase(2750 + 3 * v + 12 * band(4, 14))
    stem(
        "brake",
        0.046
        * clip(brake)
        * clip(v / 7)
        * (0.7 * np.sin(br) + 0.3 * np.sin(br * 1.63)),
    )
    skid = up(d["tire"])
    scrub = clip((abs(up(d["ay"])) - 0.78) / 0.85)
    q = phase(635 + 2.5 * v + 155 * skid + 38 * band(9, 95))
    stem(
        "tire",
        (0.044 * skid + 0.012 * scrub)
        * (np.sin(q) + 0.48 * np.sin(1.073 * q) + 0.75 * band(670, 3650)),
        1.65,
    )
    shock = env(clip(abs(up(d["az_high"])) * 3), 0.9)
    stem("body", shock * (0.07 * band(40, 180) + 0.025 * band(440, 1750)), 0.17)
    stem("road", clip(v / 55) * (0.018 * band(60, 500) + 0.011 * band(650, 3300)))
    with (folder / "contacts.csv").open() as f:
        rows = list(csv.DictReader(f))
    for w in ["FL", "FR", "RL", "RR"]:
        z = [r for r in rows if r["wheel"] == w]
        if any(
            r["kind"] not in ("road", "flat", "crest", "reference", "teeth") for r in z
        ):
            raise ValueError("Unknown surface")
        if len(z) != len(t) or not np.allclose(
            [float(r["t"]) for r in z], t, atol=1e-6, rtol=0
        ):
            raise ValueError("Contact times mismatch")
        y = np.zeros_like(time)
        kinds = np.array([r["kind"] for r in z])
        n = band(60, 1900)
        dist = np.array([float(r["distance_m"]) for r in z])
        for kind in ["reference", "teeth", "crest"]:
            for i, j in runs(kinds == kind):
                a = t[i]
                b = t[min(j, len(t) - 1)]
                if kind == "crest":
                    x = time - b
                    mask = (x >= 0) & (x < 0.24)
                    u = x[mask]
                    y[mask] += (
                        cfg["crest_gain"]
                        * np.exp(-u / 0.045)
                        * (np.sin(2 * np.pi * 78 * u) + 0.13 * n[mask])
                    )
                else:
                    pitch = float(z[i]["pitch_m"])
                    if pitch <= 0:
                        raise ValueError("Tooth spacing in metres required")
                    x = (time >= a) & (time < b)
                    phi = 2 * np.pi * (np.interp(time[x], t, dist) - dist[i]) / pitch
                    ramp = clip((time[x] - a) / 0.007) * clip((b - time[x]) / 0.02)
                    gain0 = cfg[
                        "reference_gain" if kind == "reference" else "teeth_gain"
                    ]
                    y[x] += (
                        gain0
                        * ramp
                        * (np.sin(phi) + 0.37 * n[x] * (0.5 + 0.5 * np.cos(phi)) ** 3)
                    )
        stem(
            "kerb_" + w, y, 1.2, (-0.16 if w[1] == "L" else 0.16) if not outside else 0
        )
    fade = clip(time / 0.025) * clip((t[-1] - time) / 0.055)
    master = mix * fade[:, None]
    if not np.isfinite(master).all():
        raise ValueError("Nonfinite sample in mix")
    scale = min(1, 0.85 / max(np.max(abs(master)), 1e-8))
    write(target / "mix.wav", sr, np.rint(master * scale * 32767).astype(np.int16))
    (target / "mix.json").write_text(
        json.dumps(dict(samples=len(time), gain=scale, rate=sr, view=view))
    )


if __name__ == "__main__":
    mix(sys.argv[1])
