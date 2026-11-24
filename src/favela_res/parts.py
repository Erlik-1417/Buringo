"""Architectural parts: frame + brick floors, terrace/parapet edges, stair rooms, external stairs, laundry.

Code below the marker is copied verbatim from the frozen src/build_composition_test_v2.py (lines 301-453).
"""
import math

from .core import K, MB, CLEAR, OPEN, H, COMP  # noqa: F401

# ---- verbatim from build_composition_test_v2.py ----
def comps():
    return {c: MB() for c in COMP}


def frame_floor(S, Wm, O, rect, z0, ops, st, rec):
    """Concrete frame (0.20 m columns, 0.30 m ring beam) + brick infill 0.14 m inset 3 cm, real openings."""
    x0, y0, x1, y1 = rect
    cz = z0 + CLEAR - 0.30
    side_defs = {"front": ("x", x0, x1, y0, -1), "back": ("x", x0, x1, y1 - 0.2, +1),
                 "left": ("y", y0, y1, x0, -1), "right": ("y", y0, y1, x1 - 0.2, +1)}
    cols = set()
    for side, (axis, a0, a1, c0, out) in side_defs.items():
        start = x0 if axis == "x" else y0
        holes = [(start + u, start + u + OPEN[k]["w"]) for u, k in ops.get(side, [])]
        pos = [a0, a1 - 0.2]
        span = a1 - a0
        if span > 4.3:
            want = a0 + span / 2 - 0.1
            cands = [want + d * 0.05 for d in range(-30, 31)]
            ok = [c for c in cands if a0 + 1.0 < c < a1 - 1.2 and all(c + 0.2 < h0 - 0.12 or c > h1 + 0.12 for h0, h1 in holes)]
            if ok:
                pos.append(min(ok, key=lambda c: abs(c - want)))
        pos = sorted(pos)
        for p in pos:
            cols.add((p, c0) if axis == "x" else (c0, p))
        for pa, pb in zip(pos, pos[1:]):
            lo, hi = pa + 0.2, pb
            hs = [(h0, h1) for h0, h1 in holes if h0 >= lo - 1e-6 and h1 <= hi + 1e-6]
            sub = [(u, k) for u, k in ops.get(side, []) if lo - 1e-6 <= start + u and start + u + OPEN[k]["w"] <= hi + 1e-6]
            holes_z = []
            for u, k in sub:
                o = OPEN[k]
                holes_z.append((start + u, start + u + o["w"], z0 + o["sill"], z0 + o["head"]))
                K.fill(O, axis, start + u, start + u + o["w"], c0 + 0.03, c0 + 0.17, out, z0 + o["sill"], z0 + o["head"], o["kind"], st)
                rec.append(dict(side=side, key=k, w=o["w"], h=round(o["head"] - o["sill"], 2), floor_z=round(z0, 2), frame=True))
            K.wall(Wm, axis, lo, hi, c0 + 0.03, c0 + 0.17, z0, cz, "Brick", holes_z)
            assert len(hs) == len(sub)
    for cx, cy in cols:
        S.box(cx, cy, z0, cx + 0.2, cy + 0.2, cz, "Concrete")
    S.box(x0, y0, cz, x1, y0 + 0.2, z0 + CLEAR, "Concrete"); S.box(x0, y1 - 0.2, cz, x1, y1, z0 + CLEAR, "Concrete")
    S.box(x0, y0 + 0.2, cz, x0 + 0.2, y1 - 0.2, z0 + CLEAR, "Concrete"); S.box(x1 - 0.2, y0 + 0.2, cz, x1, y1 - 0.2, z0 + CLEAR, "Concrete")
    return sorted(cols)


def exposed_edges(lo, up):
    """Edges of slab rect `lo` not carrying the walls of the upper rect `up` -> [(side, a0, a1)]."""
    X0, Y0, X1, Y1 = lo
    out = []
    for side, cov_on, a0, a1, c in (("front", abs(up[1] - Y0) < 1e-6 if up else False, X0, X1, (up[0], up[2]) if up else None),
                                    ("back", abs(up[3] - Y1) < 1e-6 if up else False, X0, X1, (up[0], up[2]) if up else None),
                                    ("left", abs(up[0] - X0) < 1e-6 if up else False, Y0, Y1, (up[1], up[3]) if up else None),
                                    ("right", abs(up[2] - X1) < 1e-6 if up else False, Y0, Y1, (up[1], up[3]) if up else None)):
        segs = [(a0, a1)]
        if up and cov_on:
            segs = [(a0, c[0]), (c[1], a1)]
        out += [(side, s0, s1) for s0, s1 in segs if s1 - s0 > 0.05]
    return out


def edge_guard(R, Dt, lo, side, a0, a1, z, kind, h, mat="Brick", cap=False, rough=False):
    X0, Y0, X1, Y1 = lo
    t = 0.12
    if side in ("left", "right"):
        a0, a1 = max(a0, Y0 + t), min(a1, Y1 - t)
    if a1 - a0 < 0.05:
        return
    if rough and kind == "brick" and h > 0.4:      # unfinished parapet: courses stop at different heights
        axis = "x" if side in ("front", "back") else "y"
        c0 = {"front": Y0, "back": Y1 - t, "left": X0, "right": X1 - t}[side]
        lens = [1.9, 1.4, 2.3, 1.7, 2.6]
        drops = [0.0, 0.0, -0.19, 0.0, -0.38, 0.0, -0.19]
        off = int(abs(a0) * 3 + len(side))
        x, k = a0, 0
        while x < a1 - 1e-6:
            x2 = min(a1, x + lens[(k + off) % len(lens)])
            if a1 - x2 < 0.6:
                x2 = a1
            K.wall(R, axis, x, x2, c0, c0 + t, z, z + max(0.2, h + drops[(k + off) % len(drops)]), mat)
            x, k = x2, k + 1
        return
    if kind == "rail":
        c = {"front": Y0 + 0.05, "back": Y1 - 0.05, "left": X0 + 0.05, "right": X1 - 0.05}[side]
        K.railing(Dt, "x" if side in ("front", "back") else "y", a0, a1, c, z, h)
        return
    axis = "x" if side in ("front", "back") else "y"
    c0 = {"front": Y0, "back": Y1 - t, "left": X0, "right": X1 - t}[side]
    K.wall(R, axis, a0, a1, c0, c0 + t, z, z + h, mat)
    if cap:
        K._B(R, axis, a0, a1, c0 - 0.025, c0 + t + 0.025, z + h, z + h + 0.05, "Concrete_Sill")


def stair_room(c, rect, z0, door, mat, rec):
    """Rooftop stair room: walls 2.30 m, real door, corrugated mono-pitch roof falling to the back."""
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    x0, y0, x1, y1 = rect
    side, u = door
    rec += K.storey_walls(Wm, O, x0, y0, x1, y1, z0, z0 + 2.30, {s: mat for s in ("front", "back", "left", "right")},
                          {side: [(u, "door80")]}, z0, dict(frame="Frame_Alu", door="Door_Metal_Grey"))
    S.box(x0, y0, z0 + 2.30, x1, y1, z0 + 2.40, "Concrete")
    R.slope(x0 - 0.15, x1 + 0.15, y0 - 0.25, z0 + 2.62, y1 + 0.10, z0 + 2.44, 0.03, "Corrugated")
    x = x0 - 0.15
    while x < x1 + 0.1:
        R.slope(x, x + 0.05, y0 - 0.25, z0 + 2.645, y1 + 0.10, z0 + 2.465, 0.03, "Corrugated")
        x += 0.16
    return z0 + 2.40


def ext_stair(S, Dt, xs0, xs1, yl0, yl1, z_land, down_dir, gz):
    """External concrete stair along local y on the strip xs0..xs1: landing yl0..yl1 at z_land, flight descending
    in down_dir (+1/-1 along y) to the ground (gz(x, y) = local ground height). Returns (foot_y, risers, riser)."""
    S.box(xs0, yl0, z_land - 0.15, xs1, yl1, z_land, "Concrete")
    for yy in (yl0, yl1 - 0.2):
        S.box(xs1 - 0.2 if xs1 > 0 else xs0, yy, min(gz(xs0, yy), z_land) - 0.3, (xs1 if xs1 > 0 else xs0 + 0.2), yy + 0.2, z_land - 0.15, "Concrete")
    ystart = yl0 if down_dir < 0 else yl1
    g = gz((xs0 + xs1) / 2, ystart + down_dir * 2.5)
    n = max(3, int(math.ceil((z_land - g) / 0.185)))
    r = (z_land - g) / n
    tread = 0.27
    for i in range(1, n):
        zt = z_land - i * r
        ya = ystart + down_dir * (i - 1) * tread
        yb = ya + down_dir * tread
        S.box(xs0, min(ya, yb), min(zt - r - 0.14, gz(xs0, ya) - 0.1), xs1, max(ya, yb), zt, "Concrete")
    foot = ystart + down_dir * (n - 1) * tread
    xr = xs1 - 0.04 if xs1 > 0 else xs0 + 0.0
    xo = (xs1 - 0.05, xs1) if xs1 > 0 and xs0 >= 0 else (xs0, xs0 + 0.05)
    Dt.slope(xo[0], xo[1], ystart, z_land + 0.95, foot, z_land - (n - 1) * r + 0.95, 0.04, "Metal_Dark")
    for i in range(1, n, 4):
        y = ystart + down_dir * (i - 0.5) * tread
        zt = z_land - i * r
        Dt.box(xo[0], y - 0.02, zt, xo[1], y + 0.02, zt + 0.95, "Metal_Dark")
    return foot, n, r


CLOTHES = ["Cloth_Red", "Cloth_White", "Cloth_Blue", "Cloth_Yellow", "Cloth_White", "Cloth_Blue"]


def laundry(Dt, x0, y0, x1, y1, z):
    """Two T-posts and three clothes lines along x with a few hanging pieces (deterministic)."""
    ym = (y0 + y1) / 2
    for x in (x0, x1):
        Dt.box(x - 0.03, ym - 0.03, z, x + 0.03, ym + 0.03, z + 1.80, "Metal_Dark")
        Dt.box(x - 0.03, y0, z + 1.75, x + 0.03, y1, z + 1.80, "Metal_Dark")
    k = 0
    for y in (y0 + 0.08, ym, y1 - 0.08):
        Dt.box(x0, y - 0.004, z + 1.75, x1, y + 0.004, z + 1.758, "Metal_Dark")
        x = x0 + 0.25 + 0.2 * (k % 2)
        while x < x1 - 0.5:
            h = 0.45 + 0.25 * ((k * 7) % 3) / 2
            Dt.box(x, y - 0.006, z + 1.75 - h, x + 0.42, y + 0.006, z + 1.75, CLOTHES[k % len(CLOTHES)])
            x += 0.62
            k += 1
