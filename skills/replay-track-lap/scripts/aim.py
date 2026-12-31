"""Adapter for lap-reset AiM CSV with a channel row and units. No positional column assumptions."""

import argparse, csv, json, math
from pathlib import Path
import numpy as np


def xy(lat, lon, origin):
    # WGS84 points at ellipsoid altitude zero, projected onto the origin tangent plane.
    def xyz(p, l):
        p, l = np.deg2rad(p), np.deg2rad(l)
        e2 = 0.0066943799901413165
        n = 6378137 / np.sqrt(1 - e2 * np.sin(p) ** 2)
        return np.stack(
            [
                n * np.cos(p) * np.cos(l),
                n * np.cos(p) * np.sin(l),
                n * (1 - e2) * np.sin(p),
            ],
            axis=-1,
        )

    p, l = np.deg2rad(origin)
    return (xyz(lat, lon) - xyz(*origin)) @ np.array(
        [
            [-np.sin(l), np.cos(l), 0],
            [-np.sin(p) * np.cos(l), -np.sin(p) * np.sin(l), np.cos(p)],
        ]
    ).T


def segments(path, encoding="latin1"):
    """Find resets using only the timestamp column. Ignore unrelated channels here."""
    if Path(path).suffix.lower() in {".xlsx", ".xls", ".ods"}:
        raise ValueError(
            "Export a comma-separated CSV with names and units first. Do not rename the workbook."
        )
    with Path(path).open(encoding=encoding, newline="") as fp:
        rows = list(csv.reader(fp))
    header = next(
        (
            i
            for i, row in enumerate(rows)
            if {"Time", "GPS_Latitude", "Speed"}.issubset(row)
        ),
        None,
    )
    if header is None:
        raise ValueError(
            "Missing CSV header. Expected Time, GPS_Latitude and Speed in one row. Check delimiter and encoding."
        )
    names = rows[header]
    if any(names.count(k) > 1 for k in names if k):
        raise ValueError("Disambiguate duplicate channels before conversion")
    j = names.index("Time")
    ui = next(
        (
            i
            for i in range(header + 1, min(header + 7, len(rows)))
            if len(rows[i]) > j and rows[i][j].lower().strip() in ("sec", "s")
        ),
        None,
    )
    if ui is None:
        raise ValueError("Missing units row. Time must have unit s or sec.")
    units = rows[ui]
    data = []
    ts = []
    for line, row in enumerate(rows[ui + 1 :], ui + 2):
        if not any(v.strip() for v in row):
            continue
        try:
            sec = float(row[j])
        except (IndexError, ValueError):
            if data:
                raise ValueError(f"Unreadable Time in CSV row {line}") from None
            continue
        if not np.isfinite(sec):
            raise ValueError(f"Nonfinite Time in CSV row {line}")
        data.append((line, row))
        ts.append(sec)
    if not data:
        raise ValueError("No numeric time rows")
    t = np.asarray(ts)
    laps = np.split(np.arange(len(t)), 1 + np.where(np.diff(t) < 0)[0])
    return names, units, data, t, laps


def summarize(data, t, laps):
    print(
        "Segments by Time reset. Check valid laps independently, especially the first and last."
    )
    for i, q in enumerate(laps, 1):
        diff = np.diff(t[q])
        print(
            f"{i:3d}   rows {data[q[0]][0]}-{data[q[-1]][0]}   n={len(q)}   start={t[q[0]]:.4f}   end={t[q[-1]]:.4f}   span={t[q[-1]]-t[q[0]]:.4f}s   max_dt={max(diff,default=0.):.4f}s   duplicates={sum(diff==0)}"
        )


def convert(path, out, config, lap):
    if Path(out).resolve() in [Path(path).resolve(), Path(config).resolve()]:
        raise ValueError("Write to a new output path")
    cfg = json.loads(Path(config).read_text(encoding="utf-8"))
    names, units, data, t, laps = segments(path, cfg.get("encoding", "latin1"))
    summarize(data, t, laps)
    if not 1 <= lap <= len(laps):
        raise ValueError("Pick a recorded lap starting at 1")
    idx = laps[lap - 1]
    selected = [data[i] for i in idx]
    t = t[idx]

    def read(name, scales):
        name = cfg.get("columns", {}).get(name, name)
        if name not in names:
            raise ValueError(
                f"Missing field {name!r}. Map its name using adapter.json columns."
            )
        j = names.index(name)
        unit = units[j].lower().strip() if j < len(units) else ""
        if unit not in scales:
            raise ValueError(f"Unit {unit!r} for {name} must be one of {list(scales)}")
        nums = []
        for line, row in selected:
            try:
                value = float(row[j])
            except (IndexError, ValueError):
                raise ValueError(f"Check {name} in CSV row {line}, lap {lap}") from None
            if not math.isfinite(value):
                raise ValueError(f"Nonfinite {name} in CSV row {line}")
            nums.append(value)
        return np.array(nums) * scales[unit]

    speed = {"mph": 0.44704, "km/h": 1 / 3.6, "kmh": 1 / 3.6, "m/s": 1}
    deg = {"°": 1, "deg": 1}
    rate = {"deg/s": 1, "°/s": 1}
    g = {"g": 1, "m/s2": 1 / 9.80665}
    lat, lon = read("GPS_Latitude", deg), read("GPS_Longitude", deg)
    origin = np.array(cfg["origin_lat_lon"], dtype=float)
    offset = np.array(cfg["model_origin_xy_m"], dtype=float)
    if (
        origin.shape != (2,)
        or offset.shape != (2,)
        or not np.isfinite(offset).all()
        or not np.all(np.abs(origin) <= [90, 180])
        or abs(lat).max() > 90
        or abs(lon).max() > 180
    ):
        raise ValueError("Check latitude, longitude and model origin")
    en = xy(lat, lon, origin)
    a = math.radians(cfg["enu_to_model_deg"])
    scale = float(cfg.get("grid_scale", 1.0))
    if not math.isfinite(scale) or scale <= 0 or not math.isfinite(a):
        raise ValueError("Check grid scale and ENU rotation")
    points = (
        scale * en @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        + offset
    )
    ch = dict(
        t=t - t[0],
        x=points[:, 0],
        y=points[:, 1],
        speed=read("Speed", speed),
        rpm=read("RPM", {"rpm": 1}),
        gear=read(
            "Gear Display", {"gear": 1}
        ),  # Preserve interpolated display, discretize later.
        gas=read("Pedal Pos", {"%": 0.01}),
        brake=read("Brake P F", {"bar": 1, "kpa": 0.01, "psi": 0.0689476}),
    )
    for key, name, units0 in [
        ("ax", "Long Acc", g),
        ("ay", "Lat Acc", g),
        ("az", "VerticalAcc", g),
        ("yaw", "Yaw Rate", rate),
        ("rr", "RollRate", rate),
        ("pr", "PitchRate", rate),
        ("steer", "Steering Angle", deg),
    ]:
        mult = cfg["sign"][key]
        if mult not in (-1, 1):
            raise ValueError(key)
        ch[key] = read(name, units0) * mult
    for w in ["FL", "FR", "RL", "RR"]:
        ch[w] = read("Wheel Speed " + w, speed)
    status = cfg.get("brake_status")
    if status is not None:
        if (
            not isinstance(status, dict)
            or not isinstance(status.get("name"), str)
            or not status["name"].strip()
            or not isinstance(status.get("unit"), str)
        ):
            raise ValueError("brake_status requires an explicit channel name and unit")
        ch["brake_status"] = read(status["name"], {status["unit"].lower().strip(): 1.0})
    a = np.column_stack(list(ch.values()))
    if not np.isfinite(a).all():
        raise ValueError("Check invalid values")
    np.savetxt(out, a, delimiter=",", header=",".join(ch), comments="", fmt="%.10g")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("config", nargs="?")
    p.add_argument("out", nargs="?")
    p.add_argument("--lap", type=int)
    p.add_argument(
        "--list",
        action="store_true",
        help="Inspect Time reset segments without converting",
    )
    p.add_argument(
        "--encoding",
        default="latin1",
        help="Encoding for --list. For conversion use adapter.json.",
    )
    a = p.parse_args()
    try:
        if a.list:
            if a.config or a.out or a.lap is not None:
                p.error("Use --list with source only")
            summarize(*segments(a.source, a.encoding)[2:])
        elif not a.config or not a.out or a.lap is None:
            p.error("Provide source config out --lap N, or source --list")
        else:
            convert(a.source, a.out, a.config, a.lap)
    except (KeyError, OSError, ValueError) as e:
        p.error(str(e))
