"""Optional map-guided path fit, in local metres. No project assets or learned parameters.

Use only on a forward single-level track. Project onto sections close to expected
progress, fit flexible XY drift and softly penalize crossing a declared edge.
No line optimisation, no vehicle footprint or suspension collision test.
"""

from pathlib import Path
import csv
import numpy as np
from scipy.spatial import cKDTree
from scipy.special import expit
from scipy.sparse import diags, hstack, vstack
from scipy.sparse.linalg import spsolve

HEADER = "x_m,y_m,z_m,left_m,right_m,bank_pct,crown_m"
DEFAULTS = {
    "closed": True,
    "margin_m": 0.0,
    "edge_sigma_m": 0.35,
    "lateral_sigma_factor": 1.0,
    "window_m": 20.0,
    "wheel_blend": 0.0,
    "course_per_g_deg": 0.0,
    "slip_s": 0.55,
}


def norm(x):
    return np.linalg.norm(x, axis=-1)


def unit(x):
    size = norm(x)
    if np.any(size < 1e-6):
        raise ValueError("Coincident sections or reversing unresolvable hairpin")
    return x / size[..., None]


def left(x):
    return np.stack([-x[..., 1], x[..., 0]], axis=-1)


def dot(x, y):
    return np.sum(x * y, axis=-1)


def axis(M, vectors):
    return hstack([diags(col) @ M for col in vectors.T], format="csr")


def distribution(x):
    x = np.abs(x)
    return dict(
        median_m=float(np.median(x)),
        p95_m=float(np.percentile(x, 95)),
        maximum_m=float(np.max(x)),
        count=len(x),
    )


class Road:
    def __init__(self, path, options):
        if not isinstance(options, dict) or set(options) - DEFAULTS.keys():
            raise ValueError(
                "Expected road_fit object with keys from " + str(list(DEFAULTS))
            )
        opts = self.options = dict(DEFAULTS, **options)
        if type(opts["closed"]) is not bool:
            raise ValueError("closed must be true or false")
        for key in DEFAULTS.keys() - {"closed"}:
            value = opts[key]
            if (
                type(value) not in (float, int)
                or not np.isfinite(value)
                or (key != "course_per_g_deg" and value < 0)
            ):
                raise ValueError("Invalid road parameter " + key)
            if (
                key not in ("margin_m", "wheel_blend", "course_per_g_deg")
                and value == 0
            ):
                raise ValueError(key + " must be positive")
        if opts["wheel_blend"] > 1 or abs(opts["course_per_g_deg"]) > 5:
            raise ValueError("wheel_blend in [0,1], |course_per_g_deg| <=5")
        self.closed = opts["closed"]
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            if next(csv.reader(f), None) != HEADER.split(","):
                raise ValueError("Expected " + HEADER)
        a = np.loadtxt(path, skiprows=1, delimiter=",", encoding="utf-8-sig", ndmin=2)
        if a.shape[1] != 7 or not np.isfinite(a).all() or len(a) < 2:
            raise ValueError("Check road sections and units")
        if self.closed and norm(a[0, :2] - a[-1, :2]) < 1e-6:
            if not np.allclose(a[0], a[-1], rtol=0, atol=1e-5):
                raise ValueError("Conflicting duplicate section at wrap")
            a = a[:-1]
        if self.closed and len(a) < 4:
            raise ValueError("Need four or more sections for a loop")
        if np.min(a[:, 3:5]) <= opts["margin_m"]:
            raise ValueError("Left and right widths must exceed the chosen margin")
        self.a = np.vstack([a, a[0]]) if self.closed else a
        self.xy = self.a[:, :2]
        vectors = np.diff(self.xy, axis=0)
        self.tangent = unit(vectors)
        self.lengths = norm(vectors)
        # A segment-only normal flips discontinuously at each vertex. A wheel
        # near the edge can then make the solver oscillate between neighbours.
        mid = unit(self.tangent[:-1] + self.tangent[1:])
        first = (
            unit(self.tangent[0] + self.tangent[-1]) if self.closed else self.tangent[0]
        )
        self.forward = np.vstack(
            [first, mid, first if self.closed else self.tangent[-1]]
        )
        self.stations = np.r_[0.0, np.cumsum(self.lengths)]
        self.total = self.stations[-1]
        self.grade = np.diff(self.a[:, 2]) / self.lengths
        if self.lengths.min() < 0.03 or self.lengths.max() > opts["window_m"]:
            raise ValueError(
                "Check section spacing. Use metric, closely spaced centreline samples"
            )
        if self.closed and self.total <= 2 * opts["window_m"]:
            raise ValueError("Reduce window_m to less than half a lap")
        if abs(self.grade).max() > 1:
            raise ValueError("Check vertical scale or extreme rise")
        self.tree = cKDTree(self.xy[:-1] if self.closed else self.xy)

    def prepare(self, fit, t, distance):
        # Use training XY only to lift progress across the lap seam.
        stations = []
        for xy in fit[:, 1:3]:
            _, node = self.tree.query(xy)
            j = np.array([node - 1, node])
            j = (
                j % len(self.lengths)
                if self.closed
                else j[(j >= 0) & (j < len(self.lengths))]
            )
            d = xy - self.xy[j]
            along = np.clip(dot(d, self.tangent[j]), 0, self.lengths[j])
            best = np.argmin(norm(d - self.tangent[j] * along[:, None]))
            stations.append(self.stations[j[best]] + along[best])
        arc = np.asarray(stations)
        mileage = np.interp(fit[:, 0], t, distance)
        if (
            len(arc) < 2
            or np.any(np.diff(fit[:, 0]) <= 0)
            or np.any(np.diff(mileage) <= 0)
        ):
            raise ValueError(
                "Sort anchors by time and provide distinct training frames"
            )
        # Pick the lap number nearest the travelled distance. A small backward
        # scatter is tolerated for tightly spaced observations, never a branch jump.
        if self.closed:
            arc += self.total * np.rint(
                (arc[0] + mileage - mileage[0] - arc) / self.total
            )
        if arc[-1] <= arc[0] or np.any(
            np.diff(arc) < -min(4.0, 0.25 * self.options["window_m"])
        ):
            raise ValueError(
                "Training stations run backwards. Check road direction and layout"
            )
        residual = arc - mileage
        if np.any(
            np.abs(np.diff(residual))
            > self.options["window_m"] + 0.15 * np.diff(mileage)
        ) or abs(residual[-1] - residual[0]) > self.options["window_m"] + 0.15 * (
            mileage[-1] - mileage[0]
        ):
            raise ValueError(
                "Inconsistent training stations. Check track direction, layout or GPS clock"
            )
        self.progress = distance + np.interp(t, fit[:, 0], residual)
        if not self.closed and (
            min(self.progress) < -self.options["window_m"]
            or max(self.progress) > self.total + self.options["window_m"]
        ):
            raise ValueError("Open map too short for this part of the lap")
        return self.grade[self.indices(self.progress)]

    def rolling_scale(self, raw, yaw, accel, cfg, filt):
        blend = self.options["wheel_blend"]
        if not blend:
            return np.ones(len(raw))
        axle = cfg.get("driven_axle")
        if axle not in ("front", "rear"):
            raise ValueError(
                "Calibrated non-driven wheel pair required for wheel_blend"
            )
        # A ratio cancels fixed wheel diameter / CAN channel calibration.
        wheels = ["FL", "FR"] if axle == "rear" else ["RL", "RR"]
        ratio = filt((raw[wheels[0]] + raw[wheels[1]]) / 2.0, 6.0) / raw["speed"]
        quiet = (
            (abs(np.rad2deg(yaw)) < 5)
            & (raw["brake"] < 3)
            & (accel > 0.003)
            & (accel < 0.32)
            & (ratio > 0)
        )
        if np.diff(raw["t"])[quiet[:-1]].sum() < 1.0:
            raise ValueError(
                "Insufficient straight rolling observations for wheel_blend"
            )
        median = np.median(ratio[quiet])
        if np.median(abs(ratio[quiet] - median)) > 0.04 * median:
            raise ValueError("Unsteady wheel ratios on calibration straights")
        return 1.0 + blend * np.clip(ratio / median - 1.0, -0.04, 0.01)

    def indices(self, s):
        if self.closed:
            s = s % self.total
        return np.clip(
            np.searchsorted(self.stations, s, side="right") - 1,
            0,
            len(self.lengths) - 1,
        )

    def project(self, p):
        # Limit local refinements to avoid jumping to a neighbouring section.
        ref = self.progress
        s = ref.copy()
        w = self.options["window_m"]
        for step in range(9):
            i = self.indices(s)
            u = s % self.total if self.closed else s
            travel = dot(p - self.xy[i], self.tangent[i])
            ds = self.stations[i] + travel - u
            if step >= 3:
                # Solve dot(p-C(s), T(s))=0 with T linearly interpolated
                # between vertices. Normalization does not change that zero.
                f = np.clip((u - self.stations[i]) / self.lengths[i], 0, 1)[:, None]
                dt = self.forward[i + 1] - self.forward[i]
                T = self.forward[i] + f * dt
                delta = p - (self.xy[i] + self.tangent[i] * f * self.lengths[i, None])
                derivative = dot(self.tangent[i], T) - dot(delta, dt) / self.lengths[i]
                ds = dot(delta, T) / np.maximum(0.2, derivative)
            s = np.clip(s + ds, ref - w, ref + w)
            if not self.closed:
                s = np.clip(s, 0, self.total)
        i = self.indices(s)
        u = s % self.total if self.closed else s
        f = np.clip((u - self.stations[i]) / self.lengths[i], 0, 1)[:, None]
        q = self.a[i] * (1 - f) + self.a[i + 1] * f
        n = left(unit(self.forward[i] * (1 - f) + self.forward[i + 1] * f))
        side = dot(p - q[:, :2], n)
        l, r = q[:, 3] - side, q[:, 4] + side
        normal = n * np.where(l <= r, 1.0, -1.0)[:, None]
        clipped = (np.abs(s - ref) >= w - 1.0e-6) | (
            np.abs(dot(p - q[:, :2], left(n))) > 0.05
        )
        if not self.closed:
            # A tangent projection beyond the final vertex has no known road.
            longitudinal = dot(p - q[:, :2], self.tangent[i])
            clipped |= ((s == 0) & (longitudinal < -0.05)) | (
                (s == self.total) & (longitudinal > 0.05)
            )
        return s, side, np.minimum(l, r), normal, clipped

    def refine(self, t, xy, base, direction, B, D, DD, A, fit, cfg):
        # Orient the two independent uncertainties along and across the road.
        # Damping only the drift leaves measured fast variations in the base pose.
        interp = lambda y, tm: np.stack([np.interp(tm, t, k) for k in y.T], axis=1)
        dt = np.median(np.diff(t))
        stride = max(1, round(0.12 / dt))
        gp = np.arange(0, len(t), max(1, round(0.48 / dt)))
        ref = self.tangent[self.indices(np.interp(fit[:, 0], t, self.progress))]
        # Sustained disagreement with the measured training poses indicates
        # a locally unreliable fixes stream. Outliers receive bounded leverage.
        disagreement = norm(fit[:, 1:3] - interp(xy, fit[:, 0]))
        gps_floor = np.interp(t[gp], fit[:, 0], disagreement)
        gps_sigma = np.hypot(cfg["gps_sigma_m"], 2 * gps_floor)
        a = fit[:, 1:3] - interp(base, fit[:, 0])
        drift = np.median(a, axis=0)
        base = base + drift
        a -= drift
        # The anchor scale is its longitudinal sigma. Treat lateral features as
        # tighter only if the input supports doing so.
        axes = [ref, left(ref)]
        training = [axis(A, r) for r in axes]
        goal = [dot(a, r) for r in axes]
        sigma = [fit[:, 3], fit[:, 3] * self.options["lateral_sigma_factor"]]
        g = xy[gp] - base[gp]
        tangent = np.c_[np.cos(direction), np.sin(direction)]
        j = np.unique(np.r_[np.arange(0, D.shape[0], stride), D.shape[0] - 1])
        h = np.unique(np.r_[np.arange(0, DD.shape[0], stride), DD.shape[0] - 1])
        regular = [
            axis(D[j], tangent[j]) / cfg["drift_mps"],
            axis(D[j], left(tangent[j])) / cfg["drift_mps"],
            axis(DD[h], tangent[h]) / cfg["drift_mps2"],
            axis(DD[h], left(tangent[h])) / cfg["drift_mps2"],
        ]
        gps = [axis(B[gp], np.broadcast_to(r, g.shape)) for r in np.eye(2)]
        prior = vstack(regular)
        H = prior.T @ prior
        w = np.zeros(2 * B.shape[1])

        def corrected():
            return base + B @ w.reshape(2, -1).T

        for it in range(64):
            mats, values = [], []

            def add(M, y, weight):
                mats.append(diags(weight) @ M)
                values.append(y * weight)

            err = norm(corrected()[gp] - xy[gp])
            # Treat coherent large GPS departures as weak diagnostics.
            scale = gps_sigma
            weight = 1 / (scale * np.hypot(1, err / scale))
            for k in range(2):
                add(gps[k], g[:, k], weight)
                a0 = training[k] @ w - goal[k]
                mult = (
                    1 / np.sqrt(np.hypot(1, a0 / (2 * sigma[k])))
                    if it
                    else np.ones(len(a0))
                )
                add(training[k], goal[k], mult / sigma[k])
            if it:
                s, side, margin, normal, limit = self.project(corrected())
                violation = self.options["margin_m"] - margin
                # A smooth one-sided loss avoids toggling the active set from
                # one solve to the next. Include both sides of a short excursion.
                eps = 0.055
                idx = np.flatnonzero((violation > -9 * eps) & ~limit)
                if len(idx):
                    z = violation[idx] / eps
                    slope = expit(z)
                    constr = axis(B[idx], normal[idx])
                    target = constr @ w - eps * np.logaddexp(0, z) / slope
                    add(
                        constr,
                        target,
                        slope * np.sqrt(dt / 0.06) / self.options["edge_sigma_m"],
                    )
            M = vstack(mats, format="csr")
            u = spsolve((H + M.T @ M).tocsc(), M.T @ np.concatenate(values))
            if not np.isfinite(u).all():
                raise ValueError(
                    "Singular map fit. Check anchor spread and map registration"
                )
            delta = np.max(np.abs(w - u))
            w = 0.42 * w + 0.58 * u if it else u
            if it > 3 and delta < 1.0e-5:
                break
        pos = corrected()
        s, side, margin, normal, limit = self.project(pos)
        if limit.any():
            raise ValueError(
                "Projection exceeded the local window. Review station assignment first"
            )
        report = dict(
            options=self.options,
            length_xy_m=float(self.total),
            max_gps_sigma_m=float(gps_sigma.max()),
            iterations=it + 1,
            last_change_m=float(delta),
            converged=bool(delta < 1.0e-5),
            peak_shift_m=float(norm(pos - xy).max()),
            min_margin_m=float(margin.min()),
            min_margin_time_s=float(t[margin.argmin()]),
            points_below_target=int(np.sum(margin < self.options["margin_m"])),
            distance_outside_m=float(max(0.0, -margin.min())),
            margin_scope="vehicle reference point only",
        )
        return pos, dict(station_m=s, lateral_m=side, margin_m=margin), report


def scores(road, t, rows, path):
    if not len(rows):
        return None
    s = np.interp(rows[:, 0], t, road.progress)
    u = road.tangent[road.indices(s)]
    delta = (
        np.c_[
            np.interp(rows[:, 0], t, path[:, 0]), np.interp(rows[:, 0], t, path[:, 1])
        ]
        - rows[:, 1:3]
    )
    return dict(
        along=distribution(dot(delta, u)), lateral=distribution(dot(delta, left(u)))
    )
