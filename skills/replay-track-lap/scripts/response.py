"""Optional lens-only rotation. Fit the supported high-frequency difference, not the whole pose.

Input columns are two calibrated camera-to-world quaternions on the same telemetry
clock, in Blender camera basis (+X right, +Y up, -Z viewing). WXYZ throughout.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt
from scipy.spatial.transform import Rotation

from replay import clock_grid

HEADER = "t,ref_w,ref_x,ref_y,ref_z,rig_w,rig_x,rig_y,rig_z"


def residual(t, reference, rigid, low=1.55, high=10.75, cap_deg=1.25):
    """Small-angle difference in camera-local rotation-vector axes in radians."""
    t = np.asarray(t, float)
    if len(t) < 60:
        raise ValueError("Need enough time samples for a zero-phase filter")
    dt, u = clock_grid(t)
    fs = 1 / (u[1] - u[0])
    if not (0 < low < high < 0.49 * min(fs, 1 / dt) and 0 < cap_deg <= 5.0):
        raise ValueError(
            "Check pass band against sample rate and the positive cap <=5 degrees"
        )

    def axes(q):
        q = np.asarray(q, float)
        if (
            q.shape != (len(t), 4)
            or not np.isfinite(q).all()
            or np.max(abs(np.linalg.norm(q, axis=1) - 1)) > 0.005
        ):
            raise ValueError("Expected finite unit quaternions W,X,Y,Z")
        return Rotation.from_quat(q[:, [1, 2, 3, 0]])

    local = (axes(rigid).inv() * axes(reference)).as_rotvec()
    if np.max(np.linalg.norm(local, axis=1)) > np.deg2rad(8):
        raise ValueError(
            "Large attitude residual. Check time, quaternion order and axes."
        )
    x = np.column_stack([np.interp(u, t, col) for col in local.T])
    y = sosfiltfilt(
        butter(3, [low, high], btype="bandpass", fs=fs, output="sos"), x, axis=0
    )
    z = np.column_stack([np.interp(t, u, col) for col in y.T])
    z[:, 1] = 0.0  # never use the lens to change the global heading
    cap = np.deg2rad(cap_deg)
    taper = np.sin(np.pi / 2 * np.clip(np.minimum(t, t[-1] - t) / 0.35, 0.0, 1.0)) ** 2
    return cap * np.tanh(z / cap) * taper[:, None]


def bake(folder, path, low=1.55, high=10.75, cap_deg=1.25):
    folder, path = Path(folder), Path(path)
    with path.open(encoding="utf-8-sig") as f:
        if next(csv.reader(f), None) != HEADER.split(","):
            raise ValueError("Expected header " + HEADER)
    inp = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2, encoding="utf-8-sig")
    motion = folder / "motion.csv"
    t = np.genfromtxt(motion, delimiter=",", names=True)["t"]
    if inp.shape != (len(t), 9) or not np.allclose(inp[:, 0], t, atol=1e-7, rtol=0):
        raise ValueError("Both camera series must follow the exact motion.csv clock")
    rv = residual(t, inp[:, 1:5], inp[:, 5:9], low, high, cap_deg)
    out = folder / "response.csv"
    np.savetxt(
        out,
        np.c_[t, rv[:, 0], rv[:, 2]],
        fmt="%.12g",
        delimiter=",",
        header="t,rx_rad,rz_rad",
        comments="",
    )
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    report = dict(
        samples=len(t),
        passband_hz=[low, high],
        soft_limit_deg_per_axis=cap_deg,
        mode="camera-local rotation vector, no translation or local Y component",
        peak_deg_xz=np.rad2deg(abs(rv[:, [0, 2]]).max(axis=0)).tolist(),
        motion_sha256=digest(motion),
        input_sha256=digest(path),
        response_sha256=digest(out),
    )
    (folder / "response.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("rotations")
    parser.add_argument("--low", type=float, default=1.55)
    parser.add_argument("--high", type=float, default=10.75)
    parser.add_argument("--cap-deg", type=float, default=1.25)
    args = parser.parse_args()
    print(
        json.dumps(
            bake(args.folder, args.rotations, args.low, args.high, args.cap_deg),
            indent=2,
        )
    )
