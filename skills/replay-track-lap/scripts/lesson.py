"""Rebuild ONLY the synthetic teaching excerpts, never a private session.
Run after regenerating the 12-second demo and mixing it with cut_listener.csv.
Always writes a new, separate staging directory. Inspect assets before copying.
"""

import argparse
import csv
import json
from pathlib import Path
from collections import OrderedDict

import numpy as np
from scipy.io import wavfile

# Select a short temporal window for each cause. Keep a common scale for both curbs.
EXCERPTS = [
    (
        "brake",
        3.25,
        5.10,
        4.04,
        4,
        "Brake squeal",
        "Listen for pressure crossing the gate and the tail after release. The lamps use an independent switch.",
    ),
    (
        "tire",
        5.94,
        7.06,
        6.52,
        1,
        "Tire scrub",
        "Watch steering, yaw and wheel-speed difference during the correction. Solo this layer before playing the mix.",
    ),
    (
        "body",
        7.00,
        7.80,
        7.30,
        8,
        "Body impact",
        "Vertical acceleration residuals excite the body on the same impact. It overlaps the rumble and is quieter outside.",
    ),
    (
        "kerb_FL",
        7.00,
        7.80,
        7.18,
        4,
        "Front left",
        "The front tire reaches the serrated pad at 7.18 s. Listen to the onset, then switch to rear left for the same time window.",
    ),
    (
        "kerb_RL",
        7.00,
        7.80,
        7.28,
        4,
        "Rear left",
        "The rear tire starts at 7.28 s, 0.10 s or about 2.4 output frames later. Each axle is timed independently. No extra delay is needed.",
    ),
    (
        "engine",
        7.82,
        9.10,
        8.40,
        1,
        "Upshift cut",
        "RPM and firing frequency drop on the shift from third to fourth. The envelope dips briefly at the shift center.",
    ),
    (
        "crest_FL",
        9.18,
        9.98,
        9.44,
        4,
        "Front left · Crest",
        "Same gain as the serrated section. Entry at 9.30 s is quiet. Listen for the light drop at 9.44 s. Keep the mix level unchanged.",
    ),
]


def main(folder, out):
    with (folder / "motion.csv").open() as f:
        sample = list(csv.DictReader(f))
    if len(sample) != 601 or not all(
        abs(float(r["t"]) - i / 50) < 1e-7 for i, r in enumerate(sample)
    ):
        raise ValueError("Only for the 12-second synthetic fixture")
    if (folder / "listener.csv").read_bytes() != (
        folder / "cut_listener.csv"
    ).read_bytes():
        raise ValueError("Copy the generated director listener and remix first")
    with (folder / "contacts.csv").open() as f:
        kinds = list(csv.DictReader(f))
    for w, first, last, kind in (
        ("FL", 7.18, 7.34, "teeth"),
        ("RL", 7.28, 7.44, "teeth"),
        ("FL", 9.30, 9.44, "crest"),
    ):
        ids = [
            round(float(r["t"]) * 50)
            for r in kinds
            if r["wheel"] == w and r["kind"] == kind
        ]
        if ids != list(range(round(first * 50), round(last * 50))):
            raise ValueError("Unexpected practice contacts")
    out.mkdir(parents=True, exist_ok=False)
    ear = out / "ear"
    ear.mkdir()
    channels = OrderedDict(
        t=2,
        rpm=0,
        gear=0,
        brake=2,
        light=0,
        steer=2,
        front_deg=2,
        yaw=2,
        ay=3,
        heave_mm=3,
    )
    with (out / "practice-signals.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(channels)
        for r in sample:

            def value(k, n):
                y = float(r["heave"]) * 1000 if k == "heave_mm" else float(r[k])
                return round(y, n) if n else round(y)

            writer.writerow([value(k, n) for k, n in channels.items()])
    rows = []
    for key, start, stop, at, mult, label, note in EXCERPTS:
        stem = key if key != "crest_FL" else "kerb_FL"
        rate, signal = wavfile.read(folder / "audio" / (stem + ".wav"))
        assert rate == 48000 and signal.shape == (576000, 2)
        region = signal[round(start * rate) : round(stop * rate)]
        peaks = np.array([np.max(np.abs(a)) for a in np.array_split(region, 200)])
        peak = max(peaks)
        if not np.isfinite(peak) or peak <= 0 or peak * mult > 0.90:
            raise ValueError("Check synthetic levels for " + key)
        env = np.minimum(
            1,
            np.minimum(np.arange(len(region)), np.arange(len(region))[::-1])
            / (0.008 * rate),
        )
        wavfile.write(
            ear / (key + ".wav"),
            rate,
            np.rint(region * env[:, None] * mult * 32767).astype("int16"),
        )
        rows.append(
            dict(
                key=key,
                stem=stem,
                label=label,
                note=note,
                start=start,
                stop=stop,
                at=at,
                mult=mult,
                peak_db=round(float(20 * np.log10(peak)), 1),
                wave=np.round(peaks / peak, 3).tolist(),
            )
        )
    (ear / "list.json").write_text(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print("Exported", len(rows), "synthetic clips and", len(sample), "control samples")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    main(a.folder, a.out)
