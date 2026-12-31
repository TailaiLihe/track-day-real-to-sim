# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Metre-based section exercise. No input downloads and no project data.

Build a strip from a local XY centreline and a bank/crown at each station.
Road and curb corners are shared geometrically, paint and tooth pitch are
independent. The XY footprint test is for one level of road only.
"""
import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass, field
import json
import math
import struct
from pathlib import Path

COLUMNS = "x_m y_m z_m left_m right_m bank_pct crown_m".split()
SNAP = 1e-5
LEFT, RIGHT = 1, -1


def as_float3(point):
    """Round to Blender mesh precision before validating the XY projection."""
    return struct.unpack("=3f", struct.pack("=3f", *point))


def number(x):
    if isinstance(x, bool) or not math.isfinite(float(x)):
        raise ValueError(f"Expected a finite number, got {x!r}")
    return float(x)


def mix(a, b, u):
    if u == 0. or u == 1.:
        return tuple(a if u == 0. else b)
    return tuple(p + (q-p)*u for p, q in zip(a, b))


def smooth(u):
    u = max(0., min(1., u))
    return u*u*(3.-2.*u)


def unit(a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = math.hypot(dx, dy)
    if d < 1.e-5:
        raise ValueError("Coincident XY stations or hairpin cusp")
    return dx/d, dy/d


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def bounds(poly):
    return (min(p[0] for p in poly), min(p[1] for p in poly),
            max(p[0] for p in poly), max(p[1] for p in poly))


def clipped_area(poly, box):
    """Area of a convex XY polygon clipped by a CCW convex footprint."""
    for a, b in zip(box, box[1:] + box[:1]):
        if not poly:
            return 0.
        out = []
        start = poly[-1]
        prev = cross(a, b, start)
        for end in poly:
            h = cross(a, b, end)
            if (prev >= 0) != (h >= 0):
                out.append(mix(start[:2], end[:2], prev/(prev-h)))
            if h >= 0:
                out.append(end)
            start, prev = end, h
        poly = out
    return sum(abs(cross(poly[0], poly[k], poly[k+1]))*.5
               for k in range(1, len(poly)-1))


@dataclass
class Strip:
    name: str
    verts: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    paint: list = field(default_factory=list)
    uv: list = field(default_factory=list)
    support_z: list = field(default_factory=list)

    def backed(self, embed_m=.04):
        """Close this strip vertically below both the top and its support.

        No offset along tilted normals. Each XY footprint stays identical,
        even on steep teeth and when the shoulder is level above a bank.
        """
        embed = number(embed_m)
        if embed <= 0 or len(self.support_z) != len(self.verts) or not self.faces:
            raise ValueError("Provide a support height per vertex and positive embed depth")
        n = len(self.verts)
        out = Strip(self.name, list(self.verts), list(self.faces), list(self.paint), list(self.uv))
        for (x, y, z), ground in zip(self.verts, self.support_z):
            base = (x, y, min(ground, z)-embed)
            if as_float3(base)[2] >= as_float3((x,y,z))[2]:
                raise ValueError("Backing too thin at this elevation")
            out.verts.append(base)
        boundary = {}
        for j, face in enumerate(self.faces):
            uv = self.uv[4*j:4*j+4]
            out.faces.append(tuple(v+n for v in reversed(face)))
            out.paint.append(self.paint[j])
            out.uv.extend(reversed(uv))
            for a, b in zip(face, face[1:]+face[:1]):
                if (b, a) in boundary:
                    del boundary[b, a]
                else:
                    boundary[a, b] = self.paint[j]
        for (a, b), paint in boundary.items():
            out.faces.append((b, a, a+n, b+n))
            out.paint.append(paint)
            length = math.dist(out.verts[a][:2], out.verts[b][:2])
            da = out.verts[a][2]-out.verts[a+n][2]
            db = out.verts[b][2]-out.verts[b+n][2]
            out.uv.extend(((length, db), (0., da), (0., 0.), (length, 0.)))
        return out

    def quad(self, ids, paint, uv):
        x = [self.verts[i] for i in ids]
        f32 = list(map(as_float3, x))
        if (min(cross(p[j-1], p[j], p[(j+1) % 4]) for p in (x, f32)
                for j in range(4)) <= 1.e-12):
            raise ValueError(f"{self.name} folded or degenerate near {x[0]}."
                             " Check station order, width, bend radius and the profile.")
        self.faces.append(ids)
        self.paint.append(paint)
        self.uv.extend(uv)


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        data = csv.reader(f)
        if next(data, []) != COLUMNS:
            raise ValueError("Expected " + ",".join(COLUMNS))
        return [tuple(number(x) for x in row) for row in data if row]


class Course:
    def __init__(self, rows, closed=False, line_m=.14, inset_m=0.):
        self.line = number(line_m)
        self.inset = number(inset_m)
        if self.inset < 0 or 0 < self.inset < .001:
            raise ValueError("Line inset must be zero or >= 0.001 m")
        self.closed = closed
        self.rows = [tuple(map(number, r)) for r in rows]
        if not .01 <= self.line <= 1. or any(len(r) != 7 for r in self.rows):
            raise ValueError("Use seven columns and a line width of 0.01 to 1 m")
        if closed and self.rows and self.rows[0] == self.rows[-1]:
            self.rows.pop()
        n = len(self.rows)
        if n < (4 if closed else 2):
            raise ValueError("Not enough sections")
        if any(min(r[3], r[4]) < self.line+self.inset+.15 or abs(r[5]) > 100.
               or abs(r[6]) > min(r[3], r[4]) for r in self.rows):
            raise ValueError("Check left/right widths, bank in percent and crown in metres")
        seq = self.rows + self.rows[:int(closed)]
        self.s = [0.]
        self.normals = []
        direction = []
        for a, b in zip(seq, seq[1:]):
            direction.append(unit(a, b))
            self.s.append(self.s[-1]+math.dist(a[:2], b[:2]))
        self.length = self.s[-1]
        for i in range(n):
            v = direction[(i-1) % len(direction)] if i or closed else direction[0]
            w = direction[i % len(direction)] if i+1 < n or closed else direction[-1]
            dx, dy = unit((0., 0.), (v[0]+w[0], v[1]+w[1]))
            self.normals.append((-dy, dx))

    def idx(self, s):
        if not 0. <= s <= self.length:
            raise ValueError(f"Station {s:.4f} outside [0, {self.length:.4f}]")
        i = min(len(self.s)-2, bisect_right(self.s, s)-1)
        return i, (i+1) % len(self.rows), (s-self.s[i])/(self.s[i+1]-self.s[i])

    def point(self, i, u):
        x, y, z, l, r, bank, c = self.rows[i]
        dx, dy = self.normals[i]
        return (x+u*dx, y+u*dy, z+.01*bank*u-c*(u/(l if u >= 0 else r))**2)

    def base(self, s, side, outside=0.):
        # Continue the bank tangent beyond the edge, stop the parabolic crown.
        def edge(i):
            h = self.rows[i][3 if side == LEFT else 4]
            x, y, z = self.point(i, side*h)
            dx, dy = self.normals[i]
            return (x+side*outside*dx, y+side*outside*dy,
                    z+side*.01*self.rows[i][5]*outside)
        i, j, t = self.idx(s)
        return mix(edge(i), edge(j), t)

    def square(self, s, side, outside, size):
        """Centre offset measured from paved edge. Negative is on the track."""
        if size <= 0:
            raise ValueError("Expected a positive footprint")
        p = self.base(s, side, outside)
        i, j, t = self.idx(s)
        nx, ny = unit((0., 0.), mix(self.normals[i], self.normals[j], t))
        return [(p[0]+size*.5*(u*ny+v*nx), p[1]+size*.5*(-u*nx+v*ny))
                for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))]

    def road(self, divisions=6):
        part = Strip("01 • Road")
        pad = int(self.inset > 0.)
        span = 2*divisions+3+2*pad
        columns = []
        for i, row in enumerate(self.rows):
            l, r = row[3], row[4]
            ru, lu = r-self.inset, l-self.inset
            us = [-ru] + [(ru-self.line)*j/divisions for j in range(-divisions, 0)]
            us += [(lu-self.line)*j/divisions for j in range(divisions+1)] + [lu]
            if pad:
                us = [-r] + us + [l]
            columns.append(us)
            part.verts.extend(self.point(i, u) for u in us)
        for i, s in enumerate(self.s[:-1]):
            k = (i+1) % len(self.rows)
            for j in range(span-1):
                a, b = i*span+j, k*span+j
                # Forward then left. Write the full final station in UV at the seam.
                uv = [(columns[q][v], p) for q, v, p in
                      ((i, j, s), (k, j, self.s[i+1]), (k, j+1, self.s[i+1]), (i, j+1, s))]
                part.quad((a, b, b+1, a+1),
                          "White" if j in (pad, span-2-pad) else "Asphalt", uv)
        return part

    def overlap(self, footprint):
        """Total plan area over the paved envelope, including both edge lines."""
        if len(footprint) < 3 or any(cross(footprint[i-1], p, footprint[(i+1) % len(footprint)])
                                    <= 0 for i, p in enumerate(footprint)):
            raise ValueError("Use convex CCW footprints")
        x, y, xx, yy = bounds(footprint)
        area = 0.
        for s, t in zip(self.s, self.s[1:]):
            quad = [self.base(s, RIGHT), self.base(t, RIGHT),
                    self.base(t, LEFT), self.base(s, LEFT)]
            a, b, c, d = bounds(quad)
            if not (a >= xx or c <= x or b >= yy or d <= y):
                area += clipped_area(quad, footprint)
        return area

    def curb(self, spec, label):
        try:
            return self._curb(label, **spec)
        except TypeError as exc:
            raise ValueError(f"Invalid keys in curb {label}: {exc}") from exc

    def _curb(self, label, *, side, start_m, end_m, kind, width_m, height_m,
              pitch_m=1., teeth_per_paint=1, taper_m=.8, rise=.15, first="Red",
              gap_m=0., height_base="support", profile=None):
        sign = {"L": LEFT, "R": RIGHT}.get(side)
        a, b, width, height, pitch, taper, rise = map(number,
            (start_m, end_m, width_m, height_m, pitch_m, taper_m, rise))
        gap = number(gap_m)
        if gap < 0 or height_base not in ("support", "edge"):
            raise ValueError("gap_m must be non-negative. height_base must be support or edge")
        if (not sign or kind not in ("flat", "raised", "saw") or
                first not in ("Red", "White", "Yellow") or
                not (0 <= a < b <= self.length and width >= .05 and 0 <= height <= .5
                     and .04 <= pitch <= 10. and .01 <= taper <= (b-a)/2 and .03 <= rise <= .97)
                or type(teeth_per_paint) is not int or not 1 <= teeth_per_paint <= 32):
            raise ValueError(f"Invalid side, extent or section in {label}")
        if kind != "saw" and teeth_per_paint != 1:
            raise ValueError("teeth_per_paint applies to saw profiles only")
        if kind == "saw" and height <= 0:
            raise ValueError("Saw height must be positive")
        # Measure arc at the paved edge in 3D, regardless of any inset.
        def snap(value):
            q = bisect_right(self.s, value)
            nearest = min(self.s[max(q-1, 0):q+1], key=lambda x: abs(value-x))
            return nearest if abs(nearest-value) < SNAP else value
        a, b = snap(a), snap(b)
        st = [a] + [s for s in self.s if a < s < b] + [b]
        arc = [0.]
        for s, t in zip(st, st[1:]):
            arc.append(arc[-1]+math.dist(self.base(s, sign), self.base(t, sign)))
        count = max(1, int(arc[-1]/(pitch*teeth_per_paint)+.5))
        seg = count*teeth_per_paint
        dt = arc[-1]/seg
        if seg > 100000:
            raise ValueError("Split this section into smaller spans")
        # Include the centreline stations so a curb never shortcuts a corner.
        cuts = [k*dt for k in range(seg)] + [arc[-1]]
        if kind == "saw":
            cuts += [(k+rise)*dt for k in range(seg)]
        else:
            cuts += [(k+t)*dt for k in range(seg) for t in (.25, .5, .75)]
        cuts.extend([min(taper, arc[-1]*.5), max(arc[-1]*.5, arc[-1]-taper)])
        cuts.sort()
        # Snap nearly identical changes to a section boundary.
        samples = list(arc)
        prev = -1.
        for d in cuts:
            q = bisect_right(arc, d)
            if d-prev > SNAP and min(abs(d-v) for v in arc[max(q-1, 0):q+1]) > SNAP:
                samples.append(d)
                prev = d
        samples.sort()
        part = Strip(f"{label} • {side} • {kind}")
        columns = (0., .08, .20, .36, .56, .70, .80, .89, .96, 1.)
        shapes = {"flat": (0., .8, 1., 1., 1., 1., 1., 1., .85, .2),
                  "raised": (0., .07, .28, .57, .88, 1., .97, .77, .39, .08),
                  "saw": (0., .16, .51, .85, .98, 1., 1., .99, .75, .14)}
        if profile is not None:
            # Pairs: fraction of width from the road, fraction of the peak height.
            if (kind != "raised" or not isinstance(profile, list) or not 3 <= len(profile) <= 65
                    or any(not isinstance(pair, list) or len(pair) != 2 for pair in profile)):
                raise ValueError("Use 3 to 65 [width, height] pairs for a raised profile")
            columns, heights = zip(*[tuple(map(number, pair)) for pair in profile])
            if (columns[0] != 0. or columns[-1] != 1. or
                    any(u >= v for u, v in zip(columns, columns[1:])) or
                    heights[0] != 0. or min(heights) < 0. or max(heights) != 1.):
                raise ValueError("Profile must span 0 to 1, increase in width, start at zero and peak at 1")
            shapes[kind] = heights
        total = 0.
        for k, d in enumerate(samples):
            i = min(len(arc)-2, bisect_right(arc, d)-1)
            s = st[i]+(st[i+1]-st[i])*(d-arc[i])/(arc[i+1]-arc[i])
            s = min(b, max(a, s))
            phase = d/dt % 1.
            f = min(phase/rise, (1.-phase)/(1.-rise)) if kind == "saw" else 1.
            amp = height*f*smooth(min(d, arc[-1]-d)/taper)
            total = max(total, amp)
            for frac, h in zip(columns, shapes[kind]):
                x, y, z = self.base(s, sign, gap+width*frac)
                part.support_z.append(z)
                if height_base == "edge":
                    z = self.base(s, sign)[2]
                part.verts.append((x, y, z+h*amp))
            if k:
                dp = samples[k-1]
                block = min(count-1, int((d+dp)*.5/(dt*teeth_per_paint)))
                color = (first if first == "Yellow" or block % 2 == 0
                         else ("White" if first == "Red" else "Red"))
                m = len(columns)
                for j in range(m-1):
                    lo = (k-1)*m+j
                    hi = lo+m
                    u, v = width*columns[j], width*columns[j+1]
                    ids = (lo, hi, hi+1, lo+1)
                    uv = [(u, dp), (u, d), (v, d), (v, dp)]
                    part.quad(ids[::sign], color, uv[::sign])
        return part, dict(side=side, kind=kind, arc_m=arc[-1],
                          paint_blocks=1 if first == "Yellow" else count,
                          teeth=seg if kind == "saw" else 0,
                          pitch_m=dt, reference=height_base, gap_m=gap,
                          first_peak_offset_m=gap+width*columns[shapes[kind].index(1.)],
                          highest_above_reference_m=total)


def sample():
    """Invented right bend. Coordinates have no associated place or datum."""
    rows = []
    x = y = 0.
    for i in range(161):
        s = i*.5
        if i:
            rot = min(1.36, max(0., (s-.25-10.)/38.))
            x += .5*math.sin(rot)
            y += .5*math.cos(rot)
        rows.append(tuple(round(v, 7) for v in
            (x, y, .019*s+.45*math.sin(.077*s), 5.35, 5.35,
             1.7 + 3.2*smooth((s-8.)/23.) - 3.8*smooth((s-53.)/19.), .025)))
    settings = dict(closed=False, line_m=.14, curbs=[
        dict(side="R", start_m=6., end_m=32., kind="saw", width_m=1.04, height_m=.058,
             pitch_m=.79, teeth_per_paint=1, taper_m=1.3, rise=.12),
        dict(side="R", start_m=34., end_m=54., kind="raised", width_m=.92, height_m=.10,
             first="Yellow", taper_m=2.0, pitch_m=1.0),
        dict(side="L", start_m=14., end_m=30., kind="flat", width_m=1.50, height_m=.009,
             taper_m=1.5, pitch_m=1.2),
        dict(side="L", start_m=39., end_m=67., kind="saw", width_m=.98, height_m=.044,
             pitch_m=.22, teeth_per_paint=5, rise=.17, taper_m=1.1)
    ], markers=[
        dict(s_m=s, side="L", outside_m=.53, size_m=.36)
        for s in (9., 12., 33., 36.)])
    return rows, settings


def load_inputs(source):
    if source is None:
        return sample()
    return (read_csv(source/"sections.csv"),
            json.loads((source/"layout.json").read_text(encoding="utf-8")))


def build(rows, layout):
    if not isinstance(layout, dict):
        raise ValueError("layout.json must contain one object")
    for key in ("curbs", "markers"):
        values = layout.get(key, [])
        if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
            raise ValueError(f"{key} must be an array of objects")
    if set(layout) - {"closed", "line_m", "inset_m", "curbs", "markers"}:
        raise ValueError("Unrecognized layout keys")
    closed = layout.get("closed", False)
    if not isinstance(closed, bool):
        raise ValueError("closed must be a JSON Boolean")
    road = Course(rows, closed, layout.get("line_m", .14), layout.get("inset_m", 0.))
    parts = [road.road()]
    curb_info, spans, markers = [], [], []
    for i, spec in enumerate(layout.get("curbs", [])):
        part, info = road.curb(spec, f"{i+2:02d}")
        start, end = number(spec["start_m"]), number(spec["end_m"])
        for side, a, b in spans:
            if side == spec["side"] and max(a, start) < min(b, end):
                raise ValueError("Curb intervals overlap on the same side")
        spans.append((spec["side"], start, end))
        parts.append(part)
        curb_info.append(info)
    for m in layout.get("markers", []):
        if set(m) != {"s_m", "side", "outside_m", "size_m"} or m["side"] not in ("L", "R"):
            raise ValueError("Expected s_m, side (L/R), outside_m, size_m in each marker")
        side = LEFT if m["side"] == "L" else RIGHT
        st, offset, w = [number(m[k]) for k in ("s_m", "outside_m", "size_m")]
        area = road.overlap(road.square(st, side, offset, w))
        markers.append(dict(side=m["side"], s_m=st, outside_m=offset, size_m=w,
                            overlap_m2=area, clear=area < 1.e-8))
    report = dict(closed=closed, length_xy_m=road.length, line_m=road.line, inset_m=road.inset,
                  sections=len(road.rows), faces=sum(len(p.faces) for p in parts),
                  curbs=curb_info, markers=markers, marker_count=len(markers), clear=all(m["clear"] for m in markers))
    return road, parts, report


def from_grid(positions, crossfalls, origin):
    """Join fit_grid.apply result to measured sections using point IDs, never row order."""
    def table(path, keys):
        rows = {}
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            fields = reader.fieldnames
            if not fields or set(fields) != set(keys) or len(fields) != len(keys):
                raise ValueError(f"{path.name}: expected " + ", ".join(keys))
            for row in reader:
                key = (row["id"] or "").strip()
                if not key or key in rows or None in row or None in row.values():
                    raise ValueError(f"{path.name} line {reader.line_num}: missing or duplicate ID or field")
                rows[key] = {k: number(row[k]) for k in keys if k != "id"}
        return rows
    xy = table(positions, ("id", "x", "y", "local_x_m", "local_y_m", "e_m", "n_m"))
    fields = table(crossfalls, ("id", "h_m", "left_m", "right_m", "bank_pct", "crown_m"))
    if set(xy) != set(fields):
        raise ValueError("Mismatching IDs between positions and cross sections")
    out = []
    origin = number(origin)
    for label, point in xy.items():
        f = fields[label]
        out.append((point["local_x_m"], point["local_y_m"], f["h_m"]-origin,
                    f["left_m"], f["right_m"], f["bank_pct"], f["crown_m"]))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    demo = sub.add_parser("demo", help="Generate an invented bend. Optionally supply the guide's layout.")
    demo.add_argument("--out-dir", required=True, type=Path)
    demo.add_argument("--layout", type=Path, help="Complete layout JSON for the invented 80 m bend")
    join = sub.add_parser("join", help="Join grid positions with supplied cross sections")
    join.add_argument("positions", type=Path)
    join.add_argument("measurements", type=Path)
    join.add_argument("--h0", type=float, required=True)
    join.add_argument("--closed", action="store_true")
    join.add_argument("--out-dir", type=Path, required=True)
    check = sub.add_parser("check")
    check.add_argument("source", type=Path)
    check.add_argument("--report", type=Path)
    args = p.parse_args()
    try:
        if args.action in ("demo", "join"):
            if args.action == "demo":
                rows, layout = sample()
                if args.layout:
                    layout = json.loads(args.layout.read_text(encoding="utf-8-sig"))
                    build(rows, layout)
            else:
                rows = from_grid(args.positions, args.measurements, args.h0)
                layout = dict(closed=args.closed, line_m=.14, curbs=[], markers=[])
                build(rows, layout)
            dest = args.out_dir
            dest.mkdir(parents=True, exist_ok=False)
            with (dest/"sections.csv").open("x", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([COLUMNS]+rows)
            (dest/"layout.json").write_text(json.dumps(layout, indent=2)+"\n", encoding="utf-8")
            print("Created sections.csv and layout.json.")
            return 0
        _, _, info = build(*load_inputs(args.source))
        payload = json.dumps(info, indent=2, allow_nan=False)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            with args.report.open("x", encoding="utf-8") as f:
                f.write(payload+"\n")
        print(payload)
        return 0 if info["clear"] else 3
    except (OSError, ValueError, KeyError, TypeError, csv.Error, OverflowError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
