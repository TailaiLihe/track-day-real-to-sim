"""Optional PyAV alternative to ffprobe. Index decoded video presentation timestamps, not packets.
Usage: python scripts/source_pts.py onboard.mp4 work/pts.csv
"""

from pathlib import Path
import argparse
import csv
import json
import numpy as np

from vision import checked_pts


def index(video, output, stream=0):
    import av

    path = Path(output)
    if path.exists():
        raise FileExistsError(path)
    with av.open(str(video)) as f:
        if stream < 0 or stream >= len(f.streams.video):
            raise ValueError("Invalid video stream index")
        v = f.streams.video[stream]
        v.thread_type = "AUTO"
        pts = []
        shape = None
        for i, frame in enumerate(f.decode(v)):
            if frame.pts is None or frame.time_base is None:
                raise ValueError(f"Missing PTS at display frame {i}")
            if shape is None:
                shape = frame.width, frame.height
            if shape != (frame.width, frame.height):
                raise ValueError(
                    f"Resolution changed at frame {i}. Split and recalibrate"
                )
            pts.append([i, float(frame.pts * frame.time_base)])
    table = checked_pts(pts)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["frame0", "pts"])
        writer.writerows((j, format(x, ".12f")) for j, x in pts)
    dt = np.diff(table[:, 1])
    return dict(
        frames=len(table),
        size_wh=shape,
        first_s=pts[0][1],
        last_s=pts[-1][1],
        median_dt_s=float(np.median(dt)),
        max_dt_s=float(dt.max()),
        largest_gap_after=int(np.argmax(dt)),
        nominal_stream_index=stream,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("output")
    p.add_argument(
        "--stream", type=int, default=0, help="0-based video stream within the file"
    )
    args = p.parse_args()
    print(json.dumps(index(args.video, args.output, args.stream), indent=2))
