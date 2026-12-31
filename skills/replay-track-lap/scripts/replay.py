"""Offline, metric, forward-only teaching solver. Separate sensor controls from rendered motion."""

import argparse, json
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import butter, sosfiltfilt
from scipy.sparse import diags, vstack
from scipy.sparse.linalg import lsqr
from scipy.interpolate import BSpline
from lighting import report as lamp_report

WHEELS = ["FL", "FR", "RL", "RR"]


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[0, mask, 0].astype(int)))
    return edges.reshape(-1, 2)


def integrate(y, t):
    return cumulative_trapezoid(y, t, axis=0, initial=0)


def band(y, fs, cut):
    return sosfiltfilt(butter(3, min(cut, 0.42 * fs), fs=fs, output="sos"), y, axis=0)


def brake_gate(p, on, off):
    state = False
    out = []
    for x in p:
        if x >= on:
            state = True
        elif x <= off:
            state = False
        out.append(state)
    return np.array(out)


def clock_grid(t):
    """AiM can append a fractional sample exactly at the beacon. Preserve that boundary."""
    step = np.diff(t)
    if len(step) < 2 or not np.isfinite(t).all() or np.any(step <= 0):
        raise ValueError("Need increasing finite times without duplicates")
    dt = float(np.median(step))
    if (
        abs(t[0]) > 1e-6
        or dt > 0.050000001
        or np.max(abs(step[:-1] - dt)) > 0.05 * dt + 1e-10
        or step[-1] > 1.05 * dt + 1e-10
    ):
        raise ValueError(
            "Need regular zero-based times >=20 Hz. Only a short final interval is allowed."
        )
    # Filter on a uniform temporary grid including both endpoints. Keep original
    # readings and sample times for output, derivatives, integration and events.
    n = int(np.rint((t[-1] - t[0]) / dt))
    if n < 2:
        raise ValueError("Need a longer segment")
    u = np.linspace(t[0], t[-1], n + 1)
    if len(u) == len(t) and np.max(abs(t - u)) < 1e-9:
        u = t
    return dt, u


def solve(folder):
    folder = Path(folder)
    cfg = json.loads((folder / "replay.json").read_text())
    raw = np.genfromtxt(folder / "lap.csv", delimiter=",", names=True, dtype=float)
    if len(raw) < 60:
        raise ValueError("Need a longer segment")
    for name in raw.dtype.names:
        if not np.isfinite(raw[name]).all():
            raise ValueError(name)
    t = raw["t"]
    dt, u = clock_grid(t)
    fs = 1 / dt
    uniform_fs = 1 / (u[1] - u[0])

    def uniform_filter(y, fn):
        if u is t:
            return fn(y)
        v = np.asarray(y).reshape(len(t), -1)
        a = np.column_stack([np.interp(u, t, col) for col in v.T])
        b = fn(a)
        return np.column_stack([np.interp(t, u, col) for col in b.T]).reshape(y.shape)

    def filt(y, cut):
        return uniform_filter(y, lambda v: band(v, uniform_fs, cut))

    if (
        np.min(raw["speed"]) < 3
        or np.min(raw["brake"]) < 0
        or np.max(abs(raw["gas"] - 0.5)) > 0.501
    ):
        raise ValueError("Check units and remove pit stops")
    for label in ("light", "squeal"):
        if not cfg[label + "_on"] > cfg[label + "_off"] >= 0:
            raise ValueError("Check pressure thresholds")
    for key in (
        "roll_scale",
        "radius_m",
        "wheelbase_m",
        "track_m",
        "steering_ratio",
        "knot_s",
        "gps_sigma_m",
        "drift_mps",
        "drift_mps2",
    ):
        if not cfg[key] > 0:
            raise ValueError(key)
    speed = raw["speed"]
    v = speed * cfg["roll_scale"]
    xy = np.column_stack([raw["x"], raw["y"]])
    yaw = np.deg2rad(filt(raw["yaw"], 5))
    lat = filt(raw["ay"], 4)
    long = filt(raw["ax"], 4)
    steer = filt(raw["steer"], 5)

    def slow(x, s):
        return uniform_filter(
            x, lambda v: gaussian_filter1d(v, uniform_fs * s, axis=0, mode="nearest")
        )

    hp = lambda x, s: x - slow(x, s)
    vel = np.gradient(slow(xy, 0.2), t, axis=0)
    course = np.unwrap(np.arctan2(vel[:, 1], vel[:, 0]))
    heading = integrate(yaw, t)
    tr = np.loadtxt(folder / "anchors.csv", delimiter=",", skiprows=1, ndmin=2)
    if (
        tr.shape[1] != 5
        or not np.isfinite(tr).all()
        or np.any(tr[:, 3] <= 0)
        or np.any((tr[:, 0] < 0) | (tr[:, 0] > t[-1]))
        or not np.isin(tr[:, 4], [0, 1]).all()
    ):
        raise ValueError("Invalid anchor or clock")
    fit = tr[tr[:, 4] == 0]
    test = tr[tr[:, 4] == 1]
    if len(fit) < 2:
        raise ValueError("Need >=2 spatial anchors")
    mode = cfg.get("heading_source", "gps")
    if mode == "gps":
        diff = np.unwrap(np.angle(np.exp(1j * (course - heading))))
        heading += slow(diff, 1.6)
        heading_report = dict(mode=mode)
    elif mode == "visual":
        import guidance

        bearings = guidance.read(folder, tr)
        reference = bearings[bearings[:, 3] == 0]
        heading, heading_report = guidance.fit(
            t, heading, reference, float(cfg.get("gyro_bias_sigma_deg_s", 0.05))
        )
    else:
        raise ValueError("Set heading_source to gps or visual")
    road = None
    road_metrics = {}
    use_road = cfg.get("road_fit")
    if use_road is not None:
        import corridor

        if mode != "visual":
            raise ValueError(
                "road_fit requires visual headings for this forward-lap solver"
            )
        road = corridor.Road(folder / "road.csv", use_road)
        rolling = road.rolling_scale(raw, yaw, long, cfg, filt)
        v = v * rolling
        grade = road.prepare(fit, t, integrate(v, t))
        v = v / np.sqrt(1 + grade**2)
    # Kinematic short-window side-slip change, not a measured absolute slip angle.
    beta_rate = 9.80665 * lat / (v if road is not None else speed) - yaw
    beta = hp(
        integrate(beta_rate, t), road.options["slip_s"] if road is not None else 0.55
    )
    direction = heading + beta
    if road is not None:
        direction += np.deg2rad(road.options["course_per_g_deg"] * lat)
    base = xy[0] + integrate(
        v[:, None] * np.c_[np.cos(direction), np.sin(direction)], t
    )
    # Correct slow drift, keep the high-frequency attitude separate.
    # Cover the full lap with equal spans, including a partial last interval.
    # An unconstrained final control point can generate a nonphysical jump.
    segments = max(1, int(np.ceil(t[-1] / cfg["knot_s"])))
    knots = np.r_[np.zeros(3), np.linspace(0, t[-1], segments + 1), np.full(3, t[-1])]
    B = BSpline.design_matrix(t, knots, 3).tocsr()
    interp = lambda p, q: np.stack([np.interp(q, t, u) for u in p.T], axis=1)
    A = BSpline.design_matrix(fit[:, 0], knots, 3).tocsr()
    a = fit[:, 1:3] - interp(base, fit[:, 0])
    D = diags(1 / np.diff(t)) @ (B[1:] - B[:-1])
    DD = diags(2 / (t[2:] - t[:-2])) @ (D[1:] - D[:-1])
    if road is not None:
        pos, road_metrics, road_report = road.refine(
            t, xy, base, direction, B, D, DD, A, fit, cfg
        )
        road_report.update(
            fit=corridor.scores(road, t, fit, pos),
            holdout_raw=corridor.scores(road, t, test, xy),
            holdout_fit=corridor.scores(road, t, test, pos),
        )
    else:
        stride = max(1, round(fs / 5))
        derivative_rows = np.unique(
            np.r_[np.arange(0, D.shape[0], stride), D.shape[0] - 1]
        )
        curvature_rows = np.unique(
            np.r_[np.arange(0, DD.shape[0], stride), DD.shape[0] - 1]
        )
        obs = xy[::stride] - base[::stride]
        G = B[::stride]

        def robust(e, s):
            return (1 + (np.linalg.norm(e, axis=1) / s) ** 2) ** (-0.25) / s

        coeff = np.zeros((B.shape[1], 2))
        for _ in range(5):
            w = robust(G @ coeff - obs, cfg["gps_sigma_m"])
            h = robust(A @ coeff - a, fit[:, 3])
            M = vstack(
                [
                    diags(w) @ G,
                    diags(h) @ A,
                    D[derivative_rows] / cfg["drift_mps"],
                    DD[curvature_rows] / cfg["drift_mps2"],
                ]
            )
            y = np.vstack(
                [
                    obs * w[:, None],
                    a * h[:, None],
                    np.zeros((M.shape[0] - len(obs) - len(a), 2)),
                ]
            )
            coeff = np.column_stack(
                [lsqr(M, u, atol=1e-9, btol=1e-9, iter_lim=2000)[0] for u in y.T]
            )
        pos = base + B @ coeff
    vel = np.gradient(pos, t, axis=0)
    chi = np.unwrap(np.arctan2(vel[:, 1], vel[:, 0]))
    psi = chi - beta
    if mode == "visual":
        # Preserve measured high-frequency yaw; share only the low-frequency
        # residual between integrated attitude and the corrected path.
        delta = np.unwrap(np.angle(np.exp(1j * (psi - heading))))
        psi = heading + slow(delta, 1.2)
        heading_report.update(
            fit=guidance.score(t, psi, reference),
            holdout=guidance.score(t, psi, bearings[bearings[:, 3] == 1]),
            gyro_vs_body_p95_deg_s=float(
                np.percentile(abs(np.rad2deg(np.gradient(psi, t) - yaw)), 95)
            ),
        )
    path_speed = np.linalg.norm(vel, axis=1)
    roll = cfg["roll_per_g"] * filt(lat, 1.8)
    pitch = cfg["pitch_per_g"] * filt(long, 1.8)
    # rr, pr and pitch here are left-up and nose-up positive. Blender pitch is negated.
    for name, slow_angle in [("rr", roll), ("pr", pitch)]:
        residual = raw[name] - np.gradient(slow_angle, t)
        slow_angle += hp(integrate(filt(residual, 10), t), 0.095)
    heave = hp(
        integrate(hp(integrate(filt(hp(raw["az"], 0.1), 10) * 9.80665, t), 0.07), t),
        0.07,
    )
    heave = np.clip(heave, -cfg["heave_limit_m"], cfg["heave_limit_m"])
    wheels = np.column_stack([filt(raw[k], 5) for k in WHEELS])
    if np.any(wheels < 0):
        raise ValueError("Check wheel direction or locked wheel filter overshoot")
    front = wheels[:, :2].mean(1)
    rear = wheels[:, 2:].mean(1)
    gentle = (
        (np.abs(np.rad2deg(yaw)) < 5)
        & (raw["brake"] < 3)
        & (long > 0)
        & (long < 0.32)
        & (front > 2)
        & (rear > 2)
    )
    straight_s = float(np.diff(t)[gentle[:-1]].sum())
    if straight_s < 1 - 1e-8:
        raise ValueError("Need >=1 s of mild straight driving for wheel calibration")
    drive = cfg.get("driven_axle")
    ratio = (
        front / np.maximum(rear, 1) if drive == "front" else rear / np.maximum(front, 1)
    )
    wh = ratio / np.median(ratio[gentle]) - 1
    angles = integrate(
        wheels
        * np.median(v[gentle, None] / np.maximum(wheels[gentle], 1), axis=0)
        / cfg["radius_m"],
        t,
    )
    # Optional. Keep old CSV files usable and never guess which axle is driven.
    shifts, centers = [], {}
    if drive is None:
        gear = median_filter(np.rint(raw["gear"]), size=5, mode="nearest")
        shifts = [
            dict(
                index=int(i),
                gear_from=int(gear[i - 1]),
                gear_to=int(gear[i]),
                displayed_s=float(t[i]),
                time_s=float(t[i]),
                offset_s=0.0,
                source="display_only",
            )
            for i in np.flatnonzero(np.diff(gear)) + 1
        ]
    else:
        from shifts import estimate

        if drive not in ("front", "rear"):
            raise ValueError("Set driven_axle to front or rear, or omit the option")
        left, right = ("RL", "RR") if drive == "rear" else ("FL", "FR")
        gear, shifts, centers = estimate(
            t,
            raw["rpm"],
            raw["gear"],
            raw[left],
            raw[right],
            radius_s=float(cfg.get("shift_search_s", 1.05)),
            support_s=float(cfg.get("shift_support_s", 0.10)),
        )
    p_gate = brake_gate(raw["brake"], cfg["light_on"], cfg["light_off"])
    threshold = cfg.get("brake_status_threshold")
    if threshold is not None:
        if "brake_status" not in raw.dtype.names:
            raise ValueError(
                "Missing brake_status in lap.csv. Configure the adapter or omit the threshold."
            )
        if type(threshold) not in (int, float) or not np.isfinite(threshold):
            raise ValueError("brake_status_threshold must be a finite number")
        lamp = raw["brake_status"] >= threshold
        source = "status_threshold"
    else:
        lamp = p_gate
        source = "pressure_hysteresis"
    lights = lamp_report(t, raw["brake"], p_gate, lamp, cfg["fps"], source)
    lights["threshold"] = threshold
    opposite = (steer * yaw < 0) & (abs(steer) > 10) & (abs(np.rad2deg(yaw)) > 3)
    candidate = np.zeros(len(t))
    events = []
    for i, j in runs(opposite):
        stop = float(t[min(j, len(t) - 1)])
        if stop - t[i] < 0.2 - 1e-8:
            continue
        candidate[i:j] = 1
        lo = max(0, i - round(fs * 0.3))
        k = i + np.argmax(abs(steer[i:j]))
        events.append(
            dict(
                start=float(t[i]),
                end_exclusive=stop,
                peak=float(t[k]),
                kind="countersteer_candidate",
                steer_deg=float(steer[k]),
                excess=float(wh[k]),
                delta_beta_deg=float(
                    np.rad2deg(integrate(beta_rate[lo : k + 1], t[lo : k + 1])[-1])
                ),
                window_start=float(t[lo]),
            )
        )
    tire = np.clip(
        slow(
            0.75
            * np.clip((wh - 0.037) / 0.057, 0, 1)
            * np.clip((abs(lat) - 0.36) / 0.58, 0, 1)
            * raw["gas"]
            + candidate,
            0.04,
        ),
        0,
        1,
    )
    table = dict(
        t=t,
        x=pos[:, 0],
        y=pos[:, 1],
        raw_x=xy[:, 0],
        raw_y=xy[:, 1],
        course=np.rad2deg(chi),
        heading=np.rad2deg(psi),
        beta_proxy=np.rad2deg(beta),
        speed=speed,
        path_speed=path_speed,
        ax=long,
        ay=lat,
        az_high=hp(raw["az"], 0.1),
        yaw=np.rad2deg(yaw),
        roll=roll,
        pitch=pitch,
        heave=heave,
        steer=steer,
        front_deg=steer / cfg["steering_ratio"],
        brake=raw["brake"],
        light=lamp.astype(int),
        pressure_light=p_gate.astype(int),
        rpm=raw["rpm"],
        gear=gear,
        gear_display=raw["gear"],
        gas=raw["gas"],
        wh=wh,
        tire=tire,
        counter=candidate,
    )
    if "brake_status" in raw.dtype.names:
        table["brake_status"] = raw["brake_status"]
    for i, k in enumerate(WHEELS):
        table["spin_" + k] = angles[:, i]

    def error(q, data):
        if not len(q):
            return None
        e = np.linalg.norm(interp(data, q[:, 0]) - q[:, 1:3], axis=1)
        return dict(
            n=len(q),
            median_m=float(np.median(e)),
            p95_m=float(np.percentile(e, 95)),
            max_m=float(e.max()),
            worst_s=float(q[e.argmax(), 0]),
        )

    if road is not None:
        table.update(
            road_metrics,
            rolling_scale=rolling,
            map_grade_pct=grade * 100.0,
            horizontal_speed=v,
        )
    report = dict(
        duration_s=float(t[-1]),
        hz=float(fs),
        orientation=heading_report,
        train=error(fit, pos),
        holdout_raw=error(test, xy),
        holdout_fit=error(test, pos),
        peak_adjust_m=float(np.max(np.linalg.norm(pos - xy, axis=1))),
        straight_s=straight_s,
        final_step_s=float(t[-1] - t[-2]),
        filter_points=len(u),
        wheel_baseline=float(np.median(ratio[gentle])),
        peak_heave_m=float(max(abs(heave))),
        events=events,
        lamp=lights,
        wheel_ratio="front/rear" if drive == "front" else "rear/front",
        shifts=shifts,
        gear_ratio_rpm_per_mps=centers,
        dt_s=dt,
        path_speed_end_mps=float(path_speed[-1]),
        peak_speed_mps=float(path_speed.max()),
        max_path_to_expected_ratio=float((path_speed / v).max()),
    )
    np.savetxt(
        folder / "motion.csv",
        np.column_stack(list(table.values())),
        delimiter=",",
        header=",".join(table),
        comments="",
        fmt="%.10g",
    )
    if road is not None:
        report["road"] = road_report
    (folder / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    solve(p.parse_args().folder)
