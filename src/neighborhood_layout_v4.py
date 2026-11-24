"""Stage A v4: ARCHITECTURAL MASSING CORRECTION on top of the approved v3 urban layout.

Streets, terrain, platforms, building footprints, door positions, market and connections are taken unchanged from
neighborhood_layout_v3 (its cached GEN / SPECS). Only the building massing is re-decided here:
  * storey distribution ~ 35 % one-storey / 45 % two / 15 % three / 5 % four (4 only where large + uphill),
  * modest self-built volumes: partial / stepped upper floors (nested sub-footprints), unfinished brick-and-column tops,
    rooftop tanks / small rooms, bare-slab or parapet or tile roofs, exposed-brick upper storeys, varied floor heights,
  * per-building facade style (window size / spacing / sill / skip rate), balconies only where the outside is free.
Importing this module patches neighborhood_layout_v3.SPECS so that the v3 builder / validator / renderer use the new specs.
"""
import math
import random

import neighborhood_layout_v3 as V3
from neighborhood_layout_v3 import (G, NG, OBS, SIZE, GEN, PALETTE, SHOP_SIGNS, area, centroid, clamp, edge_frame, ground_z,  # noqa: F401
                                    street_val, wchoice, _bilinear, _is_rect, _blocked_free, cam_along)

SEED4 = 20261121
TARGET = [(1, 35), (2, 45), (3, 15), (4, 5)]


def _sub(q, u0, u1, v0, v1):
    return [_bilinear(q, u0, v0), _bilinear(q, u1, v0), _bilinear(q, u1, v1), _bilinear(q, u0, v1)]


def _region(rng, ratio):
    """a sub-rectangle (u0,u1,v0,v1) of a quad covering ~ratio of its area, anchored at the back, a side, a corner or centred."""
    kind = rng.choice(["back", "back", "side", "corner", "centre"])
    r = math.sqrt(ratio)
    if kind == "back":
        return (0.0, 1.0, 1.0 - ratio, 1.0) if rng.random() < 0.6 else (0.0, 1.0, 0.0, ratio)
    if kind == "side":
        return (0.0, ratio, 0.0, 1.0) if rng.random() < 0.5 else (1.0 - ratio, 1.0, 0.0, 1.0)
    if kind == "corner":
        u0 = 0.0 if rng.random() < 0.5 else 1.0 - r
        v0 = 0.0 if rng.random() < 0.5 else 1.0 - r
        return (u0, u0 + r, v0, v0 + r)
    m = (1.0 - r) / 2
    return (m, 1.0 - m, m, 1.0 - m)


def build_specs4():
    rng = random.Random(SEED4)
    free = _blocked_free(GEN)
    old = V3.SPECS
    # ---- storey allocation by a "tallness" score (uphill, big, away from the primary street, noise) -> target percentages
    items = [s for s in old]
    ys = [centroid(s["vols"][0]["poly"])[1] for s in items]
    ars = [area(s["vols"][0]["poly"]) for s in items]
    score = []
    for s, y, a in zip(items, ys, ars):
        sc = 0.45 * (y / 60.0) + 0.35 * min(a / 40.0, 1.0) + rng.uniform(0, 0.55)
        if s["kind"] == "ext":
            sc = -9
        if street_val(*s["access"])[1] == 1:
            sc -= 0.25
        score.append(sc)
    order = sorted(range(len(items)), key=lambda i: -score[i])
    n_tot = len(items)
    cnt = {k: round(n_tot * w / 100.0) for k, w in TARGET}
    cnt[1] = n_tot - cnt[2] - cnt[3] - cnt[4]
    storeys = {}
    for k in (4, 3, 2):
        got = 0
        for i in order:
            if got >= cnt[k]:
                break
            if i in storeys:
                continue
            if k == 4 and (ars[i] < 24 or ys[i] < 24):
                continue                          # four storeys only where large and uphill
            if k == 3 and ars[i] < 18:
                continue
            storeys[i] = k
            got += 1
    for i in range(n_tot):
        storeys.setdefault(i, 1)
    out = []
    signs = list(SHOP_SIGNS)
    rng.shuffle(signs)
    for idx, s in enumerate(items):
        n = storeys[idx]
        poly = s["vols"][0]["poly"]
        col = s["col"]
        a = ars[idx]
        e = s["door"][1]
        h0 = rng.choice([2.6, 2.8, 3.0])
        hts = [h0] + [rng.choice([2.5, 2.6, 2.7]) for _ in range(5)]
        z0 = s["g_front"] + rng.choice([0.2, 0.2, 0.38, 0.56])
        vols = []
        top_frame = False
        if n == 1:
            r = rng.random()
            roof = "flat" if r < 0.35 else "flat_open" if r < 0.5 else ("gable_x" if (_is_rect(poly) and r < 0.7) else "mono_" + rng.choice("NSEW"))
            vols.append(dict(poly=poly, f0=0, f1=1, roof=roof, col=col, par=rng.choice([0.3, 0.45, 0.9])))
            if roof in ("flat", "flat_open") and a > 14 and rng.random() < 0.22:   # future floor: unfinished frame on part of the slab
                q = _sub(poly, *_region(rng, rng.uniform(0.4, 0.7)))
                if area(q) > 5:
                    vols.append(dict(poly=q, f0=1, f1=2, roof="frame", kind="frame", col=col))
        else:
            lower_n = 2 if n >= 3 else 1
            full2 = n == 2 and rng.random() < 0.3          # a plain two-storey volume
            if full2:
                roof = "flat" if rng.random() < 0.45 else ("gable_x" if (_is_rect(poly) and rng.random() < 0.4) else "mono_" + rng.choice("NSEW"))
                v0 = dict(poly=poly, f0=0, f1=2, roof=roof, col=col, par=rng.choice([0.3, 0.45, 0.9]))
                if rng.random() < 0.4:
                    v0["col_up"] = rng.choice(["brick", "brick", col])
                vols.append(v0)
            else:
                vols.append(dict(poly=poly, f0=0, f1=lower_n, roof=rng.choice(["flat", "flat", "flat_open"]), col=col, par=rng.choice([0.3, 0.45, 0.9])))
                q = poly
                f = lower_n
                ratios = {2: [rng.uniform(0.5, 0.9)], 3: [rng.uniform(0.65, 0.9)], 4: [rng.uniform(0.7, 0.9), rng.uniform(0.5, 0.75)]}[n]
                while f < n:
                    ratio = ratios.pop(0) if ratios else 0.6
                    qq = _sub(q, *_region(rng, ratio))
                    if area(qq) < 5.0:
                        vols[-1]["f1"] = n
                        break
                    ucol = "brick" if rng.random() < 0.35 else (col if rng.random() < 0.7 else wchoice(rng, PALETTE))
                    last = f + 1 == n
                    roof = "flat"
                    if last:
                        r = rng.random()
                        roof = "flat" if r < 0.5 else ("flat_open" if r < 0.6 else "mono_" + rng.choice("NSEW"))
                    vols.append(dict(poly=qq, f0=f, f1=f + 1, roof=roof, col=ucol, par=rng.choice([0.3, 0.45])))
                    if last and rng.random() < (0.12 if n == 2 else 0.25):        # unfinished top floor: columns + partial brick infill
                        vols[-1]["roof"] = "frame"
                        vols[-1]["kind"] = "frame"
                    q = qq
                    f += 1
        # facade style
        ws = dict(w=rng.choice([0.7, 0.9, 1.1, 1.3]), h=rng.choice([0.9, 1.1, 1.3]), sp=rng.choice([2.0, 2.6, 3.4]),
                  skip=rng.choice([0.1, 0.25, 0.4]), sill=rng.choice([0.9, 1.0, 1.2]))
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
        multi = [vi for vi, v in enumerate(vols) if v["f0"] <= 1 < v["f1"] and v.get("kind") != "frame"]
        if multi and rng.random() < 0.3:
            vi = multi[0]
            pv = vols[vi]["poly"]
            for ei in range(len(pv)):
                aa, tt, nn, ll = edge_frame(pv, ei)
                if ll < 3.0 or (vi == 0 and ei == e):
                    continue
                mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 1.3, aa[1] + tt[1] * ll / 2 + nn[1] * 1.3
                i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                if free[i][j] and not OBS[i][j] and 0.6 < mx < SIZE - 0.6 and 0.6 < my < SIZE - 0.6:
                    balcony.append((vi, ei, rng.choice([0.35, 0.5, 0.65]), min(rng.choice([1.4, 2.0, 2.4]), ll - 0.8)))
                    break
        # rooftop tank / room on the highest flat roof
        tank = room = None
        flat = [vi for vi, v in enumerate(vols) if v["roof"] in ("flat", "flat_open")]
        if flat:
            top = max(flat, key=lambda vi: vols[vi]["f1"])
            above_exists = any(u["f0"] >= vols[top]["f1"] for u in vols)
            if rng.random() < 0.5:
                tank = top
            if rng.random() < 0.12 and area(vols[top]["poly"]) > 16 and not above_exists and tank != top:
                room = top
        shop = sign = None
        _, de, ufrac = s["door"][0], s["door"][1], s["door"][2]
        ln_door = edge_frame(poly, e)[3]
        if street_val(*s["access"])[1] == 1 and n <= 2 and ln_door >= 3.4 and rng.random() < 0.6:
            shop = (0, e)
            if signs:
                sign = signs.pop()
        out.append(dict(id=s["id"], name=f"{s['kind']} {s['id']}", kind=s["kind"], prop=s["prop"], col=col, vols=vols, door=s["door"],
                        shop=shop, sign=sign, win=win, balcony=balcony, tank=tank, room=room, z0=round(z0, 3), access=s["access"],
                        g_front=s["g_front"], n=n, parent=s.get("parent"), hts=hts, wstyle=ws))
    return out


SPECS = build_specs4()
V3.SPECS = SPECS            # the v3 builder / validator / renderer now use the corrected massing
V3.FOOTPRINTS = {s["id"]: s["vols"][0]["poly"] for s in SPECS}

CAMERAS = {
    "A1_Aerial": ((-22.0, -28.0, 52.0), (30.0, 26.0, 3.0), 26),
    "A2_FromFrontDoor": ((25.9, 16.15, 4.1), (13.5, 17.6, 3.0), 17),
    "A3_StreetLevel": cam_along("P", 0.04, 0.34, 1.8, 20),
    "A6_Skyline": ((30.0, -26.0, 9.0), (30.0, 30.0, 5.5), 30),
}

if __name__ == "__main__":
    import collections
    c = collections.Counter(max(v["f1"] for v in s["vols"] if v.get("kind") != "frame") for s in SPECS)
    print(len(SPECS), {k: f"{c[k]} ({100 * c[k] / len(SPECS):.0f}%)" for k in sorted(c)})
