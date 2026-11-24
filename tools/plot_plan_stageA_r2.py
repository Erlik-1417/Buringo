"""Stage A milestone 3, revision R2: residential plot plan (planning only - no geometry).

    python tools/plot_plan_stageA_r2.py [--out plans/stageA_plot_plan_r2.json] [--img previews/plot_plan_r2]

Uses src/favela_res/parcels_r2.py (r1 generator, r1 tool and r1 outputs are unchanged) and the v3 layout read-only.
Writes the plan data (JSON), the top-down plan + area zooms, a coverage diagnosis image and the R1 vs R2 comparison.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import plot_plan_stageA as T1  # noqa: E402  (r1 tool: helpers only)
from favela_res import parcels as PC  # noqa: E402
from favela_res import parcels_r2 as PR  # noqa: E402
from favela_res.core import L  # noqa: E402
from favela_res.site import world_rect  # noqa: E402
from favela_res.data.composition_v2 import UNITS as V2  # noqa: E402

# Key landmark views (R2): only buildings the view line actually crosses (+-1.2 m) are capped at 2 storeys; elsewhere
# partial visibility of the future landmark between rooftops is accepted (user decision, R2 review).
KEY_VIEWS = [("Plaza -> landmark", (30.5, 32.3), (58.0, 58.0)), ("Rua do Alto -> landmark", (47.0, 33.0), (58.0, 58.0))]
VIEW_BUFFER = 1.2
R1_SIGHTLINES = PC.SIGHTLINES


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def v2_obstacles_r2():
    """V2 units kept exactly; 0.6 m clearance on their fronts, backs and window sides, NONE along their blank party
    walls (unit 'party' sides), so a new house may share such a wall. External stairs / tank tower / balcony +0.4 m."""
    obs0, info = T1.v2_obstacles()
    obs, zones = [], {}
    for u in V2:
        pa = u.get("party", ())
        W, D = u["W"], u["D"]
        z = world_rect(u, (0.0 if "left" in pa else -0.6, -0.6, W if "right" in pa else W + 0.6, D if "back" in pa else D + 0.6))
        obs.append((z, 0.0))
        zones[u["id"]] = z
        info[u["id"]]["party"] = list(pa)
    obs += [o for o in obs0 if o[1] == 0.4]
    return obs, info, zones


def in_view(poly):
    pts = poly + [((poly[0][0] + poly[2][0]) / 2, (poly[0][1] + poly[2][1]) / 2)]
    for name, a, b in KEY_VIEWS:
        # the view line crosses the footprint, or passes within the buffer
        if L.pip(*_closest_on_seg(poly, a, b), poly) or any(L.seg_dist_pt(p[0], p[1], a[0], a[1], b[0], b[1]) < VIEW_BUFFER for p in pts):
            return name
    return None


def _closest_on_seg(poly, a, b):
    cx, cy = sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((cx - a[0]) * dx + (cy - a[1]) * dy) / (dx * dx + dy * dy)))
    return a[0] + dx * t, a[1] + dy * t


def coverable(site, cells_free=None):
    """Cells that ANY credible house rectangle (4.6 x 5.2, 6.0 x 4.3 or 4.0 x 7.0; any position, 5 deg steps) can cover."""
    import numpy as np
    n, G = site.n, PC.GRID
    free = np.array(site.free if cells_free is None else cells_free, dtype=bool)
    pad = 60
    F = np.zeros((n + 2 * pad, n + 2 * pad), dtype=bool)
    F[pad:pad + n, pad:pad + n] = free
    cov = np.zeros((n, n), dtype=bool)
    for W, D in ((4.6, 5.2), (6.0, 4.3), (4.0, 7.0)):
        for k in range(36):
            t = math.radians(k * 5)
            ax, ay = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
            offs = sorted({(round((u * ax[0] + v * ay[0]) / G), round((u * ax[1] + v * ay[1]) / G))
                           for u in [0.05 + (W - 0.1) * q / int(W / 0.2) for q in range(int(W / 0.2) + 1)]
                           for v in [0.05 + (D - 0.1) * q / int(D / 0.2) for q in range(int(D / 0.2) + 1)]})
            ok = np.ones((n, n), dtype=bool)
            for a, b in offs:
                ok &= F[pad + a: pad + a + n, pad + b: pad + b + n]
            C = np.zeros_like(F)
            for a, b in offs:
                C[pad + a: pad + a + n, pad + b: pad + b + n] |= ok
            cov |= C[pad:pad + n, pad:pad + n]
    return cov


def poly_cells(n, poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for i in range(max(0, int(min(xs) / PC.GRID)), min(n, int(max(xs) / PC.GRID) + 1)):
        for j in range(max(0, int(min(ys) / PC.GRID)), min(n, int(max(ys) / PC.GRID) + 1)):
            if L.pip((i + 0.5) * PC.GRID, (j + 0.5) * PC.GRID, poly):
                yield i, j


def main():
    out = ROOT / arg("--out", "plans/stageA_plot_plan_r2.json")
    img = ROOT / arg("--img", "previews/plot_plan_r2")
    obs, v2info, v2zones = v2_obstacles_r2()
    site, allp = PR.generate(obs)
    becos = [l for l in allp if l["use"] == "beco"]
    lots = [l for l in allp if l["use"] != "beco"]
    n = site.n
    # ------------------------------------------------------------------ ids, areas, clusters (+ V2 party-wall contacts)
    for lot in lots:
        c = lot["bld"]
        lot["centre"] = (round(sum(p[0] for p in c) / 4, 2), round(sum(p[1] for p in c) / 4, 2))
        lot["area"] = PC.area_of(*lot["centre"])
        lot["attached_v2"] = [uid for uid, v in v2info.items() if L.poly_dist(lot["bld"], v["footprint"]) < 0.1]
    clusters = {}
    for lot in lots:
        clusters.setdefault(lot["cluster"], []).append(lot)
    for cid, mem in clusters.items():
        ax = mem[0]["x_axis"]
        for m in mem:
            m["s"] = round(m["centre"][0] * ax[0] + m["centre"][1] * ax[1], 3)
        mem.sort(key=lambda q: q["s"])
    order = sorted(lots, key=lambda q: (q["area"], q["cluster"], q["s"]))
    cnt = {}
    for lot in order:
        cnt[lot["area"]] = cnt.get(lot["area"], 0) + 1
        lot["id"] = f"{lot['area']}{cnt[lot['area']]:02d}"
    # ------------------------------------------------------------------ families, storeys, units, levels
    k = 0
    for cid in sorted(clusters, key=lambda c: min(m["id"] for m in clusters[c])):
        mem = clusters[cid]
        homes_in = [m for m in mem if m["use"] == "home"]
        for i, lot in enumerate(mem):
            k += 1
            first, last = i == 0, i == len(mem) - 1
            free_l = first and T1.side_free(site, lot, lots, "left") and not lot["attached_v2"]
            free_r = last and T1.side_free(site, lot, lots, "right") and not lot["attached_v2"]
            lot["party"] = [s for s, att in (("left", not first), ("right", not last)) if att] + (["V2 " + "/".join(lot["attached_v2"])] if lot["attached_v2"] else [])
            w, d = lot["bld_W"], lot["bld_D"]
            fp = w * d
            if lot["use"] == "shop":
                fam, st = "D_low", 1
            elif lot["narrow"]:
                fam, st = "D_row", 3                       # narrow sobrado: three storeys over a 4.0-4.6 m frontage
            elif (free_l or free_r) and d >= 5.5 and w >= 4.8 and k % 2 == 1:
                fam, st = "C_expand", 3
                lot["stair_side"] = "left" if free_l else "right"
            elif PC.busy_front(L.STREET[lot["street"]], *lot["centre"]) and k % 4 == 0:
                fam, st = "D_low", 1
            elif k % 6 == 0:
                fam, st = "Old_plastered", 2
            elif k % 7 == 3:
                fam, st = "D_sheet", 2
            else:
                fam = "D_row"
                st = 3 if (k % 3 != 0 and fp >= 30) else 2      # natural height differences along a row (about 2 in 3 rise to 3F)
            if len(homes_in) == 1 and lot["use"] == "home" and fam == "D_row" and fp >= 38 and k % 2 == 0:
                st = 3                                             # single house filling its pocket grows upwards
            view = in_view(lot["bld"])
            lot["key_view"] = view
            st_cap = min(st, 2) if view else st
            lot["storeys_uncapped"] = st
            st = st_cap
            lot["family"], lot["storeys"] = fam, st
            gross = fp * st
            if lot["use"] == "shop":
                units = 0
            elif fam == "C_expand" and st >= 3:
                units = 2                                          # upper flat by the external stair
            else:
                units = 1 if gross < 80 else (2 if gross < 130 else 3)
                units = min(units, st)
            lot["gross_floor_m2"] = round(gross, 1)
            lot["units"] = units
            lot["unit_note"] = ("one family" if units == 1 else f"{units} independent flats (about {gross / units:.0f} m2 each; " +
                                ("external stair" if fam == "C_expand" else "own street door to the stair") + ")") if units else "shop / kiosk"
            o, ax, ay = lot["origin"], lot["x_axis"], lot["y_axis"]
            front = [L.ground_z(o[0] + ax[0] * w * a / 8 - ay[0] * 0.4, o[1] + ax[1] * w * a / 8 - ay[1] * 0.4) for a in range(9)]
            under = [L.ground_z(o[0] + ax[0] * w * a / 6 + ay[0] * d * b / 6, o[1] + ax[1] * w * a / 6 + ay[1] * d * b / 6) for a in range(7) for b in range(7)]
            ffl = max(max(front) + 0.12, max(under) - 0.45)
            lot["ground_front_m"] = round(min(front), 2)
            lot["ffl_m"] = round(ffl, 2)
            lot["slope_under_building_m"] = round(max(under) - min(under), 2)
            lot["entrance_risers"] = math.ceil(max(0.0, ffl - sum(front) / len(front)) / 0.18 - 1e-9)
    # ------------------------------------------------------------------ cluster classification
    for cid, mem in clusters.items():
        homes_in = [m for m in mem if m["use"] == "home"]
        v2c = sorted({u for m in mem for u in m["attached_v2"]})
        if len(homes_in) >= 2 or (homes_in and (v2c or len(mem) > 1)):
            kind = "attached"
        elif homes_in:
            kind = "isolated house"
        else:
            kind = "kiosk / shop"
        for m in mem:
            m["cluster_kind"] = kind
            m["cluster_homes"] = len(homes_in)
            m["cluster_v2"] = v2c
    # ------------------------------------------------------------------ why is an isolated house alone? (probe both sides)
    mxa = L.MARKET["rect"]
    exr = [e["rect"] for e in L.EXISTING.values()]

    def blocker(x, y, me):
        if not (0.3 < x < L.SIZE - 0.3 and 0.3 < y < L.SIZE - 0.3):
            return "map edge (future 150 m expansion)"
        v = site.street(x, y)
        if v < 0:
            return "street / stair"
        if v < 0.25:
            return "street edge"
        gi, gj = int(x / L.G), int(y / L.G)
        if L.EDGE[gi][gj]:
            return "retaining-wall band"
        if L.OBS[gi][gj]:
            return "protected block / plaza"
        if mxa[0] - 0.6 < x < mxa[2] + 0.6 and mxa[1] - 0.6 < y < mxa[3] + 0.6 or any(r[0] - 1 < x < r[2] + 1 and r[1] - 1 < y < r[3] + 1 for r in exr):
            return "protected building clearance"
        if any(math.hypot(x - c[1][0], y - c[1][1]) < 1.5 for c in L.CONNECTIONS):
            return "connection clearance"
        if any(L.pip(x, y, z) for z in v2zones.values()):
            return "V2 clearance"
        for q in lots:
            if q is not me and (L.pip(x, y, q["lot"]) or any(L.pip(x, y, a_["poly"]) for a_ in q["annexes"])):
                return f"plot {q['id']}"
        return None

    for lot in lots:
        if lot["cluster_kind"] != "isolated house":
            continue
        o, ax, ay, w, dd = lot["origin"], lot["x_axis"], lot["y_axis"], lot["W"], lot["bld_D"]
        why = {}
        for side, base, sg in (("left", 0.0, -1), ("right", w, 1)):
            res = None
            for t in [0.1 * q for q in range(1, 47)]:
                hits = [blocker(o[0] + ax[0] * (base + sg * t) + ay[0] * v, o[1] + ax[1] * (base + sg * t) + ay[1] * v, lot) for v in (0.4, dd / 2, dd - 0.4)]
                hits = [h for h in hits if h]
                if hits:
                    res = f"{hits[0]} after {t:.1f} m"
                    break
            if res is None:
                res = "4.6 m of free land beside it, but too shallow / irregular for a house (see land diagnosis)"
            why[side] = res
        lot["isolation_why"] = why
    # ------------------------------------------------------------------ flags
    for lot in lots:
        f = []
        if lot["use"] == "shop":
            f.append("small: shop/kiosk only (R1)")
        if lot["narrow"]:
            f.append(f"narrow {lot['W']} m sobrado: attached, {lot['bld_D']} m deep, 3 storeys - straight stair along one party wall")
        elif lot["use"] == "home" and lot["W"] < 4.8:
            f.append("narrow frontage < 4.8 m")
        if lot["use"] == "home" and lot["bld_D"] < 5.0:
            f.append(f"wide-shallow house {lot['W']} x {lot['bld_D']} m (stair along the back wall)")
        if lot["slope_under_building_m"] > 1.0:
            f.append(f"steep: {lot['slope_under_building_m']} m fall under the building (stepped foundation)")
        if lot["entrance_risers"] > 4:
            f.append(f"raised entrance: {lot['entrance_risers']} risers")
        if lot["through_block"]:
            f.append("through-block plot: blank back wall on the lane behind (narrow block)")
        if lot["key_view"] and lot["storeys_uncapped"] > lot["storeys"]:
            f.append(f"height cap 2 storeys (key view: {lot['key_view']})")
        if lot["joined"]:
            f.append(lot["joined"])
        if lot["infill_gap"]:
            f.append("infill home between two existing houses")
        if lot["attached_v2"]:
            f.append("shares the blank party wall of V2 " + "/".join(lot["attached_v2"]))
        if lot["cluster_kind"] == "isolated house":
            f.append("isolated: alone in its land pocket (see report)")
        if lot.get("beco"):
            f.append(f"interior plot reached by a {lot['beco_len']} m beco (1.0 m wide)")
        lot["flags"] = f
    # ------------------------------------------------------------------ checks
    checks = []

    def front_pts(l):
        o, ax, ay, w = l["origin"], l["x_axis"], l["y_axis"], l["W"]
        return [(o[0] + ax[0] * (0.03 + (w - 0.06) * q / 20) + ay[0] * 0.03, o[1] + ax[1] * (0.03 + (w - 0.06) * q / 20) + ay[1] * 0.03) for q in range(21)]
    in_street = [l["id"] for l in lots if any(site.street(*p) < 0.2 for p in front_pts(l))]
    in_street += [l["id"] + "-annex" for l in lots for a in l["annexes"] if any(site.street(*p) < 0.45 for p in a["poly"])]
    checks.append(dict(name="no plot or annex touches a street (fronts >= 0.2 m, annexes >= 0.5 m from every street)", ok=not in_street, value=in_street))
    polys = [(l["id"], l["lot"]) for l in lots] + [(l["id"] + "-annex" + str(q), a["poly"]) for l in lots for q, a in enumerate(l["annexes"])]
    ov = []
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            a, b = polys[i], polys[j]
            if a[0].split("-")[0] == b[0].split("-")[0]:
                continue
            if PR.near(PR.bbox(a[1]), b[1], 0.0) and L.sat_pen(a[1], b[1]) > 0.02:
                ov.append((a[0], b[0]))
    checks.append(dict(name="no overlapping lots / annexes", ok=not ov, value=ov))
    v2ov = []
    for l in lots:
        for p in [l["lot"]] + [a["poly"] for a in l["annexes"]]:
            for uid, z in v2zones.items():
                if L.sat_pen(p, z) > 0.03:
                    v2ov.append((l["id"], uid))
            for uid, v in v2info.items():
                for e in v["extras"]:
                    if L.poly_dist(p, e) < 0.35:
                        v2ov.append((l["id"], uid + " stair/tank/balcony"))
    checks.append(dict(name="approved V2 units kept: >= 0.6 m to their fronts, backs and window sides; contact only on blank party walls", ok=not v2ov, value=sorted(set(v2ov))))
    door_bad = []
    for l in lots:
        o, ax, ay = l["origin"], l["x_axis"], l["y_axis"]
        door = (o[0] + ax[0] * l["W"] * l["door_q"] - ay[0] * 0.3, o[1] + ax[1] * l["W"] * l["door_q"] - ay[1] * 0.3)
        l["door_access"] = (round(door[0], 2), round(door[1], 2))
        best = None
        blockers = [q["lot"] for q in lots] + [a["poly"] for q in lots for a in q["annexes"]]
        for ang in range(0, 360, 10):
            dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            t = 0.0
            while t < 1.8:
                t += 0.1
                x, y = door[0] + dx * t, door[1] + dy * t
                if any(L.pip(x, y, q) for q in blockers if min(p[0] for p in q) - 0.1 < x < max(p[0] for p in q) + 0.1 and min(p[1] for p in q) - 0.1 < y < max(p[1] for p in q) + 0.1):
                    break
                if site.street(x, y) < 0:
                    best = t if best is None else min(best, t)
                    break
        if best is None and l.get("beco"):
            best = l["beco_len"] + 0.3
        l["door_to_street_m"] = round(best, 2) if best is not None else None
        if best is None:
            door_bad.append(l["id"])
    checks.append(dict(name="every plot entrance reaches a street on open ground (<= 1.8 m, or through its reserved beco)", ok=not door_bad, value=door_bad))
    bov = [(b["id"], l["id"]) for b in becos for l in lots for p in [l["lot"]] + [a["poly"] for a in l["annexes"]] if L.sat_pen(b["lot"], p) > 0.02]
    checks.append(dict(name="reserved becos stay clear of every lot and annex", ok=not bov, value=bov))
    prot = []
    for hid, e in L.EXISTING.items():
        if e["door_access"]:
            dd = min(L.poly_dist(p, [e["door_access"]] * 3) for l in lots for p in [l["lot"]] + [a["poly"] for a in l["annexes"]])
            prot.append((hid, round(dd, 2)))
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    ox0, ox1 = L.MARKET["opening_x"]
    mk = min(L.poly_dist(p, [((ox0 + ox1) / 2, my0 - 0.5)] * 3) for l in lots for p in [l["lot"]] + [a["poly"] for a in l["annexes"]])
    prot.append(("M1 opening", round(mk, 2)))
    checks.append(dict(name="protected entrances (H1 player home, H2, Mercadinho) keep >= 2 m clear", ok=all(dd >= 2.0 for _, dd in prot), value=prot))
    cb = [(c[0], round(min(L.poly_dist(p, [c[1]] * 3) for l in lots for p in [l["lot"]] + [a["poly"] for a in l["annexes"]]), 2)) for c in L.CONNECTIONS]
    checks.append(dict(name="all 13 edge connections to the future 150 x 150 m map stay clear (>= 1.5 m)", ok=all(dd >= 1.45 for _, dd in cb), value=cb))
    hx, hy = L.EXISTING["H1"]["door_access"]
    cand = [(math.hypot((i + 0.5) * PC.GRID - hx, (j + 0.5) * PC.GRID - hy), (i, j)) for i in range(int((hx - 8) / PC.GRID), int((hx + 8) / PC.GRID))
            for j in range(int((hy - 8) / PC.GRID), int((hy + 8) / PC.GRID)) if 0 <= i < n and 0 <= j < n and site.sv[i][j] < 0]
    start = min(cand)[1]
    seen, stack = {start}, [start]
    while stack:
        i, j = stack.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if 0 <= q[0] < n and 0 <= q[1] < n and q not in seen and site.sv[q[0]][q[1]] < 0:
                seen.add(q)
                stack.append(q)
    reach = {c[0]: any((int(min(max(c[1][0], 0.1), 59.9) / PC.GRID) + a, int(min(max(c[1][1], 0.1), 59.9) / PC.GRID) + b) in seen for a in range(-3, 4) for b in range(-3, 4)) for c in L.CONNECTIONS}
    door_net = sum(1 for l in lots if l["door_to_street_m"] is not None)
    checks.append(dict(name="street network from the player-home doorstep reaches all 13 connections", ok=all(reach.values()), value=reach))
    checks.append(dict(name="plot entrances connected to the street network", ok=door_net == len(lots), value=f"{door_net}/{len(lots)}"))
    shape_bad = [l["id"] for l in lots if l["use"] == "home" and not PR.house_ok(l["bld_W"], l["bld_D"], l["cluster_homes"] >= 2 or bool(l["attached_v2"]))]
    checks.append(dict(name="house shapes credible: >= 4.6 x 5.0 m (24 m2), wide-shallow >= 6.0 x 4.3 m (26 m2), narrow 4.0-4.6 m only attached and >= 7.0 m deep (28 m2)", ok=not shape_bad, value=shape_bad))
    sliv = []
    blds = [(l, l["bld"]) for l in lots] + [(l, a["poly"]) for l in lots for a in l["annexes"]]
    for i in range(len(blds)):
        for j in range(i + 1, len(blds)):
            (la, pa), (lb, pb) = blds[i], blds[j]
            if la is lb or not PR.near(PR.bbox(pa), pb, PR.GAP_MIN):
                continue
            dd = L.poly_dist(pa, pb)
            if PR.TOUCH <= dd < PR.GAP_MIN:
                par = abs(la["x_axis"][0] * lb["x_axis"][0] + la["x_axis"][1] * lb["x_axis"][1]) >= 0.85
                b2b = la["y_axis"][0] * lb["y_axis"][0] + la["y_axis"][1] * lb["y_axis"][1] < -0.5
                if par and not b2b:
                    sliv.append((la["id"], lb["id"], round(dd, 2)))
    checks.append(dict(name="no unusable side slivers: parallel same-facing buildings share the wall or keep a >= 0.9 m passage", ok=not sliv, value=sliv))
    vbad = [l["id"] for l in lots if in_view(l["bld"]) and l["storeys"] > 2]
    checks.append(dict(name="key landmark views: buildings crossed by a key view line have <= 2 storeys", ok=not vbad, value=vbad))
    # ------------------------------------------------------------------ coverage, leftovers and density
    import numpy as np
    cov = coverable(site)
    inlot = np.zeros((n, n), dtype=bool)
    built = np.zeros((n, n), dtype=bool)
    for l in lots:
        for i, j in poly_cells(n, l["lot"]):
            inlot[i, j] = True
        for p in [l["bld"]] + [a["poly"] for a in l["annexes"]]:
            for i, j in poly_cells(n, p):
                built[i, j] = True
                inlot[i, j] = True
    free = np.array(site.free, dtype=bool)
    left = free & ~inlot
    cov_left = coverable(site, left.tolist())                       # could ANY credible house still fit in the leftovers?
    G2 = PC.GRID ** 2
    coverage = dict(free_buildable_m2=round(free.sum() * G2), coverable_by_a_house_m2=round(cov.sum() * G2),
                    new_built_m2=round(built.sum() * G2), new_lots_m2=round(inlot.sum() * G2),
                    coverable_used_share=round((cov & inlot).sum() / max(1, cov.sum()), 3),
                    leftover_m2=round(left.sum() * G2), leftover_where_a_house_still_fits_m2=round(cov_left.sum() * G2))
    seen = np.zeros((n, n), dtype=bool)
    opens = []
    for i in range(n):
        for j in range(n):
            if left[i, j] and not seen[i, j]:
                st_, cells = [(i, j)], []
                seen[i, j] = True
                while st_:
                    a, b = st_.pop()
                    cells.append((a, b))
                    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        q = (a + da, b + db)
                        if 0 <= q[0] < n and 0 <= q[1] < n and left[q] and not seen[q]:
                            seen[q] = True
                            st_.append(q)
                ar = len(cells) * G2
                if ar >= 15:
                    cx = sum((a + 0.5) * PC.GRID for a, b in cells) / len(cells)
                    cy = sum((b + 0.5) * PC.GRID for a, b in cells) / len(cells)
                    house_fit = sum(1 for a, b in cells if cov_left[a, b]) * G2
                    opens.append(dict(area=PC.area_of(cx, cy), centre=(round(cx, 1), round(cy, 1)), m2=round(ar, 1), house_fits_m2=round(house_fit, 1), cells=cells))
    opens.sort(key=lambda o: -o["m2"])
    for k_, o in enumerate(opens):
        o["id"] = f"OS{k_ + 1:02d}"
        cs = o["cells"][::3]
        o["touching_plots"] = sorted(set(l["id"] for l in lots for (a_, b_) in cs
                                         if l["bbox"][0] - 0.4 < (a_ + 0.5) * PC.GRID < l["bbox"][2] + 0.4 and l["bbox"][1] - 0.4 < (b_ + 0.5) * PC.GRID < l["bbox"][3] + 0.4
                                         and L.poly_dist(l["lot"], [((a_ + 0.5) * PC.GRID, (b_ + 0.5) * PC.GRID)] * 3) < 0.3))
        if o["house_fits_m2"] > 0:
            o["use"] = "REVIEW: a credible house could still fit here"
        elif o["m2"] <= 30 and o["touching_plots"]:
            o["use"] = f"quintal / service strip of {o['touching_plots'][0]}"
        else:
            o["use"] = "strip too thin for a house: garden, laundry court, stair landing or play corner"
    dens = {}
    tot_ns = tot_b = 0.0
    for code, name in PC.AREAS:
        ns = sum(1 for i in range(n) for j in range(n) if site.sv[i][j] >= 0 and PC.area_of((i + 0.5) * PC.GRID, (j + 0.5) * PC.GRID) == code) * G2
        al = [l for l in lots if l["area"] == code]
        bld = sum(l["bld_W"] * l["bld_D"] for l in al)
        anx = sum(a["m2"] for l in al for a in l["annexes"])
        v2b = sum(u["W"] * u["D"] for u in V2 if PC.area_of(*world_rect(u, (u["W"] / 2, u["D"] / 2, u["W"] / 2, u["D"] / 2))[0]) == code)
        prot_b = sum((e["rect"][2] - e["rect"][0]) * (e["rect"][3] - e["rect"][1]) for e in L.EXISTING.values()) + (mx1 - mx0) * (my1 - my0) if code == "A" else 0.0
        tot_ns += ns
        tot_b += bld + anx + v2b + prot_b
        cl = {m["cluster"] for m in al if m["use"] == "home"}
        dens[code] = dict(name=name, non_street_ground_m2=round(ns), new_homes=sum(1 for l in al if l["use"] == "home"),
                          shops_kiosks=sum(1 for l in al if l["use"] == "shop"), residential_units=sum(l["units"] for l in al),
                          new_house_footprint_m2=round(bld), annex_m2=round(anx), v2_footprint_m2=round(v2b),
                          ground_coverage_incl_existing=round((bld + anx + v2b + prot_b) / ns, 3) if ns else None,
                          attached_clusters=sum(1 for c in cl if clusters[c][0]["cluster_kind"] == "attached"),
                          isolated_houses=sum(1 for c in cl if clusters[c][0]["cluster_kind"] == "isolated house"),
                          storeys={s_: sum(1 for l in al if l["storeys"] == s_) for s_ in (1, 2, 3)},
                          families={f: sum(1 for l in al if l["family"] == f) for f in ("C_expand", "D_row", "D_low", "D_sheet", "Old_plastered")},
                          open_spaces_ge_15m2=[o["id"] for o in opens if o["area"] == code])
    coverage["ground_coverage_total_incl_existing"] = round(tot_b / tot_ns, 3)
    homes = [l for l in lots if l["use"] == "home"]
    cl_h = {}
    for l in homes:
        cl_h.setdefault(l["cluster"], []).append(l)
    summary = dict(new_homes=len(homes), new_units=sum(l["units"] for l in lots), shops_kiosks=sum(1 for l in lots if l["use"] == "shop"),
                   annexes=sum(len(l["annexes"]) for l in lots), narrow_homes=sum(1 for l in homes if l["narrow"]),
                   attached_clusters=sum(1 for c, m in cl_h.items() if m[0]["cluster_kind"] == "attached"),
                   homes_in_attached_clusters=sum(len(m) for c, m in cl_h.items() if m[0]["cluster_kind"] == "attached"),
                   isolated_houses=sum(1 for c, m in cl_h.items() if m[0]["cluster_kind"] == "isolated house"),
                   cluster_sizes=sorted((len(m) for m in cl_h.values()), reverse=True), generator_stats=site.stats)
    # ------------------------------------------------------------------ write JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    data = dict(version="stageA_plot_plan_r2", generator="src/favela_res/parcels_r2.py + tools/plot_plan_stageA_r2.py", date="2026-11-19",
                rules=dict(home_shapes="4.6-6.6 x >= 5.0 m (>= 24 m2); wide-shallow >= 6.0 x 4.3 m (>= 26 m2); narrow 4.0-4.6 m attached only, >= 7.0 m deep (>= 28 m2)",
                           depth_cycle_m=PR.DEPTHS, row_max_homes=PR.ROW_MAX, passage_min_m=PR.GAP_MIN, snap_pivots_deg=PR.SNAP_PIVOTS,
                           owner_rule=f"beyond {PR.OWNER_FROM} m depth own-street land only, except through-block plots in narrow blocks",
                           v2_clearance="0.6 m on fronts, backs and window sides; 0 on blank party walls", key_views=KEY_VIEWS, view_buffer_m=VIEW_BUFFER,
                           units="1 per building below 80 m2 gross floor area, 2 below 130 m2, else 3 (never more than storeys); C_expand 3F = 2 (external stair)"),
                summary=summary, coverage=coverage,
                v2_units_kept={uid: dict(family=v["family"], storeys=v["storeys"], party=v["party"]) for uid, v in v2info.items()},
                plots=[{k_: v for k_, v in l.items() if k_ not in ("bbox",)} for l in sorted(lots, key=lambda q: q["id"])],
                becos=[dict(id=b["id"], length_m=b["lot_D"], polygon=b["lot"]) for b in becos],
                open_spaces=[{k_: v for k_, v in o.items() if k_ != "cells"} for o in opens], areas=dens, checks=checks,
                passed=all(c["ok"] for c in checks))
    out.write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    print("WROTE", out, "plots", len(lots), "passed", data["passed"])
    for c in checks:
        print("CHECK", "OK " if c["ok"] else "FAIL", c["name"], "" if c["ok"] else str(c["value"])[:300])
    print("SUMMARY", summary)
    print("COVERAGE", coverage)
    for code, dd in dens.items():
        print("AREA", code, {k_: v for k_, v in dd.items() if k_ != "name"})
    print("OPEN", [(o["id"], o["area"], o["m2"], o["use"][:30]) for o in opens[:25]])
    draw(site, lots, v2info, opens, img, becos, cov, built)


FAMCOL = dict(C_expand=(214, 120, 52), D_row=(236, 160, 70), D_low=(244, 205, 105), D_sheet=(200, 150, 120), Old_plastered=(205, 170, 135))


def base_map(d, site, S, P, font):
    n, g = site.n, PC.GRID
    zmin, zmax = -0.5, 6.5
    for i in range(n):
        for j in range(n):
            x, y = (i + 0.5) * g, (j + 0.5) * g
            v = site.sv[i][j]
            if v < 0:
                st = L.street_val(x, y)[1]
                col = (118, 118, 122) if st == 1 and v < -0.55 else ((170, 170, 172) if st == 1 else (196, 194, 188))
            else:
                t = (L.ground_z(x, y) - zmin) / (zmax - zmin)
                col = (int(232 - 40 * t), int(222 - 46 * t), int(196 - 52 * t))
                if L.EDGE[int(x / L.G)][int(y / L.G)]:
                    col = (150, 112, 82)
            d.rectangle([P(x - g / 2, y + g / 2), P(x + g / 2, y - g / 2)], fill=col)
    d.polygon([P(*p) for p in L.PLAZA], fill=(176, 200, 160), outline=(90, 120, 80))
    for k, srec in json.load(open(ROOT / "favela_neighborhood_60x60_stageA_v3.layout.json"))["stairs"].items():
        a, b = srec["bottom"], srec["top"]
        d.line([P(*a), P(*b)], fill=(60, 60, 60), width=int(srec["width_m"] * S))
        for q in range(srec["risers"] + 1):
            t = q / srec["risers"]
            cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            d.ellipse([P(cx - 0.06, cy + 0.06), P(cx + 0.06, cy - 0.06)], fill=(230, 230, 230))


def draw(site, lots, v2info, opens, img, becos, cov, built):
    from PIL import Image, ImageDraw, ImageFont
    S = 40
    W = int(L.SIZE * S)
    LEG = 760
    im = Image.new("RGB", (W + LEG, W), (250, 248, 243))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
        fbig = ImageFont.truetype("arialbd.ttf", 30)
        fmid = ImageFont.truetype("arialbd.ttf", 19)
    except OSError:
        font = fbig = fmid = ImageFont.load_default()

    def P(x, y):
        return (x * S, (L.SIZE - y) * S)
    base_map(d, site, S, P, font)
    g = PC.GRID
    for name, a, b in KEY_VIEWS:
        steps = int(math.dist(a, b) / 0.6)
        for q in range(0, steps, 2):
            t0, t1 = q / steps, (q + 1) / steps
            d.line([P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=(150, 40, 150), width=5)
        d.ellipse([P(a[0] - 0.4, a[1] + 0.4), P(a[0] + 0.4, a[1] - 0.4)], fill=(150, 40, 150))
    d.polygon([P(57.4, 59.7), P(59.7, 59.7), P(59.7, 57.4)], fill=(150, 40, 150))
    d.text(P(43.5, 59.4), "FUTURE LANDMARK ZONE ->\n(beyond NE corner, 150x150 map)", fill=(120, 20, 120), font=fmid)
    for o in opens:
        for a, b in o["cells"]:
            x, y = (a + 0.5) * g, (b + 0.5) * g
            if (a + b) % 3 == 0:
                d.rectangle([P(x - g / 2, y + g / 2), P(x + g / 2, y - g / 2)], fill=(210, 60, 60) if o["house_fits_m2"] > 0 else (120, 170, 110))
        if o["m2"] >= 25:
            d.text(P(o["centre"][0] - 0.6, o["centre"][1] + 0.3), f"{o['id']}\n{o['m2']:.0f}m2", fill=(40, 90, 40), font=font)
    for hid, e in L.EXISTING.items():
        x0, y0, x1, y1 = e["rect"]
        d.rectangle([P(x0, y1), P(x1, y0)], fill=(60, 105, 200), outline=(20, 40, 110), width=3)
        d.text(P(x0 + 0.3, y1 - 0.4), hid + (" PLAYER HOME (V10.1)" if hid == "H1" else ""), fill=(255, 255, 255), font=fmid)
    x0, y0, x1, y1 = L.BLOCK_RECT
    d.rectangle([P(x0, y1), P(x1, y0)], outline=(20, 40, 110), width=3)
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    d.rectangle([P(mx0, my1), P(mx1, my0)], fill=(55, 165, 155), outline=(20, 90, 85), width=3)
    d.text(P(mx0 + 0.4, my1 - 0.5), "MERCADINHO", fill=(255, 255, 255), font=fmid)
    for uid, v in v2info.items():
        d.polygon([P(*p) for p in v["footprint"]], fill=(150, 75, 35), outline=(70, 30, 10))
        for e in v["extras"]:
            d.polygon([P(*p) for p in e], outline=(70, 30, 10))
        c = v["footprint"]
        d.text(P(sum(p[0] for p in c) / 4 - 0.5, sum(p[1] for p in c) / 4 + 0.3), f"{uid}\nV2 {v['storeys']}F", fill=(255, 255, 255), font=font)
    for b in becos:
        d.polygon([P(*p) for p in b["lot"]], fill=(205, 200, 190), outline=(110, 100, 90))
    for l in lots:
        d.polygon([P(*p) for p in l["lot"]], fill=(246, 232, 200), outline=(120, 100, 70))
    for l in lots:
        for a in l["annexes"]:
            d.polygon([P(*p) for p in a["poly"]], fill=(196, 128, 160), outline=(60, 40, 20))
        d.polygon([P(*p) for p in l["bld"]], fill=FAMCOL[l["family"]], outline=(60, 40, 20))
        o, ax, ay = l["origin"], l["x_axis"], l["y_axis"]
        d.line([P(*o), P(o[0] + ax[0] * l["W"], o[1] + ax[1] * l["W"])], fill=(30, 30, 30), width=4)
        if l.get("stair_side"):
            base = 0.0 if l["stair_side"] == "left" else l["W"]
            sg = -0.45 if l["stair_side"] == "left" else 0.45
            s0 = (o[0] + ax[0] * (base + sg), o[1] + ax[1] * (base + sg))
            s1 = (s0[0] + ay[0] * 4.3, s0[1] + ay[1] * 4.3)
            d.line([P(*s0), P(*s1)], fill=(90, 50, 20), width=6)
        bx, by = l["centre"]
        txt = f"{l['id']}\n{l['W']:.1f}x{l['bld_D']:.1f}\n{l['storeys']}F" + (f" {l['units']}u" if l["units"] > 1 else "")
        d.text(P(bx - 0.9, by + 0.75), txt, fill=(20, 20, 20), font=font)
        if l["cluster_kind"] == "isolated house":
            d.ellipse([P(bx + 1.1, by + 1.2), P(bx + 1.7, by + 0.6)], fill=(210, 30, 30))
    # cluster outlines: thick dark outline around every building of an attached cluster
    for l in lots:
        if l["cluster_kind"] == "attached":
            d.polygon([P(*p) for p in l["bld"]], outline=(20, 20, 20))
            d.line([P(*p) for p in l["bld"] + [l["bld"][0]]], fill=(25, 25, 25), width=3)
    labelled = set()
    for l in sorted(lots, key=lambda q: q["s"]):
        if l["cluster_kind"] == "attached" and l["cluster"] not in labelled:
            labelled.add(l["cluster"])
            mem = [m for m in lots if m["cluster"] == l["cluster"]]
            cx = sum(m["centre"][0] for m in mem) / len(mem)
            cy = sum(m["centre"][1] for m in mem) / len(mem)
            tag = f"{l['cluster']} x{l['cluster_homes']}" + (" +V2" if l["cluster_v2"] else "")
            tw = len(tag) * 9
            px, py = P(cx, cy - 1.0)
            d.rectangle([px - tw / 2 - 4, py - 2, px + tw / 2 + 4, py + 20], fill=(30, 30, 30))
            d.text((px - tw / 2, py), tag, fill=(255, 230, 120), font=font)
    for cid, (cx, cy), dr, note in L.CONNECTIONS:
        d.ellipse([P(cx - 0.6, cy + 0.6), P(cx + 0.6, cy - 0.6)], fill=(230, 60, 60), outline=(120, 0, 0), width=2)
        d.text(P(cx - 0.4, cy + 1.5), cid, fill=(150, 0, 0), font=fmid)
    for x in (13, 53):
        d.line([P(x, 0), P(x, 37)], fill=(40, 40, 40), width=2)
    d.line([P(13, 37), P(53, 37)], fill=(40, 40, 40), width=2)
    d.line([P(0, 31), P(13, 31)], fill=(40, 40, 40), width=2)
    d.line([P(20, 37), P(20, 60)], fill=(40, 40, 40), width=2)
    d.line([P(13, 31), P(13, 37)], fill=(40, 40, 40), width=2)
    d.line([P(42, 37), P(42, 60)], fill=(40, 40, 40), width=2)
    d.line([P(53, 37), P(60, 37)], fill=(40, 40, 40), width=2)
    for code, xy in dict(A=(14.0, 36.2), B=(1.0, 30.2), C=(1.0, 59.0), D=(21.0, 59.0), E=(43.0, 57.6), F=(53.6, 36.2)).items():
        d.text(P(*xy), f"AREA {code}", fill=(20, 20, 20), font=fbig)
    lx = W + 30
    d.text((lx, 30), "STAGE A - RESIDENTIAL PLOT PLAN R2", fill=(0, 0, 0), font=fbig)
    d.text((lx, 75), "planning only - no geometry built", fill=(80, 80, 80), font=fmid)
    items = [((60, 105, 200), "Protected Stage-1 block (H1 = V10.1 player home)"), ((55, 165, 155), "Protected Mercadinho"),
             ((150, 75, 35), "Approved Composition V2 units (kept)"), ((214, 120, 52), "New: C_expand (ext. stair, 2 flats)"),
             ((236, 160, 70), "New: D_row (attached row house / sobrado)"), ((244, 205, 105), "New: D_low (1 storey, shop / kiosk)"),
             ((200, 150, 120), "New: D_sheet (sheet-roof upper room)"), ((205, 170, 135), "New: Old_plastered"),
             ((196, 128, 160), "Annex / puxadinho (1 storey, laje)"), ((246, 232, 200), "Lot / quintal"),
             ((205, 200, 190), "Reserved beco (1.0 m passage)"), ((120, 170, 110), "Open strip, too thin for a house (hatched)"),
             ((210, 60, 60), "Open land where a house could still fit (hatched)"),
             ((118, 118, 122), "Rua Principal road"), ((196, 194, 188), "Streets / alleys / paths"), ((176, 200, 160), "Plaza (largo)"),
             ((150, 112, 82), "Platform edge / retaining wall band"), ((230, 60, 60), "Edge connection to 150x150 map"),
             ((150, 40, 150), "Key landmark view (buildings crossed: max 2F)"), ((210, 30, 30), "Red dot = isolated house (alone in its pocket)")]
    y = 120
    for col, txt in items:
        d.rectangle([lx, y, lx + 34, y + 22], fill=col, outline=(40, 40, 40))
        d.text((lx + 46, y + 2), txt, fill=(0, 0, 0), font=font)
        y += 32
    d.text((lx, y + 8), "Thick outline + black tag 'CLnn xN' = attached cluster of N homes\n(+V2 = shares a blank party wall of an approved V2 unit).\n"
                        "Label: id, width x depth (m), storeys, units (u) if > 1.\nThick black line = street front.  Brown bar = external stair side.\n"
                        "Terrain tint darker = higher.  Grey bars with dots = v3 stairs.", fill=(0, 0, 0), font=font)
    y += 120
    d.line([(lx, y + 20), (lx + 10 * S, y + 20)], fill=(0, 0, 0), width=6)
    for q in range(11):
        d.line([(lx + q * S, y + 12), (lx + q * S, y + 28)], fill=(0, 0, 0), width=2)
    d.text((lx, y + 34), "0                 5                10 m", fill=(0, 0, 0), font=font)
    d.polygon([(lx + 600, y - 20), (lx + 585, y + 25), (lx + 615, y + 25)], fill=(0, 0, 0))
    d.text((lx + 594, y + 30), "N", fill=(0, 0, 0), font=fmid)
    img.mkdir(parents=True, exist_ok=True)
    im.save(img / "plot_plan_r2_overview.png")
    zooms = dict(A=(12.5, -0.5, 53.5, 37.5), B=(-0.5, -0.5, 16, 32), C=(-0.5, 29, 21.5, 60.5), D=(17, 34, 43.5, 60.5), E=(39, 34, 60.5, 60.5), F=(36, -0.5, 60.5, 38))
    for code, (x0, y0, x1, y1) in zooms.items():
        crop = im.crop((int(x0 * S), int((L.SIZE - y1) * S), int(x1 * S), int((L.SIZE - y0) * S)))
        f = 1.6 if code != "A" else 1.0
        crop = crop.resize((int(crop.width * f), int(crop.height * f)))
        crop.save(img / f"plot_plan_r2_area_{code}.png")
    # coverage diagnosis: free land, land any credible house could cover, what R2 builds
    im2 = Image.new("RGB", (W, W + 120), (255, 255, 255))
    d2 = ImageDraw.Draw(im2)
    base_map(d2, site, S, P, font)
    n = site.n
    for i in range(n):
        for j in range(n):
            if site.free[i][j]:
                x, y = (i + 0.5) * g, (j + 0.5) * g
                col = (60, 170, 80) if cov[i, j] else (250, 225, 120)
                if built[i, j]:
                    col = (40, 40, 40) if cov[i, j] else (90, 60, 120)
                d2.rectangle([P(x - g / 2, y + g / 2), P(x + g / 2, y - g / 2)], fill=col)
    for uid, v in v2info.items():
        d2.polygon([P(*p) for p in v["footprint"]], fill=(150, 75, 35))
    for hid, e in L.EXISTING.items():
        x0, y0, x1, y1 = e["rect"]
        d2.rectangle([P(x0, y1), P(x1, y0)], fill=(60, 105, 200))
    d2.rectangle([P(mx0, my1), P(mx1, my0)], fill=(55, 165, 155))
    yy = W + 10
    for col, txt in [((250, 225, 120), "free land too thin for any credible house"), ((60, 170, 80), "free land a house could cover, unused (no further house fits without overlapping)"),
                     ((40, 40, 40), "R2 buildings"), ((90, 60, 120), "R2 annexes / kiosks on land too thin for a house")]:
        d2.rectangle([20, yy, 50, yy + 22], fill=col, outline=(0, 0, 0))
        d2.text((60, yy + 2), txt, fill=(0, 0, 0), font=fmid)
        yy += 27
    im2.save(img / "plot_plan_r2_land_diagnosis.png")
    print("IMAGES", img)


if __name__ == "__main__":
    main()
