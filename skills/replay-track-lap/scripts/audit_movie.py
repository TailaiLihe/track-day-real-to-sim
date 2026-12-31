"""Decode a finished lap and check its frame clock, basic image continuity and sound.

Optional dependency: PyAV. Diagnostic flags are review points, not automatic edits.
Usage: python scripts/audit_movie.py work movie.mp4 --size 1280 720
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np


def audit(path, seconds, fps, size=None, sample_rate=48000, silent=False, cuts=None):
    import av

    if not math.isfinite(seconds) or seconds <= 0 or type(fps) is not int or fps < 1:
        raise ValueError("Invalid duration or frame rate")
    count = math.ceil(seconds * fps - 1e-7)
    if size and (len(size) != 2 or min(size) < 1):
        raise ValueError("Expected width height")
    marks = {1}
    if cuts is not None:
        cursor = 1
        for c in cuts:
            if not isinstance(c, dict):
                raise ValueError("Expected a list of shots with inclusive in/out")
            at = c.get("in", c.get("frame"))
            if (
                type(at) is not int
                or type(c.get("out")) is not int
                or at != cursor
                or c["out"] < cursor
            ):
                raise ValueError("Broken cut list")
            marks.add(cursor)
            cursor = c["out"] + 1
        if cursor != count + 1:
            raise ValueError("Cut list length mismatch")
    flagged = {"black": [], "white": [], "static": [], "flash": []}
    details = dict(flags=flagged, expected_frames=count, clock_s=seconds, fps=fps)
    with av.open(str(path)) as media:
        if len(media.streams.video) != 1 or len(media.streams.audio) != int(not silent):
            raise ValueError(
                "Expected one picture track and either one stereo track or --silent"
            )
        v = media.streams.video[0]
        v.thread_type = "AUTO"
        actual = [v.width, v.height]
        if size and actual != list(size):
            raise ValueError("Frame size mismatch")
        prev = None
        avg = []
        tick = float(v.time_base)
        if tick > 1.0 / fps + 1e-10:
            raise ValueError("Coarse video timestamps")
        err = 0.0
        for i, f in enumerate(media.decode(v)):
            if f.pts is None or [f.width, f.height] != actual:
                raise ValueError(f"Missing PTS or changed frame size at {i+1}")
            err = max(err, abs(float(f.time) - i / fps))
            # Compare a small luma image. Decode every frame, never sample the timeline.
            y = (
                f.reformat(width=160, height=90, format="gray")
                .to_ndarray()
                .astype(np.float32)
            )
            mean = float(y.mean())
            avg.append(mean)
            if mean < 6.0:
                flagged["black"].append(i + 1)
            if mean > 248.0:
                flagged["white"].append(i + 1)
            if (
                i + 1 not in marks
                and prev is not None
                and np.mean(abs(y - prev)) < 0.01
            ):
                flagged["static"].append(i + 1)
            if i >= 2 and i + 1 not in marks and i not in marks:
                a, b = avg[-2] - avg[-3], avg[-1] - avg[-2]
                if a * b < 0 and min(abs(a), abs(b)) > 12:
                    flagged["flash"].append(i)
            prev = y
        if len(avg) != count or err > min(tick, 0.49 / fps) + 0.000001:
            raise ValueError(
                f"Expected {count} constant-rate frames starting at zero. Decoded {len(avg)}, max time error {err:.6f}s"
            )
        duration = float(v.duration * v.time_base) if v.duration is not None else None
        if (
            duration is not None
            and abs(duration - count / fps) > min(tick, 0.49 / fps) + 0.000001
        ):
            raise ValueError("Last picture held for the wrong duration")
        details.update(
            decoded=len(avg),
            size=actual,
            video=v.codec_context.name,
            video_duration_s=duration,
            max_pts_error_ms=1000 * err,
            quantized_end_ms=(count / fps - seconds) * 1000,
        )
    if not silent:
        with av.open(str(path)) as media:
            a = media.streams.audio[0]
            sr = int(a.codec_context.sample_rate)
            if sr != sample_rate or a.codec_context.channels != 2:
                raise ValueError("Sample rate or stereo channel mismatch")
            length = round(seconds * sr)
            announced = (
                round(float(a.duration * a.time_base) * sr)
                if a.duration is not None
                else None
            )
            if announced is not None and abs(announced - length) > max(2, sr * 0.002):
                raise ValueError(
                    "Audio presentation duration differs from telemetry by over 2 ms"
                )
            pos = 0
            tail = 0
            peak = np.zeros(2)
            for frame in media.decode(a):
                if frame.pts is None or abs(round(float(frame.time) * sr) - pos) > 1:
                    raise ValueError("Audio hole, overlap or shifted start")
                vals = frame.to_ndarray()
                vals = (
                    vals.reshape(2, -1)
                    if frame.format.is_planar
                    else vals.reshape(-1, 2).T
                )
                if vals.dtype.kind == "i":
                    vals = vals.astype(float) / (2.0 ** (8 * vals.dtype.itemsize - 1))
                if vals.dtype.kind != "f" or not np.isfinite(vals).all():
                    raise ValueError("Invalid or unsupported audio samples")
                usable = max(0, min(length - pos, frame.samples))
                if usable:
                    peak = np.maximum(peak, np.max(abs(vals[:, :usable]), axis=1))
                pos += frame.samples
                tail = frame.samples
            # AAC may leave one final partial packet after the edit list.
            allowance = (
                tail if announced is not None and a.codec_context.name == "aac" else 0
            )
            if pos < length - 1 or pos > length + allowance or min(peak) < 1e-6:
                raise ValueError("Incomplete, unexpectedly long or silent channel")
            details.update(
                audio=a.codec_context.name,
                sample_rate=sr,
                signal_samples=length,
                decoded_samples=pos,
                presentation_samples=announced,
                peak_dbfs=(20 * np.log10(peak)).tolist(),
                over_full_scale=bool(peak.max() >= 1),
            )
    return details


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("movie", type=Path)
    p.add_argument("--size", type=int, nargs=2)
    p.add_argument("--plan", type=Path)
    p.add_argument("--silent", action="store_true")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    replay = json.loads((args.folder / "replay.json").read_text(encoding="utf-8"))
    times = np.genfromtxt(args.folder / "motion.csv", names=True, delimiter=",")["t"]
    if (
        times.ndim != 1
        or len(times) < 2
        or abs(times[0]) > 1e-7
        or not np.isfinite(times).all()
        or min(np.diff(times)) <= 0
    ):
        raise ValueError("Invalid telemetry clock")
    cuts = json.loads(args.plan.read_text(encoding="utf-8")) if args.plan else None
    result = audit(
        args.movie,
        float(times[-1]),
        replay["fps"],
        args.size,
        replay["sample_rate"],
        args.silent,
        cuts,
    )
    s = json.dumps(result, indent=2, allow_nan=False)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(s + "\n")
    print(s)


if __name__ == "__main__":
    main()
