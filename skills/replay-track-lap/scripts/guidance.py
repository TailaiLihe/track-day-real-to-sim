"""Optional body bearings for poor GPS course. Never fit a time-varying pose from test frames."""

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


def wrap(degrees):
    return (np.asarray(degrees) + 180.0) % 360.0 - 180.0


def camera_axes(forward, up):
    """3x3 body -> OpenCV. Body coordinates X forward, Y left, Z up."""

    def unit(v):
        a = np.asarray(v, dtype=float)
        if a.shape != (3,) or not np.isfinite(a).all() or np.linalg.norm(a) < 1e-6:
            raise ValueError(
                "Check forward_body and up_body. Nonzero, nonparallel vectors required"
            )
        return a / np.linalg.norm(a)

    z = unit(forward)
    x = unit(np.cross(z, unit(up)))
    return np.stack([x, np.cross(z, x), z])


def body_bearing(world_to_cv, body_to_cv):
    """Extract yaw of the car's forward axis in map XY, even for a tilted/sideways mount."""
    R = np.asarray(world_to_cv)
    if (
        R.shape != (3, 3)
        or not np.isfinite(R).all()
        or not np.allclose(R.T @ R, np.eye(3), atol=1e-5)
        or np.linalg.det(R) < 0
    ):
        raise ValueError("Expected a proper world-to-camera rotation")
    forward = R.T @ body_to_cv[:, 0]
    if np.hypot(*forward[:2]) < 0.2:
        raise ValueError("Vehicle points vertically. Check camera extrinsics")
    return float(np.rad2deg(np.arctan2(forward[1], forward[0])))


def read(folder, anchors):
    path = Path(folder) / "bearings.csv"
    if not path.is_file():
        raise ValueError(
            "Visual mode requires bearings.csv. Re-run vision with sigma_heading_deg."
        )
    with path.open(encoding="utf-8-sig") as f:
        if next(csv.reader(f), None) != ["t", "heading_deg", "sigma_deg", "test"]:
            raise ValueError(
                "Expected bearings.csv header t,heading_deg,sigma_deg,test"
            )
    rows = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2, encoding="utf-8-sig")
    if (
        rows.shape != (len(anchors), 4)
        or not np.isfinite(rows).all()
        or np.any(rows[:, 2] <= 0)
        or np.any(rows[:, 2] > 90)
        or np.any(np.diff(rows[:, 0]) <= 0)
        or not np.allclose(rows[:, 0], anchors[:, 0], rtol=0, atol=1e-7)
        or not np.array_equal(rows[:, 3], anchors[:, 4])
    ):
        raise ValueError(
            "Bearings must match anchors by row, time and split with 0 < sigma_deg <= 90"
        )
    return rows


def fit(t, gyro_rad, fit_rows, rate_sigma=0.05):
    """Fit one circular offset and a regularized constant rate error, never a heading spline."""
    if (
        not np.isfinite(rate_sigma)
        or not 0 < rate_sigma <= 2.0
        or len(fit_rows) < 3
        or np.ptp(fit_rows[:, 0]) < 1.0
        or np.any(fit_rows[:, 3])
    ):
        raise ValueError(
            "Need >=3 training bearings spanning >=1 second and a valid gyro prior"
        )
    times, obs, sigma = fit_rows[:, :3].T
    gyro = np.rad2deg(gyro_rad)
    offset = wrap(obs - np.interp(times, t, gyro))
    # Start with the circular centre, refine the median on its local branch.
    mean = np.mean(np.exp(1j * np.deg2rad(offset)))
    if abs(mean) < 0.6:
        raise ValueError(
            "Inconsistent gyro and visual headings. Check sign, time and camera mount"
        )
    initial = np.rad2deg(np.angle(mean))
    initial += np.median(wrap(offset - initial))
    centre = float(np.mean(times))

    def residual(p):
        e = wrap(offset - p[0] - p[1] * (times - centre)) / sigma
        return np.r_[e, p[1] / rate_sigma]

    solution = least_squares(residual, [initial, 0.0], loss="soft_l1", f_scale=1.5)
    c, rate = solution.x
    if not solution.success or not np.isfinite([c, rate]).all() or abs(rate) > 2.0:
        raise ValueError(
            "Unstable bearing fit. Check alignment before using the result"
        )
    origin = float(wrap(c - rate * centre))
    corrected = gyro_rad + np.deg2rad(origin + rate * t)
    return corrected, dict(
        mode="visual",
        offset_deg=origin,
        rate_correction_deg_s=float(rate),
        rate_sigma_deg_s=rate_sigma,
        n_fit=len(times),
        train_span_s=[float(min(times)), float(max(times))],
        extrapolation_s=[float(min(times) - t[0]), float(t[-1] - max(times))],
        resultant=float(abs(mean)),
    )


def score(t, heading_rad, rows):
    if not len(rows):
        return None
    err = np.abs(wrap(rows[:, 1] - np.interp(rows[:, 0], t, np.rad2deg(heading_rad))))
    return dict(
        n=len(rows),
        median_deg=float(np.median(err)),
        p95_deg=float(np.percentile(err, 95)),
        max_deg=float(err.max()),
        worst_s=float(rows[err.argmax(), 0]),
    )
