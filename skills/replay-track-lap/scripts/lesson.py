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
        "制动啸叫",
        "压力过门限，松开后还有尾音。红灯有自己的开关，不能用啸叫推断亮灯时刻。",
    ),
    (
        "tire",
        5.94,
        7.06,
        6.52,
        1,
        "轮胎擦滑",
        "反打窗口里观察手轮、横摆和轮速差。先听这一层，再播放全混音。",
    ),
    (
        "body",
        7.00,
        7.80,
        7.30,
        8,
        "车身冲击",
        "同一次冲击，车身层由垂向加速度残差激励。它会与齿响重叠，外景里电平较低。",
    ),
    (
        "kerb_FL",
        7.00,
        7.80,
        7.18,
        4,
        "左前轮",
        "前轮在 7.18 秒进入锯齿测试垫。听起音的位置，再切换左后轮。两段用同一个时间窗。",
    ),
    (
        "kerb_RL",
        7.00,
        7.80,
        7.28,
        4,
        "左后轮",
        "后轮到 7.28 秒才开始响，晚 0.10 秒，约 2.4 个输出帧。两轴已分别算过，不再人为加延迟。",
    ),
    (
        "engine",
        7.82,
        9.10,
        8.40,
        1,
        "升挡卸载",
        "三挡升四挡时转速下降，发动机基频随之下降。包络在换挡中心短暂减弱。",
    ),
    (
        "crest_FL",
        9.18,
        9.98,
        9.44,
        4,
        "左前轮 · 凸肩",
        "和左前轮锯齿段使用相同增益。9.30 秒上垫，9.44 秒离开才有轻响。不要因为听起来轻就放大整条混音。",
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
