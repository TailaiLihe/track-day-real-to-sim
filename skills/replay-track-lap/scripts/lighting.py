"""Discrete brake events and shutter-safe key times. Runs inside Blender without SciPy."""

from bisect import bisect_left, bisect_right
from math import ceil, isfinite


def lamp_plan(times, states, fps):
    """Left-held telemetry at the output sample times. Frames and edges are 1-based."""
    t, s = list(map(float, times)), list(map(float, states))
    if (
        type(fps) is not int
        or fps <= 0
        or len(t) != len(s)
        or len(t) < 2
        or not all(map(isfinite, t))
        or abs(t[0]) > 1e-6
        or any(a >= b for a, b in zip(t, t[1:]))
        or any(v not in (0.0, 1.0) for v in s)
    ):
        raise ValueError(
            "Expected increasing lap seconds, binary switch and integer fps"
        )
    t[0] = 0.0
    count = ceil(t[-1] * fps - 1e-7)
    if count < 1:
        raise ValueError("Lap shorter than the output clock tolerance")
    sample_times = [i / fps for i in range(count)]
    # Common decimal CSV rounding tolerance only. Never interpolate a switch.
    tol = 1e-8
    sampled = [int(s[bisect_right(t, u + tol) - 1]) for u in sample_times]
    keys, edges, unseen = [], [], []
    for j, value in enumerate(sampled):
        if j == 0 or value != sampled[j - 1]:
            # Place the hold boundary half way between frames. For a centred
            # shutter shorter than one frame both neighbours remain constant.
            keys.append((j + 0.5, value))
            if j:
                edges.append(j + 1)
    # If several edges occur before one camera sample, only the last can
    # be represented and only if the frame actually changes state.
    used = set()
    for i in range(len(t) - 1, 0, -1):
        if s[i] == s[i - 1]:
            continue
        j = bisect_left(sample_times, t[i] - tol)
        if j + 1 not in edges or j in used:
            unseen.append(dict(t=t[i], state=int(s[i])))
        used.add(j)
    unseen.reverse()
    return dict(states=sampled, keys=keys, edges=edges, unresolved=unseen)


def report(times, pressure, p_gate, states, fps, source):
    """Report disagreements. Pressure is a diagnostic and cannot dim an active switch."""
    plan = lamp_plan(times, states, fps)
    events = []
    start = None
    for i in range(len(times) + 1):
        value = i < len(states) and bool(states[i])
        if value and start is None:
            start = i
        elif not value and start is not None:
            events.append(
                dict(
                    on_s=float(times[start]),
                    off_s=float(times[i]) if i < len(times) else None,
                    peak_pressure_bar=float(max(pressure[start:i])),
                    pressure_overlap=any(map(bool, p_gate[start:i])),
                )
            )
            start = None
    return dict(
        source=source,
        events=events,
        frame_edges=plan["edges"],
        first_state=plan["states"][0],
        unresolved=plan["unresolved"],
        pressure_gate_disagreement_s=sum(
            float(b - a)
            for a, b, p, s in zip(times, times[1:], p_gate, states)
            if bool(p) != bool(s)
        ),
    )
