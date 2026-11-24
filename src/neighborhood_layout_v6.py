"""Stage A v6: REALISTIC BUILDING PROPORTIONS on top of the v5 neighbourhood.

Audit of v5 (tools/audit_buildings.py): median ground floor 12 m2, 51 of 76 "houses" below 14 m2 or narrower than 3.2 m,
7 wedding-cake stacks. v6 therefore
  1. MERGES undersized neighbouring masses into attached residences (several ground volumes behind shared walls = one house
     with annexes) and REMOVES isolated miniature boxes (open plot instead of a toy house),
  2. RE-MASSES merged / cake-like / too-slender buildings with simple coherent forms: one primary volume, at most ONE upper
     extension that shares two exterior walls with the volume below, a functional rooftop utility room only where it fits,
     tile / flat / unfinished-slab roofs, storeys limited by the primary volume's width (no tall thin towers),
  3. leaves already credible buildings (v5 specs) untouched.
Streets, terrain, platforms, stairs, market, home and connections are NOT touched; ground footprints change only through
merging (union of existing volumes) or removal. Importing this module patches neighborhood_layout_v3.SPECS / GEN.
"""
import copy
import json
import math
import random
from pathlib import Path

import neighborhood_layout_v3 as V3
import neighborhood_layout_v5 as V5
from neighborhood_layout_v3 import G, NG, OBS, SIZE, GEN, area, centroid, clamp, edge_frame, street_val, _is_rect, _blocked_free, cam_along, ground_z  # noqa: F401
from neighborhood_layout_v4 import _sub
from neighborhood_layout_v5 import dims, front_param, outside_free, pick_tank_room, closed_n

SEED6 = 20261123
V5_SPECS = copy.deepcopy(V5.SPECS)
LOG = dict(merged={}, removed={}, remassed={}, kept=[])


def vol_area(s):
    return sum(area(v["poly"]) for v in s["vols"] if v["f0"] == 0)


def shared_edges(child, parent, tol=0.45):
    n = 0
    for i in range(len(child)):
        a, b = child[i], child[(i + 1) % len(child)]
        for j in range(len(parent)):
            c, d = parent[j], parent[(j + 1) % len(parent)]
            if V3.seg_dist_pt(a[0], a[1], *c, *d) < tol and V3.seg_dist_pt(b[0], b[1], *c, *d) < tol:
                n += 1
                break
    return n


def is_cake(s):
    allup = [v for v in s["vols"] if v["f0"] > 0 and v.get("kind") != "room"]
    ups = [v for v in allup if v.get("kind") != "frame"]
    if len(allup) >= 2:
        return True
    for v in ups:
        below = [u for u in s["vols"] if u["f1"] == v["f0"] and u is not v]
        if below and shared_edges(v["poly"], below[0]["poly"]) < 2:
            return True
    return False


def slender(s):
    g = [v for v in s["vols"] if v["f0"] == 0]
    m = min(dims(g[0]["poly"]))
    h = sum(s.get("hts", [3.0] * 6)[:closed_n(s)])
    return h / max(m, 0.1)


def touching(specs):
    adj = {s["id"]: set() for s in specs}
    for i, a in enumerate(specs):
        pa = a["vols"][0]["poly"]
        ba = V3.bbox(pa)
        for b in specs[i + 1:]:
            pb = b["vols"][0]["poly"]
            bb = V3.bbox(pb)
            if ba[0] > bb[2] + 0.2 or bb[0] > ba[2] + 0.2 or ba[1] > bb[3] + 0.2 or bb[1] > ba[3] + 0.2:
                continue
            if 0 <= V3.poly_dist(pa, pb) <= 0.04:
                adj[a["id"]].add(b["id"])
                adj[b["id"]].add(a["id"])
    return adj


# ----------------------------------------------------------------------------- aligned extension regions
def aligned_region(rng, ratio):
    """sub-rectangle of the front-parametrised quad (v=0 front, v=1 back) that shares >= 2 exterior walls."""
    kind = rng.choice(["back_left", "back_right", "back_full", "side_left", "side_right"])
    r = clamp(ratio, 0.42, 0.7)
    w = math.sqrt(r) * rng.uniform(0.95, 1.12)
    w = clamp(w, 0.5, 0.9)
    h = clamp(r / w, 0.45, 0.9)
    if kind == "back_left":
        return (0.0, w, 1.0 - h, 1.0)
    if kind == "back_right":
        return (1.0 - w, 1.0, 1.0 - h, 1.0)
    if kind == "back_full":
        return (0.0, 1.0, 1.0 - clamp(r, 0.4, 0.55), 1.0)
    if kind == "side_left":
        return (0.0, clamp(r, 0.45, 0.6), 0.0, 1.0)
    return (1.0 - clamp(r, 0.45, 0.6), 1.0, 0.0, 1.0)


def corner_room(q, du, dv, left):
    """small functional room (du x dv metres) in a back corner of quad q, aligned with two walls."""
    wu = math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1])
    wv = math.hypot(q[3][0] - q[0][0], q[3][1] - q[0][1])
    fu, fv = du / wu, dv / wv
    return _sub(q, 0.0, fu, 1.0 - fv, 1.0) if left else _sub(q, 1.0 - fu, 1.0, 1.0 - fv, 1.0)


# ----------------------------------------------------------------------------- re-massing
def remass(spec, ground, rng, free, n_pref, allow4):
    """ground = [(poly)] ground volumes (primary first). Returns the new vols list + description."""
    e = spec["door"][1]
    main = ground[0]
    mw, md = dims(main)
    A = sum(area(p) for p in ground)
    m = max(min(mw, md), 0.7 * math.sqrt(A)) if len(ground) > 1 else min(mw, md)
    n_max = max(1, int(1.7 * m / 2.7))
    if A < 24:
        n_max = 1
    if n_max >= 3 and A < 45:
        n_max = 2
    if n_max >= 4 and (A < 70 or m < 7.0 or not allow4):
        n_max = 3
    if min(mw, md) < 3.5:
        n_max = 1
    if n_max >= 3 and min(mw, md) < 5.2:
        n_max = 2
    n = min(n_pref, n_max)
    col = spec["col"]
    hts = [rng.choice([2.7, 2.8, 3.0])] + [rng.choice([2.6, 2.6, 2.7]) for _ in range(5)]
    q = front_param(main, e) if len(main) == 4 else None
    vols = []
    desc = []
    roof_main = "flat"
    r = rng.random()
    if n == 1:
        if r < 0.20 and m >= 4.0:
            roof_main = "mono_" + rng.choice("NSEW")
        elif r < 0.32:
            roof_main = "slab_rebar"
        else:
            roof_main = "flat"
    elif n == 2:
        if r < 0.15 and m >= 4.5:
            roof_main = "mono_" + rng.choice("NSEW")
        elif r < 0.25 and m >= 5.4 and _is_rect(main):
            roof_main = rng.choice(["gable_x", "gable_y"])
        elif r < 0.33:
            roof_main = "slab_rebar"
    main_n = n
    upper = None
    # one aligned upper extension at most
    if q is not None and roof_main in ("flat",) and area(main) >= 26 and m >= 4.4:
        if n == 1 and rng.random() < 0.30:
            upper = (1, 2, aligned_region(rng, rng.uniform(0.45, 0.6)))
            desc.append("ampliacao no andar de cima alinhada a duas paredes")
        elif n == 3 or n == 4:
            main_n = n - 1
            upper = (n - 1, n, aligned_region(rng, rng.uniform(0.5, 0.7)))
            desc.append("ultimo andar parcial alinhado a duas paredes")
    vol0 = dict(poly=main, f0=0, f1=main_n, roof=roof_main if upper is None else "flat", col=col, par=rng.choice([0.45, 0.55, 0.9]))
    if rng.random() < 0.3 and n >= 2:
        vol0["par_edges"] = [0, 1, 3]
    vols.append(vol0)
    for i, poly in enumerate(ground[1:], 1):
        pa = area(poly)
        pm = min(dims(poly)) if len(poly) == 4 else 3.0
        f1 = main_n if (pa >= 0.55 * area(main) and main_n <= 2 and pm >= 3.6) else 1
        rf = rng.choice(["flat", "flat_open", "flat"])
        if f1 == 1 and pm >= 3.4 and rng.random() < 0.2:
            rf = "mono_" + rng.choice("NSEW")
        vols.append(dict(poly=poly, f0=0, f1=f1, roof=rf, col=col if rng.random() < 0.7 else "brick", par=0.3))
        desc.append("anexo funcional de 1 pavimento" if f1 == 1 else "ala anexa com a mesma altura")
    if upper is not None:
        f0, f1, reg = upper
        uq = _sub(q, *reg)
        kind = None
        uroof = "flat" if rng.random() < 0.7 else "flat_open"
        ucol = col if rng.random() < 0.6 else "brick"
        v = dict(poly=uq, f0=f0, f1=f1, roof=uroof, col=ucol, par=0.3)
        if rng.random() < 0.15:
            v["roof"], v["kind"] = "frame", "frame"
        vols.append(v)
    # functional rooftop utility room (laundry / water) only where it fits and nothing else sits on the roof
    if upper is None and roof_main == "flat" and q is not None and area(main) >= 24 and m >= 4.4 and n >= 2 and rng.random() < 0.22:
        rm = corner_room(q, 2.0, 2.3, rng.random() < 0.5)
        vols.append(dict(poly=rm, f0=main_n, f1=main_n + 1, roof="flat_open", col=col if rng.random() < 0.6 else "brick", kind="room"))
        desc.append("quarto de servico / lavanderia na laje")
    if not desc:
        desc.append({"flat": "volume unico coerente, laje com platibanda", "slab_rebar": "laje inacabada com ferragem exposta"}.get(roof_main, "volume unico com cobertura em telha"))
    return vols, hts, desc, n


def refill(gen, c, ang0, rng):
    """a properly sized house (>= 22 m2, >= 3.8 m wide) near centre c: random rectangle slid until it touches its nearest
    neighbour (shared wall) - only inside free space (>= 1.0 m alleys, street clearance, no overlap)."""
    for _ in range(700):
        x, y = c[0] + rng.uniform(-3.2, 3.2), c[1] + rng.uniform(-3.2, 3.2)
        i, j = int(clamp(x / G, 0, NG - 1)), int(clamp(y / G, 0, NG - 1))
        if OBS[i][j] or gen.owner[i][j] or V3.SV[i][j] < 0.9:
            continue
        ang = ang0 + rng.choice([0, 0, math.radians(8), -math.radians(8)])
        ca, sa = math.cos(ang), math.sin(ang)
        nearest = None
        for o in gen.placed:
            ox, oy = centroid(o["poly"])
            dd = (ox - x) ** 2 + (oy - y) ** 2
            if nearest is None or dd < nearest[0]:
                nearest = (dd, ox, oy)
        for shr in (1.0, 0.9, 0.8):
            w, d = rng.uniform(4.4, 6.6) * shr, rng.uniform(4.6, 7.0) * shr
            poly = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
            if not gen.free_poly(poly, slivers=False):
                continue
            vx, vy = (nearest[1] - x, nearest[2] - y) if nearest else (1.0, 0.0)
            vl = math.hypot(vx, vy) or 1.0
            vx, vy = vx / vl, vy / vl
            lo, hi = 0.0, 5.0
            for _it in range(13):
                mid = (lo + hi) / 2
                sh = [(px + vx * mid, py + vy * mid) for px, py in poly]
                if gen.free_poly(sh, slivers=False):
                    lo = mid
                else:
                    hi = mid
            sh = [(px + vx * lo, py + vy * lo) for px, py in poly]
            if area(sh) >= 22 and min(dims(sh)) >= 3.8 and gen.free_poly(sh):
                return sh
    return None


def pick_door(poly, free, comp, rng):
    best = None
    for e in range(len(poly)):
        a_, t_, nrm, ln = edge_frame(poly, e)
        if ln < 2.2:
            continue
        for fr in (0.2, 0.35, 0.5, 0.65, 0.8):
            u = max(0.4, min(fr * ln, ln - 1.4))
            px, py = a_[0] + t_[0] * (u + 0.47) + nrm[0], a_[1] + t_[1] * (u + 0.47) + nrm[1]
            if not (0.5 < px < SIZE - 0.5 and 0.5 < py < SIZE - 0.5) or not V3._free_at(free, comp, px, py, 0.3):
                continue
            if any(abs(pl.sd(px, py)) < pl.w / 2 + 1.9 for pl in V3.PLATFORMS):
                continue
            v, kd = street_val(px, py)
            score = abs(v) + (0.0 if kd == 1 else 0.6 if kd == 2 else 1.0) * 0.5 + rng.uniform(0, 0.8)
            if best is None or score < best[0]:
                best = (score, e, u, ln, (px, py))
    return best


def build():
    rng = random.Random(SEED6)
    specs = copy.deepcopy(V5_SPECS)
    byid = {s["id"]: s for s in specs}
    adj = touching(specs)
    placed = {b["id"]: b for b in V3.GEN.placed}
    orig_dims = {s["id"]: (round(vol_area(s), 1), tuple(round(x, 1) for x in dims(s["vols"][0]["poly"]))) for s in specs}
    orig_n = {s["id"]: closed_n(s) for s in specs}
    # ---- 1. merge undersized masses into neighbours (union-find with size / compactness limits)
    parent = {s["id"]: s["id"] for s in specs}
    members = {s["id"]: [s["id"]] for s in specs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def garea(g):
        return sum(vol_area(byid[i]) for i in members[g])

    def gdiag(g):
        bbs = [V3.bbox(byid[i]["vols"][0]["poly"]) for i in members[g]]
        return math.hypot(max(b[2] for b in bbs) - min(b[0] for b in bbs), max(b[3] for b in bbs) - min(b[1] for b in bbs))

    def small(g):
        main = max(members[g], key=lambda i: vol_area(byid[i]))
        return garea(g) < 26 or min(dims(byid[main]["vols"][0]["poly"])) < 3.7

    changed = True
    while changed:
        changed = False
        groups = sorted({find(i) for i in parent}, key=garea)
        for g in groups:
            if find(g) != g or not small(g):
                continue
            nb = set()
            for i in members[g]:
                for o in adj[i]:
                    if find(o) != g:
                        nb.add(find(o))
            nb = [h for h in nb if garea(h) + garea(g) <= 95 and max(gdiag(h), 0) < 15.5]
            if not nb:
                continue
            best = max(nb, key=lambda h: (garea(h) >= 14, garea(h)))
            if gdiag(best) > 14.5:
                continue
            members[best] += members.pop(g)
            parent[g] = best
            changed = True
            break
    groups = {}
    for i in parent:
        groups.setdefault(find(i), []).extend([] if i in groups.get(find(i), []) else [])
    final = {}
    for g in {find(i) for i in parent}:
        final[g] = members[g]
    # ---- 2. groups that are still too small: ENLARGE the best member into a proper house inside the free space around it
    #         (uniform growth about its centre; keeps >= 1.0 m alleys, street clearance, no overlaps) or remove it if impossible
    small_groups = []
    for g, mem in list(final.items()):
        A = sum(vol_area(byid[i]) for i in mem)
        m = max(min(dims(byid[i]["vols"][0]["poly"])) for i in mem)
        if (len(mem) == 1 and (A < 15.0 or m < 3.0)) or (len(mem) > 1 and (A < 20.0 or (m < 3.0 and A < 30.0))):
            small_groups.append((g, mem))
    removed, enlarged = [], {}
    pm = {b["id"]: b for b in V3.GEN.placed}
    for g, mem in small_groups:
        primary = max(mem, key=lambda i: min(dims(byid[i]["vols"][0]["poly"])) * math.sqrt(vol_area(byid[i])))
        for i in mem:
            for (ci, cj) in V3.poly_cells(pm[i]["poly"]):
                V3.GEN.owner[ci][cj] = 0
        V3.GEN.placed = [b for b in V3.GEN.placed if b["id"] not in set(mem)]
        poly0 = pm[primary]["poly"]
        cx, cy = centroid(poly0)
        got = None
        for f in (2.7, 2.5, 2.3, 2.15, 2.0, 1.85, 1.7, 1.55, 1.4, 1.3, 1.2, 1.1, 1.0):
            cand = [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in poly0]
            if area(cand) > 56:
                continue
            if V3.GEN.free_poly(cand):
                got = cand
                break
        if not (got is not None and area(got) >= 18.0 and min(dims(got)) >= 3.4):
            a0, a1 = poly0[0], poly0[1]
            cx2 = sum(centroid(pm[i]["poly"])[0] for i in mem) / len(mem)
            cy2 = sum(centroid(pm[i]["poly"])[1] for i in mem) / len(mem)
            got = refill(V3.GEN, (cx2, cy2), math.atan2(a1[1] - a0[1], a1[0] - a0[0]), rng)
        if got is not None and area(got) >= 18.0 and min(dims(got)) >= 3.4:
            b = dict(pm[primary])
            b["poly"] = got
            V3.GEN.add(b)
            byid[primary]["vols"][0]["poly"] = got
            enlarged[primary] = dict(members=mem, area_before=round(sum(vol_area(byid[i]) for i in mem), 1), area_after=round(area(got), 1),
                                     size_after=tuple(round(x, 1) for x in dims(got)))
            final[g] = [primary]
            continue
        removed.extend(mem)
        del final[g]
    for sid in removed:
        LOG["removed"][sid] = dict(area_m2=orig_dims[sid][0], size_m=orig_dims[sid][1], why="miniatura isolada sem espaco para casa credivel: lote deixado livre")
    for sid, info in enlarged.items():
        LOG.setdefault("enlarged", {})[sid] = info
    # ---- 3. new doors for enlarged houses (door must sit on an accessible connected cell)
    seeds = []
    pst = V3.STREET["P"]
    for sx in range(0, int(pst.L), 3):
        x, y, _, _ = pst.at(sx)
        seeds.append((int(x / G), int(y / G)))
    free = _blocked_free(V3.GEN)
    comp = V3._flood(free, seeds)
    for sid in list(enlarged):
        poly = byid[sid]["vols"][0]["poly"]
        best = None
        for e in range(len(poly)):
            a_, t_, nrm, ln = edge_frame(poly, e)
            if ln < 2.2:
                continue
            for fr in (0.2, 0.35, 0.5, 0.65, 0.8):
                u = max(0.4, min(fr * ln, ln - 1.4))
                px, py = a_[0] + t_[0] * (u + 0.47) + nrm[0], a_[1] + t_[1] * (u + 0.47) + nrm[1]
                if not (0.5 < px < SIZE - 0.5 and 0.5 < py < SIZE - 0.5) or not V3._free_at(free, comp, px, py, 0.3):
                    continue
                if any(abs(pl.sd(px, py)) < pl.w / 2 + 1.9 for pl in V3.PLATFORMS):
                    continue
                v, kd = street_val(px, py)
                score = abs(v) + (0.0 if kd == 1 else 0.6 if kd == 2 else 1.0) * 0.5 + rng.uniform(0, 0.8)
                if best is None or score < best[0]:
                    best = (score, e, u, ln, (px, py))
        if best is None:
            removed.append(sid)
            LOG["removed"][sid] = dict(area_m2=orig_dims[sid][0], size_m=orig_dims[sid][1], why="ampliada mas sem acesso valido para a porta")
            enlarged.pop(sid)
            LOG["enlarged"].pop(sid, None)
            final = {g: m_ for g, m_ in final.items() if sid not in m_}
            V3.GEN.placed = [b for b in V3.GEN.placed if b["id"] != sid]
            continue
        _, e, u, ln, acc = best
        a_, t_, nrm, _l = edge_frame(poly, e)
        gf = ground_z(a_[0] + t_[0] * (u + 0.47) + nrm[0] * 0.3, a_[1] + t_[1] * (u + 0.47) + nrm[1] * 0.3)
        sp = byid[sid]
        sp["door"], sp["access"], sp["g_front"] = (0, e, u / ln), acc, round(gf, 3)
        sp["z0"] = round(gf + rng.choice([0.2, 0.2, 0.38]), 3)
        sp["shop"] = sp["sign"] = None
        sp.pop("awning", None)
    plist = V3.GEN.placed
    V3.GEN.placed = []
    V3.GEN.owner = [[0] * NG for _ in range(NG)]
    for b in plist:
        V3.GEN.add(b)
    free = _blocked_free(V3.GEN)
    # ---- 3b. re-house vacated space: properly sized new houses (>= 22 m2, >= 3.8 m wide) with shared walls where possible
    new_polys = {}
    for k in range(18):
        for _t in range(80):
            c = (rng.uniform(2.0, 58.0), rng.uniform(2.0, 58.0))
            i, j = int(c[0] / G), int(c[1] / G)
            if OBS[i][j] or V3.GEN.owner[i][j] or V3.SV[i][j] < 1.5:
                continue
            near = min(V3.GEN.placed, key=lambda o: (centroid(o["poly"])[0] - c[0]) ** 2 + (centroid(o["poly"])[1] - c[1]) ** 2)
            a0, a1 = near["poly"][0], near["poly"][1]
            poly = refill(V3.GEN, c, math.atan2(a1[1] - a0[1], a1[0] - a0[0]), rng)
            if poly:
                sid = f"N{k:03d}"
                V3.GEN.add(dict(id=sid, poly=poly, kind="back", prop=sid, parent=None))
                new_polys[sid] = poly
                break
    free = _blocked_free(V3.GEN)
    comp = V3._flood(free, seeds)
    tmpl = [byid[m_[0]] for m_ in final.values()][0]
    for sid, poly in list(new_polys.items()):
        best = pick_door(poly, free, comp, rng)
        if best is None:
            V3.GEN.placed = [b for b in V3.GEN.placed if b["id"] != sid]
            continue
        _, e, u, ln, acc = best
        a_, t_, nrm, _l = edge_frame(poly, e)
        gf = ground_z(a_[0] + t_[0] * (u + 0.47) + nrm[0] * 0.3, a_[1] + t_[1] * (u + 0.47) + nrm[1] * 0.3)
        sp = copy.deepcopy(tmpl)
        sp.update(id=sid, name=f"house {sid}", kind="house", prop=sid, col=V3.wchoice(rng, V3.PALETTE), vols=[dict(poly=poly, f0=0, f1=1, roof="flat", col="white")],
                  door=(0, e, u / ln), access=acc, g_front=round(gf, 3), z0=round(gf + rng.choice([0.2, 0.2, 0.38]), 3), shop=None, sign=None,
                  win=[], balcony=[], tank=None, room=None, n=1, parent=None)
        sp.pop("awning", None)
        byid[sid] = sp
        specs.append(sp)
        orig_dims[sid] = (0.0, (0.0, 0.0))
        orig_n[sid] = 1
        final[sid] = [sid]
        LOG.setdefault("added", {})[sid] = dict(area_m2=round(area(poly), 1), size_m=tuple(round(x, 1) for x in dims(poly)), why="casa de familia em lote vago (dimensoes realistas)")
    plist = V3.GEN.placed
    V3.GEN.placed = []
    V3.GEN.owner = [[0] * NG for _ in range(NG)]
    for b in plist:
        V3.GEN.add(b)
    free = _blocked_free(V3.GEN)
    # ---- 4. assemble the new specs
    out = []
    n4 = 0
    for g, mem in sorted(final.items(), key=lambda kv: kv[0]):
        mem = sorted(mem, key=lambda i: -vol_area(byid[i]))
        # primary = largest member that has a door edge on a long wall (all do); keep its door/z0
        mem = sorted(mem, key=lambda i: -(min(dims(byid[i]["vols"][0]["poly"])) * math.sqrt(vol_area(byid[i]))))
        primary = byid[mem[0]]
        merged = len(mem) > 1
        s = copy.deepcopy(primary)
        ground = [byid[i]["vols"][0]["poly"] for i in mem]
        flagged = merged or is_cake(primary) or slender(primary) > 1.7 or min(dims(ground[0])) < 3.7 or vol_area(primary) < 24
        if not flagged:
            out.append(s)
            LOG["kept"].append(s["id"])
            continue
        n_prev = max(orig_n[i] for i in mem)
        if merged or vol_area(primary) < 24:
            n_pref = V3.wchoice(rng, [(1, 35), (2, 50), (3, 12), (4, 3)])
        else:
            n_pref = n_prev
        allow4 = n4 < 2
        vols, hts, desc, n = remass(s, ground, rng, free, n_pref, allow4)
        if n >= 4:
            n4 += 1
        s["vols"], s["hts"] = vols, hts
        s["n"] = n
        s["wstyle"] = dict(w=rng.choice([0.9, 1.0, 1.1, 1.2]), h=rng.choice([1.0, 1.1, 1.2, 1.3]), sp=rng.choice([2.4, 3.0, 3.6]),
                           skip=rng.choice([0.15, 0.25]), sill=rng.choice([1.0, 1.1]), bias=rng.choice([0.0, 0.4, 0.7]), var=True)
        e = s["door"][1]
        win = []
        for vi, v in enumerate(vols):
            if v.get("kind") == "frame":
                continue
            pv = v["poly"]
            for ei in range(len(pv)):
                aa, tt, nn, ll = edge_frame(pv, ei)
                if ll < 1.6:
                    continue
                mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 0.5, aa[1] + tt[1] * ll / 2 + nn[1] * 0.5
                i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                if v["f0"] == 0 and not (vi == 0 and ei == e) and not free[i][j] and street_val(mx, my)[0] > 0.1:
                    continue
                win.append((vi, ei))
        s["win"] = win
        s["balcony"] = []
        if n >= 2 and rng.random() < 0.25:
            pv = vols[0]["poly"]
            for ei in range(len(pv)):
                aa, tt, nn, ll = edge_frame(pv, ei)
                if ll < 3.4 or ei == e:
                    continue
                mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 1.3, aa[1] + tt[1] * ll / 2 + nn[1] * 1.3
                i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                if free[i][j] and not OBS[i][j] and 0.6 < mx < SIZE - 0.6 and 0.6 < my < SIZE - 0.6 and vols[0]["f1"] >= 2:
                    s["balcony"].append((0, ei, rng.choice([0.35, 0.65]), 1.5))
                    break
        s["tank"], s["room"] = pick_tank_room(vols, rng, 0.45, 0.0)
        if s.get("shop") and not (n <= 2 and edge_frame(vols[0]["poly"], e)[3] >= 3.4):
            s["shop"] = s["sign"] = None
        if s.get("awning") and n > 2:
            s.pop("awning")
        s["kind"] = "house" if not merged else "attached"
        out.append(s)
        LOG["remassed"][s["id"]] = dict(
            members=mem, previous=[dict(id=i, area_m2=orig_dims[i][0], size_m=orig_dims[i][1], storeys=orig_n[i]) for i in mem],
            revised=dict(area_m2=round(sum(area(p) for p in ground), 1), main_size_m=tuple(round(x, 1) for x in dims(ground[0])), storeys=n, volumes=len(vols)),
            changes=desc, reasons=(["fusao de massas pequenas"] if merged else []) + (["pilha tipo bolo"] if is_cake(primary) else []) +
            (["esbelta demais"] if slender(primary) > 1.7 else []) + (["pequena demais"] if vol_area(primary) < 24 else []))
        if merged:
            for i in mem[1:]:
                LOG["merged"][i] = s["id"]
    return out


SPECS = build()
V3.SPECS = SPECS
V3.FOOTPRINTS = {s["id"]: s["vols"][0]["poly"] for s in SPECS}


def _cam_for(ids, dist=9.0, elev=4.6, lens=22):
    pts = [centroid(byid_poly) for byid_poly in (next(s for s in V5_SPECS if s["id"] == i)["vols"][0]["poly"] for i in ids)]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    ax, ay = next(s for s in V5_SPECS if s["id"] == ids[0])["access"]
    dx, dy = ax - cx, ay - cy
    ln = math.hypot(dx, dy) or 1.0
    px, py = cx + dx / ln * dist, cy + dy / ln * dist
    px, py = clamp(px, 0.5, SIZE - 0.5), clamp(py, 0.5, SIZE - 0.5)
    return ((px, py, ground_z(px, py) + elev), (cx, cy, ground_z(cx, cy) + 2.0), lens)


def _tiny_cluster():
    tiny = [s for s in V5_SPECS if vol_area(s) < 12]
    best, bn = None, -1
    for s in tiny:
        c = centroid(s["vols"][0]["poly"])
        near = [t for t in tiny if math.hypot(centroid(t["vols"][0]["poly"])[0] - c[0], centroid(t["vols"][0]["poly"])[1] - c[1]) < 6.5]
        if len(near) > bn:
            best, bn = [t["id"] for t in near][:4], len(near)
    return best


_CAKE = [s["id"] for s in V5_SPECS if is_cake(s) and closed_n(s) >= 3][:1] or [s["id"] for s in V5_SPECS if is_cake(s)][:1]
CAMERAS = {
    "P1_Cake": _cam_for(_CAKE, 15.0, 10.5, 30),
    "P2_Miniature": _cam_for(_tiny_cluster(), 15.0, 10.5, 30),
    "A1_Aerial": ((-22.0, -28.0, 52.0), (30.0, 26.0, 3.0), 26),
    "A2_FromFrontDoor": ((25.9, 16.15, 4.1), (13.5, 17.6, 3.0), 17),
    "A3_Street": cam_along("P", 0.04, 0.34, 1.8, 20),
    "A6_Skyline": ((30.0, -26.0, 9.0), (30.0, 30.0, 5.5), 30),
    "A7_Skyline_West": ((-24.0, 30.0, 11.0), (30.0, 30.0, 6.0), 30),
}

if __name__ == "__main__":
    import collections
    print("v5", len(V5_SPECS), "-> v6", len(SPECS), "| merged", len(LOG["merged"]), "removed", len(LOG["removed"]), "remassed", len(LOG["remassed"]), "kept", len(LOG["kept"]))
    print("closed storeys", dict(sorted(collections.Counter(closed_n(s) for s in SPECS).items())))
    ar = sorted(vol_area(s) for s in SPECS)
    print("ground area min/median/max", round(ar[0], 1), round(ar[len(ar) // 2], 1), round(ar[-1], 1))
    print("cameras", {k: [round(c, 1) for c in v[0]] for k, v in CAMERAS.items() if k.startswith("P")}, _CAKE, _tiny_cluster())
    out = Path(__file__).resolve().parents[1] / "previews" / "neighborhood_stageA_v6"
    out.mkdir(parents=True, exist_ok=True)
    (out / "modifications_v6.json").write_text(json.dumps(LOG, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
