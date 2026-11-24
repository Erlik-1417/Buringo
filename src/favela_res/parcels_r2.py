"""Residential plot plan generator r2 (Stage A milestone 3, revision R2). Pure python, deterministic, no geometry.

Diagnosis of r1 (docs/STAGE_A_PLOT_PLAN_R2.md section 1):
  * physical: of 1698 m2 free buildable land only ~1228 m2 can be covered by ANY credible house rectangle (any position,
    any angle); the rest are strips too thin for a house. The strips end at crossing lanes, platform bands and curves,
    so most r1 singles were alone in their strip - not skipped land.
  * rules that did cost homes: (1) a 0.6 m clearance around every approved V2 unit, also along its blank party walls;
    (2) a 5.0 m minimum house depth (rejects the wide, shallow street house typical of steep lanes); (3) the
    nearest-street land split in narrow blocks (both sides < 5 m, neither could build); (4) no narrow homes;
    (5) attachment only by chance (score bonus) - no candidate was ever generated AT a neighbour's corner.

r2 method (parcels.py and all r1 outputs unchanged; same protected inputs, read only):
  1. global greedy packing as r1 (best credible plot first, lazily re-evaluated; a lone plot that leaves room for an
     attached neighbour - one-step lookahead - beats a wider plot that does not), with two candidate kinds per anchor:
     street-oriented plots, and plots SNAPPED to a neighbour's front corner (same axes, pivot <= 16 deg, front stagger
     -0.3..+0.6 m) which share its side wall; attached plots get +12, so rows form where the strip allows;
  2. house shapes: 4.6-6.6 m wide x >= 5.0 m deep (>= 24 m2), or wide-shallow 6.0-7.2 m x >= 4.3 m (>= 26 m2);
     narrow 4.0-4.6 m only when attached, >= 7.0 m deep and >= 28 m2; house depth follows a varied cycle 5.6-8.0 m;
  3. land split: beyond 5 m depth only land whose nearest street is the plot's own (r1), EXCEPT in narrow blocks where
     a plot may run through to the street behind (blank back wall on that lane) because neither side could build;
  4. no unusable slivers: a plot beside a parallel, same-facing building either shares the wall (< 0.08 m) or keeps a
     usable passage >= 0.9 m; back-to-back and perpendicular contacts are free;
  5. join pass: same-street neighbours with a 0.08-3.0 m side gap are joined (one house widened, <= 7.2 m) when the
     row stays <= 4 homes; infill pass: a 4.0-7.2 m gap between two houses gets an attached infill home;
  6. interior land through 1.0 m becos (<= 12 m) as r1; small shops on busy fronts (R1);
  7. annex pass (puxadinho): 1-storey rooms / covered terraces >= 1.6 m wide attached to a house's side or rear, only
     on land left after all houses, never touching another cluster (passages stay >= 0.9 m), never at a door or apron.
Clusters = groups of touching buildings (the plan tool adds V2 party-wall contacts).
"""
import heapq
import math

from .core import L
from .parcels import GRID, Site, rect, busy_front, beco_to_street, _street_dir, lot_mask

WIDTHS_N = (5.4, 5.0, 4.6, 6.0)
WIDE_SEED = 6.6
NARROW = (4.4, 4.2, 4.0)
DEPTHS = (7.0, 6.0, 7.6, 6.4, 8.0, 5.6, 6.8)
HOME_MIN_D, HOME_MIN_A = 5.0, 24.0
WIDE_MIN_W, WIDE_MIN_D, WIDE_MIN_A = 6.0, 4.3, 26.0
NARROW_W, MIN_W, NARROW_MIN_D, NARROW_MIN_A = 4.6, 4.0, 7.0, 28.0
YARD_MAX = 1.5
OWNER_FROM = 5.0
DMAX = 10.0
ROW_MAX = 4
GAP_MIN, TOUCH = 0.9, 0.08
SNAP_PIVOTS = (0.0, 8.0, -8.0, 16.0, -16.0)
SNAP_STAGGER = (0.0, 0.3, -0.3, 0.6)
SETBACKS = (0.0, 0.2, 0.4, 0.6, 0.9, 1.2)
ACCESS = 1.8
ATTACH_BONUS = 12.0
LOOKAHEAD_TOP = 4
PAIR_BONUS = 8.0         # a lone plot that leaves room for an attached neighbour beats a wider plot that does not
SCORE_BASE = 30.0        # every credible home scores about the same: the packer optimises homes + attachment, not plot size
ANCHOR_STEP = 3
SHOP_WIDTHS = (4.2, 3.6, 3.0)
ANNEX_W = (2.4, 2.0, 1.6)


def rot(v, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def bbox(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


def near(bb, poly, m):
    b = bbox(poly)
    return not (bb[0] - m > b[2] or bb[2] + m < b[0] or bb[1] - m > b[3] or bb[3] + m < b[1])


def rect_free(site, o, ax, ay, w, d0, d1, lots, owner=None, skip=None):
    nu = max(2, int(w / GRID) + 1)
    nv = max(2, int((d1 - d0) / GRID) + 1)
    for a in range(nu + 1):
        u = 0.03 + (w - 0.06) * a / nu
        for b in range(nv + 1):
            v = d0 + 0.03 + (d1 - d0 - 0.06) * b / nv
            x, y = o[0] + ax[0] * u + ay[0] * v, o[1] + ax[1] * u + ay[1] * v
            if not site.ok(x, y):
                return False
            if owner is not None and v > OWNER_FROM and site.nearest(x, y) != owner:
                return False
    poly = rect(o, ax, ay, w, d1)
    for lot in lots:
        if lot is skip or not near(lot["bbox"], poly, 0.0):
            continue
        for q in [lot["lot"]] + [a["poly"] for a in lot.get("annexes", ())]:
            if L.sat_pen(poly, q) > 0.02:
                return False
    return True


def free_depth(site, o, ax, ay, w, lots, owner=None, dmax=DMAX, skip=None):
    d, step = 0.0, 0.2
    while d + step <= dmax + 1e-9 and rect_free(site, o, ax, ay, w, d, d + step, lots, owner, skip):
        d += step
    while d > 0 and not rect_free(site, o, ax, ay, w, 0.0, d, lots, owner, skip):
        d -= step
    return round(d, 2)


def through_depth(site, lots, o, ax, ay, w, d_owner):
    d2 = free_depth(site, o, ax, ay, w, lots, None)
    if d2 <= d_owner + 0.4:
        return None
    rear = [site.street(o[0] + ax[0] * w * q + ay[0] * (d2 + 0.3), o[1] + ax[1] * w * q + ay[1] * (d2 + 0.3)) for q in (0.2, 0.5, 0.8)]
    return d2 if max(rear) < 0.6 else None


def house_ok(w, bd, narrow_ok):
    if w >= WIDE_MIN_W - 1e-6 and bd >= WIDE_MIN_D and w * bd >= WIDE_MIN_A:
        return True
    if w >= NARROW_W - 1e-6:
        return bd >= HOME_MIN_D and w * bd >= HOME_MIN_A
    if narrow_ok and w >= MIN_W - 1e-6:
        return bd >= NARROW_MIN_D and w * bd >= NARROW_MIN_A
    return False


def sized(w, d, k, narrow_ok):
    for target in (DEPTHS[k % len(DEPTHS)], 9.0):
        bd = round(min(d, target), 2)
        if house_ok(w, bd, narrow_ok):
            rest = d - bd
            return bd, round(bd + (min(rest, YARD_MAX) if rest >= 0.6 else rest), 2)
    return None


def buildings(lots):
    for l in lots:
        if l["use"] == "beco":
            continue
        yield l, l["bld"]
        for a in l.get("annexes", ()):
            yield l, a["poly"]


def gap_ok(poly, ax, ay, lots, own=()):
    """No sliver between parallel, same-facing buildings: share the wall (< TOUCH) or keep a passage >= GAP_MIN."""
    bb = bbox(poly)
    for l, q in buildings(lots):
        if l in own or not near(bb, q, GAP_MIN):
            continue
        dist = L.poly_dist(poly, q)
        if dist < TOUCH or dist >= GAP_MIN:
            continue
        if abs(ax[0] * l["x_axis"][0] + ax[1] * l["x_axis"][1]) < 0.85:      # perpendicular-ish: corner contact is fine
            continue
        if ay[0] * l["y_axis"][0] + ay[1] * l["y_axis"][1] < -0.5:           # back-to-back
            continue
        return False
    return True


def touching(poly, lots, own=()):
    bb = bbox(poly)
    for l, q in buildings(lots):
        if l not in own and near(bb, q, TOUCH) and L.poly_dist(poly, q) < TOUCH:
            return l
    return None


def door_reach(site, o, ax, ay, w):
    """Door position along the front (fraction of the width) whose doorstep is <= ACCESS from a street, else None."""
    for q in (0.5, 0.3, 0.7, 0.15, 0.85):
        s = site.street(o[0] + ax[0] * w * q - ay[0] * 0.05, o[1] + ax[1] * w * q - ay[1] * 0.05)
        if s <= ACCESS:
            return q
    return None


def make(site, lots, o, ax, ay, w, k, owner, narrow_ok, frontage=True, skip=None):
    if not rect_free(site, o, ax, ay, w, 0.0, 0.2, lots, owner, skip):
        return None
    d = free_depth(site, o, ax, ay, w, lots, owner, skip=skip)
    through = False
    if owner is not None and sized(w, d, k, narrow_ok) is None:
        d2 = through_depth(site, lots, o, ax, ay, w, d)
        if d2 is not None:
            d, through = d2, True
    sz = sized(w, d, k, narrow_ok)
    if sz is None:
        return None
    bd, lot_d = sz
    bld = rect(o, ax, ay, w, bd)
    if not gap_ok(bld, ax, ay, [l for l in lots if l is not skip]):
        return None
    blen = 0.0
    door_q = door_reach(site, o, ax, ay, w)
    if door_q is None:
        door_q = 0.5
        if frontage:
            return None
        fm = (o[0] + ax[0] * w / 2, o[1] + ax[1] * w / 2)
        blen = beco_to_street(site, lots, fm, ay)
        if blen is None:
            return None
    return dict(o=o, ax=ax, ay=ay, w=w, d=d, bd=bd, lot_d=lot_d, through=through, blen=blen, use="home", door_q=door_q,
                score=SCORE_BASE + 0.15 * min(w * bd, 40.0) - 1.5 * blen)


def pair_potential(site, lots, c, owner, frontage, k):
    """Lookahead: could a second home still attach beside this plot? (keeps pockets that hold two homes from being
    taken by one wide house)."""
    o, ax, ay, w = c["o"], c["ax"], c["ay"], c["w"]
    fake = dict(use="home", origin=o, x_axis=ax, y_axis=ay, W=w, bld_W=w, bld_D=c["bd"], lot=rect(o, ax, ay, w, c["lot_d"]),
                bld=rect(o, ax, ay, w, c["bd"]), annexes=[])
    fake["bbox"] = bbox(fake["lot"])
    trial = lots + [fake]
    for side in (1, -1):
        corner = (o[0] + ax[0] * w, o[1] + ax[1] * w) if side > 0 else tuple(o)
        for w2 in (5.0, 4.6, 4.2):
            for p in SNAP_PIVOTS[:3]:
                ax2, ay2 = rot(ax, p * side), rot(ay, p * side)
                for st in SNAP_STAGGER[:3]:
                    o2 = (corner[0] + ay2[0] * st, corner[1] + ay2[1] * st) if side > 0 else                          (corner[0] - ax2[0] * w2 + ay2[0] * st, corner[1] - ax2[1] * w2 + ay2[1] * st)
                    c2 = make(site, trial, o2, ax2, ay2, w2, k + 1, owner, True, frontage)
                    if c2 and min(c2["bd"], c["bd"]) - max(st, 0.0) >= 3.0:
                        return True
    return False


def candidates(site, lots, x, y, owner, frontage, k):
    """Best plot for one anchor: street-oriented plots + plots snapped to a nearby house's front corner."""
    best = None

    def consider(c, bonus):
        nonlocal best
        if c:
            c["score"] += bonus
            if best is None or c["score"] > best["score"]:
                best = c
    sd = _street_dir(site, x, y)
    street_c = []
    if sd is not None:
        ay = sd
        ax = (ay[1], -ay[0])
        ws = WIDTHS_N + (WIDE_SEED,)
        r_ = k % len(ws)
        for w in ws[r_:] + ws[:r_]:                  # varied width preference per anchor (deterministic)
            for shift in (0.0, -w / 2, -w):
                o = (x + ax[0] * shift, y + ax[1] * shift)
                for e in (SETBACKS if frontage else (0.0,)):
                    t = (o[0] + ay[0] * e, o[1] + ay[1] * e)
                    if rect_free(site, t, ax, ay, w, 0.0, 0.2, lots, owner):
                        c = make(site, lots, t, ax, ay, w, k, owner, False, frontage)
                        if c:
                            c["score"] += ATTACH_BONUS if touching(rect(t, ax, ay, w, c["bd"]), lots) else 0.0
                            street_c.append(c)
                        break
        street_c.sort(key=lambda c: -c["score"])
        for c in street_c[:LOOKAHEAD_TOP]:          # lookahead on the best few: prefer plots that leave room for a neighbour
            if c["score"] < SCORE_BASE + 12 and pair_potential(site, lots, c, owner, frontage, k):
                c["score"] += PAIR_BONUS
        for c in street_c:
            consider(c, 0.0)
    for l in lots:                                   # snapped to a neighbour's front corner (row growth)
        if l["use"] != "home" or abs(l["origin"][0] - x) > 9 or abs(l["origin"][1] - y) > 9:
            continue
        lo, lax, lay, lw = l["origin"], l["x_axis"], l["y_axis"], l["W"]
        for side in (1, -1):
            corner = (lo[0] + lax[0] * lw, lo[1] + lax[1] * lw) if side > 0 else tuple(lo)
            if math.hypot(corner[0] - x, corner[1] - y) > 4.5:
                continue
            for w in WIDTHS_N + NARROW:
                found = None
                for p in SNAP_PIVOTS:
                    ax2, ay2 = rot(lax, p * side), rot(lay, p * side)
                    for st in SNAP_STAGGER:
                        o2 = (corner[0] + ay2[0] * st, corner[1] + ay2[1] * st) if side > 0 else \
                             (corner[0] - ax2[0] * w + ay2[0] * st, corner[1] - ax2[1] * w + ay2[1] * st)
                        c = make(site, lots, o2, ax2, ay2, w, k, owner, True, frontage)
                        if c and min(c["bd"], l["bld_D"]) - max(st, 0.0) >= 3.0:
                            found = c
                            break
                    if found:
                        break
                if found:
                    consider(found, ATTACH_BONUS)
                    break
    return best


def _shape(lot):
    o, ax, ay = lot["origin"], lot["x_axis"], lot["y_axis"]
    lot["lot"] = rect(o, ax, ay, lot["W"], lot["lot_D"])
    lot["bld"] = rect(o, ax, ay, lot["bld_W"], lot["bld_D"])
    lot["bbox"] = bbox(lot["lot"])


def _record(lots, c, sid, k):
    o, ax, ay, w = c["o"], c["ax"], c["ay"], c["w"]
    beco_id = None
    if c["blen"] > 0:
        fm = (o[0] + ax[0] * w / 2, o[1] + ax[1] * w / 2)
        bo = (fm[0] - ax[0] * 0.5, fm[1] - ax[1] * 0.5)
        blen = c["blen"]
        bp = [bo, (bo[0] + ax[0], bo[1] + ax[1]), (bo[0] + ax[0] - ay[0] * blen, bo[1] + ax[1] - ay[1] * blen), (bo[0] - ay[0] * blen, bo[1] - ay[1] * blen)]
        beco_id = f"BECO{k}"
        lots.append(dict(use="beco", id=beco_id, W=1.0, lot_D=blen, lot=bp, bbox=bbox(bp), x_axis=ax, y_axis=ay, street=sid))
    lot = dict(street=sid, side=0, cluster=None, use=c["use"], W=round(w, 2), lot_D=round(c["lot_d"], 2), free_D=round(c["d"], 2),
               bld_W=round(w, 2), bld_D=round(c["bd"], 2), rear=None, corridor=0.0, beco=beco_id, beco_len=c["blen"], infill=beco_id is not None,
               through_block=bool(c.get("through")), narrow=c["use"] == "home" and w < NARROW_W - 1e-6, joined=None, infill_gap=False,
               origin=(o[0], o[1]), x_axis=ax, y_axis=ay, door_q=c.get("door_q", 0.5), angle_deg=round(math.degrees(math.atan2(ax[1], ax[0])), 1), annexes=[], s=0.0)
    _shape(lot)
    lots.append(lot)
    return lot


def _pack(site, lots, anchors, frontage, k):
    heap = []
    for idx, (x, y, sid) in enumerate(anchors):
        c = candidates(site, lots, x, y, sid if frontage else None, frontage, idx)
        if c:
            heapq.heappush(heap, (-c["score"], idx))
    while heap:
        neg, idx = heapq.heappop(heap)
        x, y, sid = anchors[idx]
        if any(L.pip(x, y, l["lot"]) for l in lots if l["bbox"][0] <= x <= l["bbox"][2] and l["bbox"][1] <= y <= l["bbox"][3]):
            continue
        c = candidates(site, lots, x, y, sid if frontage else None, frontage, idx)
        if c is None:
            continue
        if c["score"] < -neg - 1e-6:
            heapq.heappush(heap, (-c["score"], idx))
            continue
        k += 1
        new = _record(lots, c, sid, k)
        cx, cy = sum(p[0] for p in new["lot"]) / 4, sum(p[1] for p in new["lot"]) / 4
        for j, (x2, y2, sid2) in enumerate(anchors):     # anchors near the new plot may now snap to it
            if j != idx and abs(x2 - cx) < 7 and abs(y2 - cy) < 7:
                c2 = candidates(site, lots, x2, y2, sid2 if frontage else None, frontage, j)
                if c2:
                    heapq.heappush(heap, (-c2["score"], j))
    return k


def _rows(lots):
    """Groups of buildings connected by shared walls (houses + their annexes), union-find."""
    items = [l for l in lots if l["use"] != "beco"]
    parent = {id(l): id(l) for l in items}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if not near(a["bbox"], b["lot"], 3.0):
                continue
            pa = [a["bld"]] + [q["poly"] for q in a.get("annexes", ())]
            pb = [b["bld"]] + [q["poly"] for q in b.get("annexes", ())]
            if any(L.poly_dist(x, y) < TOUCH for x in pa for y in pb):
                parent[find(id(a))] = find(id(b))
    groups = {}
    for l in items:
        groups.setdefault(find(id(l)), []).append(l)
    return list(groups.values())


def _row_of(lot, lots):
    for g in _rows(lots):
        if lot in g:
            return g
    return [lot]


def _join(site, lots):
    """Close 0.08-3.0 m side gaps between same-street neighbours by widening one house (<= 7.2 m) when the joined
    row keeps <= ROW_MAX homes."""
    homes = [l for l in lots if l["use"] == "home"]
    done = 0
    for a in homes:
        for b in homes:
            if a is b or a["street"] != b["street"] or a["x_axis"][0] * b["x_axis"][0] + a["x_axis"][1] * b["x_axis"][1] < 0.9:
                continue
            g = L.poly_dist(a["bld"], b["bld"])
            if not (TOUCH <= g <= 3.0):
                continue
            ao, ax, ay = a["origin"], a["x_axis"], a["y_axis"]
            bc = (sum(p[0] for p in b["bld"]) / 4, sum(p[1] for p in b["bld"]) / 4)
            if (bc[0] - ao[0]) * ax[0] + (bc[1] - ao[1]) * ax[1] < a["W"]:
                continue                                   # b must lie to the right of a
            ra, rb = _row_of(a, lots), _row_of(b, lots)
            if ra is not rb and sum(1 for m in ra + rb if m["use"] == "home") > ROW_MAX:
                continue
            ok = None
            for w2 in sorted({round(a["W"] + g - 0.02, 2), round(a["W"] + g + 0.02, 2)}):
                if w2 > 7.2:
                    continue
                others = [l for l in lots if l is not a]
                if not rect_free(site, ao, ax, ay, w2, 0.0, a["bld_D"], [l for l in others if l is not b], a["street"]):
                    continue
                bld = rect(ao, ax, ay, w2, a["bld_D"])
                if L.poly_dist(bld, b["bld"]) < TOUCH and L.sat_pen(bld, b["bld"]) <= 0.05:
                    ok = w2
                    break
            if ok is None:
                continue
            a["joined"] = f"widened {ok - a['W']:.2f} m to share a wall with its neighbour"
            a["W"] = a["bld_W"] = ok
            a["lot_D"] = a["bld_D"] if not rect_free(site, ao, ax, ay, ok, a["bld_D"], a["lot_D"], [l for l in lots if l is not a and l is not b], a["street"]) else a["lot_D"]
            _shape(a)
            done += 1
    return done


def _infill(site, lots, k):
    """A 4.0-7.2 m gap between two same-street houses facing the same way gets an infill home attached to both."""
    homes = [l for l in lots if l["use"] == "home"]
    n = 0
    for a in homes:
        for b in homes:
            if a is b or a["street"] != b["street"] or a["x_axis"][0] * b["x_axis"][0] + a["x_axis"][1] * b["x_axis"][1] < 0.9:
                continue
            ao, ax, ay = a["origin"], a["x_axis"], a["y_axis"]
            corner = (ao[0] + ax[0] * a["W"], ao[1] + ax[1] * a["W"])
            bo = b["origin"]
            g = (bo[0] - corner[0]) * ax[0] + (bo[1] - corner[1]) * ax[1]
            off = (bo[0] - corner[0]) * ay[0] + (bo[1] - corner[1]) * ay[1]
            if not (MIN_W <= g <= 7.2) or abs(off) > 1.2:
                continue
            for st in (0.0, 0.3, 0.6):
                o = (corner[0] + ay[0] * st, corner[1] + ay[1] * st)
                c = make(site, lots, o, ax, ay, round(g - 0.02, 2), k + n, a["street"], True, True)
                if c:
                    lot = _record(lots, c, a["street"], k + n + 1)
                    lot["infill_gap"] = True
                    n += 1
                    break
    return n


def _shops(site, lots, front):
    for x, y, sid in front:
        if not busy_front(L.STREET[sid], x, y):
            continue
        if any(L.pip(x, y, l["lot"]) for l in lots if l["bbox"][0] - 0.1 < x < l["bbox"][2] + 0.1 and l["bbox"][1] - 0.1 < y < l["bbox"][3] + 0.1):
            continue
        ay = _street_dir(site, x, y)
        if ay is None:
            continue
        ax = (ay[1], -ay[0])
        done = None
        for w in SHOP_WIDTHS:
            for shift in (0.0, -w / 2, -w):
                o = (x + ax[0] * shift, y + ax[1] * shift)
                for e in SETBACKS:
                    t = (o[0] + ay[0] * e, o[1] + ay[1] * e)
                    if not rect_free(site, t, ax, ay, w, 0.0, 0.2, lots, sid):
                        continue
                    d = free_depth(site, t, ax, ay, w, lots, sid, dmax=6.0)
                    dq = door_reach(site, t, ax, ay, w)
                    if d >= 3.4 and dq is not None and gap_ok(rect(t, ax, ay, w, d), ax, ay, lots):
                        done = dict(o=t, ax=ax, ay=ay, w=w, d=d, bd=d, lot_d=d, blen=0.0, use="shop", door_q=dq)
                    break
                if done:
                    break
            if done:
                break
        if done:
            _record(lots, done, sid, 0)


def _annexes(site, lots):
    """Puxadinhos: 1-storey rooms / covered terraces on land left after all houses, attached to their own house only."""
    n = 0
    doors = []
    for l in lots:
        if l["use"] in ("home", "shop"):
            o, ax, ay = l["origin"], l["x_axis"], l["y_axis"]
            doors.append((o[0] + ax[0] * l["W"] * l["door_q"] - ay[0] * 0.3, o[1] + ax[1] * l["W"] * l["door_q"] - ay[1] * 0.3))
    for l in [q for q in lots if q["use"] == "home"]:
        o, ax, ay, w, bd = l["origin"], l["x_axis"], l["y_axis"], l["bld_W"], l["bld_D"]
        opts = []
        for aw in ANNEX_W:                       # side annexes: >= 1.0 m behind the front, along the house side
            for ln in sorted({round(bd - 1.0, 2), 4.0, 3.0, 2.2}, reverse=True):
                if 2.2 <= ln <= bd - 1.0:
                    v0 = bd - ln                     # flush with the rear wall
                    opts.append(("side-right", (o[0] + ax[0] * w + ay[0] * v0, o[1] + ax[1] * w + ay[1] * v0), aw, ln))
                    opts.append(("side-left", (o[0] - ax[0] * aw + ay[0] * v0, o[1] - ax[1] * aw + ay[1] * v0), aw, ln))
        for ad in (3.0, 2.4, 1.8):               # rear annex over the back yard / leftover behind
            opts.append(("rear", (o[0] + ay[0] * bd, o[1] + ay[1] * bd), w, ad))
        for kind, ao, aw, ad in opts:
            if any(a["kind"] == kind for a in l["annexes"]) or len(l["annexes"]) >= 3:
                continue
            poly = rect(ao, ax, ay, aw, ad)
            others = [q for q in lots if q is not l]
            if not rect_free(site, ao, ax, ay, aw, 0.0, ad, others, None):
                continue
            if any(L.sat_pen(poly, a["poly"]) > 0.02 for a in l["annexes"]):
                continue
            if any(site.street(*p) < 0.5 for p in poly):
                continue
            if any(L.poly_dist(poly, [dp] * 3) < 1.0 for dp in doors):
                continue
            if not gap_ok(poly, ax, ay, lots, [l]) or touching(poly, lots, [l]):
                continue
            l["annexes"].append(dict(kind=kind, poly=poly, W=round(aw, 2), D=round(ad, 2), m2=round(aw * ad, 1), storeys=1))
            n += 1
    return n


def generate(fixed_polys):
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
    k = _pack(site, lots, front, True, 0)
    stats = dict(packed_homes=sum(1 for l in lots if l["use"] == "home"))
    stats["joined"] = _join(site, lots)
    stats["infill_homes"] = _infill(site, lots, k + 500)
    inlot = lot_mask(site, lots)
    inner = [a for a in inner if not inlot[int(a[0] / GRID)][int(a[1] / GRID)]][::2]
    _pack(site, lots, inner, False, k + 1000)
    stats["back_plots"] = sum(1 for l in lots if l["use"] == "home" and l["beco"])
    _shops(site, lots, front)
    stats["annexes"] = _annexes(site, lots)
    for g_, row in enumerate(sorted(_rows(lots), key=lambda r: min(m["origin"] for m in r))):
        for m in row:
            m["cluster"] = f"CL{g_ + 1:02d}"
    site.stats = stats
    return site, lots
