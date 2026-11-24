"""Stage A v5: targeted MASSING REFINEMENT of the locked v4 neighbourhood.

Everything urban (streets, terrain, platforms, walls, stairs, market, connections) and every ground-level footprint / door /
entrance level is taken unchanged from v4. Only the residential MASSING of selected buildings is re-decided, as believable
construction histories (original house + later addition, partially finished rooftop room, upper floor over part of the ground
floor, different construction phases, unfinished concrete roof with exposed reinforcement, rooftop laundry, attached clusters
with different heights / finishes) and the front row gets individual articulation (awnings, roof forms, partial parapets).
Importing this module patches neighborhood_layout_v3.SPECS with the refined specs.
"""
import copy
import json
import math
import random
from pathlib import Path

import neighborhood_layout_v3 as V3
import neighborhood_layout_v4 as V4
from neighborhood_layout_v3 import G, NG, OBS, SIZE, GEN, area, centroid, clamp, edge_frame, street_val, _is_rect, _blocked_free, cam_along, ground_z  # noqa: F401
from neighborhood_layout_v4 import _sub

SEED5 = 20261122
V4_SPECS = copy.deepcopy(V4.SPECS)
V4_FOOT = {s["id"]: [tuple(p) for p in s["vols"][0]["poly"]] for s in V4_SPECS}
LOG = {}


def closed_n(s):
    return max(v["f1"] for v in s["vols"] if v.get("kind") != "frame")


def dims(poly):
    e = [math.hypot(poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]) for i in range(4)]
    return (e[0] + e[2]) / 2, (e[1] + e[3]) / 2


def front_param(poly, e):
    """quad re-ordered so that the door edge is v = 0 (front) and v = 1 is the back."""
    return [poly[(e + k) % 4] for k in range(4)]


def region_back(rng, ratio, side=None):
    r = math.sqrt(ratio)
    side = side or rng.choice(["left", "right", "centre"])
    if ratio >= 0.7:
        return (0.0, 1.0, 1.0 - ratio, 1.0)
    w = max(r, 0.45)
    h = ratio / w
    u0 = {"left": 0.0, "right": 1.0 - w, "centre": (1.0 - w) / 2}[side]
    return (u0, u0 + w, 1.0 - h, 1.0)


def touching_pairs(specs):
    out = {s["id"]: set() for s in specs}
    for i, a in enumerate(specs):
        for b in specs[i + 1:]:
            pa, pb = a["vols"][0]["poly"], b["vols"][0]["poly"]
            ba, bb = V3.bbox(pa), V3.bbox(pb)
            if ba[0] > bb[2] + 0.2 or bb[0] > ba[2] + 0.2 or ba[1] > bb[3] + 0.2 or bb[1] > ba[3] + 0.2:
                continue
            if 0 <= V3.poly_dist(pa, pb) <= 0.04:
                out[a["id"]].add(b["id"])
                out[b["id"]].add(a["id"])
    return out


def pick_tank_room(vols, rng, want_tank=0.55, want_room=0.0):
    flat = [i for i, v in enumerate(vols) if v["roof"] in ("flat", "flat_open", "slab_rebar")]
    tank = room = None
    if flat:
        top = max(flat, key=lambda i: (vols[i]["f1"], area(vols[i]["poly"])))
        covered = any(u["f0"] >= vols[top]["f1"] for u in vols)
        if not covered and rng.random() < want_tank:
            tank = top
        if not covered and rng.random() < want_room and area(vols[top]["poly"]) > 14 and tank != top:
            room = top
    return tank, room


def outside_free(poly, e, depth, free):
    a, t, nn, ln = edge_frame(poly, e)
    for f in (0.25, 0.5, 0.75):
        x, y = a[0] + t[0] * ln * f + nn[0] * (depth + 0.6), a[1] + t[1] * ln * f + nn[1] * (depth + 0.6)
        i, j = int(clamp(x / G, 0, NG - 1)), int(clamp(y / G, 0, NG - 1))
        if not free[i][j] or OBS[i][j] or not (0.6 < x < SIZE - 0.6 and 0.6 < y < SIZE - 0.6):
            return False
    return True


# ----------------------------------------------------------------------------- construction histories
def hist_addition(s, rng, e):
    """original one-storey house + a smaller later addition upstairs (different finish, own roof)."""
    q = front_param(s["vols"][0]["poly"], e)
    col = s["col"]
    base = dict(poly=s["vols"][0]["poly"], f0=0, f1=1, roof=rng.choice(["flat", "flat", "mono_N", "mono_S"]), col=col, par=rng.choice([0.3, 0.45]))
    up = _sub(q, *region_back(rng, rng.uniform(0.35, 0.55)))
    uc = "brick" if rng.random() < 0.55 else rng.choice(["white", "grey", "ochre", "blue"])
    vols = [base, dict(poly=up, f0=1, f1=2, roof=rng.choice(["flat", "mono_E", "mono_W"]), col=uc, par=0.3)]
    return vols, "casa original + puxadinho no andar de cima"


def hist_roomtop(s, rng, e):
    """two-storey home with a partially completed rooftop room (columns + brick infill)."""
    q = front_param(s["vols"][0]["poly"], e)
    base = dict(poly=s["vols"][0]["poly"], f0=0, f1=2, roof="flat", col=s["col"], par=rng.choice([0.3, 0.55]), par_edges=[0, 1, 3] if rng.random() < 0.6 else None)
    if base["par_edges"] is None:
        del base["par_edges"]
    fr = _sub(q, *region_back(rng, rng.uniform(0.3, 0.42), rng.choice(["left", "right"])))
    vols = [base, dict(poly=fr, f0=2, f1=3, roof="frame", kind="frame", col=s["col"])]
    return vols, "sobrado com quarto na laje ainda inacabado"


def hist_overhang(s, rng, e, free):
    """upper floor extending over part of the ground floor (modest 0.4 m cantilever slab)."""
    poly = s["vols"][0]["poly"]
    q = front_param(poly, e)
    ok = outside_free(poly, e, 0.4, free) and min(dims(poly)) > 4.2
    u0 = rng.choice([0.0, 0.25])
    up = _sub(q, u0, u0 + 0.7, 0.0, rng.uniform(0.65, 0.85))
    if ok:
        a, t, nn, ln = edge_frame(poly, e)
        up[0] = (up[0][0] + nn[0] * 0.4, up[0][1] + nn[1] * 0.4)
        up[1] = (up[1][0] + nn[0] * 0.4, up[1][1] + nn[1] * 0.4)
    vols = [dict(poly=poly, f0=0, f1=1, roof="flat", col=s["col"], par=0.3),
            dict(poly=up, f0=1, f1=2, roof=rng.choice(["flat", "mono_S"]), col=s["col"] if rng.random() < 0.6 else "brick", par=0.3)]
    return vols, "andar superior avancando sobre parte do terreo" if ok else "andar superior sobre parte do terreo"


def hist_phases(s, rng, e):
    """two construction phases: painted ground floor, unpainted brick upper floor with its own tile roof."""
    q = front_param(s["vols"][0]["poly"], e)
    up = _sub(q, *region_back(rng, rng.uniform(0.6, 0.78)))
    vols = [dict(poly=s["vols"][0]["poly"], f0=0, f1=1, roof="flat", col=s["col"], par=0.3),
            dict(poly=up, f0=1, f1=2, roof=rng.choice(["mono_N", "mono_S", "mono_E"]), col="brick")]
    return vols, "duas fases de obra: terreo pintado, andar de tijolo aparente"


def hist_rebar(s, rng, e):
    """modest single-storey home with an unfinished concrete roof and exposed reinforcement."""
    return [dict(poly=s["vols"][0]["poly"], f0=0, f1=1, roof="slab_rebar", col=s["col"])], "casa terrea com laje inacabada e ferragem exposta"


def hist_laundry(s, rng, e):
    """two-storey residence with a rooftop laundry / utility space (partial walls + small room + tank)."""
    poly = s["vols"][0]["poly"]
    vols = [dict(poly=poly, f0=0, f1=2, roof="flat", col=s["col"], par=rng.choice([0.3, 0.55]),
                 rwall=[((e + 2) % 4, 0.1, 0.65, 1.2), ((e + 1) % 4, 0.55, 1.0, 1.2)])]
    return vols, "sobrado com area de servico / lavanderia na laje"


def hist_three_phases(s, rng, e, n4=False):
    """three-storey structure built in phases: 2 storeys full, third partial in another finish, fourth (if any) only a frame."""
    poly = s["vols"][0]["poly"]
    q = front_param(poly, e)
    v0 = dict(poly=poly, f0=0, f1=2, roof="flat", col=s["col"], par=0.3)
    q3 = _sub(q, *region_back(rng, rng.uniform(0.55, 0.72)))
    v1 = dict(poly=q3, f0=2, f1=3, roof="flat" if (n4 or rng.random() < 0.5) else "mono_S", col="brick" if rng.random() < 0.5 else s["col"], par=0.3)
    vols = [v0, v1]
    if n4:
        q4 = _sub(q3, 0.1, 0.8, 0.35, 0.95)
        vols.append(dict(poly=q4, f0=3, f1=4, roof="flat", col=s["col"], par=0.3))
    else:
        if rng.random() < 0.55:
            q4 = _sub(q3, *region_back(rng, 0.45, rng.choice(["left", "right"])))
            vols.append(dict(poly=q4, f0=3, f1=4, roof="frame", kind="frame", col=s["col"]))
    return vols, "estrutura construida em fases (andares parciais, topo inacabado)"


def style_windows(rng, asym=True):
    return dict(w=rng.choice([0.7, 0.9, 1.1]), h=rng.choice([0.9, 1.1, 1.4]), sp=rng.choice([2.2, 3.0, 3.8]), skip=rng.choice([0.2, 0.3, 0.45]),
                sill=rng.choice([0.9, 1.1, 1.3]), bias=rng.choice([0.4, 0.7, 1.0]) if asym else 0.0, var=True)


def refine():
    rng = random.Random(SEED5)
    free = _blocked_free(V3.GEN)
    specs = copy.deepcopy(V4_SPECS)
    byid = {s["id"]: s for s in specs}
    adj = touching_pairs(specs)
    streetk = {s["id"]: street_val(*s["access"])[1] for s in specs}
    reasons = {}

    def mark(sid, why):
        reasons.setdefault(sid, []).append(why)

    # ---- 1. detect apartment-like buildings
    for s in specs:
        sid, n = s["id"], closed_n(s)
        w, d = dims(s["vols"][0]["poly"]) if len(s["vols"][0]["poly"]) == 4 else (9, 9)
        nonframe = [v for v in s["vols"] if v.get("kind") != "frame"]
        if n >= 3:
            mark(sid, "3-4 pavimentos empilhados")
        if n >= 3 and min(w, d) < 5.6:
            mark(sid, "torre estreita")
        if len(nonframe) == 1 and nonframe[0]["f1"] >= 2 and nonframe[0]["roof"] in ("flat", "flat_open"):
            mark(sid, "caixa de apartamento (dois pavimentos identicos, laje plana)")
    for sid, nb in adj.items():
        a = byid[sid]
        for o in nb:
            b = byid[o]
            if sid < o and closed_n(a) == closed_n(b) and a["vols"][-1]["roof"] == b["vols"][-1]["roof"] and closed_n(a) >= 2:
                mark(o, "vizinho colado identico (altura e cobertura)")
    for s in specs:
        if s["kind"] == "row" and streetk[s["id"]] in (1, 2) and rng.random() < 0.55:
            mark(s["id"], "fileira da frente uniforme")
    # ---- 2. apply histories
    for s in specs:
        sid = s["id"]
        if sid not in reasons or len(s["vols"][0]["poly"]) != 4:
            continue
        n = closed_n(s)
        e = s["door"][1]
        poly = s["vols"][0]["poly"]
        w, d = dims(poly)
        why_hist = None
        vols = None
        heavy = any(r in ("3-4 pavimentos empilhados", "torre estreita") for r in reasons[sid])
        box = any(r.startswith("caixa") for r in reasons[sid])
        if heavy:
            keep4 = n >= 4 and sid in sorted(x["id"] for x in specs if closed_n(x) >= 4)[:2] and min(w, d) >= 5.2
            if n >= 3 and (min(w, d) < 5.0 or not keep4):
                vols, why_hist = hist_three_phases(s, rng, e, n4=keep4)
            else:
                vols, why_hist = hist_three_phases(s, rng, e, n4=keep4)
        elif box:
            c = rng.choice(["addition", "roomtop", "overhang", "phases", "laundry"])
            if c == "addition":
                vols, why_hist = hist_addition(s, rng, e)
            elif c == "roomtop":
                vols, why_hist = hist_roomtop(s, rng, e)
            elif c == "overhang":
                vols, why_hist = hist_overhang(s, rng, e, free)
            elif c == "phases":
                vols, why_hist = hist_phases(s, rng, e)
            else:
                vols, why_hist = hist_laundry(s, rng, e)
        else:
            # neighbour twin or front row: change the roof form / height relation, add front articulation
            top = s["vols"][-1]
            if n == 1 and rng.random() < 0.45:
                vols, why_hist = hist_rebar(s, rng, e)
            elif n == 1 and rng.random() < 0.5:
                vols = copy.deepcopy(s["vols"])
                vols[0]["roof"] = rng.choice(["mono_N", "mono_S", "mono_E", "mono_W", "gable_x"] if _is_rect(poly) else ["mono_N", "mono_S", "mono_E", "mono_W"])
                why_hist = "mudanca de forma de cobertura em relacao ao vizinho"
            elif n >= 2 and rng.random() < 0.5:
                vols, why_hist = hist_phases(s, rng, e) if rng.random() < 0.5 else hist_addition(s, rng, e)
            else:
                vols = copy.deepcopy(s["vols"])
                for v in vols:
                    if v["roof"] in ("flat", "flat_open") and v.get("kind") != "frame":
                        v["par"] = rng.choice([0.3, 0.9])
                        v["par_edges"] = [0, 1, 3] if rng.random() < 0.5 else [0]
                        if rng.random() < 0.5:
                            v["roof"] = "flat"
                            v.pop("rwall", None)
                why_hist = "variacao de platibanda e altura de laje"
        s["vols"] = vols
        tank, room = pick_tank_room(vols, rng, 0.5, 0.0)
        s["tank"], s["room"] = tank, room
        s["wstyle"] = style_windows(rng, True)
        s["hts"] = [rng.choice([2.6, 2.8, 3.0])] + [rng.choice([2.5, 2.6, 2.7]) for _ in range(5)]
        # windows: exposed edges of the new volumes (ground volume keeps the v4 rule)
        win = []
        for vi, v in enumerate(vols):
            if v.get("kind") == "frame":
                continue
            pv = v["poly"]
            for ei in range(len(pv)):
                aa, tt, nn, ll = edge_frame(pv, ei)
                if ll < 1.6:
                    continue
                if vi == 0:
                    mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 0.5, aa[1] + tt[1] * ll / 2 + nn[1] * 0.5
                    i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                    if ei != e and not free[i][j] and street_val(mx, my)[0] > 0.1:
                        continue
                win.append((vi, ei))
        s["win"] = win
        s["balcony"] = []
        for vi, v in enumerate(vols):
            if v["f0"] <= 1 < v["f1"] and v.get("kind") != "frame" and rng.random() < 0.3:
                pv = v["poly"]
                for ei in range(len(pv)):
                    aa, tt, nn, ll = edge_frame(pv, ei)
                    if ll < 3.0 or (vi == 0 and ei == e):
                        continue
                    mx, my = aa[0] + tt[0] * ll / 2 + nn[0] * 1.3, aa[1] + tt[1] * ll / 2 + nn[1] * 1.3
                    i, j = int(clamp(mx / G, 0, NG - 1)), int(clamp(my / G, 0, NG - 1))
                    if free[i][j] and not OBS[i][j] and 0.6 < mx < SIZE - 0.6 and 0.6 < my < SIZE - 0.6:
                        s["balcony"].append((vi, ei, rng.choice([0.35, 0.65]), min(1.6, ll - 0.8)))
                        break
                if s["balcony"]:
                    break
        mark(sid, "-> " + why_hist)
    # ---- 3. front row individuality: awnings on selected entrances (no plot / road change)
    for s in specs:
        if s["kind"] == "row" and streetk[s["id"]] in (1, 2) and s["vols"][0]["f1"] <= 2 and rng.random() < 0.5 and not s.get("shop"):
            poly = s["vols"][0]["poly"]
            e = s["door"][1]
            if outside_free(poly, e, 0.8, free) and edge_frame(poly, e)[3] >= 3.2:
                s["awning"] = round(rng.choice([0.6, 0.8]), 2)
                reasons.setdefault(s["id"], []).append("+ marquise sobre a entrada")
    for sid, r in reasons.items():
        LOG[sid] = r
    return specs


SPECS = refine()
V3.SPECS = SPECS
V3.FOOTPRINTS = {s["id"]: s["vols"][0]["poly"] for s in SPECS}
MODIFIED = sorted(LOG)

CAMERAS = {
    "A1_Aerial": ((-22.0, -28.0, 52.0), (30.0, 26.0, 3.0), 26),
    "A2_FromFrontDoor": ((25.9, 16.15, 4.1), (13.5, 17.6, 3.0), 17),
    "A3_FrontRow": cam_along("P", 0.62, 0.30, 1.8, 20),
    "A6_Skyline": ((30.0, -26.0, 9.0), (30.0, 30.0, 5.5), 30),
    "A7_Skyline_West": ((-24.0, 30.0, 11.0), (30.0, 30.0, 6.0), 30),
}

if __name__ == "__main__":
    import collections
    c = collections.Counter(closed_n(s) for s in SPECS)
    print(len(SPECS), "modified", len(MODIFIED), {k: c[k] for k in sorted(c)})
    out = Path(__file__).resolve().parents[1] / "previews" / "neighborhood_stageA_v5"
    out.mkdir(parents=True, exist_ok=True)
    (out / "modifications_v5.json").write_text(json.dumps(LOG, indent=1, ensure_ascii=False), encoding="utf-8")
