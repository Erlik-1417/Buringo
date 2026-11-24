"""Stage A milestone 3: residential plot plan for the whole 60 x 60 m neighbourhood (planning only - no geometry).

    python tools/plot_plan_stageA.py [--out plans/stageA_plot_plan_r1.json] [--img previews/plot_plan_r1]

Writes the plot data (JSON), a top-down plan image (+ one zoom per development area) and prints a summary.
Uses src/favela_res (parcels, families rules, unit builder for the approved V2 obstacles) and the v3 layout read-only.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from favela_res import parcels as PC  # noqa: E402
from favela_res.core import L, H  # noqa: E402
from favela_res.site import to_world, unit_ffl, world_rect  # noqa: E402
from favela_res.unit import build_unit  # noqa: E402
from favela_res.data.composition_v2 import UNITS as V2  # noqa: E402


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def v2_obstacles():
    obs, info = [], {}
    for u in V2:
        ffl = unit_ffl(u)
        gz = lambda x, y, u=u, ffl=ffl: L.ground_z(*to_world(u, x, y)) - ffl  # noqa: E731
        _, inf = build_unit(u, gz)
        fp = world_rect(u, (0, 0, u["W"], u["D"]))
        obs.append((fp, 0.6))
        extra = []
        if "ext_stair_strip" in inf:
            extra.append(world_rect(u, inf["ext_stair_strip"]))
        if "tank_tower_local" in inf:
            tx, ty = inf["tank_tower_local"]
            extra.append(world_rect(u, (tx - 0.6, ty - 0.6, tx + 0.6, ty + 0.6)))
        b = u.get("balcony")
        if b:
            extra.append(world_rect(u, (b["x0"], -b["depth"], b["x1"], 0.0)))
        for e in extra:
            obs.append((e, 0.4))
        info[u["id"]] = dict(footprint=fp, extras=extra, family=u.get("family"), storeys=len(u["floors"]))
    return obs, info


def side_free(site, lot, lots, which):
    """Is there a >= 0.95 m free strip beside the plot (for an external stair) over the first 5 m of depth?"""
    o, ax, ay, w = lot["origin"], lot["x_axis"], lot["y_axis"], lot["W"]
    base = 0.0 if which == "left" else w
    sgn = -1 if which == "left" else 1
    for v in [0.4 + 0.5 * q for q in range(10)]:
        if v > min(lot["lot_D"], 5.2):
            break
        for off in (0.3, 0.6, 0.95):
            x = o[0] + ax[0] * (base + sgn * off) + ay[0] * v
            y = o[1] + ax[1] * (base + sgn * off) + ay[1] * v
            if not site.ok(x, y) or any(L.pip(x, y, q["lot"]) for q in lots if q is not lot and q["bbox"][0] - 1 < x < q["bbox"][2] + 1 and q["bbox"][1] - 1 < y < q["bbox"][3] + 1):
                return False
    return True


def in_corridor(poly):
    for name, a, b in PC.SIGHTLINES:
        for p in poly + [((poly[0][0] + poly[2][0]) / 2, (poly[0][1] + poly[2][1]) / 2)]:
            if L.seg_dist_pt(p[0], p[1], a[0], a[1], b[0], b[1]) < PC.SIGHT_BUFFER:
                return name
    return None


def main():
    out = ROOT / arg("--out", "plans/stageA_plot_plan_r1.json")
    img = ROOT / arg("--img", "previews/plot_plan_r1")
    obs, v2info = v2_obstacles()
    site, allp = PC.generate(obs)
    becos = [l for l in allp if l["use"] == "beco"]
    lots = [l for l in allp if l["use"] != "beco"]
    # ------------------------------------------------------------------ ids, areas, clusters
    for lot in lots:
        c = lot["lot"]
        lot["centre"] = (round(sum(p[0] for p in c) / 4, 2), round(sum(p[1] for p in c) / 4, 2))
        lot["area"] = PC.area_of(*lot["centre"])
    order = sorted(lots, key=lambda q: (q["area"], q["street"], q["cluster"], q["s"]))
    cnt = {}
    for lot in order:
        cnt[lot["area"]] = cnt.get(lot["area"], 0) + 1
        lot["id"] = f"{lot['area']}{cnt[lot['area']]:02d}"
    clusters = {}
    for lot in sorted(lots, key=lambda q: (q["cluster"], q["s"])):
        clusters.setdefault(lot["cluster"], []).append(lot)
    # ------------------------------------------------------------------ families, storeys, levels
    k = 0
    for cid, mem in clusters.items():
        for i, lot in enumerate(mem):
            k += 1
            first, last = i == 0, i == len(mem) - 1
            free_l = first and side_free(site, lot, lots, "left")
            free_r = last and side_free(site, lot, lots, "right")
            lot["party"] = [s for s, attached in (("left", not first), ("right", not last)) if attached]
            w, d = lot["bld_W"], lot["bld_D"]
            if lot["use"] == "shop":
                fam, st = "D_low", 1
            elif (free_l or free_r) and d >= 5.5 and w >= 4.8:
                fam = "C_expand"
                st = 3 if (w >= 5.6 and d >= 6.0) else 2
                lot["stair_side"] = "left" if free_l else "right"
            elif PC.busy_front(L.STREET[lot["street"]], *lot["centre"]) and k % 3 == 0:
                fam, st = "D_low", 1
            elif k % 6 == 0:
                fam, st = "Old_plastered", 2
            elif k % 8 == 3 and (free_l or free_r or first or last):
                fam, st = "D_sheet", 2
            else:
                fam = "D_row"
                st = 3 if (k % 4 == 1 and w >= 5.6 and d >= 6.0) else 2
            cap = in_corridor(lot["bld"])
            if cap and st > 2:
                st = 2
            lot["sightline"] = cap
            lot["family"], lot["storeys"] = fam, st
            lot["units"] = 0 if lot["use"] == "shop" else (2 if (fam == "C_expand" and st >= 3 and lot.get("stair_side")) else 1)
            if lot["rear"]:                              # casa de fundos: lower and calmer than the street house
                rf = lot["rear"]
                rf["family"], rf["storeys"] = ("D_low", 1) if k % 3 == 0 else ("D_row", 2)
                if cap:
                    rf["storeys"] = min(rf["storeys"], 2)
                lot["units"] += 1
                ur = [L.ground_z(*pt) for pt in rf["poly"]]
                rf["slope_m"] = round(max(ur) - min(ur), 2)
            # levels: front ground, highest ground under the building, floor level and steps (as unit_ffl)
            o, ax, ay = lot["origin"], lot["x_axis"], lot["y_axis"]
            front = [L.ground_z(o[0] + ax[0] * w * a / 8 - ay[0] * 0.4, o[1] + ax[1] * w * a / 8 - ay[1] * 0.4) for a in range(9)]
            under = [L.ground_z(o[0] + ax[0] * w * a / 6 + ay[0] * d * b / 6, o[1] + ax[1] * w * a / 6 + ay[1] * d * b / 6) for a in range(7) for b in range(7)]
            ffl = max(max(front) + 0.12, max(under) - 0.45)
            lot["ground_front_m"] = round(min(front), 2)
            lot["ffl_m"] = round(ffl, 2)
            lot["slope_under_building_m"] = round(max(under) - min(under), 2)
            lot["entrance_risers"] = math.ceil(max(0.0, ffl - sum(front) / len(front)) / 0.18 - 1e-9)
    # ------------------------------------------------------------------ flags (difficult / unusual plots)
    for lot in lots:
        f = []
        if lot["use"] == "shop":
            f.append("small: shop/utility only (R1)")
        if lot["W"] < 4.8 and lot["use"] == "home":
            f.append("narrow frontage < 4.8 m")
        if lot["slope_under_building_m"] > 1.0:
            f.append(f"steep: {lot['slope_under_building_m']} m fall under the building (stepped foundation)")
        if lot["entrance_risers"] > 4:
            f.append(f"raised entrance: {lot['entrance_risers']} risers")
        if lot["lot_D"] - lot["bld_D"] > 2.5:
            f.append(f"deep lot: {round(lot['lot_D'] - lot['bld_D'], 1)} m back yard")
        if lot["bld_D"] < 5.2 and lot["use"] == "home" and not lot["rear"]:
            f.append("shallow building depth < 5.2 m")
        if lot["sightline"]:
            f.append(f"height cap 2 storeys (sightline: {lot['sightline']})")
        if lot["rear"]:
            f.append(f"rear house (casa de fundos) {lot['rear']['W']} x {lot['rear']['D']} m via 0.9 m corridor")
            if lot["rear"]["slope_m"] > 1.0:
                f.append(f"steep rear house: {lot['rear']['slope_m']} m fall")
        mem = clusters[lot["cluster"]]
        if len(mem) == 1 and not lot.get("infill"):
            f.append("isolated (single-plot cluster)")
        if lot.get("beco"):
            f.append(f"interior plot reached by a {lot['beco_len']} m beco (1.0 m wide)")
        lot["flags"] = f
    # ------------------------------------------------------------------ circulation and access checks
    checks = []
    def front_pts(l):
        o, ax, ay, w = l["origin"], l["x_axis"], l["y_axis"], l["W"]
        return [(o[0] + ax[0] * (0.03 + (w - 0.06) * q / 20) + ay[0] * 0.03, o[1] + ax[1] * (0.03 + (w - 0.06) * q / 20) + ay[1] * 0.03) for q in range(21)]
    in_street = [l["id"] for l in lots if any(site.street(*p) < 0.2 for p in front_pts(l))]
    checks.append(dict(name="no plot touches a street (front edge >= 0.2 m from every street)", ok=not in_street, value=in_street))
    ov = []
    for i in range(len(lots)):
        for j in range(i + 1, len(lots)):
            a, b = lots[i], lots[j]
            if a["bbox"][0] > b["bbox"][2] or b["bbox"][0] > a["bbox"][2] or a["bbox"][1] > b["bbox"][3] or b["bbox"][1] > a["bbox"][3]:
                continue
            if L.sat_pen(a["lot"], b["lot"]) > 0.02:
                ov.append((a["id"], b["id"]))
    checks.append(dict(name="no overlapping lots", ok=not ov, value=ov))
    v2ov = [(l["id"], uid) for l in lots for uid, v in v2info.items() if L.poly_dist(l["lot"], v["footprint"]) < 0.55]
    checks.append(dict(name="approved V2 units kept (>= 0.6 m to every new lot)", ok=not v2ov, value=v2ov))
    door_bad = []
    for l in lots:
        o, ax, ay = l["origin"], l["x_axis"], l["y_axis"]
        door = (o[0] + ax[0] * l["W"] / 2 - ay[0] * 0.3, o[1] + ax[1] * l["W"] / 2 - ay[1] * 0.3)
        l["door_access"] = (round(door[0], 2), round(door[1], 2))
        # walk from the door point towards the nearest street: must reach street within 1.8 m without crossing a lot
        best = None
        for ang in range(0, 360, 10):
            dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            t = 0.0
            while t < 1.8:
                t += 0.1
                x, y = door[0] + dx * t, door[1] + dy * t
                if any(L.pip(x, y, q["lot"]) for q in lots if q["bbox"][0] - 0.5 < x < q["bbox"][2] + 0.5 and q["bbox"][1] - 0.5 < y < q["bbox"][3] + 0.5):
                    break
                if site.street(x, y) < 0:
                    best = t if best is None else min(best, t)
                    break
        if best is None and l.get("beco"):
            best = l["beco_len"] + 0.3                  # reached through its reserved beco (checked free when reserved)
        l["door_to_street_m"] = round(best, 2) if best is not None else None
        if best is None:
            door_bad.append(l["id"])
    checks.append(dict(name="every plot entrance reaches a street on open ground (<= 1.8 m, or through its reserved beco)", ok=not door_bad, value=door_bad))
    bov = [(b["id"], l["id"]) for b in becos for l in lots if L.sat_pen(b["lot"], l["lot"]) > 0.02]
    checks.append(dict(name="reserved becos stay clear of every lot", ok=not bov, value=bov))
    for l in lots:
        if l["rear"]:
            l["rear"]["access"] = "0.9 m corridor inside the lot from the street front to a 1 m patio"
    prot = []
    for hid, e in L.EXISTING.items():
        if e["door_access"]:
            d = min(L.poly_dist(l["lot"], [e["door_access"]] * 3) for l in lots)
            prot.append((hid, round(d, 2)))
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    ox0, ox1 = L.MARKET["opening_x"]
    mk = min(L.poly_dist(l["lot"], [((ox0 + ox1) / 2, my0 - 0.5)] * 3) for l in lots)
    prot.append(("M1 opening", round(mk, 2)))
    checks.append(dict(name="protected entrances (H1 player home, H2, Mercadinho) keep >= 2 m clear", ok=all(d >= 2.0 for _, d in prot), value=prot))
    cb = [(c[0], round(min(L.poly_dist(l["lot"], [c[1]] * 3) for l in lots), 2)) for c in L.CONNECTIONS]
    checks.append(dict(name="all 13 edge connections to the future 150 x 150 m map stay clear (>= 1.5 m)", ok=all(d >= 1.45 for _, d in cb), value=cb))
    # street network connectivity (lots never occupy street cells, but verify on the plan grid)
    n = site.n
    hx, hy = L.EXISTING["H1"]["door_access"]          # nearest street cell to the player-home doorstep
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
    fam_bad = [l["id"] for l in lots if l["use"] == "home" and (min(l["bld_W"], l["bld_D"]) < 4.3 or l["bld_W"] * l["bld_D"] < 24)]
    fam_bad += [l["id"] + "-rear" for l in lots if l["rear"] and (min(l["rear"]["W"], l["rear"]["D"]) < 4.3 or l["rear"]["W"] * l["rear"]["D"] < 24)]
    checks.append(dict(name="independent homes meet the 4.3 m / 24 m2 guideline (R1); smaller plots are shops/utility only", ok=not fam_bad, value=fam_bad))
    # ------------------------------------------------------------------ leftover open land and density per area
    inlot = [[False] * n for _ in range(n)]
    for l in lots:
        xs, ys = [p[0] for p in l["lot"]], [p[1] for p in l["lot"]]
        for i in range(max(0, int(min(xs) / PC.GRID)), min(n, int(max(xs) / PC.GRID) + 1)):
            for j in range(max(0, int(min(ys) / PC.GRID)), min(n, int(max(ys) / PC.GRID) + 1)):
                if L.pip((i + 0.5) * PC.GRID, (j + 0.5) * PC.GRID, l["lot"]):
                    inlot[i][j] = True
    v2cells = [[False] * n for _ in range(n)]
    for uid, v in v2info.items():
        fp = v["footprint"]
        xs, ys = [p[0] for p in fp], [p[1] for p in fp]
        for i in range(max(0, int(min(xs) / PC.GRID)), min(n, int(max(xs) / PC.GRID) + 1)):
            for j in range(max(0, int(min(ys) / PC.GRID)), min(n, int(max(ys) / PC.GRID) + 1)):
                if L.pip((i + 0.5) * PC.GRID, (j + 0.5) * PC.GRID, fp):
                    v2cells[i][j] = True
    open_cells = [[site.free[i][j] and not inlot[i][j] for j in range(n)] for i in range(n)]
    seen = [[False] * n for _ in range(n)]
    opens = []
    for i in range(n):
        for j in range(n):
            if open_cells[i][j] and not seen[i][j]:
                st, cells = [(i, j)], []
                seen[i][j] = True
                while st:
                    a, b = st.pop()
                    cells.append((a, b))
                    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        q = (a + da, b + db)
                        if 0 <= q[0] < n and 0 <= q[1] < n and open_cells[q[0]][q[1]] and not seen[q[0]][q[1]]:
                            seen[q[0]][q[1]] = True
                            st.append(q)
                ar = len(cells) * PC.GRID ** 2
                if ar >= 15:
                    cx = sum((a + 0.5) * PC.GRID for a, b in cells) / len(cells)
                    cy = sum((b + 0.5) * PC.GRID for a, b in cells) / len(cells)
                    xs, ys = [(a + 0.5) * PC.GRID for a, b in cells], [(b + 0.5) * PC.GRID for a, b in cells]
                    opens.append(dict(area=PC.area_of(cx, cy), centre=(round(cx, 1), round(cy, 1)), m2=round(ar, 1),
                                      extent=(round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)), cells=cells))
    opens.sort(key=lambda o: -o["m2"])
    for k_, o in enumerate(opens):
        o["id"] = f"OS{k_ + 1:02d}"
        cs = o["cells"][::3]
        touch = sorted(set(l["id"] for l in lots for (a_, b_) in cs
                           if l["bbox"][0] - 0.4 < (a_ + 0.5) * PC.GRID < l["bbox"][2] + 0.4 and l["bbox"][1] - 0.4 < (b_ + 0.5) * PC.GRID < l["bbox"][3] + 0.4
                           and L.poly_dist(l["lot"], [((a_ + 0.5) * PC.GRID, (b_ + 0.5) * PC.GRID)] * 3) < 0.3))
        near_st = sum(1 for (a_, b_) in cs if 0 <= site.sv[a_][b_] < 1.2) / max(1, len(cs))
        o["touching_plots"] = touch
        if o["m2"] <= 30 and touch:
            o["use"] = f"back yard / quintal of {touch[0]}"
        elif o["m2"] <= 60:
            o["use"] = "quiet space: small garden, laundry court or play corner" + (" on the street" if near_st > 0.2 else " (inner)")
        else:
            o["use"] = "large leftover - REVIEW (narrow / irregular land between lanes; garden, terraces or future annexes)"
    dens = {}
    for code, name in PC.AREAS:
        nonstreet = built = lotc = 0
        for i in range(n):
            x = (i + 0.5) * PC.GRID
            for j in range(n):
                y = (j + 0.5) * PC.GRID
                if PC.area_of(x, y) != code or site.sv[i][j] < 0:
                    continue
                nonstreet += 1
                lotc += inlot[i][j]
        bld = sum(l["bld_W"] * l["bld_D"] + (l["rear"]["W"] * l["rear"]["D"] if l["rear"] else 0) for l in lots if l["area"] == code)
        v2b = sum(u["W"] * u["D"] for u in V2) if code == "A" else 0.0
        prot_b = sum((e["rect"][2] - e["rect"][0]) * (e["rect"][3] - e["rect"][1]) for e in L.EXISTING.values()) + (mx1 - mx0) * (my1 - my0) if code == "A" else 0.0
        ns = nonstreet * PC.GRID ** 2
        al = [l for l in lots if l["area"] == code]
        dens[code] = dict(name=name, non_street_ground_m2=round(ns), new_plots=len(al),
                          new_homes=sum(1 for l in al if l["use"] == "home"), rear_houses=sum(1 for l in al if l["rear"]), small_shop_plots=sum(1 for l in al if l["use"] == "shop"),
                          residential_units=sum(l["units"] for l in al), new_building_footprint_m2=round(bld),
                          building_share_incl_existing=round((bld + v2b + prot_b) / ns, 3) if ns else None,
                          lot_share_new=round(lotc * PC.GRID ** 2 / ns, 3) if ns else None,
                          open_spaces_ge_15m2=[o["id"] for o in opens if o["area"] == code],
                          storeys={s_: sum(1 for l in al if l["storeys"] == s_) for s_ in (1, 2, 3, 4)},
                          families={f: sum(1 for l in al if l["family"] == f) for f in ("C_expand", "D_row", "D_low", "D_sheet", "Old_plastered")})
    # ------------------------------------------------------------------ write JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    data = dict(version="stageA_plot_plan_r1", generator="src/favela_res/parcels.py + tools/plot_plan_stageA.py", date="2026-11-19",
                rules=dict(widths=PC.WIDTHS, cluster_sizes=PC.CLUSTER, passage_m=PC.PASSAGE, lot_max_m=PC.LOT_MAX, building_depth_max_m=PC.BLD_MAX,
                           home_guideline=f"{PC.HOME_MIN_SIDE} m / {PC.HOME_MIN_AREA} m2 (R1)", aprons=PC.APRON, sightlines=PC.SIGHTLINES, sight_buffer_m=PC.SIGHT_BUFFER),
                v2_units_kept={uid: dict(family=v["family"], storeys=v["storeys"]) for uid, v in v2info.items()},
                plots=[{k_: v for k_, v in l.items() if k_ not in ("bbox",)} for l in sorted(lots, key=lambda q: q["id"])],
                becos=[dict(id=b["id"], length_m=b["lot_D"], polygon=b["lot"]) for b in becos],
                open_spaces=[{k_: v for k_, v in o.items() if k_ != "cells"} for o in opens], areas=dens, checks=checks,
                passed=all(c["ok"] for c in checks))
    out.write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    print("WROTE", out, "plots", len(lots), "passed", data["passed"])
    for c in checks:
        print("CHECK", "OK " if c["ok"] else "FAIL", c["name"], "" if c["ok"] else str(c["value"])[:300])
    for code, dd in dens.items():
        print("AREA", code, {k_: v for k_, v in dd.items() if k_ not in ("name",)})
    print("OPEN", [(o["id"], o["area"], o["m2"], o["use"][:40]) for o in opens[:25]])
    draw(site, lots, v2info, opens, img, becos)


def draw(site, lots, v2info, opens, img, becos=()):
    from PIL import Image, ImageDraw, ImageFont
    S = 40
    W = int(L.SIZE * S)
    LEG = 720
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
    zmin, zmax = -0.5, 6.5
    n = site.n
    g = PC.GRID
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
                gi, gj = int(x / L.G), int(y / L.G)
                if L.EDGE[gi][gj]:
                    col = (150, 112, 82)
            d.rectangle([P(x - g / 2, y + g / 2), P(x + g / 2, y - g / 2)], fill=col)
    # contours every 1 m
    for i in range(0, n - 1):
        for j in range(0, n - 1):
            x, y = (i + 0.5) * g, (j + 0.5) * g
            z0, z1, z2 = L.ground_z(x, y), L.ground_z(x + g, y), L.ground_z(x, y + g)
            if math.floor(z0) != math.floor(z1) or math.floor(z0) != math.floor(z2):
                if site.sv[i][j] >= 0:
                    d.point(P(x, y), fill=(140, 120, 95))
    d.polygon([P(*p) for p in L.PLAZA], fill=(176, 200, 160), outline=(90, 120, 80))
    for k, srec in json.load(open(ROOT / "favela_neighborhood_60x60_stageA_v3.layout.json"))["stairs"].items():
        a, b = srec["bottom"], srec["top"]
        d.line([P(*a), P(*b)], fill=(60, 60, 60), width=int(srec["width_m"] * S))
        for q in range(srec["risers"] + 1):
            t = q / srec["risers"]
            cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            d.ellipse([P(cx - 0.06, cy + 0.06), P(cx + 0.06, cy - 0.06)], fill=(230, 230, 230))
    # sightlines + landmark arrow
    for name, a, b in PC.SIGHTLINES:
        steps = int(math.dist(a, b) / 0.6)
        for q in range(0, steps, 2):
            t0, t1 = q / steps, (q + 1) / steps
            d.line([P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=(150, 40, 150), width=4)
    d.polygon([P(57.4, 59.7), P(59.7, 59.7), P(59.7, 57.4)], fill=(150, 40, 150))
    d.text(P(43.5, 59.4), "FUTURE LANDMARK ZONE ->\n(beyond NE corner, 150x150 map)", fill=(120, 20, 120), font=fmid)
    # open spaces
    for o in opens:
        for a, b in o["cells"]:
            x, y = (a + 0.5) * g, (b + 0.5) * g
            if (a + b) % 3 == 0:
                d.rectangle([P(x - g / 2, y + g / 2), P(x + g / 2, y - g / 2)], fill=(120, 170, 110))
        d.text(P(o["centre"][0] - 0.6, o["centre"][1] + 0.3), f"{o['id']}\n{o['m2']:.0f}m2", fill=(40, 90, 40), font=font)
    # protected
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
    FAMCOL = dict(C_expand=(214, 120, 52), D_row=(236, 160, 70), D_low=(244, 205, 105), D_sheet=(200, 150, 120), Old_plastered=(205, 170, 135))
    for b in becos:
        d.polygon([P(*p) for p in b["lot"]], fill=(205, 200, 190), outline=(110, 100, 90))
    for l in lots:
        d.polygon([P(*p) for p in l["lot"]], fill=(246, 232, 200), outline=(120, 100, 70))
        d.polygon([P(*p) for p in l["bld"]], fill=FAMCOL[l["family"]], outline=(60, 40, 20))
        if l["rear"]:
            rc = tuple(max(0, c - 28) for c in FAMCOL[l["rear"]["family"]])
            d.polygon([P(*p) for p in l["rear"]["poly"]], fill=rc, outline=(60, 40, 20))
            rp = l["rear"]["poly"]
            rx, ry = sum(p[0] for p in rp) / 4, sum(p[1] for p in rp) / 4
            d.text(P(rx - 0.5, ry + 0.3), f"{l['id']}r\n{l['rear']['storeys']}F", fill=(20, 20, 20), font=font)
            o_, ax_, ay_ = l["origin"], l["x_axis"], l["y_axis"]
            c0 = (o_[0] + ax_[0] * 0.45, o_[1] + ax_[1] * 0.45)
            c1 = (c0[0] + ay_[0] * (l["bld_D"] + 1.0), c0[1] + ay_[1] * (l["bld_D"] + 1.0))
            d.line([P(*c0), P(*c1)], fill=(120, 90, 50), width=2)
        o, ax, ay = l["origin"], l["x_axis"], l["y_axis"]
        a = (o[0], o[1])
        b = (o[0] + ax[0] * l["W"], o[1] + ax[1] * l["W"])
        d.line([P(*a), P(*b)], fill=(30, 30, 30), width=4)                                  # street front
        if l.get("stair_side"):
            base = 0.0 if l["stair_side"] == "left" else l["W"]
            sg = -0.45 if l["stair_side"] == "left" else 0.45
            s0 = (o[0] + ax[0] * (base + sg), o[1] + ax[1] * (base + sg))
            s1 = (s0[0] + ay[0] * 4.3, s0[1] + ay[1] * 4.3)
            d.line([P(*s0), P(*s1)], fill=(90, 50, 20), width=6)
        cx, cy = l["centre"]
        bc = l["bld"]
        bx, by = sum(p[0] for p in bc) / 4, sum(p[1] for p in bc) / 4
        d.text(P(bx - 0.55, by + 0.35), f"{l['id']}\n{l['storeys']}F", fill=(20, 20, 20), font=font)
        if l["flags"] and any(f.startswith(("small", "steep", "narrow", "raised", "shallow", "isolated")) for f in l["flags"]):
            d.ellipse([P(bx + 0.9, by + 0.9), P(bx + 1.5, by + 0.3)], fill=(210, 30, 30))
    for cid, (cx, cy), dr, note in L.CONNECTIONS:
        d.ellipse([P(cx - 0.6, cy + 0.6), P(cx + 0.6, cy - 0.6)], fill=(230, 60, 60), outline=(120, 0, 0), width=2)
        d.text(P(cx - 0.4, cy + 1.5), cid, fill=(150, 0, 0), font=fmid)
    for code, name in PC.AREAS:
        pass
    for x in (13, 53):
        d.line([P(x, 0), P(x, 37)], fill=(40, 40, 40), width=2)
    d.line([P(13, 37), P(53, 37)], fill=(40, 40, 40), width=2)
    d.line([P(0, 31), P(13, 31)], fill=(40, 40, 40), width=2)
    d.line([P(20, 37), P(20, 60)], fill=(40, 40, 40), width=2)
    d.line([P(13, 31), P(13, 37)], fill=(40, 40, 40), width=2)
    d.line([P(0, 37), P(13, 37)], fill=(40, 40, 40), width=0)
    d.line([P(42, 37), P(42, 60)], fill=(40, 40, 40), width=2)
    d.line([P(53, 37), P(60, 37)], fill=(40, 40, 40), width=2)
    for code, xy in dict(A=(14.0, 36.2), B=(1.0, 30.2), C=(1.0, 59.0), D=(21.0, 59.0), E=(43.0, 57.6), F=(53.6, 36.2)).items():
        d.text(P(*xy), f"AREA {code}", fill=(20, 20, 20), font=fbig)
    # legend
    lx = W + 30
    d.text((lx, 30), "STAGE A - RESIDENTIAL PLOT PLAN r1", fill=(0, 0, 0), font=fbig)
    d.text((lx, 75), "planning only - no geometry built", fill=(80, 80, 80), font=fmid)
    items = [((60, 105, 200), "Protected Stage-1 block (H1 = V10.1 player home)"), ((55, 165, 155), "Protected Mercadinho"),
             ((150, 75, 35), "Approved Composition V2 units (kept)"), ((214, 120, 52), "New: C_expand (phased, ext. stair)"),
             ((236, 160, 70), "New: D_row (attached row house)"), ((244, 205, 105), "New: D_low (1 storey, shop front)"),
             ((200, 150, 120), "New: D_sheet (sheet-roof upper room)"), ((205, 170, 135), "New: Old_plastered"),
             ((246, 232, 200), "Lot / back yard (quintal)"), ((205, 200, 190), "Reserved beco (1.0 m passage) to interior plots"), ((200, 140, 60), "Rear house (casa de fundos), darker; thin line = 0.9 m corridor"), ((120, 170, 110), "Open space >= 15 m2 (hatched)"),
             ((118, 118, 122), "Rua Principal road"), ((170, 170, 172), "Rua Principal sidewalk"), ((196, 194, 188), "Streets / alleys / paths"),
             ((176, 200, 160), "Plaza (largo)"), ((150, 112, 82), "Platform edge / retaining wall band"), ((230, 60, 60), "Edge connection to 150x150 map"),
             ((150, 40, 150), "Landmark sightline (plots inside: max 2 storeys)"), ((210, 30, 30), "Flag: difficult / small plot (see report)")]
    y = 120
    for col, txt in items:
        d.rectangle([lx, y, lx + 34, y + 22], fill=col, outline=(40, 40, 40))
        d.text((lx + 46, y + 2), txt, fill=(0, 0, 0), font=font)
        y += 34
    d.text((lx, y + 10), "Thick black line = street front.  Brown bar = external stair side.\n'2F' = proposed storeys.  Terrain tint darker = higher.\nDots = 1 m contour.  Grey bars with dots = v3 stairs.", fill=(0, 0, 0), font=font)
    y += 90
    d.line([(lx, y + 20), (lx + 10 * S, y + 20)], fill=(0, 0, 0), width=6)
    for q in range(11):
        d.line([(lx + q * S, y + 12), (lx + q * S, y + 28)], fill=(0, 0, 0), width=2)
    d.text((lx, y + 34), "0                 5                10 m", fill=(0, 0, 0), font=font)
    d.polygon([(lx + 600, y - 20), (lx + 585, y + 25), (lx + 615, y + 25)], fill=(0, 0, 0))
    d.text((lx + 594, y + 30), "N", fill=(0, 0, 0), font=fmid)
    img.mkdir(parents=True, exist_ok=True)
    im.save(img / "plot_plan_r1_overview.png")
    zooms = dict(A=(12.5, -0.5, 53.5, 37.5), B=(-0.5, -0.5, 16, 32), C=(-0.5, 29, 21.5, 60.5), D=(17, 34, 43.5, 60.5), E=(39, 34, 60.5, 60.5), F=(36, -0.5, 60.5, 38))
    for code, (x0, y0, x1, y1) in zooms.items():
        crop = im.crop((int(x0 * S), int((L.SIZE - y1) * S), int(x1 * S), int((L.SIZE - y0) * S)))
        f = 1.6 if code != "A" else 1.0
        crop = crop.resize((int(crop.width * f), int(crop.height * f)))
        crop.save(img / f"plot_plan_r1_area_{code}.png")
    print("IMAGES", img)


if __name__ == "__main__":
    main()
