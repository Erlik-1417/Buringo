"""60 x 60 m favela district - Stage A v3: GENERATED dense, irregular layout (pure python, no bpy).

Replaces the v1/v2 "terraces + parcels" structure. Method (all deterministic, seed SEED):
  1. a street HIERARCHY of smoothed polylines (primary road, a looping secondary ring, branching lanes, narrow alleys),
  2. a gently sloping hillside heightfield + two flat pads (approved home block, Mercadinho) + two raised platforms
     (retaining walls, auto-generated stairs where a street climbs onto a platform),
  3. buildings GROW: rows of quads that follow the street edge (shared walls, stepped facades, random widths/depths),
     then second-row buildings attach flush to the back/side walls of existing ones (trapezoid footprints, extensions);
     non-touching neighbours must keep >= 1.0 m (a deliberate alley) - no slivers, no overlaps,
  4. every building gets a door on an accessible, connected free cell (else it is dropped), a floor level derived from the
     ground in front of the door (raised entrances), storeys, partial upper floors, roofs, rooftop tanks/rooms.
Imported by build_neighborhood_stageA_v3.py, the validator and the renderer. World frame: x east, y north, z up, metres.
"""
import bisect
import math
import random

SEED = 20261120
SIZE = 60.0
G = 0.3                      # generation / terrain grid cell (m)
NG = int(round(SIZE / G))    # 200

BLOCK_OFFSET = (22.0, 14.0, 2.4)
BLOCK_RECT = (22.0, 14.0, 37.0, 29.0)
HOME_KEEPOUT = (22.1, 16.29, 31.4, 25.69)
EXISTING = {
    "H1": dict(name="Casa do Jogador (BLD_Residential_001)", rect=(22.5, 16.69, 31.0, 25.29), door_access=(25.45, 16.6)),
    "H2": dict(name="Armarinho (BLD_Residential_002)", rect=(32.3, 16.73, 36.9, 23.3), door_access=(34.0, 16.2)),
    "H3": dict(name="Casa rosa (BLD_Residential_003)", rect=(23.65, 25.57, 30.35, 29.12), door_access=None),
    "H4": dict(name="Casa azul (BLD_Residential_004)", rect=(31.9, 23.78, 36.9, 28.85), door_access=None),
}
MARKET = dict(id="M1", name="Mercadinho", rect=(39.5, 12.4, 49.0, 20.0), floor_z=1.05, roof_z=3.75, opening_x=(40.3, 45.5))
MARKET_STAIR = dict(start=(52.9, 18.2), end=(49.05, 18.2), width=1.6)   # from the ring lane up to the roof walkway (Laje)


# ----------------------------------------------------------------------------- small geometry helpers
def clamp(v, a, b):
    return a if v < a else b if v > b else v


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def seg_dist_pt(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else clamp(((px - ax) * dx + (py - ay) * dy) / l2, 0.0, 1.0)
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def pip(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def area(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def ccw(p):
    return list(p) if area(p) > 0 else list(reversed(p))


def bbox(p):
    xs = [q[0] for q in p]
    ys = [q[1] for q in p]
    return (min(xs), min(ys), max(xs), max(ys))


def centroid(p):
    return (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))


def seg_seg_dist(a, b, c, d):
    def ccw_(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) > (q[1] - p[1]) * (r[0] - p[0])
    if ccw_(a, c, d) != ccw_(b, c, d) and ccw_(a, b, c) != ccw_(a, b, d):
        return 0.0
    return min(seg_dist_pt(a[0], a[1], c[0], c[1], d[0], d[1]), seg_dist_pt(b[0], b[1], c[0], c[1], d[0], d[1]),
               seg_dist_pt(c[0], c[1], a[0], a[1], b[0], b[1]), seg_dist_pt(d[0], d[1], a[0], a[1], b[0], b[1]))


def sat_pen(p, q):
    """Penetration depth of two convex polygons (> 0 overlap, <= 0 separated)."""
    best = 1e9
    for poly in (p, q):
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            ax, ay = a[1] - b[1], b[0] - a[0]
            ln = math.hypot(ax, ay)
            if ln < 1e-9:
                continue
            ax, ay = ax / ln, ay / ln
            pa = [x * ax + y * ay for x, y in p]
            pb = [x * ax + y * ay for x, y in q]
            best = min(best, min(max(pa), max(pb)) - max(min(pa), min(pb)))
    return best


def poly_dist(p, q):
    if sat_pen(p, q) > 0.02:
        return -1.0
    d = 1e9
    for i in range(len(p)):
        for j in range(len(q)):
            d = min(d, seg_seg_dist(p[i], p[(i + 1) % len(p)], q[j], q[(j + 1) % len(q)]))
            if d == 0.0:
                return 0.0
    return d


def edge_frame(poly, i):
    a, b = poly[i], poly[(i + 1) % len(poly)]
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    t = ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln)
    return a, t, (t[1], -t[0]), ln


# ----------------------------------------------------------------------------- streets
def catmull(pts, step=0.5):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step))
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


# id, name, kind (1 primary, 2 secondary, 3 lane/alley), half width, control points
STREET_DEFS = [
    ("P", "Rua Principal", 1, 1.9, [(0, 9.6), (8, 8.6), (15, 10.4), (23, 9.8), (31, 11.0), (38, 10.2), (44, 9.2), (50, 9.4), (55.5, 11.0), (60, 10.0)]),
    ("S1", "Rua da Volta", 2, 1.2, [(15, 10.4), (14.0, 15.5), (15.3, 21.5), (13.6, 27.5), (16.0, 33.0), (21.5, 36.2), (28.5, 35.0), (34.5, 36.6),
                                    (40.5, 35.2), (46.5, 31.6), (52.0, 27.0), (55.0, 21.5), (55.3, 15.8), (55.5, 11.0)]),
    ("A1", "Beco da Casa", 3, 0.85, [(14.4, 17.0), (17.5, 17.4), (21.6, 16.7)]),
    ("A2", "Beco do Mercado", 3, 0.8, [(38.0, 11.8), (38.1, 16.5), (38.3, 22.0), (40.5, 27.0), (46.4, 31.6)]),
    ("A3", "Escada Sul 1", 3, 0.75, [(26.5, 8.4), (27.3, 4.5), (26.5, 0.0)]),
    ("A4", "Escada Sul 2", 3, 0.75, [(48.0, 8.0), (48.8, 4.0), (48.0, 0.0)]),
    ("S2", "Ladeira Oeste", 2, 0.95, [(15.8, 33.2), (10.5, 37.2), (5.2, 41.6), (0.0, 45.0)]),
    ("S3", "Beco da Caixa", 2, 0.95, [(24.0, 36.0), (24.8, 42.0), (22.0, 48.0), (24.6, 54.0), (23.2, 60.0)]),
    ("S4", "Ladeira Leste", 2, 0.95, [(40.0, 35.5), (43.0, 41.5), (41.0, 47.0), (45.0, 53.0), (44.0, 60.0)]),
    ("S5", "Rua do Alto", 2, 0.95, [(46.5, 32.0), (50.0, 37.0), (55.0, 40.0), (60.0, 41.5)]),
    ("S6", "Beco do Leste", 3, 0.8, [(53.9, 25.5), (57.5, 28.5), (60.0, 28.0)]),
    ("S8", "Viela Norte", 3, 0.8, [(9.5, 38.0), (10.2, 46.5), (6.5, 54.0), (7.5, 60.0)]),
    ("S10", "Viela do Alto", 3, 0.8, [(43.0, 50.0), (50.0, 54.0), (56.0, 50.0), (60.0, 52.0)]),
    ("S11", "Beco do Muro", 3, 0.7, [(13.9, 24.0), (8.0, 26.5), (3.0, 25.0), (0.0, 26.5)]),
    ("S12", "Beco da Lavanderia", 3, 0.7, [(14.0, 15.2), (8.0, 14.2), (3.5, 15.5), (0.0, 15.0)]),
]


class Street:
    def __init__(self, sid, name, kind, hw, ctrl, phase):
        self.id, self.name, self.kind, self.hw0 = sid, name, kind, hw
        self.pts = catmull(ctrl)
        self.cum = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.L = self.cum[-1]
        self.phase = phase
        self.ctrl = ctrl

    def hw(self, s):
        return self.hw0 * (1.0 + 0.10 * math.sin(s * 0.33 + self.phase)) if self.kind < 3 else self.hw0 * (1.0 + 0.08 * math.sin(s * 0.5 + self.phase))

    def at(self, s):
        s = clamp(s, 0.0, self.L)
        k = min(bisect.bisect_right(self.cum, s) - 1, len(self.pts) - 2)
        a, b = self.pts[k], self.pts[k + 1]
        seg = self.cum[k + 1] - self.cum[k]
        t = 0.0 if seg == 0 else (s - self.cum[k]) / seg
        tx, ty = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, tx, ty)


_rng_w = random.Random(SEED + 1)
STREETS = [Street(sid, nm, kd, hw, ctrl, _rng_w.uniform(0, 6.28)) for sid, nm, kd, hw, ctrl in STREET_DEFS]
STREET = {s.id: s for s in STREETS}


# ----------------------------------------------------------------------------- terrain
def base_z(x, y):
    return 0.2 + 0.085 * (y - 4.0) + 0.25 * math.sin(x / 8.0 + 0.6) * math.cos(y / 9.0)


class Platform:
    def __init__(self, pid, poly, h, w=2.2):
        self.id, self.poly, self.h, self.w = pid, poly, h, w
        self.bb = bbox(poly)

    def sd(self, x, y):
        d = min(seg_dist_pt(x, y, *self.poly[i], *self.poly[(i + 1) % len(self.poly)]) for i in range(len(self.poly)))
        return d if pip(x, y, self.poly) else -d

    def weight(self, x, y):
        x0, y0, x1, y1 = self.bb
        m = self.w
        if x < x0 - m or x > x1 + m or y < y0 - m or y > y1 + m:
            return 0.0
        return clamp(0.5 + self.sd(x, y) / self.w, 0.0, 1.0)


PLATFORMS = [
    Platform("PLT_A", [(-2, 31.0), (6, 30.0), (12.5, 33.5), (17.5, 40.0), (18.5, 47.0), (15.5, 52.5), (9, 55.5), (-2, 56.0)], 1.5),
    Platform("PLT_B", [(46.0, 43.0), (54.0, 42.0), (62, 43.0), (62, 62), (48.0, 62), (47.5, 50.0)], 1.4),
]
PADS = [  # rect, z, blend distance
    ((21.6, 13.6, 37.4, 29.6), 2.36, 4.0),
    ((38.9, 11.8, 49.6, 20.6), MARKET["floor_z"] - 0.04, 2.5),
]


def ground_z(x, y):
    z = base_z(x, y)
    for p in PLATFORMS:
        z += p.h * p.weight(x, y)
    for (x0, y0, x1, y1), zp, bl in PADS:
        d = math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))
        w = 1.0 - smooth(d / bl)
        if w > 0:
            z = z * (1 - w) + zp * w
    return z


# ----------------------------------------------------------------------------- fields on the generation grid
def _cell(i, j):
    return ((i + 0.5) * G, (j + 0.5) * G)


SV = [[99.0] * NG for _ in range(NG)]    # signed distance to the nearest street edge (< 0 inside a street)
SK = [[0] * NG for _ in range(NG)]


def _stamp(st):
    for k in range(len(st.pts) - 1):
        (ax, ay), (bx, by) = st.pts[k], st.pts[k + 1]
        h = st.hw(st.cum[k])
        r = h + 2.0
        i0, i1 = max(0, int((min(ax, bx) - r) / G)), min(NG - 1, int((max(ax, bx) + r) / G))
        j0, j1 = max(0, int((min(ay, by) - r) / G)), min(NG - 1, int((max(ay, by) + r) / G))
        for i in range(i0, i1 + 1):
            cx = (i + 0.5) * G
            col = SV[i]
            for j in range(j0, j1 + 1):
                d = seg_dist_pt(cx, (j + 0.5) * G, ax, ay, bx, by) - h
                if d < col[j]:
                    col[j] = d
                    SK[i][j] = st.kind


for _st in STREETS:
    _stamp(_st)


def street_val(x, y):
    i, j = int(clamp(x / G, 0, NG - 1)), int(clamp(y / G, 0, NG - 1))
    return SV[i][j], SK[i][j]


PLAZA = [(26.0, 30.4), (30.5, 30.0), (34.6, 31.0), (35.0, 33.4), (30.8, 34.2), (26.8, 33.6)]
PLAZA_TREE = (28.0, 32.0)
PLAZA_BENCH = (30.6, 33.0, 2.8)

OBS = [[False] * NG for _ in range(NG)]     # cells buildings may not use (block, market stair, plaza, platform edges)
EDGE = [[False] * NG for _ in range(NG)]    # platform ramp band (walls there, passable only along streets)


def _mark_obs():
    rects = [(21.4, 13.4, 37.6, 29.6), (49.0, 15.9, 53.5, 20.4)]
    for i in range(NG):
        for j in range(NG):
            x, y = _cell(i, j)
            if any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in rects) or pip(x, y, PLAZA):
                OBS[i][j] = True
            for p in PLATFORMS:
                if abs(p.sd(x, y)) <= p.w / 2 + 0.1 and p.bb[0] - 4 < x < p.bb[2] + 4 and p.bb[1] - 4 < y < p.bb[3] + 4:
                    EDGE[i][j] = True
                    if SV[i][j] > -0.2:
                        OBS[i][j] = True


_mark_obs()


def poly_cells(poly):
    x0, y0, x1, y1 = bbox(poly)
    out = []
    for i in range(max(0, int(x0 / G)), min(NG - 1, int(x1 / G)) + 1):
        for j in range(max(0, int(y0 / G)), min(NG - 1, int(y1 / G)) + 1):
            x, y = _cell(i, j)
            if pip(x, y, poly):
                out.append((i, j))
    return out


# ----------------------------------------------------------------------------- generation
PALETTE = [("brick", 22), ("white", 22), ("grey", 16), ("ochre", 8), ("blue", 6), ("coral", 6), ("turq", 4), ("mustard", 5), ("sage", 4), ("pink", 4)]
SHOP_SIGNS = ["PADARIA", "BAR DO ZÉ", "SALÃO", "MERCEARIA", "FERRAGENS", "LANCHES"]


def wchoice(rng, table):
    tot = sum(w for _, w in table)
    r = rng.uniform(0, tot)
    for k, w in table:
        r -= w
        if r <= 0:
            return k
    return table[-1][0]


class Gen:
    def __init__(self):
        self.rng = random.Random(SEED)
        self.placed = []          # dict(id, poly, bb, kind, prop, parent, front)
        self.owner = [[0] * NG for _ in range(NG)]
        mk = MARKET["rect"]
        self.add(dict(id="M1", poly=[(mk[0], mk[1]), (mk[2], mk[1]), (mk[2], mk[3]), (mk[0], mk[3])], kind="market", prop=0, parent=None, front=0))
        self.next_id = 1

    def add(self, b):
        b["poly"] = ccw(b["poly"])
        b["bb"] = bbox(b["poly"])
        self.placed.append(b)
        k = len(self.placed)
        for (i, j) in poly_cells(b["poly"]):
            self.owner[i][j] = k
        return b

    def free_poly(self, poly, parent=None, slivers=True):
        x0, y0, x1, y1 = bbox(poly)
        if x0 < 0.4 or y0 < 0.4 or x1 > SIZE - 0.4 or y1 > SIZE - 0.4:
            return False
        if area(poly) < 5.0:
            return False
        for (i, j) in poly_cells(poly):
            if OBS[i][j] or SV[i][j] < 0.15 or self.owner[i][j]:
                return False
        n = len(poly)
        for e in range(n):
            a, b = poly[e], poly[(e + 1) % n]
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            for s in range(int(ln / 0.5) + 1):
                t = min(1.0, s * 0.5 / ln)
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                v, _ = street_val(x, y)
                i, j = int(clamp(x / G, 0, NG - 1)), int(clamp(y / G, 0, NG - 1))
                if v < 0.12 or OBS[i][j]:
                    return False
        for o in self.placed:
            bb = o["bb"]
            if bb[0] > x1 + 1.0 or bb[2] < x0 - 1.0 or bb[1] > y1 + 1.0 or bb[3] < y0 - 1.0:
                continue
            d = poly_dist(poly, o["poly"])
            if d < 0:                      # overlap
                return False
            if slivers and 0.04 < d < 1.0:   # sliver gap (alleys must be walkable: >= 1.0 m on the 0.25 m nav grid)
                return False
        return True

    # ---- rows along streets
    def _try_row(self, st, side, s, w, d, setback, prev, flush):
        hw = max(st.hw(s + w * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0))
        o = hw + 0.32 + setback
        pa, pb, pm = st.at(s), st.at(min(s + w, st.L)), st.at(min(s + w / 2, st.L))
        ax, ay = pa[0] - side * pa[3] * o, pa[1] + side * pa[2] * o
        bx, by = pb[0] - side * pb[3] * o, pb[1] + side * pb[2] * o
        vx, vy = bx - ax, by - ay
        vl = math.hypot(vx, vy)
        if vl < 2.0:
            return None
        vx, vy = vx / vl, vy / vl
        mx, my = (-vy, vx) if side > 0 else (vy, -vx)
        # chord sagitta: if the street bulges towards the chord, push the facade away
        cmx, cmy = pm[0] - side * pm[3] * o, pm[1] + side * pm[2] * o
        dev = ((cmx - (ax + bx) / 2) * mx + (cmy - (ay + by) / 2) * my)
        if dev < 0:
            o += -dev + 0.05
            ax, ay = pa[0] - side * pa[3] * o, pa[1] + side * pa[2] * o
            bx, by = pb[0] - side * pb[3] * o, pb[1] + side * pb[2] * o
            vx, vy = bx - ax, by - ay
            vl = math.hypot(vx, vy)
            vx, vy = vx / vl, vy / vl
            mx, my = (-vy, vx) if side > 0 else (vy, -vx)
        fl, ml = (ax, ay), (mx, my)
        if flush and prev is not None:
            pfr, po, pmm = prev[0], prev[1], prev[2]
            fl = (pfr[0] + pmm[0] * (o - po), pfr[1] + pmm[1] * (o - po))
            ml = pmm
            vx, vy = bx - fl[0], by - fl[1]
            vl = math.hypot(vx, vy)
            if vl < 2.0:
                return None
            vx, vy = vx / vl, vy / vl
            mx, my = (-vy, vx) if side > 0 else (vy, -vx)
        fr = (bx, by)
        br = (fr[0] + mx * d, fr[1] + my * d)
        bl = (fl[0] + ml[0] * d, fl[1] + ml[1] * d)
        poly = [fl, fr, br, bl]
        if area(poly) < 0:
            poly = [fl, bl, br, fr]
        if not self._convex(poly) or not self.free_poly(poly):
            return None
        return poly, fr, o, (mx, my)

    def rows(self):
        rng = self.rng
        for st in sorted(STREETS, key=lambda s: s.kind):
            for side in (+1, -1):
                s = rng.uniform(0.3, 2.0)
                prev = None
                while s < st.L - 2.0:
                    if st.kind == 3 and rng.random() < 0.12:
                        s += rng.uniform(2.0, 3.5)
                        prev = None
                        continue
                    w0 = rng.uniform(3.4, 7.5)
                    d0 = rng.uniform(4.5, 10.0)
                    setback = rng.choice([0.0, 0.0, 0.0, 0.35, 0.7, 1.0]) if st.kind < 3 else rng.choice([0.0, 0.0, 0.25])
                    got = None
                    for wm in (1.0, 0.82, 0.68, 0.55):
                        for dm in (1.0, 0.85, 0.7, 0.55, 0.42):
                            for flush in ((True, False) if prev is not None else (False,)):
                                got = self._try_row(st, side, s, w0 * wm, d0 * dm, setback, prev, flush)
                                if got:
                                    break
                            if got:
                                break
                        if got:
                            break
                    if not got:
                        s += 0.5
                        prev = None
                        continue
                    poly, fr, o, m = got
                    self.add(dict(id=f"B{self.next_id:03d}", poly=poly, kind="row", prop=self.next_id, parent=None, street=st.id, side=side))
                    self.next_id += 1
                    prev = (fr, o, m)
                    s += w0 * wm
                    r = rng.random()
                    if r < 0.88:
                        pass
                    elif r < 0.96:
                        s += rng.choice([1.1, 1.3, 1.6, 2.0])
                        prev = None
                    else:
                        s += rng.uniform(2.0, 4.0)
                        prev = None

    # ---- second row / extensions attach flush to existing walls
    def grow(self, attempts):
        rng = self.rng
        for _ in range(attempts):
            par = rng.choice(self.placed)
            poly = par["poly"]
            n = len(poly)
            e = rng.randrange(n)
            a, t, nrm, ln = edge_frame(poly, e)
            if ln < 2.0:
                continue
            mid = (a[0] + t[0] * ln / 2 + nrm[0] * 0.6, a[1] + t[1] * ln / 2 + nrm[1] * 0.6)
            v, _k = street_val(*mid)
            if par["kind"] == "market" and nrm[1] < -0.5:
                continue
            if v < 0.6:
                continue
            ext = rng.random() < 0.22
            w = rng.uniform(1.6, 3.0) if ext else rng.uniform(3.0, 7.5)
            d = rng.uniform(1.6, 3.2) if ext else rng.uniform(3.0, 8.0)
            u0 = rng.uniform(-w + 1.2, ln - 1.2)
            ang0, ang1 = rng.choice([0, 0, 0, 8, -8, 15, -15]), rng.choice([0, 0, 0, 8, -8, 15, -15])
            cand = None
            for shr in (1.0, 0.8, 0.62, 0.5):
                c0 = (a[0] + t[0] * u0, a[1] + t[1] * u0)
                c1 = (a[0] + t[0] * (u0 + w * shr), a[1] + t[1] * (u0 + w * shr))
                d0, d1 = None, None
                cand = None
                import math as _m
                def rot(v, deg):
                    r_ = _m.radians(deg)
                    return (v[0] * _m.cos(r_) - v[1] * _m.sin(r_), v[0] * _m.sin(r_) + v[1] * _m.cos(r_))
                dd0, dd1 = rot(nrm, ang0), rot(nrm, ang1)
                b0 = (c0[0] + dd0[0] * d * shr, c0[1] + dd0[1] * d * shr)
                b1 = (c1[0] + dd1[0] * d * shr, c1[1] + dd1[1] * d * shr)
                q = [c0, c1, b1, b0]
                if area(q) < 0:
                    q = [c0, b0, b1, c1]
                if area(q) > 0 and self._convex(q) and self.free_poly(q, par):
                    cand = q
                    break
            if cand is None:
                continue

            if ext:
                self.add(dict(id=f"B{self.next_id:03d}", poly=cand, kind="ext", prop=par["prop"], parent=par["id"]))
            else:
                self.add(dict(id=f"B{self.next_id:03d}", poly=cand, kind="back", prop=(par["prop"] if rng.random() < 0.35 else self.next_id),
                              parent=par["id"]))
            self.next_id += 1

    def infill(self, attempts, small=False):
        """interior houses: random spots in the free land, aligned to the nearest existing wall (houses behind houses)."""
        rng = self.rng
        for _ in range(attempts):
            x, y = rng.uniform(1.0, SIZE - 1.0), rng.uniform(1.0, SIZE - 1.0)
            i, j = int(x / G), int(y / G)
            if OBS[i][j] or SV[i][j] < 0.9 or self.owner[i][j]:
                continue
            best = None
            for o in self.placed:
                cx, cy = centroid(o["poly"])
                dd = (cx - x) ** 2 + (cy - y) ** 2
                if best is None or dd < best[0]:
                    best = (dd, o)
            if best is None:
                continue
            poly0 = best[1]["poly"]
            e = rng.randrange(len(poly0))
            _a, t, _n, _l = edge_frame(poly0, e)
            ang = math.atan2(t[1], t[0]) + rng.choice([0, 0, 0, math.radians(10), -math.radians(10)])
            ca, sa = math.cos(ang), math.sin(ang)
            nx, ny = best[1]["poly"], None
            cx, cy = centroid(best[1]["poly"])
            vx, vy = cx - x, cy - y
            vl = math.hypot(vx, vy) or 1.0
            vx, vy = vx / vl, vy / vl
            for shr in (1.0, 0.8, 0.65, 0.55):
                w, d = (rng.uniform(2.6, 5.0), rng.uniform(2.6, 5.2)) if small else (rng.uniform(3.6, 7.0) * shr, rng.uniform(3.6, 7.4) * shr)
                pts = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
                poly = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts]
                if not self.free_poly(poly, slivers=False):
                    continue
                lo, hi = 0.0, 5.0
                for _it in range(13):
                    mid = (lo + hi) / 2
                    sh = [(px + vx * mid, py + vy * mid) for px, py in poly]
                    if self.free_poly(sh, slivers=False):
                        lo = mid
                    else:
                        hi = mid
                sh = [(px + vx * lo, py + vy * lo) for px, py in poly]
                if self.free_poly(sh):
                    self.add(dict(id=f"B{self.next_id:03d}", poly=sh, kind="back", prop=self.next_id, parent=None))
                    self.next_id += 1
                    break

    @staticmethod
    def _convex(p):
        n = len(p)
        sg = 0
        for i in range(n):
            a, b, c = p[i], p[(i + 1) % n], p[(i + 2) % n]
            cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if abs(cr) < 1e-9:
                continue
            s = 1 if cr > 0 else -1
            if sg == 0:
                sg = s
            elif s != sg:
                return False
        return True


def _blocked_free(gen, include_edge=True):
    """walkable free cells for the 2-D accessibility flood (streets open, ramp band blocked except along streets)."""
    free = [[True] * NG for _ in range(NG)]
    for i in range(NG):
        for j in range(NG):
            if gen.owner[i][j]:
                free[i][j] = False
            elif EDGE[i][j] and SV[i][j] > -0.2:
                free[i][j] = False
    x0, y0, x1, y1 = (21.9, 13.9, 37.1, 29.2)
    for i in range(NG):
        for j in range(NG):
            x, y = _cell(i, j)
            if x0 <= x <= x1 and y0 <= y <= y1 and not (y < 16.9):
                free[i][j] = False
    # erode by one cell so that corridors narrower than ~0.7 m do not count as connections
    er = [row[:] for row in free]
    for i in range(1, NG - 1):
        for j in range(1, NG - 1):
            if free[i][j] and SV[i][j] > 0 and not (free[i + 1][j] and free[i - 1][j] and free[i][j + 1] and free[i][j - 1]):
                er[i][j] = False
    return er


def _flood(free, seeds):
    comp = [[False] * NG for _ in range(NG)]
    stack = [s for s in seeds if free[s[0]][s[1]]]
    for s in stack:
        comp[s[0]][s[1]] = True
    while stack:
        i, j = stack.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < NG and 0 <= b < NG and free[a][b] and not comp[a][b]:
                comp[a][b] = True
                stack.append((a, b))
    return comp


def _free_at(free, comp, x, y, rad=0.45):
    i0, j0 = int(x / G), int(y / G)
    r = int(math.ceil(rad / G))
    for i in range(i0 - r, i0 + r + 1):
        for j in range(j0 - r, j0 + r + 1):
            if not (0 <= i < NG and 0 <= j < NG) or not (free[i][j] and comp[i][j]):
                return False
    return True


def _prune(gen, seeds, rng):
    """drop buildings without an accessible door (repeat until stable); returns {index: best door}."""
    while True:
        free = _blocked_free(gen)
        comp = _flood(free, seeds)
        doors = {}
        drop = []
        for k, b in enumerate(gen.placed):
            if b["kind"] == "market":
                continue
            poly = b["poly"]
            best = None
            for e in range(len(poly)):
                a, t, nrm, ln = edge_frame(poly, e)
                if ln < 2.2:
                    continue
                for fr in (0.2, 0.35, 0.5, 0.65, 0.8):
                    u = max(0.4, min(fr * ln, ln - 1.4))
                    px, py = a[0] + t[0] * (u + 0.47) + nrm[0] * 1.0, a[1] + t[1] * (u + 0.47) + nrm[1] * 1.0
                    if not (0.5 < px < SIZE - 0.5 and 0.5 < py < SIZE - 0.5):
                        continue
                    if not _free_at(free, comp, px, py, 0.3):
                        continue
                    if any(abs(pl.sd(px, py)) < pl.w / 2 + 1.9 for pl in PLATFORMS):
                        continue
                    v, kd = street_val(px, py)
                    score = abs(v) + (0.0 if kd == 1 else 0.6 if kd == 2 else 1.0) * 0.5 + rng.uniform(0, 0.8)
                    if best is None or score < best[0]:
                        best = (score, e, u, ln, (px, py))
            if best is None:
                drop.append(k)
            else:
                doors[k] = best
        if not drop:
            return doors
        keep = [b for k, b in enumerate(gen.placed) if k not in set(drop)]
        gen.placed = []
        gen.owner = [[0] * NG for _ in range(NG)]
        for b in keep:
            gen.add(b)


def generate():
    gen = Gen()
    gen.rows()
    gen.grow(60000)
    gen.infill(25000)
    gen.grow(60000)
    seeds = []
    p = STREET["P"]
    for s in range(0, int(p.L), 3):
        x, y, _, _ = p.at(s)
        seeds.append((int(x / G), int(y / G)))
    rng = random.Random(SEED + 7)
    _prune(gen, seeds, rng)
    # second round on the pruned layout: smaller infill houses / sheds into the remaining pockets (their doors are re-checked)
    gen.infill(30000, small=True)
    gen.grow(60000)
    doors = _prune(gen, seeds, rng)
    return gen, doors


def _is_rect(poly, tol=4.0):
    if len(poly) != 4:
        return False
    for i in range(4):
        a, b, c = poly[i], poly[(i + 1) % 4], poly[(i + 2) % 4]
        v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
        if abs(math.degrees(math.acos(clamp(cosang, -1, 1))) - 90) > tol:
            return False
    return True


def _bilinear(q, u, v):
    p0, p1, p2, p3 = q
    bx0, by0 = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
    bx1, by1 = p3[0] + (p2[0] - p3[0]) * u, p3[1] + (p2[1] - p3[1]) * u
    return (bx0 + (bx1 - bx0) * v, by0 + (by1 - by0) * v)


def build_specs():
    gen, doors = generate()
    rng = random.Random(SEED + 11)
    free = _blocked_free(gen)
    specs = []
    prop_col = {}
    signs = list(SHOP_SIGNS)
    rng.shuffle(signs)
    for k, b in enumerate(gen.placed):
        if b["kind"] == "market":
            continue
        _score, e, u, ln, acc = doors[k]
        poly = b["poly"]
        pid = b["prop"]
        if pid not in prop_col:
            prop_col[pid] = wchoice(rng, PALETTE)
        col = prop_col[pid]
        a, t, nrm, _ln = edge_frame(poly, e)
        g_front = ground_z(a[0] + t[0] * (u + 0.47) + nrm[0] * 0.3, a[1] + t[1] * (u + 0.47) + nrm[1] * 0.3)
        z0 = g_front + rng.choice([0.2, 0.2, 0.38, 0.56, 0.74])
        cx, cy = centroid(poly)
        near_primary = street_val(*acc)[1] == 1
        if b["kind"] == "ext":
            n = 1
        elif near_primary:
            n = wchoice(rng, [(1, 14), (2, 46), (3, 32), (4, 8)])
        else:
            n = wchoice(rng, [(1, 6), (2, 36), (3, 42), (4, 16)])
        if b["kind"] == "back":
            n = max(1, min(4, n + rng.choice([0, 0, 0, 1])))
        vols = []
        partial = n >= 2 and b["kind"] != "ext" and rng.random() < 0.55 and len(poly) == 4
        n_low = n - 1 if partial else n
        roof = "flat"
        r = rng.random()
        if not partial:
            if _is_rect(poly) and r < 0.22 and n <= 3:
                roof = rng.choice(["gable_x", "gable_y"])
            elif r < 0.50:
                roof = "mono_" + rng.choice("NSEW")
        elif r < 0.25:
            roof = "flat"
        vols.append(dict(poly=poly, f0=0, f1=n_low, roof=roof, col=col))
        has_flat_top = roof == "flat"
        upper_idx = None
        if partial:
            u0 = rng.choice([0.0, 0.0, 0.2, 0.35])
            u1 = rng.choice([0.65, 0.8, 1.0, 1.0])
            v0 = rng.choice([0.0, 0.3, 0.45, 0.55])
            v1 = rng.choice([0.55, 0.7, 1.0])
            if u1 - u0 < 0.4:
                u1 = u0 + 0.45
            if v1 - v0 < 0.35:
                v1 = min(1.0, v0 + 0.4)
            q = [_bilinear(poly, u0, v0), _bilinear(poly, u1, v0), _bilinear(poly, u1, v1), _bilinear(poly, u0, v1)]
            if area(q) > 4.5:
                kind = "frame" if rng.random() < 0.28 else None
                ucol = col if rng.random() < 0.7 else wchoice(rng, PALETTE)
                vol = dict(poly=q, f0=n_low, f1=n_low + 1, roof="frame" if kind else ("mono_" + rng.choice("NSEW") if rng.random() < 0.3 else "flat"), col=ucol)
                if kind:
                    vol["kind"] = "frame"
                vols.append(vol)
                upper_idx = 1
                if vols[0]["roof"] != "flat":
                    vols[0]["roof"] = "flat"
            else:
                vols[0]["f1"] = n
        win = []
        for vi, v in enumerate(vols):
            pv = v["poly"]
            for ei in range(len(pv)):
                aa, tt, nn, ll = edge_frame(pv, ei)
                if ll < 1.6:
                    continue
                if vi == 0 and ei != e:
                    mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 0.5, aa[1] + tt[1] * ll / 2 + nn[1] * 0.5
                    i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                    if not free[i][j] and street_val(mx, my)[0] > 0.1:
                        continue
                win.append((vi, ei))
        balcony = []
        if n >= 2 and rng.random() < 0.35:
            for ei in range(len(poly)):
                aa, tt, nn, ll = edge_frame(poly, ei)
                if ll < 3.0 or ei == e:
                    continue
                mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 1.3, aa[1] + tt[1] * ll / 2 + nn[1] * 1.3
                i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                if free[i][j] and not OBS[i][j] and 0.6 < mx < SIZE - 0.6 and 0.6 < my < SIZE - 0.6:
                    balcony.append((0, ei, 0.5, min(2.2, ll - 0.8)))
                    break
            ex_, ey_ = a[0] + t[0] * (u + 0.47) + nrm[0] * 1.3, a[1] + t[1] * (u + 0.47) + nrm[1] * 1.3
            if not balcony and ln >= 3.0 and 0.6 < ex_ < SIZE - 0.6 and 0.6 < ey_ < SIZE - 0.6:
                balcony.append((0, e, rng.choice([0.7, 0.8]), min(2.0, ln - 1.4)))
        tank = room = None
        if rng.random() < 0.55:
            tv = upper_idx if (upper_idx is not None and vols[upper_idx]["roof"] == "flat") else (0 if vols[0]["roof"] == "flat" and upper_idx is None else None)
            if tv is not None:
                tank = tv
        if rng.random() < 0.12 and upper_idx is None and vols[0]["roof"] == "flat" and area(poly) > 22:
            room = 0
            if tank == 0:
                tank = None
        shop = None
        sign = None
        if near_primary and n <= 2 and ln >= 3.4 and rng.random() < 0.6:
            shop = (0, e)
            if signs:
                sign = signs.pop()
        specs.append(dict(id=b["id"], name=f"{b['kind']} {b['id']}", kind=b["kind"], prop=pid, col=col, vols=vols, door=(0, e, u / ln),
                          shop=shop, sign=sign, win=win, balcony=balcony, tank=tank, room=room, z0=round(z0, 3),
                          access=acc, g_front=round(g_front, 3), n=n, parent=b.get("parent")))
    return gen, specs


def _load_or_build():
    import os
    import pickle
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_layout_v3.pkl")
    src = os.path.abspath(__file__)
    if os.path.isfile(cache) and os.path.getmtime(cache) > os.path.getmtime(src):
        try:
            placed, specs = pickle.load(open(cache, "rb"))
            g = object.__new__(Gen)
            g.rng = random.Random(SEED)
            g.placed = []
            g.owner = [[0] * NG for _ in range(NG)]
            for b in placed:
                g.add(b)
            g.next_id = len(placed) + 1
            return g, specs
        except Exception:
            pass
    g, specs = build_specs()
    try:
        pickle.dump((g.placed, specs), open(cache, "wb"))
    except OSError:
        pass
    return g, specs


GEN, SPECS = _load_or_build()
FOOTPRINTS = {s["id"]: s["vols"][0]["poly"] for s in SPECS}

# future connections: street ends on the 60 x 60 boundary
CONNECTIONS = []
_cn = 0
for _st in STREETS:
    for _end, _idx in (("start", 0), ("end", -1)):
        _x, _y = _st.pts[_idx]
        if _x < 0.05 or _x > SIZE - 0.05 or _y < 0.05 or _y > SIZE - 0.05:
            _cn += 1
            _dir = "W" if _x < 0.05 else "E" if _x > SIZE - 0.05 else "S" if _y < 0.05 else "N"
            _px = min(max(_x, 0.5), SIZE - 0.5) if _dir in "NS" else (0.0 if _dir == "W" else SIZE)
            _py = min(max(_y, 0.5), SIZE - 0.5) if _dir in "WE" else (0.0 if _dir == "S" else SIZE)
            CONNECTIONS.append((f"C{_cn}", (_px, _py), _dir, f"{_st.name} continua"))


def _on_street(sid, s_frac, off=0.0):
    st = STREET[sid]
    x, y, tx, ty = st.at(st.L * s_frac)
    return (round(x - ty * off, 2), round(y + tx * off, 2))


EVENTS = [
    ("E1", "Soleira da casa", (25.45, 16.7)),
    ("E2", "Balcao do mercadinho", (41.0, 14.2)),
    ("E3", "Pracinha", (30.5, 32.2)),
    ("E4", "Entrada do Beco da Casa", _on_street("A1", 0.15)),
    ("E5", "Rua Principal (em frente a casa)", _on_street("P", 0.47)),
    ("E6", "Laje do Mercadinho", (44.0, 17.0)),
    ("E7", "Beco do Mercado (alto)", _on_street("A2", 0.7)),
    ("E8", "Mirante da rua", _on_street("P", 0.33)),
    ("E9", "Viela Norte", _on_street("S8", 0.5)),
    ("E10", "Plataforma leste", _on_street("S10", 0.7)),
]

ROUTES = [(s.name, [(round(x, 2), round(y, 2)) for x, y in s.pts[2:-2:4]]) for s in STREETS if s.kind >= 2]

CAMERAS = {}  # filled by build script / renderer (needs the generated layout)


def platform_crossings():
    """For every (street, platform): the interval along the street where the ramp is (0.02 < weight < 0.98)."""
    out = []
    for st in STREETS:
        for p in PLATFORMS:
            run = None
            n = int(st.L / 0.2)
            for k in range(n + 1):
                s = k * 0.2
                x, y, _, _ = st.at(s)
                w = p.weight(x, y)
                inside = 0.02 < w < 0.98
                if inside and run is None:
                    run = [s, s]
                elif inside:
                    run[1] = s
                elif run is not None:
                    out.append((st.id, p.id, run[0], run[1]))
                    run = None
            if run is not None:
                out.append((st.id, p.id, run[0], run[1]))
    return out


if __name__ == "__main__":
    print("buildings", len(SPECS), "streets", len(STREETS), "connections", len(CONNECTIONS))
    print("crossings", platform_crossings())


# ----------------------------------------------------------------------------- preview cameras
_pip = pip  # alias used by the v2 helper functions that the v3 builder reuses


def cam_along(sid, f0, f1, eye=1.7, lens=20, up=0.0):
    st = STREET[sid]
    x0, y0, *_ = st.at(st.L * f0)
    x1, y1, *_ = st.at(st.L * f1)
    return ((x0, y0, ground_z(x0, y0) + eye), (x1, y1, ground_z(x1, y1) + eye + up), lens)


CAMERAS = {
    "A1_Aerial": ((-22.0, -28.0, 52.0), (30.0, 26.0, 3.0), 26),
    "A2_FromFrontDoor": ((25.9, 16.15, 4.1), (13.5, 17.6, 3.0), 17),
    "A3_StreetLevel": cam_along("P", 0.02, 0.30, 1.75, 22),
    "A4_Alley": cam_along("S3", 0.28, 0.62, 1.7, 18),
    "A5_Market": ((30.0, 6.0, 2.0), (44.0, 15.0, 2.2), 20),
}
