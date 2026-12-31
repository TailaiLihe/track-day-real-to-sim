"""Use RPM / mean driven wheel speed to refine interpolated gear edges.

Absolute wheel calibration cancels in the ratio as long as every channel uses
one consistent scale. This is an optional timing aid for stepped gearboxes.
Keep the original gear display and reject edges without sustained support.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import median_filter


def estimate(
    t,
    rpm,
    gear_display,
    wheel_left,
    wheel_right,
    *,
    radius_s=1.05,
    support_s=0.10,
    min_rolling_mps=5.0,
    min_rpm=800,
):
    t, rpm, display, left, right = [
        np.asarray(a, dtype=float)
        for a in (t, rpm, gear_display, wheel_left, wheel_right)
    ]
    if (
        t.ndim != 1
        or len(t) < 6
        or np.any(np.diff(t) <= 0)
        or any(
            a.shape != t.shape or not np.isfinite(a).all()
            for a in (t, rpm, display, left, right)
        )
    ):
        raise ValueError("Expected equal length, finite arrays with increasing times")
    if (
        not np.isfinite([radius_s, support_s, min_rolling_mps, min_rpm]).all()
        or radius_s <= support_s
        or support_s <= 0
        or min_rolling_mps <= 0
        or min_rpm < 0
    ):
        raise ValueError("Invalid shift timing bounds")
    rate = 1.0 / np.median(np.diff(t))
    shown = median_filter(
        np.rint(display).astype(int),
        size=2 * int(0.04 * rate + 0.5) + 1,
        mode="nearest",
    )
    gear = shown.copy()
    mean_speed = 0.5 * (left + right)
    valid = (
        (rpm > min_rpm)
        & (mean_speed > min_rolling_mps)
        & (shown > 0)
        & (left > 0)
        & (right > 0)
    )
    ratio = np.divide(rpm, mean_speed, out=np.zeros_like(t), where=valid)
    ratio = median_filter(ratio, size=3, mode="nearest")
    centers = {}
    for k in np.unique(shown[valid]):
        r = ratio[(shown == k) & valid & (abs(display - k) < 0.10)]
        if len(r) < max(6, round(0.4 * rate)):
            continue
        m = np.median(r)
        if m > 0 and np.median(abs(r - m)) < 0.04 * m:
            centers[int(k)] = float(m)
    changes = np.flatnonzero(np.diff(shown)) + 1
    events = []
    support = max(2, round(support_s * rate))
    for j, index in enumerate(changes):
        a, b = int(shown[index - 1]), int(shown[index])
        mark = int(index)
        reason = "display_only"
        if (
            abs(a - b) == 1
            and a in centers
            and b in centers
            and centers[min(a, b)] > 1.06 * centers[max(a, b)]
        ):
            old, new = centers[a], centers[b]
            q = (ratio - old) / (new - old)
            # Demand a directed crossing of 50% with evidence on both sides.
            options = np.flatnonzero((q[:-1] < 0.5) & (q[1:] >= 0.5)) + 1
            options = options[abs(t[options] - t[index]) <= radius_s]
            candidates = []
            for i in options:
                if i < 2 * support or i + 2 * support > len(t):
                    continue
                if j > 0 and i <= events[-1]["index"] + support:
                    continue
                if j + 1 < len(changes) and i >= changes[j + 1] - support:
                    continue
                if not np.all(valid[i - 2 * support : i + 2 * support]):
                    continue
                pre = float(np.median(abs(q[i - 2 * support : i - support])))
                post = float(np.median(abs(1 - q[i + support : i + 2 * support])))
                if max(pre, post) < 0.30:
                    candidates.append((pre + post + 0.1 * abs(t[index] - t[i]), int(i)))
            if candidates:
                _, mark = min(candidates)
                reason = "ratio_supported"
        if mark < index:
            gear[mark:index] = b
        else:
            gear[index:mark] = a
        events.append(
            dict(
                index=mark,
                gear_from=a,
                gear_to=b,
                displayed_s=float(t[index]),
                time_s=float(t[mark]),
                offset_s=float(t[mark] - t[index]),
                source=reason,
            )
        )
    if np.any(np.diff([e["index"] for e in events]) <= 0):
        raise ValueError("Non-chronological shift times")
    return gear, events, centers
