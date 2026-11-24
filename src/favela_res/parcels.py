"""Residential plot plan generator (Stage A milestone 3). Pure python, deterministic, no geometry is built.

Inputs (all approved / protected, read only):
  neighborhood_layout_v3  street centre lines + half-widths (exact field via street_surface.StreetField), terrain
                          ground_z, protected cells OBS (player-home block keep-out, plaza, market roof stair) and
                          EDGE (platform retaining-wall bands), EXISTING Stage-1 houses, MARKET, CONNECTIONS C1-C13.
  favela_res data         the 8 approved Composition V2 units (fixed obstacles, kept exactly where they are).
Method (expansion plan section 3, user refinements R1/R2) - generate() = global greedy packer (below); the earlier
street-walking generator is kept as generate_walk() for reference only:
  * every free point 0.25-1.2 m from a street is an anchor; each anchor's best credible home plot is cached (faces its
    nearest street, front set back <= 1.2 m, widths 4.6-5.8 m, real free depth, beyond 5 m depth only land whose nearest street is its own);
  * repeatedly place the best plot (24-45 m2 house preferred, +10 if it attaches to an existing plot -> clusters,
    rear house where the lot is >= 11.4 m deep), re-evaluating only anchors whose cached plot is affected;
  * then interior land through reserved 1.0 m becos (<= 12 m), then small shop / utility plots on busy fronts (R1);
  * clusters = groups of touching plots.
Earlier design notes:
  * frontage plots along both edges of every street (hierarchy order: Rua Principal, Rua da Volta, secondary, lanes),
    front edge on the street edge + a short apron, oriented to the local street direction;
  * pass 1 (all streets): plot widths cycle through 4.6-7.4 m (no quota); each frontage plot takes its real free depth
    but at most an 8 m house + 1 m yard, and only over land whose NEAREST street is its own street (beyond its first
    0.6 m), so earlier streets cannot swallow the frontage of the streets behind them;
    plots never enter a street, protected cell, platform edge, connection buffer or another lot;
  * pass 2 (infill, deep leftover land): plots up to 16 m deep; a deep plot gets a rear house (casa de fundos) behind a
    1 m patio, reached by a 0.9 m corridor inside the lot - only when BOTH houses meet the family-home guideline;
  * consecutive plots start at the previous plot's front corner, so they attach into clusters of 2-5 (shared walls)
    separated by 1.1 m passages; a failed plot leaves a small gap (<= 1 m) before the cluster is broken;
  * independent family homes respect the 4.3 m / 24 m2 guideline (R1); smaller frontage pieces on busy streets become
    small shops / utility plots (warned, allowed by R1); anything smaller stays open ground;
  * infill pass: leftover free land gets the largest home plot that faces its nearest street, either directly (front
    0.25-1.8 m from it) or through a reserved straight 1.0 m beco (<= 12 m) over free land; repeated until nothing fits;
    what remains is open space (reported, not built);
  * attached rows keep a common orientation and may pivot <= 12 deg at the shared front corner to follow curves;
  * families: corners with a free side -> C_expand (external stair), mid-row -> D_row, small / busy-street fronts ->
    D_low, periodic calmer Old_plastered and D_sheet units; storeys 1-3 (no 4-storey proposed);
  * landmark sightline corridors (towards the future north-east landmark zone) cap plots inside them at 2 storeys.
"""
import math

from .core import L
from .street_surface import StreetField

GRID = 0.2
APRON = {1: 0.35, 2: 0.6, 3: 0.5}
WIDTHS = [5.6, 6.2, 5.0, 6.8, 5.4, 7.2, 5.8, 4.8, 6.4]
CLUSTER = [3, 4, 2, 5, 3, 4]
PASSAGE = 1.1
LOT_MAX, BLD_MAX = 16.0, 9.0
FRONT_BLD_MAX, FRONT_YARD = 7.0, 1.0   # first pass: every street keeps its own frontage (no deep lots stealing it)
CORRIDOR, PATIO = 0.9, 1.0          # casa de fundos: side corridor inside the lot, patio between the two houses
HOME_MIN_SIDE, HOME_MIN_AREA = 4.3, 24.0
STREET_ORDER = ["P", "S1", "S2", "S3", "S4", "S5", "A2", "S8", "S10", "S11", "S12", "S6", "A1", "A3", "A4"]
AREAS = [("A", "Core (test area, around the protected block)"), ("B", "West band"), ("C", "North-west platform"),
         ("D", "North-centre"), ("E", "North-east platform"), ("F", "East / south-east")]
LANDMARK_ZONE = (60.0, 60.0)
SIGHTLINES = [("Plaza -> landmark", (30.5, 32.3), (58.0, 58.0)), ("Ladeira Leste -> C7", (40.5, 35.5), (44.0, 60.0)),
              ("Rua do Alto -> C11", (47.0, 33.0), (60.0, 52.0))]
SIGHT_BUFFER = 2.5


def area_of(x, y):
    if 13 <= x < 53 and y < 37:
        return "A"
    if x < 13 and y < 31:
        return "B"
    if x < 20 and y >= 31:
        return "C"
    if y >= 37 and x < 42:
        return "D"
    if y >= 37:
        return "E"
    return "F"


class Site:
    """Free-land mask on a 0.2 m grid (True = a plot may use this point)."""

    def __init__(self, fixed_polys):
        self.field = StreetField()
        # StreetField culls segments farther than ~3 m (enough for street edges); plots need true distances deep inside
        # blocks (orientation, becos), so widen the cull box to 15 m on this private copy (street_surface is unchanged)
        self.field.segs = [(a, b, c, d_, h, kd, si, min(a, c) - h - 15, max(a, c) + h + 15, min(b, d_) - h - 15, max(b, d_) + h + 15)
                           for a, b, c, d_, h, kd, si, *_ in self.field.segs]
        n = int(round(L.SIZE / GRID))
        self.n = n
        self.sv = [[0.0] * n for _ in range(n)]
        self.sid = [[None] * n for _ in range(n)]
        self.free = [[False] * n for _ in range(n)]
        mx0, my0, mx1, my1 = L.MARKET["rect"]
        ex = [e["rect"] for e in L.EXISTING.values()]
        conns = [c[1] for c in L.CONNECTIONS]
        for i in range(n):
            x = (i + 0.5) * GRID
            for j in range(n):
                y = (j + 0.5) * GRID
                v, _k, sid_ = self.field(x, y)
                self.sv[i][j] = v
                self.sid[i][j] = sid_
                ok = 0.3 < x < L.SIZE - 0.3 and 0.3 < y < L.SIZE - 0.3 and v >= 0.25
                if ok:
                    gi, gj = int(x / L.G), int(y / L.G)
                    ok = not L.OBS[gi][gj] and not L.EDGE[gi][gj]
                if ok and mx0 - 0.6 < x < mx1 + 0.6 and my0 - 0.6 < y < my1 + 0.6:
                    ok = False
                if ok and any(r[0] - 1.0 < x < r[2] + 1.0 and r[1] - 1.0 < y < r[3] + 1.0 for r in ex):
                    ok = False
                if ok and any(math.hypot(x - cx, y - cy) < 1.5 for cx, cy in conns):
                    ok = False
                self.free[i][j] = ok
        for poly, buf in fixed_polys:          # approved V2 units (+ their external stairs / tank tower) with a clearance
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            for i in range(max(0, int((min(xs) - buf) / GRID)), min(n, int((max(xs) + buf) / GRID) + 1)):
                for j in range(max(0, int((min(ys) - buf) / GRID)), min(n, int((max(ys) + buf) / GRID) + 1)):
                    x, y = (i + 0.5) * GRID, (j + 0.5) * GRID
                    if L.pip(x, y, poly) or L.poly_dist(poly, [(x, y)] * 3) < buf:
                        self.free[i][j] = False

    def ok(self, x, y):
        i, j = int(x / GRID), int(y / GRID)
        return 0 <= i < self.n and 0 <= j < self.n and self.free[i][j]

    def nearest(self, x, y):
        i, j = int(x / GRID), int(y / GRID)
        return self.sid[i][j] if (0 <= i < self.n and 0 <= j < self.n) else None

    def street(self, x, y):
        i, j = int(x / GRID), int(y / GRID)
        return self.sv[i][j] if (0 <= i < self.n and 0 <= j < self.n) else 99.0


def rect(o, ax, ay, w, d):
    return [o, (o[0] + ax[0] * w, o[1] + ax[1] * w), (o[0] + ax[0] * w + ay[0] * d, o[1] + ax[1] * w + ay[1] * d), (o[0] + ay[0] * d, o[1] + ay[1] * d)]


def rect_free(site, o, ax, ay, w, d0, d1, lots, owner=None):
    """Is the strip of the plot between depth d0 and d1 free (samples every 0.2 m, 3 cm inset)?"""
    nu = max(2, int(w / GRID) + 1)
    nv = max(2, int((d1 - d0) / GRID) + 1)
    for a in range(nu + 1):
        u = 0.03 + (w - 0.06) * a / nu
        for b in range(nv + 1):
            v = d0 + 0.03 + (d1 - d0 - 0.06) * b / nv
            x, y = o[0] + ax[0] * u + ay[0] * v, o[1] + ax[1] * u + ay[1] * v
            if not site.ok(x, y):
                return False
            if owner is not None and d0 >= OWNER_FROM and v > 0.6 and site.nearest(x, y) != owner:
                return False
    poly = rect(o, ax, ay, w, d1)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for lot in lots:
        bb = lot["bbox"]
        if bb[0] > max(xs) or bb[2] < min(xs) or bb[1] > max(ys) or bb[3] < min(ys):
            continue
        if L.sat_pen(poly, lot["lot"]) > 0.02:
            return False
    return True


def free_depth(site, o, ax, ay, w, lots, dmax=None, owner=None):
    dmax = LOT_MAX if dmax is None else dmax
    d, step = 0.0, 0.2
    while d + step <= dmax + 1e-9 and rect_free(site, o, ax, ay, w, d, d + step, lots, owner):
        d += step
    if d > 0 and not rect_free(site, o, ax, ay, w, 0.0, d, lots):
        while d > 0 and not rect_free(site, o, ax, ay, w, 0.0, d, lots):
            d -= step
    return round(d, 2)


def busy_front(st, x, y):
    if st.kind == 1:
        return True
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    near_market = math.hypot(max(mx0 - x, 0, x - mx1), max(my0 - y, 0, y - my1)) < 6
    near_plaza = L.poly_dist(L.PLAZA, [(x, y)] * 3) < 4
    return near_market or near_plaza


def split_lot(w, d):
    """Front house + 1 m patio + rear house (casa de fundos) reached by a 0.9 m side corridor inside the lot.
    Only when BOTH houses meet the family-home guideline (R1); otherwise None."""
    hw_ = w - CORRIDOR
    if hw_ < HOME_MIN_SIDE or d < 5.0 + PATIO + 4.6:
        return None
    df = min(8.0, max(5.0, d - PATIO - 7.0))
    dr = min(7.0, d - df - PATIO)
    if dr >= 4.6 and hw_ * dr >= HOME_MIN_AREA and hw_ * df >= HOME_MIN_AREA:
        return round(df, 2), round(dr, 2)
    return None


def _frontage(st, side, s):
    x, y, tx, ty = st.at(s)
    off = st.hw(s) + APRON[st.kind]
    return (x + side * -ty * off, y + side * tx * off), (tx, ty)


def generate_walk(fixed_polys):
    site = Site(fixed_polys)
    lots = []
    k_w = 0
    for sid in STREET_ORDER:
        st = L.STREET[sid]
        for side in (1, -1):
            s, cl, cid, k_c, corner, gap = 0.4, 0, None, 0, None, 0.0
            while s < st.L - 0.4:
                fo, _t = _frontage(st, side, s)
                placed = None
                wt = WIDTHS[k_w % len(WIDTHS)]
                cands = []
                for w in [wt - 0.6 * q for q in range(6)] + [4.0, 3.6, 3.2, 2.8]:
                    if w < 2.8:
                        continue
                    if corner is not None:          # attached row: previous orientation, pivoting <= 12 deg at the shared corner
                        a0 = math.atan2(lots[-1]["x_axis"][1], lots[-1]["x_axis"][0])
                        for dg in (0, 4, -4, 8, -8, 12, -12):
                            a = a0 + math.radians(dg)
                            cands.append((w, (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))))
                    else:
                        xm, ym, txm, tym = st.at(min(st.L, s + w / 2))
                        ay = (side * -tym, side * txm)
                        cands.append((w, (ay[1], -ay[0]), ay))
                for w, ax, ay in cands:
                    xm, ym = st.at(min(st.L, s + w / 2))[:2]
                    start = corner if corner is not None else fo
                    # unit frame: y axis = away from the street, x axis = y rotated -90 deg; on the right-hand side of
                    # travel the x axis points backwards, so the plot's front-left corner is w further along travel
                    o2 = (start[0] - ax[0] * w, start[1] - ax[1] * w) if side < 0 else start
                    for e in [0.15 * q for q in range(9)]:      # streets curve / vary in width: set the front back <= 1.2 m
                        oe = (o2[0] + ay[0] * e, o2[1] + ay[1] * e)
                        if rect_free(site, oe, ax, ay, w, 0.0, 0.2, lots):
                            o2 = oe
                            break
                    else:
                        continue
                    fm = (o2[0] + ax[0] * w / 2, o2[1] + ax[1] * w / 2)
                    if corner is not None and site.street(*fm) > 1.6 + 0.25:
                        continue                    # the row drifted away from the curving street: break the cluster
                    d = free_depth(site, o2, ax, ay, w, lots, dmax=FRONT_BLD_MAX + FRONT_YARD, owner=sid)
                    home_ok = w >= HOME_MIN_SIDE and d >= 4.6 and w * min(d, FRONT_BLD_MAX) >= HOME_MIN_AREA
                    shop_ok = w < HOME_MIN_SIDE and d >= 3.4 and busy_front(st, xm, ym)
                    if home_ok or shop_ok:
                        placed = (w, d, o2, ax, ay, "home" if home_ok else "shop")
                        break
                if placed is None:
                    corner = None
                    s += 0.3
                    gap += 0.3
                    if gap > 1.0:
                        cl = 0
                    continue
                w, d, o2, ax, ay, use = placed
                gap = 0.0
                if cl == 0:
                    cid = f"{sid}{'L' if side > 0 else 'R'}{k_c}"
                    k_c += 1
                rear = None                       # rear houses only in the infill pass (deep leftover land)
                if rear:
                    df, dr = rear
                    lot_d = min(d, df + PATIO + dr + 1.2)
                    bld = rect((o2[0] + ax[0] * CORRIDOR, o2[1] + ax[1] * CORRIDOR), ax, ay, w - CORRIDOR, df)
                    o3 = (o2[0] + ax[0] * CORRIDOR + ay[0] * (df + PATIO), o2[1] + ax[1] * CORRIDOR + ay[1] * (df + PATIO))
                    rear_d = dict(W=round(w - CORRIDOR, 2), D=dr, poly=rect(o3, ax, ay, w - CORRIDOR, dr), origin=(round(o3[0], 3), round(o3[1], 3)))
                    bw, bd = w - CORRIDOR, df
                else:
                    bd = min(d, FRONT_BLD_MAX) if use == "home" else min(d, 6.0)
                    lot_d = min(d, bd + FRONT_YARD)
                    bld = rect(o2, ax, ay, w, bd)
                    rear_d, bw = None, w
                poly = rect(o2, ax, ay, w, lot_d)
                lots.append(dict(street=sid, side=side, cluster=cid, use=use, W=round(w, 2), lot_D=round(lot_d, 2), free_D=round(d, 2),
                                 bld_W=round(bw, 2), bld_D=round(bd, 2), rear=rear_d, corridor=CORRIDOR if rear_d else 0.0,
                                 origin=(round(o2[0], 3), round(o2[1], 3)), x_axis=(round(ax[0], 5), round(ax[1], 5)), y_axis=(round(ay[0], 5), round(ay[1], 5)),
                                 angle_deg=round(math.degrees(math.atan2(ax[1], ax[0])), 1), lot=poly, bld=bld,
                                 bbox=(min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)),
                                 s=round(s, 2)))
                k_w += 1
                cl += 1
                fc = (o2[0] + ax[0] * w, o2[1] + ax[1] * w) if side > 0 else o2      # forward front corner (along travel)
                s2, best = s, (9e9, s)
                while s2 < min(st.L, s + 3 * w):
                    p, t = _frontage(st, side, s2)
                    dd = (p[0] - fc[0]) * t[0] + (p[1] - fc[1]) * t[1]
                    if dd >= 0:
                        best = (0, s2)
                        break
                    s2 += 0.05
                s = best[1] if best[0] == 0 else s + w
                corner = fc
                if cl >= CLUSTER[k_c % len(CLUSTER)]:
                    corner = None
                    s += PASSAGE
                    cl = 0
    infill(site, lots)
    return site, lots


def _street_dir(site, x, y):
    """Unit vector pointing AWAY from the nearest street (gradient of the street distance)."""
    h = 0.3
    gx = site.street(x + h, y) - site.street(x - h, y)
    gy = site.street(x, y + h) - site.street(x, y - h)
    n = math.hypot(gx, gy)
    return (gx / n, gy / n) if n > 1e-6 else None


def lot_mask(site, lots):
    n = site.n
    m = [[False] * n for _ in range(n)]
    for l in lots:
        xs, ys = [p[0] for p in l["lot"]], [p[1] for p in l["lot"]]
        for i in range(max(0, int(min(xs) / GRID)), min(n, int(max(xs) / GRID) + 1)):
            for j in range(max(0, int(min(ys) / GRID)), min(n, int(max(ys) / GRID) + 1)):
                if L.pip((i + 0.5) * GRID, (j + 0.5) * GRID, l["lot"]):
                    m[i][j] = True
    return m


def beco_to_street(site, lots, fm, ay, maxlen=12.0, width=1.0):
    """Straight 1.0 m passage from the plot front-mid fm towards -ay until it reaches a street; None if blocked."""
    ax = (ay[1], -ay[0])
    t = 0.0
    while t < maxlen:
        t += 0.2
        for q in (-0.45, 0.0, 0.45):
            x = fm[0] - ay[0] * t + ax[0] * q
            y = fm[1] - ay[1] * t + ax[1] * q
            sv = site.street(x, y)
            if sv < 0:
                if q == 0.0:
                    return round(t, 2)
                continue
            if sv < 0.25:                 # the building margin along a street edge is walkable for a passage
                continue
            if not site.ok(x, y):
                return None
            for l in lots:
                bb = l["bbox"]
                if bb[0] - 0.1 < x < bb[2] + 0.1 and bb[1] - 0.1 < y < bb[3] + 0.1 and L.pip(x, y, l["lot"]):
                    return None
    return None


def infill(site, lots, min_region=22.0):
    """Second pass: in every leftover free region, place the largest home plot that faces its nearest street
    (front edge 0.25-1.8 m from the street) and fits entirely on free land; repeat until nothing fits."""
    k_inf = 0
    while True:
        inlot = lot_mask(site, lots)
        n = site.n
        best = None
        for i in range(0, n, 2):
            for j in range(0, n, 2):
                if not site.free[i][j] or inlot[i][j]:
                    continue
                x, y = (i + 0.5) * GRID, (j + 0.5) * GRID
                sv = site.street(x, y)
                if sv < 0.25 or sv > 12.0:
                    continue
                ay = _street_dir(site, x, y)
                if ay is None:
                    continue
                ax = (ay[1], -ay[0])
                for w in (7.2, 6.6, 6.0, 5.4, 4.8, 4.4):
                    for shift in (0.0, -w / 2, -w):
                        o = (x + ax[0] * shift, y + ax[1] * shift)
                        if not rect_free(site, o, ax, ay, w, 0.0, 0.2, lots):
                            continue
                        d = free_depth(site, o, ax, ay, w, lots)
                        if d < 4.6 or w * min(d, BLD_MAX) < HOME_MIN_AREA:
                            continue
                        fm = (o[0] + ax[0] * w / 2, o[1] + ax[1] * w / 2)
                        if site.street(*fm) <= 1.8:
                            blen = 0.0
                        else:
                            blen = beco_to_street(site, lots, fm, ay)
                            if blen is None:
                                continue
                        score = w * min(d, BLD_MAX) - 2.0 * blen
                        if best is None or score > best[0]:
                            best = (score, w, d, o, ax, ay, site.field(x, y)[2], blen)
                        break
        if best is None:
            break
        _, w, d, o, ax, ay, sid, blen = best
        beco_id = None
        if blen > 0:                          # reserve the passage so no later plot blocks it
            fm = (o[0] + ax[0] * w / 2, o[1] + ax[1] * w / 2)
            bo = (fm[0] - ax[0] * 0.5, fm[1] - ax[1] * 0.5)
            bpoly = [bo, (bo[0] + ax[0] * 1.0, bo[1] + ax[1] * 1.0), (bo[0] + ax[0] * 1.0 - ay[0] * blen, bo[1] + ax[1] * 1.0 - ay[1] * blen),
                     (bo[0] - ay[0] * blen, bo[1] - ay[1] * blen)]
            beco_id = f"BECO{k_inf + 1}"
            lots.append(dict(street=sid, side=0, cluster=beco_id, use="beco", id=beco_id, W=1.0, lot_D=blen, lot=bpoly,
                             bbox=(min(p[0] for p in bpoly), min(p[1] for p in bpoly), max(p[0] for p in bpoly), max(p[1] for p in bpoly))))
        k_inf += 1
        rear = split_lot(w, d)
        if rear:
            df, dr = rear
            lot_d = min(d, df + PATIO + dr + 1.2)
            bld = rect((o[0] + ax[0] * CORRIDOR, o[1] + ax[1] * CORRIDOR), ax, ay, w - CORRIDOR, df)
            o3 = (o[0] + ax[0] * CORRIDOR + ay[0] * (df + PATIO), o[1] + ax[1] * CORRIDOR + ay[1] * (df + PATIO))
            rear_d = dict(W=round(w - CORRIDOR, 2), D=dr, poly=rect(o3, ax, ay, w - CORRIDOR, dr), origin=(round(o3[0], 3), round(o3[1], 3)))
            bw, bd = w - CORRIDOR, df
        else:
            bd = min(d, BLD_MAX)
            lot_d = min(d, bd + 3.0)
            bld = rect(o, ax, ay, w, bd)
            rear_d, bw = None, w
        poly = rect(o, ax, ay, w, lot_d)
        lots.append(dict(street=sid, side=0, infill=True, beco=beco_id, beco_len=blen, cluster=f"INF{k_inf}", use="home", W=round(w, 2), lot_D=round(lot_d, 2), free_D=round(d, 2),
                         bld_W=round(bw, 2), bld_D=round(bd, 2), rear=rear_d, corridor=CORRIDOR if rear_d else 0.0,
                         origin=(round(o[0], 3), round(o[1], 3)), x_axis=(round(ax[0], 5), round(ax[1], 5)), y_axis=(round(ay[0], 5), round(ay[1], 5)),
                         angle_deg=round(math.degrees(math.atan2(ax[1], ax[0])), 1), lot=poly, bld=bld,
                         bbox=(min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)), s=0.0))
    return k_inf


# =========================================================================================== global packer (used by generate)
ANCHOR_STEP = 3                       # grid cells (0.6 m) between frontage anchors
PACK_WIDTHS = (5.8, 5.2, 4.6)
OWNER_FROM = 5.0                      # nearest-street land rule applies only beyond 5 m plot depth
SETBACKS = (0.0, 0.2, 0.4, 0.6, 0.9, 1.2)


def _cand_for(site, lots, x, y, owner, frontage=True):
    """Best plot anchored at (x, y): (score_base, w, d, o, ax, ay, rear, beco_len) or None."""
    ay = _street_dir(site, x, y)
    if ay is None:
        return None
    ax = (ay[1], -ay[0])
    best = None
    for w in PACK_WIDTHS:
        for shift in (0.0, -w / 2, -w):
            o = (x + ax[0] * shift, y + ax[1] * shift)
            oe = None
            for e in SETBACKS:
                t = (o[0] + ay[0] * e, o[1] + ay[1] * e)
                if rect_free(site, t, ax, ay, w, 0.0, 0.2, lots, owner):
                    oe = t
                    break
            if oe is None:
                continue
            d = free_depth(site, oe, ax, ay, w, lots, dmax=LOT_MAX, owner=owner)
            if d < 4.6 or w * min(d, FRONT_BLD_MAX) < HOME_MIN_AREA:
                continue
            blen = 0.0
            fm = (oe[0] + ax[0] * w / 2, oe[1] + ax[1] * w / 2)
            if site.street(*fm) > 1.8:
                if frontage:
                    continue
                blen = beco_to_street(site, lots, fm, ay)
                if blen is None:
                    continue
            rear = split_lot(w, d) if d >= 11.4 else None
            house = rear[0] * (w - CORRIDOR) if rear else w * min(d, FRONT_BLD_MAX)
            base = min(house, 45.0) + (min(rear[1] * (w - CORRIDOR), 40.0) if rear else 0.0) - 2.0 * blen
            if best is None or base > best[0]:
                best = (base, w, d, oe, ax, ay, rear, blen)
    return best


def _touching(poly, lots):
    for l in lots:
        if l["use"] == "beco":
            continue
        bb = l["bbox"]
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        if bb[0] - 0.2 > max(xs) or bb[2] + 0.2 < min(xs) or bb[1] - 0.2 > max(ys) or bb[3] + 0.2 < min(ys):
            continue
        if L.poly_dist(poly, l["lot"]) < 0.08:
            return True
    return False


def _place(lots, sid, w, d, o, ax, ay, rear, blen, k):
    beco_id = None
    if blen > 0:
        fm = (o[0] + ax[0] * w / 2, o[1] + ax[1] * w / 2)
        bo = (fm[0] - ax[0] * 0.5, fm[1] - ax[1] * 0.5)
        bpoly = [bo, (bo[0] + ax[0], bo[1] + ax[1]), (bo[0] + ax[0] - ay[0] * blen, bo[1] + ax[1] - ay[1] * blen), (bo[0] - ay[0] * blen, bo[1] - ay[1] * blen)]
        beco_id = f"BECO{k}"
        lots.append(dict(street=sid, side=0, cluster=beco_id, use="beco", id=beco_id, W=1.0, lot_D=blen, lot=bpoly,
                         bbox=(min(p[0] for p in bpoly), min(p[1] for p in bpoly), max(p[0] for p in bpoly), max(p[1] for p in bpoly))))
    if rear:
        df, dr = rear
        lot_d = min(d, df + PATIO + dr + 1.0)
        bld = rect((o[0] + ax[0] * CORRIDOR, o[1] + ax[1] * CORRIDOR), ax, ay, w - CORRIDOR, df)
        o3 = (o[0] + ax[0] * CORRIDOR + ay[0] * (df + PATIO), o[1] + ax[1] * CORRIDOR + ay[1] * (df + PATIO))
        rear_d = dict(W=round(w - CORRIDOR, 2), D=dr, poly=rect(o3, ax, ay, w - CORRIDOR, dr), origin=(round(o3[0], 3), round(o3[1], 3)))
        bw, bd = w - CORRIDOR, df
    else:
        bd = min(d, FRONT_BLD_MAX)
        lot_d = min(d, bd + FRONT_YARD)
        bld = rect(o, ax, ay, w, bd)
        rear_d, bw = None, w
    poly = rect(o, ax, ay, w, lot_d)
    lots.append(dict(street=sid, side=0, cluster=None, use="home", W=round(w, 2), lot_D=round(lot_d, 2), free_D=round(d, 2),
                     bld_W=round(bw, 2), bld_D=round(bd, 2), rear=rear_d, corridor=CORRIDOR if rear_d else 0.0, beco=beco_id, beco_len=blen,
                     infill=blen > 0, origin=(round(o[0], 3), round(o[1], 3)), x_axis=(round(ax[0], 5), round(ax[1], 5)),
                     y_axis=(round(ay[0], 5), round(ay[1], 5)), angle_deg=round(math.degrees(math.atan2(ax[1], ax[0])), 1), lot=poly, bld=bld,
                     bbox=(min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)), s=0.0))
    return poly


def _greedy(site, lots, anchors, frontage, k0=0):
    cache = {}
    for a in anchors:
        x, y, sid = a
        cache[a] = _cand_for(site, lots, x, y, sid if frontage else None, frontage)
    k = k0
    while True:
        best_a, best_s = None, None
        for a, c in cache.items():
            if c is None:
                continue
            w, d, o, ax, ay = c[1], c[2], c[3], c[4], c[5]
            bonus = 10.0 if _touching(rect(o, ax, ay, w, min(d, 9.0)), lots) else 0.0
            sc = c[0] + bonus
            if best_s is None or sc > best_s:
                best_a, best_s = a, sc
        if best_a is None:
            break
        _, w, d, o, ax, ay, rear, blen = cache[best_a]
        # re-validate against the current lots (cache entries are refreshed lazily)
        if not rect_free(site, o, ax, ay, w, 0.0, min(d, LOT_MAX), [l for l in lots]):
            cache[best_a] = _cand_for(site, lots, best_a[0], best_a[1], best_a[2] if frontage else None, frontage)
            continue
        k += 1
        poly = _place(lots, best_a[2], w, d, o, ax, ay, rear, blen, k)
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for a in list(cache):
            c = cache[a]
            if L.pip(a[0], a[1], poly):
                cache[a] = None
                continue
            if c is None:
                if min(abs(a[0] - x_) for x_ in xs) < 17 and min(abs(a[1] - y_) for y_ in ys) < 17:
                    pass
                continue
            cp = rect(c[3], c[4], c[5], c[1], c[2])
            cxs, cys = [p[0] for p in cp], [p[1] for p in cp]
            if max(cxs) < min(xs) - 0.2 or min(cxs) > max(xs) + 0.2 or max(cys) < min(ys) - 0.2 or min(cys) > max(ys) + 0.2:
                continue
            if L.sat_pen(cp, poly) > 0.02 or (c[7] > 0):
                cache[a] = _cand_for(site, lots, a[0], a[1], a[2] if frontage else None, frontage)
    return k


def _clusters(lots):
    homes = [l for l in lots if l["use"] != "beco"]
    parent = list(range(len(homes)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(homes)):
        for j in range(i + 1, len(homes)):
            a, b = homes[i], homes[j]
            if a["bbox"][0] > b["bbox"][2] + 0.1 or b["bbox"][0] > a["bbox"][2] + 0.1 or a["bbox"][1] > b["bbox"][3] + 0.1 or b["bbox"][1] > a["bbox"][3] + 0.1:
                continue
            if L.poly_dist(a["lot"], b["lot"]) < 0.08:
                parent[find(i)] = find(j)
    groups = {}
    for i, l in enumerate(homes):
        groups.setdefault(find(i), []).append(l)
    for k, (g, mem) in enumerate(sorted(groups.items(), key=lambda kv: min(m["origin"] for m in kv[1]))):
        ax = mem[0]["x_axis"]
        for m in mem:
            m["cluster"] = f"CL{k + 1:02d}"
            c = m["lot"]
            m["s"] = round(((c[0][0] + c[1][0]) / 2) * ax[0] + ((c[0][1] + c[1][1]) / 2) * ax[1], 3)


def generate(fixed_polys):
    """Global greedy packing: frontage plots first (best credible plot anywhere, attached neighbours preferred, nearest-
    street land split), then interior plots through reserved becos. Deterministic (fixed scan order, no randomness)."""
    site = Site(fixed_polys)
    lots = []
    front, inner = [], []
    for i in range(0, site.n, ANCHOR_STEP):
        for j in range(0, site.n, ANCHOR_STEP):
            if not site.free[i][j]:
                continue
            x, y = (i + 0.5) * GRID, (j + 0.5) * GRID
            sv = site.sv[i][j]
            if 0.25 <= sv <= 1.2:
                front.append((x, y, site.sid[i][j]))
            elif 1.8 < sv <= 12.0:
                inner.append((x, y, site.sid[i][j]))
    k = _greedy(site, lots, front, True)
    inlot = lot_mask(site, lots)
    inner = [a for a in inner if not inlot[int(a[0] / GRID)][int(a[1] / GRID)]][::2]
    _greedy(site, lots, inner, False, k)
    _shops(site, lots, front)
    _clusters(lots)
    return site, lots


def _shops(site, lots, front):
    """Small shop / utility plots (R1: allowed below the family-home guideline) on busy fronts only."""
    for x, y, sid in front:
        if not busy_front(L.STREET[sid], x, y):
            continue
        if any(L.pip(x, y, l["lot"]) for l in lots if l["bbox"][0] - 0.1 < x < l["bbox"][2] + 0.1 and l["bbox"][1] - 0.1 < y < l["bbox"][3] + 0.1):
            continue
        ay = _street_dir(site, x, y)
        if ay is None:
            continue
        ax = (ay[1], -ay[0])
        done = False
        for w in (4.2, 3.6, 3.0):
            for shift in (0.0, -w / 2, -w):
                o = (x + ax[0] * shift, y + ax[1] * shift)
                for e in SETBACKS:
                    t = (o[0] + ay[0] * e, o[1] + ay[1] * e)
                    if not rect_free(site, t, ax, ay, w, 0.0, 0.2, lots, sid):
                        continue
                    d = free_depth(site, t, ax, ay, w, lots, dmax=6.0, owner=sid)
                    if d >= 3.4 and site.street(t[0] + ax[0] * w / 2, t[1] + ax[1] * w / 2) <= 1.8:
                        poly = rect(t, ax, ay, w, d)
                        lots.append(dict(street=sid, side=0, cluster=None, use="shop", W=round(w, 2), lot_D=round(d, 2), free_D=round(d, 2),
                                         bld_W=round(w, 2), bld_D=round(d, 2), rear=None, corridor=0.0, beco=None, beco_len=0.0, infill=False,
                                         origin=(round(t[0], 3), round(t[1], 3)), x_axis=(round(ax[0], 5), round(ax[1], 5)), y_axis=(round(ay[0], 5), round(ay[1], 5)),
                                         angle_deg=round(math.degrees(math.atan2(ax[1], ax[0])), 1), lot=poly, bld=poly,
                                         bbox=(min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)), s=0.0))
                        done = True
                    break
                if done:
                    break
            if done:
                break
