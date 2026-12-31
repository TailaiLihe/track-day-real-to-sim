"""Regression tests with generated data. Optionally inspect the complete Blender fixture."""

from pathlib import Path
import tempfile, sys, json, csv
import numpy as np
from scipy.io import wavfile
from aim import xy, convert, segments
from replay import solve, brake_gate, runs, clock_grid
from lighting import lamp_plan
from shifts import estimate
from vision import anchors, clock, map_frames
from demo import fixture


def test_adapter():
    # Two fictitious laps. Independent checks for axis rotation, units and time reset.
    columns = [
        "Time",
        "GPS_Latitude",
        "GPS_Longitude",
        "Speed",
        "RPM",
        "Gear Display",
        "Pedal Pos",
        "Brake P F",
        "Long Acc",
        "Lat Acc",
        "VerticalAcc",
        "Yaw Rate",
        "RollRate",
        "PitchRate",
        "Steering Angle",
    ] + ["Wheel Speed " + w for w in ("FL", "FR", "RL", "RR")]
    columns.append("Pedal switch")
    units = (
        [
            "s",
            "deg",
            "deg",
            "km/h",
            "rpm",
            "gear",
            "%",
            "kpa",
            "g",
            "g",
            "g",
            "deg/s",
            "deg/s",
            "deg/s",
            "deg",
        ]
        + ["mph"] * 4
        + ["#"]
    )
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        cfg = dict(
            origin_lat_lon=[0, 0],
            enu_to_model_deg=90,
            grid_scale=0.95,
            brake_status={"name": "Pedal switch", "unit": "#"},
            model_origin_xy_m=[3, 5],
            sign=dict(ax=1, ay=1, az=1, yaw=-1, rr=1, pr=1, steer=1),
        )
        (p / "config.json").write_text(json.dumps(cfg))
        with (p / "in.csv").open("w", newline="") as out:
            w = csv.writer(out)
            w.writerows([columns, units])
            for ix, t in enumerate([0, 0.02, 0.04, 0, 0.02]):
                w.writerow(
                    [
                        t,
                        0,
                        0.001,
                        36,
                        "" if ix == 1 else 3600,
                        3.375,
                        80,
                        500,
                        0,
                        0,
                        1,
                        8,
                        0,
                        0,
                        40,
                    ]
                    + [10] * 4
                    + [ix * 1.5]
                )
        assert len(segments(p / "in.csv")[-1]) == 2
        try:
            convert(p / "in.csv", p / "unused.csv", p / "config.json", 1)
        except ValueError as exc:
            assert "RPM" in str(exc)
        else:
            raise AssertionError("Blank in selected lap should fail")
        convert(p / "in.csv", p / "out.csv", p / "config.json", 2)
        v = np.genfromtxt(p / "out.csv", delimiter=",", names=True)
        assert len(v) == 2 and abs(v["x"][0] - 3) < 0.001 and 110.7 < v["y"][0] < 110.8
        assert np.allclose(v["brake_status"], [4.5, 6]) and np.allclose(
            v["gear"], 3.375
        )
        assert np.allclose(
            [v[k][0] for k in ("speed", "gas", "brake", "yaw", "FL")],
            [10, 0.8, 5, -8, 4.4704],
        )
    print("PASS adapter units, signs, lap and rotation")


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"Invalid input accepted by {fn.__name__}")


def test_lamps():
    # True sample edge t=.04 maps to frame 2. No pressure ramps or early triggers.
    t = [0.0, 0.02, 0.04, 0.08, 0.10, 0.145, 0.16, 0.18, 0.20, 0.26]
    plan = lamp_plan(t, [0, 0, 1, 1, 0, 1, 0, 1, 1, 0], 24)
    assert plan["states"] == [0, 1, 1, 0, 0, 1, 1]
    assert plan["edges"] == [2, 4, 6]
    assert plan["keys"] == [(0.5, 0), (1.5, 1), (3.5, 0), (5.5, 1)]
    assert [i["t"] for i in plan["unresolved"]] == [0.145, 0.16, 0.26]
    assert lamp_plan([0, 0.05, 0.2], [1, 0, 1], 20)["edges"] == [2]
    assert lamp_plan([0, 0.05001, 0.2], [1, 0, 1], 20)["edges"] == [3]
    rejected(lamp_plan, [0, 1], [1, 0.4], 24)
    rejected(lamp_plan, [0, 1], [1, 0], 0)
    rejected(lamp_plan, [0, 0], [1, 0], 20)
    print(
        "PASS instant lamps, open boundaries, unsampled pulses and frame quantization"
    )


def test_shifts():
    t = np.arange(500) * 0.02
    v = 27 + 0.5 * np.sin(1.2 * t)
    rpm = v * np.where((t >= 3) & (t < 7), 142.0, 185.0)
    display = np.interp(t, [0, 3.52, 3.72, 6.23, 6.43, 9.98], [3, 3, 4, 4, 3, 3])
    gear, changes, centers = estimate(t, rpm, display, v * 0.99, v * 1.01)
    assert np.array_equal(np.flatnonzero(np.diff(gear)) + 1, [150, 350])
    assert all(c["source"] == "ratio_supported" for c in changes)
    assert centers[3] > centers[4]
    # A missing sensor or no ratio step must preserve the displayed timing.
    for bad in (np.zeros_like(rpm), 130 * v):
        g, ch, _ = estimate(t, bad, display, v, v)
        assert all(c["source"] == "display_only" for c in ch)
        assert np.array_equal(g, np.rint(display))
    rejected(estimate, t[::-1], rpm, display, v, v)
    rejected(estimate, t, rpm[:-1], display, v, v)
    print("PASS delayed display, up/down shifts and no unsupported retiming")


def test_short_finish():
    # Use many short end phases, including a beacon 6 ms after the last regular record.
    for rem in (0.002, 0.006, 0.01, 0.016, 0.02):
        t = np.r_[np.arange(601) / 50, 12 + rem]
        dt, u = clock_grid(t)
        assert abs(dt - 0.02) < 1e-9 and u[0] == 0 and u[-1] == t[-1]
        assert np.ptp(np.diff(u)) < 1e-9
    for bad in (
        [0, 0.02, 0.026, 0.046, 0.066],
        [0, 0.02, 0.04, 0.08],
        [0, 0.02, 0.02, 0.04],
        [0, 0.02, 0.04, np.nan],
        [0, 0.02, 0.01, 0.04],
    ):
        rejected(clock_grid, np.array(bad))
    with tempfile.TemporaryDirectory() as d:
        p = fixture(Path(d) / "end")
        anchors(p)
        lap = np.genfromtxt(p / "lap.csv", delimiter=",", names=True)
        # Last knot span was nearly unconstrained in the old path solver.
        tail_s = 11.566
        t = np.r_[lap["t"][lap["t"] < tail_s], tail_s]
        cols = {k: np.interp(t, lap["t"], lap[k]) for k in lap.dtype.names}
        cols["brake_status"] = np.where((t >= 3.5) & (t < 4.6), 7.0, 0.0)
        # Artificial pressure-only blip while the status stays off.
        cols["brake"][(t > 7) & (t < 7.1)] = 2.7
        np.savetxt(
            p / "lap.csv",
            np.column_stack(list(cols.values())),
            delimiter=",",
            header=",".join(cols),
            comments="",
            fmt="%.10g",
        )
        cfg = json.loads((p / "replay.json").read_text())
        cfg.update(brake_status_threshold=1.5, driven_axle="front")
        (p / "replay.json").write_text(json.dumps(cfg))
        a = np.loadtxt(p / "anchors.csv", delimiter=",", skiprows=1)
        a = a[a[:, 0] < tail_s]
        a = np.vstack([a, [tail_s, cols["x"][-1] + 2, cols["y"][-1] - 1, 0.6, 0]])
        np.savetxt(
            p / "anchors.csv", a, delimiter=",", header="t,x,y,sigma,test", comments=""
        )
        res = solve(p)
        m = np.genfromtxt(p / "motion.csv", delimiter=",", names=True)
        assert np.allclose(m["t"], t) and abs(res["final_step_s"] - 0.006) < 1e-8
        assert (
            21 < res["path_speed_end_mps"] < 35
            and res["max_path_to_expected_ratio"] < 1.25
        )
        assert res["wheel_ratio"] == "front/rear"
        assert res["lamp"]["source"] == "status_threshold"
        assert len(res["lamp"]["events"]) == 1 and res["lamp"]["frame_edges"] == [
            85,
            112,
        ]
        assert res["lamp"]["pressure_gate_disagreement_s"] > 0
        assert (m["pressure_light"][354], m["light"][354]) == (1, 0)
        assert np.array_equal(m["light"], cols["brake_status"] >= 1.5)
        cfg["brake_status_threshold"] = "?"
        (p / "replay.json").write_text(json.dumps(cfg))
        rejected(solve, p)
    print("PASS fractional finish, status vs pressure, FWD and spline endpoint")


def response_fixture(folder):
    """Optional isolated example to exercise the lens path, never a real vibration measurement."""
    from scipy.spatial.transform import Rotation
    from response import bake, HEADER, residual

    folder = Path(folder)
    t = np.genfromtxt(folder / "motion.csv", delimiter=",", names=True)["t"]
    body = Rotation.from_euler("z", np.sin(0.32 * t))
    ref = body * Rotation.from_rotvec(
        np.c_[
            0.003 * np.cos(2 * np.pi * 4 * t),
            0.006 * np.sin(t * 26),
            0.005 * np.sin(2 * np.pi * 5 * t),
        ]
    )
    q = lambda x: x.as_quat()[:, [3, 0, 1, 2]]
    rot = np.c_[t, q(ref), q(body)]
    rot[::2, 1:5] *= -1
    source = folder / "demo-orientation.csv"
    np.savetxt(source, rot, delimiter=",", header=HEADER, comments="")
    diag = bake(folder, source)
    assert 0.12 < diag["peak_deg_xz"][0] < 0.25
    delta = residual(t, q(ref), q(body))
    assert np.all(delta[:, 1] == 0) and np.allclose(delta[[0, -1]], 0)
    assert np.max(abs(residual(t, q(body), q(body)))) < 1e-10
    rejected(residual, t, q(ref) * 0, q(body))
    rejected(residual, t, q(ref), q(body), 8.0, 7.0)
    rejected(residual, t, q(ref), q(body), 1.0, 26.0)
    rejected(residual, t, q(ref), q(body), 1.0, 10.0, 12.0)
    print("PASS separate lens rotation, sign flips, Nyquist guards and zero residual")


def test_guidance():
    from guidance import body_bearing, camera_axes, fit, wrap
    from scipy.spatial.transform import Rotation

    # A nontrivial mount and banked road, crossing the atan2 branch cut.
    b = camera_axes([1, 0.46, -0.1], [0.0, 0.05, 1.0])
    for yaw in [0, -179, 179, 242]:
        R = Rotation.from_euler("ZYX", [yaw, -12, 8], degrees=True).as_matrix()
        assert abs(wrap(body_bearing(b @ R.T, b) - yaw)) < 1e-7
    rejected(camera_axes, [1, 0, 0], [1, 0, 0])
    rejected(camera_axes, [0, 0, 0], [0, 1, 0])
    rejected(body_bearing, -np.eye(3), b)
    t = np.arange(0.0, 91.0, 0.05)
    integrated = 4.1 * t
    truth = integrated + 179.5 + 0.03 * t
    idx = np.arange(0, len(t), 50)
    priors = np.c_[t[idx], wrap(truth[idx]), np.full(len(idx), 0.4), np.zeros(len(idx))]
    priors[4, 1] += 85
    est, diagnosis = fit(t, np.deg2rad(integrated), priors)
    assert np.max(abs(wrap(np.rad2deg(est) - truth))) < 0.2
    assert abs(diagnosis["rate_correction_deg_s"] - 0.03) < 0.004
    rejected(fit, t, np.deg2rad(integrated), priors[:2])
    priors[3, 3] = 1
    rejected(fit, t, np.deg2rad(integrated), priors)
    with tempfile.TemporaryDirectory() as d:
        p = fixture(Path(d) / "bearing")

        def update(name, **options):
            doc = json.loads((p / name).read_text())
            doc.update(options)
            (p / name).write_text(json.dumps(doc))

        update("camera.json", sigma_heading_deg=0.5)
        update("replay.json", heading_source="visual")
        anchors(p)
        res = solve(p)
        assert res["orientation"]["holdout"]["p95_deg"] < 1.0
        assert res["holdout_fit"]["median_m"] < 0.2
        before = (p / "motion.csv").read_bytes()
        response_fixture(p)
        path = p / "bearings.csv"
        a = np.loadtxt(path, delimiter=",", skiprows=1)

        def save(x):
            np.savetxt(
                path,
                x,
                delimiter=",",
                header="t,heading_deg,sigma_deg,test",
                comments="",
            )

        a[a[:, 3] == 1, 1] += 90
        save(a)
        res = solve(p)
        assert before == (p / "motion.csv").read_bytes()
        assert res["orientation"]["holdout"]["median_deg"] > 80
        for column, value in [(0, 0.001), (1, np.nan), (2, 0), (3, 1)]:
            bad = a.copy()
            bad[0, column] = value
            save(bad)
            rejected(solve, p)
        save(a[:-1])
        rejected(solve, p)
        update("replay.json", heading_source="automatic")
        rejected(solve, p)
    print(
        "PASS offset mount, wrap, bearing outlier, clocks, splits and visual holdout isolation"
    )


def test_corridor():
    from corridor import Road, HEADER

    with tempfile.TemporaryDirectory() as d:
        p = fixture(Path(d) / "corridor", road=True)
        anchors(p)
        summary = solve(p)
        assert summary["holdout_fit"]["p95_m"] < 0.25 and summary["road"]["converged"]
        assert summary["road"]["holdout_fit"]["along"]["count"] == 5
        before = (p / "motion.csv").read_bytes()
        data = np.genfromtxt(p / "motion.csv", delimiter=",", names=True)
        assert np.all(np.diff(data["station_m"]) > 0)
        assert max(abs(data["lateral_m"] - 0.8)) < 0.24
        assert max(abs(data["margin_m"] - 3.2)) < 0.24
        from validate_windows import validate

        blocks = validate(p, 3.0, 0.5)
        assert blocks["permanent_test_excluded"] == 5 and blocks["scored"] == 14
        assert blocks["passed_computation"] and len(blocks["windows"]) == 4
        assert blocks["position"]["p95_m"] < 0.5
        assert any(x["n_guarded"] > 0 for x in blocks["windows"])
        assert not validate(p, 20.0, 0.0)["passed_computation"]
        rejected(validate, p, 0.0, 1.0)
        rejected(validate, p, 1.0, -1.0)
        # The path cannot use the test observations, even to pick the lap number.
        for fn in ("bearings.csv", "anchors.csv"):
            path = p / fn
            table = np.loadtxt(path, delimiter=",", skiprows=1)
            table[table[:, -1] == 1, 1] += 65.0
            np.savetxt(
                path,
                table,
                header=path.read_text().splitlines()[0],
                delimiter=",",
                comments="",
            )
        res = solve(p)
        assert (p / "motion.csv").read_bytes() == before
        assert res["road"]["holdout_fit"]["along"]["median_m"] > 30
        assert (
            validate(p, 3.0, 0.5) == blocks
            and (p / "motion.csv").read_bytes() == before
        )
        print(
            "PASS block validation, gap, failed folds, protected scores and no overwriting"
        )
        options = json.loads((p / "replay.json").read_text())
        options["heading_source"] = "gps"
        (p / "replay.json").write_text(json.dumps(options))
        rejected(solve, p)
        path = p / "road.csv"

        def write(a):
            np.savetxt(path, a, header=HEADER, delimiter=",", comments="")

        for opts in [
            dict(closed=0),
            dict(margin_m=4),
            dict(unknown=True),
            dict(slip_s=0),
            dict(window_m=0.1),
            dict(edge_sigma_m=np.nan),
            dict(wheel_blend=1.2),
        ]:
            rejected(Road, path, opts)
        # Straight test for grade, asymmetric edges and unobserved open ends.
        line = np.array([[x, 0, 0.05 * x, 3.0, 4.0, 0, 0] for x in range(0, 51, 5)])
        write(line)
        t = np.arange(6.0)
        fit = np.c_[t, 10 * t, 0 * t]
        road = Road(path, dict(closed=False))
        assert np.allclose(road.prepare(fit, t, 10 * t), 0.05)
        s, y, margin, normal, clipped = road.project(
            np.c_[10 * t, np.where(t % 2 == 0, 2.0, -2.0)]
        )
        assert np.allclose(s, 10 * t) and not any(clipped)
        assert np.allclose(margin, np.where(t % 2 == 0, 1.0, 2.0))
        assert np.allclose(normal[:, 1], y / 2.0)
        assert road.project(np.c_[10 * t + 1.0, 0 * t])[-1][-1]
        rejected(road.prepare, fit, t, 50 * t)
        write(line[::-1])
        rejected(Road(path, dict(closed=False)).prepare, fit, t, 10 * t)
        write(np.vstack([line, line[-1]]))
        rejected(Road, path, dict(closed=False))
        # Wrap at station 0 once, with a repeated but consistent closing vertex.
        theta = np.linspace(0, 2 * np.pi, 81)
        u = np.ones(len(theta))
        curve = np.c_[
            20 * np.cos(theta), 20 * np.sin(theta), 0 * u, 4 * u, 5 * u, 0 * u, 0 * u
        ]
        write(curve)
        loop = Road(path, {})
        idx = np.arange(73, 89) % 80
        times = np.arange(len(idx), dtype=float)
        mileage = times * loop.total / 80
        probe = curve[idx, :2]
        sample = np.c_[times, probe][::3]
        loop.prepare(sample, times, mileage)
        stations, offset, margin, _, limit = loop.project(probe)
        assert stations[-1] > loop.total and np.allclose(
            np.diff(stations), loop.total / 80
        )
        assert np.allclose(offset, 0.0) and np.allclose(margin, 4.0) and not any(limit)
        curve[-1, 3] += 2.0
        write(curve)
        rejected(Road, path, {})
    print(
        "PASS open road, grade, asymmetric widths, lap seam, direction, off-centre solution and map holdout isolation"
    )


def test_optical():
    from optical_clock import estimate, flow
    from vision import choose_clock, clock_id, timing_only
    from scipy.integrate import cumulative_trapezoid

    t = np.arange(5001) * 0.02
    yaw = 22 * np.sin(0.75 * t) + 8 * np.sin(1.31 * t) + 5 * np.cos(3.49 * t)
    phi = cumulative_trapezoid(np.radians(yaw), t, initial=0)
    u = np.arange(0, 99.7, 1 / 6)
    v = u + 1 / 6
    start, rate = 14.57, 1.00019
    i = np.arange(len(u)) * 5
    dx = 547.0 * (np.interp(v, t, phi) - np.interp(u, t, phi))
    obs = np.c_[i, i + 5, u * rate + start, v * rate + start, i * 0 + 23, dx]
    obs[::20, 5] += 22.0
    report, m = estimate(t, yaw, obs, 14.4)
    assert (
        abs(report["bias_s"] - start) < 0.003
        and abs(report["rate"] - rate) < 0.0001
        and not report["review"]
    )
    assert (
        report["holdout_after"]["median_px"] < 0.13
        and report["holdout_before"]["median_px"] > 1.0
    )
    # Changing all reserved flow measurements should never modify the fitted clock.
    corrupt = obs.copy()
    held = np.isin(obs[:, 0], m[m[:, 6] == 1, 0])
    assert held.sum() == int(report["holdout_after"]["n"])
    corrupt[held, 5] *= 3
    alt, _ = estimate(t, yaw, corrupt, 14.4)
    assert (
        alt["bias_s"] == report["bias_s"]
        and alt["rate"] == report["rate"]
        and alt["review"]
    )
    rejected(estimate, t, yaw * 0, obs, 14.4)
    rejected(estimate, t, yaw, obs[:40], 14.4)
    reversed_yaw, _ = estimate(t, -yaw, obs, 14.4)
    assert reversed_yaw["review"]
    rng = np.random.default_rng(7)
    noise = rng.integers(0, 255, (337, 960), np.uint8)
    n, shift = flow(noise, np.roll(noise, 11, axis=1), 480, 270)
    assert n > 5 and abs(shift - 11.0) < 0.2
    assert flow(noise * 0, noise, 480, 270) == (0, 0.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "clock"
        fixture(path)
        sample = path / "record.json"
        record = {
            "rate": 1.0004,
            "bias_s": 1.0,
            "review": [],
            "input_sha256": clock_id(path),
        }
        sample.write_text(json.dumps(record))
        assert timing_only(path, sample)["frame_map"]["count"] == 288
        try:
            timing_only(path, sample)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Time map was overwritten")
        anchors(path, optical=sample)
        check = json.loads((path / "vision.json").read_text())
        assert (
            check["clock_source"] == "optical"
            and np.max(np.abs(check["residual_ms"])) < 0.01
        )
        (path / "clock.csv").unlink()
        assert choose_clock(path, sample)[2] is None
        sample.write_text(json.dumps(dict(record, review=["bad fit"])))
        rejected(choose_clock, path, sample)
        sample.write_text(json.dumps(record))
        (path / "pts.csv").write_text("wrong data")
        rejected(choose_clock, path, sample)
    print(
        "PASS central optical flow, affine clock, protected observations, wrong signs and stale reports"
    )


def test_media():
    try:
        import av
    except ImportError:
        print("SKIP PTS and movie checks (optional PyAV unavailable)")
        return
    import cv2
    from pair import verified_frames
    from source_pts import index
    from audit_movie import audit

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        film = root / "fixture.avi"
        writer = cv2.VideoWriter(
            str(film), cv2.VideoWriter_fourcc(*"MJPG"), 24, (96, 54)
        )
        if not writer.isOpened():
            raise RuntimeError("Test needs an MJPG AVI encoder")
        try:
            for value in [30, 60, 90, 130, 165, 200]:
                writer.write(np.full((54, 96, 3), value, np.uint8))
        finally:
            writer.release()
        path = root / "pts.csv"
        assert index(film, path)["frames"] == 6
        times = np.loadtxt(path, delimiter=",", skiprows=1)[:, 1]

        def frames(stream, clock, ids):
            return list(verified_frames(film, stream, clock, ids, [96, 54]))

        decoded = frames(0, times, [1, 1, 5])
        assert (
            len(decoded) == 3
            and np.array_equal(decoded[0], decoded[1])
            and decoded[2].mean() > 190
        )
        corrupt = times.copy()
        corrupt[2] += 0.003
        rejected(frames, 0, corrupt, [1, 5])
        rejected(frames, 1, times, [1])
        rejected(frames, 0, times, [6])
        args = [film, 0.25, 24, [96, 54], 48000, True]
        result = audit(*args, [{"in": 1, "out": 2}, {"in": 3, "out": 6}])
        assert result["decoded"] == 6 and not any(result["flags"].values())
        rejected(audit, *args, [{"in": 1, "out": 5}])
        rejected(audit, film, 0.2501, 24, [96, 54], 48000, True)
        rejected(audit, film, 0.25, 24, [96, 54])
        rejected(audit, film, 0.25, 24, [96, 55], 48000, True)
    print(
        "PASS sequential PTS, repeat, skipped-frame drift, silent movie and cut-list checks"
    )


def test():
    test_optical()
    test_media()
    test_adapter()
    test_lamps()
    test_guidance()
    test_corridor()
    test_shifts()
    test_short_finish()
    assert np.allclose(xy(np.array([0]), np.array([0]), [0, 0]), 0)
    assert 111 < xy(0, 0.001, [0, 0])[0] < 112
    assert brake_gate([0, 2, 1.5, 1, 0], 2, 1).tolist() == [
        False,
        True,
        True,
        False,
        False,
    ]
    assert runs(np.array([1, 1, 0, 1])).tolist() == [[0, 2], [3, 4]]
    a, b, e = clock(np.array([[0, 1], [1, 2], [3, 4], [5, 8], [7, 8], [9, 10]], float))
    assert abs(a - 1) < 1e-8 and abs(b - 1) < 1e-8 and e[3] > 1000
    with tempfile.TemporaryDirectory() as d:
        p = fixture(Path(d) / "lap")
        anchors(p)
        pairs = np.genfromtxt(p / "frame_map.csv", delimiter=",", names=True)
        assert (
            len(pairs) == 288
            and pairs[0]["frame0"] == 30
            and pairs[-1]["frame0"] == 389
            and np.max(abs(pairs["delta_ms"])) < 16.67
        )
        pts = np.loadtxt(p / "pts.csv", delimiter=",", skiprows=1)
        for wrong in (pts[1:], pts[::-1], pts[:, 0], pts[::2], pts * np.nan):
            rejected(map_frames, p, wrong, 1.0, 1.0)
        for rate, bias in [(0, 1), (-1, 1), (1, np.nan)]:
            rejected(map_frames, p, pts, rate, bias)
        try:
            map_frames(p, pts[:361], 1.0004, 1)
        except ValueError as exc:
            assert "do not cover" in str(exc)
        else:
            raise AssertionError("Missing tail should fail")
        print("PASS full PTS coverage and short video rejection")
        result = solve(p)
        assert (
            result["holdout_fit"]["median_m"] < 0.2
            and result["holdout_raw"]["median_m"] > 1.0
        )
        assert abs(result["events"][0]["peak"] - 6.52) < 0.04
        before = (p / "motion.csv").read_bytes()
        tr = np.loadtxt(p / "anchors.csv", delimiter=",", skiprows=1)
        tr[tr[:, 4] == 1, 1] += 90
        np.savetxt(
            p / "anchors.csv", tr, delimiter=",", header="t,x,y,sigma,test", comments=""
        )
        changed = solve(p)
        assert (
            before == (p / "motion.csv").read_bytes()
            and changed["holdout_fit"]["median_m"] > 80
        )
        lap = np.genfromtxt(p / "lap.csv", delimiter=",", names=True)
        lap["t"][6] = lap["t"][5]
        np.savetxt(
            p / "lap.csv",
            np.column_stack([lap[k] for k in lap.dtype.names]),
            delimiter=",",
            header=",".join(lap.dtype.names),
            comments="",
        )
        try:
            solve(p)
        except ValueError:
            pass
        else:
            raise AssertionError("Bad time accepted")
    print("PASS time, ENU, brake, countersteer, no holdout leakage, gaps")


def audio(p):
    a = p / "audio"
    sr, x = wavfile.read(a / "mix.wav")
    assert sr == 48000 and x.shape == (576000, 2) and np.max(abs(x)) <= 27853

    def energy(name, t0, t1):
        _, y = wavfile.read(a / (name + ".wav"))
        return np.max(abs(y[round(t0 * sr) : round(t1 * sr)]))

    assert energy("brake", 0, 2) == 0 and energy("brake", 3.9, 4.1) > 0.003
    assert energy("kerb_FL", 0, 6) == 0 and energy("kerb_FL", 7, 7.6) > 0
    assert 0 < energy("kerb_FL", 9, 10) < energy("kerb_FL", 7, 7.6)
    assert energy("tire", 6.3, 6.65) > energy("tire", 0, 1)
    print("PASS audio length, headroom, brakes, tire and two curb types")


if __name__ == "__main__":
    test()
    if len(sys.argv) > 1:
        audio(Path(sys.argv[1]))
