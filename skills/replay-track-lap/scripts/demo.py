"""Generate a fictitious 12 s open track fragment and synthetic 3D/2D correspondences."""

import numpy as np, json, csv, sys
from pathlib import Path
from replay import integrate


def fixture(folder, video=False, road=False):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    cfg = dict(
        roll_scale=0.98,
        drift_mps=1.3,
        drift_mps2=2.4,
        gps_sigma_m=2,
        knot_s=0.55,
        steering_ratio=14,
        radius_m=0.32,
        wheelbase_m=2.6,
        track_m=1.58,
        roll_per_g=1.4,
        pitch_per_g=1.0,
        heave_limit_m=0.016,
        light_on=2.0,
        light_off=1.0,
        squeal_on=4.0,
        squeal_off=2.0,
        cylinders=6,
        sample_rate=48000,
        fps=24,
        reference_gain=0.09,
        teeth_gain=0.025,
        crest_gain=0.007,
    )
    (folder / "replay.json").write_text(json.dumps(cfg, indent=2))
    t = np.arange(601) / 50
    bell = lambda c, w: np.exp(-0.5 * ((t - c) / w) ** 2)
    yaw = 21 * bell(6.1, 1.14) - 8 * bell(10, 0.65)
    psi = np.deg2rad(integrate(yaw, t))
    speed = 23 + t * 0.55 - 4 * bell(4.8, 0.65)
    xy = integrate(0.98 * speed[:, None] * np.c_[np.cos(psi), np.sin(psi)], t)
    gps = xy + np.c_[0.8 + 0.65 * np.sin(t * 0.8), 1.6 + 0.43 * np.cos(t * 0.65)]
    steer = yaw * 1.9 - 114 * bell(6.52, 0.21)
    ax = np.gradient(speed * 0.98, 0.02) / 9.80665
    ay = np.deg2rad(yaw) * speed * 0.98 / 9.80665 - 0.14 * bell(6.5, 0.17)
    az = 1 + 0.48 * bell(7.3, 0.04) - 0.33 * bell(7.38, 0.035)
    gear = 3 + (t >= 8.4).astype(int)
    gas = np.clip(0.52 - 0.52 * bell(4, 0.5) + 0.38 * bell(6.6, 0.5), 0, 1)
    rear = speed * 1.02 * (1 + 0.11 * bell(6.48, 0.23))
    cols = dict(
        t=t,
        x=gps[:, 0],
        y=gps[:, 1],
        speed=speed,
        rpm=(speed * 192) * (1 - 0.22 * (gear - 3)),
        gear=gear,
        gas=gas,
        brake=26 * bell(4.05, 0.32),
        ax=ax,
        ay=ay,
        az=az,
        yaw=yaw,
        rr=7 * bell(7.24, 0.045) - 6 * bell(7.33, 0.05),
        pr=13 * bell(7.3, 0.026) - 10 * bell(7.36, 0.04),
        steer=steer,
        FL=speed,
        FR=speed,
        RL=rear,
        RR=rear,
    )

    def save(name, a, head):
        np.savetxt(
            folder / name, a, delimiter=",", header=head, comments="", fmt="%.11g"
        )

    save("lap.csv", np.column_stack(list(cols.values())), ",".join(cols))
    # Segment 1 s offset in a different time base, with 0.04% drift.
    events = np.arange(0, 13, 2)
    save("clock.csv", np.c_[events, 1 + 1.0004 * events], "t,pts")
    # Include both the 1 s lead-in and the full 400 ppm drift at the tail.
    ids = np.arange(int(np.ceil((1 + 1.0004 * t[-1]) * 30)) + 1)
    save("pts.csv", np.c_[ids, ids / 30], "frame0,pts")
    cam = dict(
        K=[[490, 0, 320], [0, 490, 180], [0, 0, 1]],
        dist=[0] * 5,
        camera_in_cv_m=[0, -1.2, 0.5],
        size_wh=[640, 360],
        forward_body=[1, 0, 0],
        up_body=[0, 0, 1],
        sigma_m=0.25,
    )
    (folder / "camera.json").write_text(json.dumps(cam, indent=2))
    imagepoints = {}
    with (folder / "marks.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("frame0,u,v,X,Y,Z,split".split(","))
        for k, i in enumerate(range(36, 355, 17)):
            time = (i / 30 - 1) / 1.0004
            angle = np.interp(time, t, psi)
            u = np.array([np.cos(angle), np.sin(angle), 0])
            right = np.array([u[1], -u[0], 0])
            up = np.array([0, 0, 1])
            p = np.array([np.interp(time, t, a) for a in xy.T] + [0.0])
            imagepoints[i] = []
            for depth in [10, 22, 39]:
                for dx in [-5, 5]:
                    for h in [0, 3.4]:
                        pt = p + u * (depth + 0.5) + right * dx + up * h
                        px = 320 + 490 * dx / depth
                        py = 180 + 490 * (1.2 - h) / depth
                        imagepoints[i].append((round(px), round(py)))
                        writer.writerow(
                            [i, px, py, *pt, "test" if k % 4 == 2 else "fit"]
                        )
    if road:
        # A known off-centre route: the vehicle travels 0.8 m to the left.
        # Extra sections cover the end tangents of the open demo.
        from corridor import HEADER

        right = np.c_[np.sin(psi), -np.cos(psi)]
        tangent = np.c_[np.cos(psi), np.sin(psi)]
        centre = xy + 0.8 * right
        path = np.vstack(
            [centre[0] - 5 * tangent[0], centre[::2], centre[-1] + 5 * tangent[-1]]
        )
        ones = np.ones(len(path))
        save(
            "road.csv",
            np.c_[path, 0 * ones, 4 * ones, 5 * ones, 0 * ones, 0 * ones],
            HEADER,
        )
        cam["sigma_heading_deg"] = 0.5
        cfg.update(heading_source="visual", road_fit=dict(closed=False, margin_m=0.5))
        (folder / "camera.json").write_text(json.dumps(cam, indent=2))
        (folder / "replay.json").write_text(json.dumps(cfg, indent=2))
    if video:
        import cv2

        out = cv2.VideoWriter(
            str(folder / "points.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 30, (640, 360)
        )
        if not out.isOpened():
            raise RuntimeError("MJPG unavailable")
        for i in ids:
            img = np.full((360, 640, 3), 28, np.uint8)
            for p in imagepoints.get(i, []):
                cv2.circle(img, p, 3, (240, 240, 240), -1)
            out.write(img)
        out.release()
    return folder


if __name__ == "__main__":
    fixture(sys.argv[1], "--video" in sys.argv[2:], "--road" in sys.argv[2:])
