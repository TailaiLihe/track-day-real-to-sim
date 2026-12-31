"""Align selected front renders with original presentation frames. Offline, private output only."""

import argparse
import csv
import json
import math
from pathlib import Path
import cv2
import numpy as np


def verified_frames(video, stream, times, ids, wh):
    """Decode in display order. Verify the prefix including skipped frames, keeping repeats."""
    import av

    with av.open(str(video)) as src:
        if not 0 <= stream < len(src.streams.video):
            raise ValueError("Invalid video stream index")
        v = src.streams.video[stream]
        v.thread_type = "AUTO"
        wanted = 0
        for i, frame in enumerate(src.decode(v)):
            if (
                frame.pts is None
                or abs(float(frame.pts * frame.time_base) - times[i]) > 1e-6
            ):
                raise ValueError(
                    f"Decoded PTS disagrees with pts.csv at source frame {i}"
                )
            if [frame.width, frame.height] != list(wh):
                raise ValueError(f"Wrong orientation or size at source frame {i}")
            if i == ids[wanted]:
                pixels = frame.to_ndarray(format="bgr24")
                while wanted < len(ids) and i == ids[wanted]:
                    yield pixels
                    wanted += 1
                if wanted == len(ids):
                    return
        raise ValueError(f"Video truncated before source frame {ids[wanted]}")


def indexed_frames(video, ids):
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Source video not readable")
    index = -1
    try:
        for j in ids:
            while index < j:
                if not cap.grab():
                    raise ValueError(f"Video truncated at source frame {index+1}")
                index += 1
            ok, left = cap.retrieve()
            if not ok:
                raise ValueError(f"Failed to read source frame {index}")
            yield left
    finally:
        cap.release()


def compare(
    folder,
    video,
    renders,
    output,
    select=None,
    max_error_ms=None,
    verify_pts=False,
    stream=0,
):
    from vision import checked_pts

    if stream and not verify_pts:
        raise ValueError("Select a stream with --verify-pts")
    folder, renders, output = map(Path, (folder, renders, output))
    cfg = json.loads((folder / "camera.json").read_text(encoding="utf-8"))
    width, height = cfg["size_wh"]
    if max_error_ms is not None and (
        not math.isfinite(max_error_ms) or max_error_ms < 0
    ):
        raise ValueError("Use a finite nonnegative tolerance")
    if any(not math.isfinite(x) or abs(x) > 1e-8 for x in cfg["dist"]):
        raise ValueError("Compare in the same rectified space as front.blend")
    fps = json.loads((folder / "replay.json").read_text(encoding="utf-8"))["fps"]
    with (folder / "frame_map.csv").open() as fd:
        rows = list(csv.DictReader(fd))
    with (folder / "pts.csv").open() as fd:
        pts = list(csv.DictReader(fd))
    if not rows or not pts:
        raise ValueError("Need frame_map.csv and pts.csv")
    times = checked_pts([[r["frame0"], r["pts"]] for r in pts])[:, 1]
    if select is not None:
        if not select or min(select) < 1 or max(select) > len(rows):
            raise ValueError("Output frame outside 1.." + str(len(rows)))
        rows = [rows[f - 1] for f in sorted(set(select))]
    outframes = [int(r["frame"]) for r in rows]
    if outframes != (
        sorted(set(select)) if select is not None else list(range(1, len(rows) + 1))
    ):
        raise ValueError("Invalid output frame map")
    ids = [int(r["frame0"]) for r in rows]
    if min(ids) < 0 or max(ids) >= len(pts) or ids != sorted(ids):
        raise ValueError("Invalid source index")
    for r, j in zip(rows, ids):
        f = int(r["frame"])
        if (
            not all(
                math.isfinite(float(r[k]))
                for k in ("t", "wanted_pts", "pts", "delta_ms")
            )
            or not math.isfinite(float(pts[j]["pts"]))
            or abs(
                (float(r["pts"]) - float(r["wanted_pts"])) * 1000 - float(r["delta_ms"])
            )
            > 0.001
            or int(pts[j]["frame0"]) != j
            or abs(float(pts[j]["pts"]) - float(r["pts"])) > 1e-6
            or abs(float(r["t"]) - (f - 1) / fps) > 1e-5
        ):
            raise ValueError(f"Inconsistent frame map at {f}")
        if max_error_ms is not None and abs(float(r["delta_ms"])) > max_error_ms:
            raise ValueError(f"Frame {f} exceeds source tolerance")
        if not (renders / f"frame_{f:04d}.png").is_file():
            raise ValueError(f"Missing front render {f}")
    frames = (
        verified_frames(video, stream, times, ids, [width, height])
        if verify_pts
        else indexed_frames(video, ids)
    )
    output.mkdir(parents=True, exist_ok=False)
    try:
        for r, left in zip(rows, frames, strict=True):
            f = int(r["frame"])
            right = cv2.imread(str(renders / f"frame_{f:04d}.png"))
            if (
                right is None
                or left.shape != right.shape
                or list(left.shape[1::-1]) != [width, height]
            ):
                raise ValueError(
                    f"Check source, camera.json and rendered dimensions for {f}"
                )
            if not cv2.imwrite(
                str(output / f"pair_{f:04d}.png"), np.hstack([left, right])
            ):
                raise OSError("Failed to write comparison")
    finally:
        frames.close()
    with (output / "pairs.csv").open("x", newline="") as fd:
        writer = csv.DictWriter(fd, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(
        "PAIRED",
        len(rows),
        "images. Source left, rendered front right. Keep this folder private.",
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "video", "renders", "output"):
        a.add_argument(key)
    a.add_argument(
        "--frames", type=int, nargs="+", help="Output frames (1-based). Default all."
    )
    a.add_argument(
        "--max-error-ms",
        type=float,
        help="Max absolute difference from desired source PTS",
    )
    a.add_argument(
        "--verify-pts",
        action="store_true",
        help="Verify decoded timestamps through the last selected image using PyAV",
    )
    a.add_argument(
        "--stream",
        type=int,
        default=0,
        help="Video stream number as in source_pts.py, requires --verify-pts",
    )
    opt = a.parse_args()
    compare(
        opt.folder,
        opt.video,
        opt.renders,
        opt.output,
        opt.frames,
        opt.max_error_ms,
        opt.verify_pts,
        opt.stream,
    )
