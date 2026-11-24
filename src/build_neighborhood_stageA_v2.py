"""Stage A revision v2 (organic layout) of the 60 x 60 m favela district blockout (Blender 5.x, bpy).

    blender -b favela_stage1_v10_home.blend --python-exit-code 1 --python src/build_neighborhood_stageA_v2.py -- \
        --out favela_neighborhood_60x60_stageA_v2.blend

Same base as v1 (the approved v10 home block is only PARENTED to one empty, mesh data untouched). The v1 builder is
reused for the pieces that do not change (collections, materials, stairs, market, markers, text); the plan-dependent
pieces (polygon terrain, bent lanes, polyline walls, multi-volume buildings, props) are rebuilt here from
neighborhood_layout_v2. The base file and the v1 result are never overwritten. Deterministic (fixed seed).
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh  # noqa: F401  (used by the reused v1 props helper)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import neighborhood_layout_v2 as L  # noqa: E402
import build_neighborhood_stageA as B1  # noqa: E402

B1.L = L  # the reused v1 functions now read the v2 layout
Acc = B1.Acc
log = B1.log
SEED = 20261119
BASE_NAME = "favela_stage1_v10_home.blend"


# ----------------------------------------------------------------------------- 2-D helpers
def area(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def ccw(p):
    return list(p) if area(p) > 0 else list(reversed(p))


def centroid(p):
    return (sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p))


def offset_poly(poly, d):
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*e1), math.hypot(*e2)
        n1, n2 = (e1[1] / l1, -e1[0] / l1), (e2[1] / l2, -e2[0] / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((p1[0] + (n1[0] + n2[0]) * k, p1[1] + (n1[1] + n2[1]) * k))
    return out


def edge_frame(poly, i):
    a, b = poly[i], poly[(i + 1) % len(poly)]
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    t = ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln)
    return a, t, (t[1], -t[0]), ln  # outward normal = right of travel for a CCW polygon


def obox(acc, a, t, n, u0, u1, d0, d1, z0, z1, mat):
    assert u1 > u0 and d1 > d0 and z1 > z0, f"{acc.name}: degenerate oriented box {(u0, u1, d0, d1, z0, z1)}"

    def P(u, d, z):
        return (a[0] + t[0] * u + n[0] * d, a[1] + t[1] * u + n[1] * d, z)
    c = [(u0, d0), (u0, d1), (u1, d1), (u1, d0)]
    acc.hexa([P(u, d, z0) for u, d in c] + [P(u, d, z1) for u, d in c], mat)


def prism(acc, poly, zb, zt, mats):
    mb, mt, ms = (mats, mats, mats) if isinstance(mats, str) else mats
    assert area(poly) > 0, f"{acc.name}: polygon not CCW"
    zf = zt if callable(zt) else (lambda x, y: zt)
    bot = [(x, y, zb) for x, y in poly]
    top = [(x, y, zf(x, y)) for x, y in poly]
    acc.poly(list(reversed(bot)), mb)
    acc.poly(top, mt)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        acc.poly([bot[i], bot[j], top[j], top[i]], ms)


# ----------------------------------------------------------------------------- terrain / lanes / walls
def build_terrain(coll):
    acc = Acc("TERRAIN_District_Zones", coll)
    for zid, polys, c0, cx, topkey in L.ZONES:
        for poly in polys:
            prism(acc, ccw(poly), L.BASE_Z, lambda x, y, c0=c0, cx=cx: c0 + cx * (x - 30.0),
                  ("BO_Wall_Concrete", f"BO_Ground_{topkey}", "BO_Wall_Concrete"))
    return acc.flush()


def lane_polygon(lane):
    kind = lane[0]
    if kind == "h":
        _, lid, name, pl, a, b, mk = lane
        poly = [(x, y + a) for x, y in pl] + [(x, y + b) for x, y in reversed(pl)]
        probe = [(x, y + a + 0.03, ) for x, y in pl] + [(x, y + b - 0.03) for x, y in reversed(pl)]
        mx = sum(x for x, _ in pl) / len(pl)
        probe = [(x + (0.03 if x < mx else -0.03), y) for x, y in probe]
    elif kind == "v":
        _, lid, name, pl, hw, mk = lane
        poly = [(x + hw, y) for x, y in pl] + [(x - hw, y) for x, y in reversed(pl)]
        my = sum(y for _, y in pl) / len(pl)
        probe = [((x + hw - 0.03), y + (0.03 if y < my else -0.03)) for x, y in pl] + \
                [((x - hw + 0.03), y + (0.03 if y < my else -0.03)) for x, y in reversed(pl)]
    else:
        _, lid, name, poly, mk = lane
        cx, cy = centroid(poly)
        probe = [(x + (cx - x) * 0.04, y + (cy - y) * 0.04) for x, y in poly]
    return lid, poly, probe, mk


def build_lanes(coll):
    acc = Acc("ROAD_District_Lanes", coll)
    for lane in L.LANES:
        lid, poly, probe, mk = lane_polygon(lane)
        zones = {L.zone_at(px, py) for px, py in probe}
        assert len(zones) == 1 and None not in zones, f"lane {lid} spans zones {zones}"
        c0, cx = L._PLANE[next(iter(zones))]
        poly = ccw(poly)
        bot = [(x, y, c0 + cx * (x - 30.0) - 0.06) for x, y in poly]
        top = [(x, y, c0 + cx * (x - 30.0) + 0.03) for x, y in poly]
        acc.poly(list(reversed(bot)), f"BO_Lane_{mk}")
        acc.poly(top, f"BO_Lane_{mk}")
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            acc.poly([bot[i], bot[j], top[j], top[i]], f"BO_Lane_{mk}")
    return acc.flush()


def build_walls(coll):
    acc = Acc("WALL_District_Retaining_Rails", coll)
    for wid, pl, side, h, gaps in L.WALLS:
        lo, hi = (0.0, 0.25) if side > 0 else (-0.25, 0.0)
        for (ax, ay), (bx, by) in zip(pl, pl[1:]):
            ln = math.hypot(bx - ax, by - ay)
            k = max(1, math.ceil(ln / 2.5))
            d = ((bx - ax) / ln, (by - ay) / ln)
            n = (-d[1], d[0])
            for s in range(k):
                sx, sy = ax + (bx - ax) * s / k, ay + (by - ay) * s / k
                ex, ey = ax + (bx - ax) * (s + 1) / k, ay + (by - ay) * (s + 1) / k
                mx, my = (sx + ex) / 2, (sy + ey) / 2
                if any(g[0] <= px <= g[2] and g[1] <= py <= g[3] for g in gaps for px, py in ((sx, sy), (mx, my), (ex, ey))):
                    continue
                zs = [L.ground_z(px + n[0] * side * 0.15, py + n[1] * side * 0.15) for px, py in ((sx, sy), (mx, my), (ex, ey))]
                z0, z1 = min(zs) - 0.15, max(zs) + h
                c = [(sx + n[0] * lo, sy + n[1] * lo), (ex + n[0] * lo, ey + n[1] * lo),
                     (ex + n[0] * hi, ey + n[1] * hi), (sx + n[0] * hi, sy + n[1] * hi)]
                acc.hexa([(x, y, z0) for x, y in c] + [(x, y, z1) for x, y in c], "BO_Wall_Concrete")
    return acc.flush()


# ----------------------------------------------------------------------------- buildings
def find_spot(poly, w, d, avoid, prefer="back_right"):
    inset = offset_poly(poly, -0.35)
    xs, ys = [p[0] for p in inset], [p[1] for p in inset]
    cands = []
    xv = min(xs)
    while xv <= max(xs) - w + 1e-9:
        yv = min(ys)
        while yv <= max(ys) - d + 1e-9:
            cands.append((xv, yv))
            yv += 0.25
        xv += 0.25
    cands.sort(key=lambda c: (-c[1], -c[0] if prefer == "back_right" else c[0]))
    for x, y in cands:
        corners = [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]
        if not all(L._pip(px, py, inset) for px, py in corners):
            continue
        if any(not (x + w < a[0] - 0.2 or x > a[2] + 0.2 or y + d < a[1] - 0.2 or y > a[3] + 0.2) for a in avoid):
            continue
        return x, y
    return None


def vol_bbox(poly):
    return (min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly))


def build_building(spec, coll, report, rng):
    bid = spec["id"]
    vols = spec["vols"]
    ground = [v for v in vols if v["f0"] == 0]
    samples = []
    for v in ground:
        cx, cy = centroid(v["poly"])
        pts = [(x + (cx - x) * 0.02, y + (cy - y) * 0.02) for x, y in v["poly"]] + [(cx, cy)]
        n = len(v["poly"])
        pts += [((v["poly"][i][0] + v["poly"][(i + 1) % n][0]) / 2, (v["poly"][i][1] + v["poly"][(i + 1) % n][1]) / 2) for i in range(n)]
        samples += [L.ground_z(x, y) for x, y in pts]
    z0, zmin = max(samples), min(samples)
    assert z0 - zmin < 1.0, f"{bid}: ground varies {z0 - zmin:.2f} m under the footprint"
    n_st = max(v["f1"] for v in vols)
    fl = [z0]
    for h in [3.0] + [2.8] * (n_st - 1):
        fl.append(fl[-1] + h)
    mass, det = Acc(f"BLD_{bid}_Mass", coll), Acc(f"BLD_{bid}_Details", coll)
    # front direction from the door edge
    dv, de, dfrac = spec["door"]
    fa, ft, fn, fln = edge_frame(vols[dv]["poly"], de)
    front_n = fn
    top_extent = z0
    roofs = []
    for vi, v in enumerate(vols):
        poly = ccw(v["poly"])
        assert poly == v["poly"] or area(v["poly"]) > 0, f"{bid} vol {vi} not CCW"
        poly = v["poly"]
        wall = f"BO_Wall_{v.get('col', spec['col'])}"
        f0, f1 = v["f0"], v["f1"]
        frame = v.get("kind") == "frame"
        if f0 == 0:
            prism(mass, offset_poly(poly, 0.05), zmin - 0.35, z0 + 0.05, "BO_Foundation")
            body0 = z0
        else:
            prism(mass, offset_poly(poly, 0.06), fl[f0] - 0.02, fl[f0] + 0.2, "BO_Roof_Slab")  # floor slab / cantilever underside
            body0 = fl[f0] + 0.2
        body1 = fl[f1]
        if not frame:
            prism(mass, poly, body0, body1, wall)
            for i in range(f0 + 1, f1):
                prism(mass, offset_poly(poly, 0.06), fl[i] - 0.09, fl[i] + 0.07, "BO_Roof_Slab")
        roof = v["roof"]
        roofs.append(roof)
        if frame:
            ins = offset_poly(poly, -0.28)
            n = len(ins)
            zt = body0
            h = body1 - zt
            cols = list(ins)
            for i in range(n):
                a, t, nn, ln = edge_frame(ins, i)
                k = max(1, round(ln / 2.6))
                cols += [(a[0] + t[0] * ln * j / k, a[1] + t[1] * ln * j / k) for j in range(1, k)]
            for cx_, cy_ in cols:
                mass.box(cx_ - 0.13, cy_ - 0.13, zt, cx_ + 0.13, cy_ + 0.13, zt + h, "BO_Column")
                mass.box(cx_ - 0.015, cy_ - 0.015, zt + h, cx_ + 0.015, cy_ + 0.015, zt + h + 0.7, "BO_Rail")
            for i in range(n):  # partial brick infill on the back and sides, front left open
                a, t, nn, ln = edge_frame(poly, i)
                if nn[0] * front_n[0] + nn[1] * front_n[1] > 0.5:
                    continue
                ai, ti, ni, li = edge_frame(ins, i)
                obox(mass, ai, ti, ni, 0.0, li, -0.1, 0.1, zt, zt + 1.1, "BO_Wall_brick")
            top_extent = max(top_extent, zt + h + 0.7)
        elif roof == "flat":
            prism(mass, offset_poly(poly, 0.1), body1, body1 + 0.2, "BO_Roof_Slab")
            for i in range(len(poly)):
                a, t, nn, ln = edge_frame(poly, i)
                obox(mass, a, t, nn, 0.0, ln, -0.14, -0.02, body1 + 0.2, body1 + 0.65, wall)
            top_extent = max(top_extent, body1 + 0.65)
        elif roof.startswith("mono_"):
            hi = roof[-1]
            rise = 1.0
            ep = offset_poly(poly, 0.2)
            bx0, by0, bx1, by1 = vol_bbox(ep)

            def zz(px, py, hi=hi, bx0=bx0, by0=by0, bx1=bx1, by1=by1, base=body1 + 0.2):
                t = {"N": (py - by0) / (by1 - by0), "S": (by1 - py) / (by1 - by0),
                     "E": (px - bx0) / (bx1 - bx0), "W": (bx1 - px) / (bx1 - bx0)}[hi]
                return base + rise * t
            prism(mass, ep, body1, zz, ("BO_Roof_Metal", "BO_Roof_Metal", wall))
            top_extent = max(top_extent, body1 + 0.2 + rise)
        elif roof.startswith("gable_"):
            bx0, by0, bx1, by1 = vol_bbox(poly)
            assert abs(area(poly) - (bx1 - bx0) * (by1 - by0)) < 1e-6, f"{bid} vol {vi}: gable needs an axis-aligned rectangle"
            mass.gable(bx0 - 0.2, by0 - 0.2, bx1 + 0.2, by1 + 0.2, body1, 1.3, roof[-1], "BO_Roof_Metal")
            top_extent = max(top_extent, body1 + 1.3)
        else:
            assert roof == "none"
        top_extent = max(top_extent, body1)
    # --- rooftop tank / room (flat roofs only)
    for key, (w, d) in (("tank", (1.2, 1.2)), ("room", (2.0, 2.2))):
        vi = spec.get(key)
        if vi is None:
            continue
        v = vols[vi]
        assert v["roof"] == "flat", f"{bid}: {key} needs a flat roof"
        above = [vol_bbox(u["poly"]) for u in vols if u["f0"] >= v["f1"]]
        spot = find_spot(v["poly"], w, d, above, "back_right" if key == "tank" else "back_left")
        assert spot, f"{bid}: no room for the rooftop {key}"
        rz = fl[v["f1"]] + 0.2
        x, y = spot
        wall = f"BO_Wall_{v.get('col', spec['col'])}"
        if key == "tank":
            mass.box(x, y, rz, x + w, y + d, rz + 0.4, "BO_Column")
            mass.cyl(x + w / 2, y + d / 2, rz + 0.4, rz + 1.5, 0.55, "BO_Tank", 10)
            top_extent = max(top_extent, rz + 1.5)
        else:
            mass.box(x, y, rz, x + w, y + d, rz + 2.3, wall)
            mass.box(x - 0.1, y - 0.1, rz + 2.3, x + w + 0.1, y + d + 0.1, rz + 2.45, "BO_Roof_Slab")
            top_extent = max(top_extent, rz + 2.45)
    # --- door + step
    a, t, nn, ln = edge_frame(vols[dv]["poly"], de)
    door_u = min(max(dfrac * ln, 0.4), ln - 1.4)
    obox(det, a, t, nn, door_u, door_u + 0.95, 0.0, 0.08, z0, z0 + 2.15, "BO_Door")
    obox(det, a, t, nn, door_u - 0.1, door_u + 1.05, 0.0, 0.5, z0 - 0.02, z0 + 0.15, "BO_Stair")
    access = (a[0] + t[0] * (door_u + 0.47) + nn[0] * 1.0, a[1] + t[1] * (door_u + 0.47) + nn[1] * 1.0)
    shop = spec.get("shop")
    if shop:
        sa, st_, sn, sln = edge_frame(vols[shop[0]]["poly"], shop[1])
        sw = min(3.6, sln * 0.55)
        su = door_u + 1.4 if door_u + 1.4 + sw <= sln - 0.3 else door_u - 0.4 - sw
        su = max(su, 0.3)
        obox(det, sa, st_, sn, su, su + sw, 0.0, 0.08, z0 + 0.1, z0 + 2.4, "BO_Shutter")
    # --- windows
    for vi, ei in spec["win"]:
        v = vols[vi]
        if v.get("kind") == "frame":
            continue
        a2, t2, n2, ln2 = edge_frame(v["poly"], ei)
        if ln2 < 1.6:
            continue
        k = max(1, int(ln2 / 2.5))
        for st in range(v["f0"], v["f1"]):
            for j in range(k):
                u = ln2 * (j + 0.5) / k - 0.45 + rng.uniform(-0.2, 0.2)
                u = max(0.25, min(u, ln2 - 1.15))
                if st == 0 and (vi, ei) == (dv, de):
                    if shop:
                        continue
                    if abs((u + 0.45) - (door_u + 0.47)) < 1.5:
                        continue
                if rng.random() < 0.12 and st > 0:
                    continue
                zb = fl[st] + (1.0 if st == 0 else 1.2)
                obox(det, a2, t2, n2, u, u + 0.9, 0.0, 0.05, zb, zb + 1.15, "BO_Window")
    # --- balconies
    for vi, ei, frac, bw in spec.get("balcony", []):
        v = vols[vi]
        assert v["f0"] <= 1 < v["f1"], f"{bid}: balcony volume does not contain storey 1"
        a2, t2, n2, ln2 = edge_frame(v["poly"], ei)
        bu = min(max(frac * ln2 - bw / 2, 0.3), ln2 - 0.3 - bw)
        bz = fl[1]
        obox(det, a2, t2, n2, bu, bu + bw, 0.0, 1.0, bz - 0.15, bz, "BO_Roof_Slab")
        obox(det, a2, t2, n2, bu, bu + bw, 0.94, 1.0, bz, bz + 1.0, "BO_Rail")
        obox(det, a2, t2, n2, bu, bu + 0.06, 0.0, 0.94, bz, bz + 1.0, "BO_Rail")
        obox(det, a2, t2, n2, bu + bw - 0.06, bu + bw, 0.0, 0.94, bz, bz + 1.0, "BO_Rail")
    mass.flush()
    det.flush()
    bb = [vol_bbox(v["poly"]) for v in ground]
    rect = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))
    feats = []
    if shop:
        feats.append("shop")
    if spec.get("balcony"):
        feats.append("balcony")
    if spec.get("tank") is not None:
        feats.append("tank")
    if spec.get("room") is not None:
        feats.append("room")
    if any(v.get("kind") == "frame" for v in vols):
        feats.append("setback")
    if any(v.get("over") for v in vols):
        feats.append("overhang")
    if len(vols) > 1:
        feats.append("multi_volume")
    report["buildings"][bid] = dict(
        name=spec["name"], rect=rect, volumes=len(vols), storeys=n_st, tier=spec["tier"],
        roof="+".join(sorted(set(roofs))), roofs=roofs, colour=spec["col"], features=feats, base_z=round(z0, 3),
        height_m=round(top_extent - z0, 2), rot=0.0, facing=spec["facing"],
        door_access=[round(access[0], 2), round(access[1], 2)], door_access_z=round(L.ground_z(*access), 3),
        setback="setback" in feats, overhang="overhang" in feats)
    return access, (a, t, nn, ln, door_u)


# ----------------------------------------------------------------------------- props
def build_props(coll_props, coll_util, coll_largo, report):
    p = Acc("PROP_District_Structural", coll_props)
    for tx in L.TANK_PAD["xs"]:
        zt = L.ground_z(tx, L.TANK_PAD["y"]) + 0.03
        p.box(tx - 0.5, L.TANK_PAD["y"] - 0.5, zt, tx + 0.5, L.TANK_PAD["y"] + 0.5, zt + 1.2, "BO_Column")
        p.cyl(tx, L.TANK_PAD["y"], zt + 1.2, zt + 2.4, 0.5, "BO_Tank", 10)
    for (xa, xb, ya, yb) in L.SITE_LOTS:
        zz = L.ground_z((xa + xb) / 2, (ya + yb) / 2) + 0.03
        p.box(xa + 0.8, ya + 0.8, zz, xb - 0.8, yb - 0.8, zz + 0.2, "BO_Foundation")
        for cx_ in (xa + 1.0, xb - 1.0):
            for cy_ in (ya + 1.0, (ya + yb) / 2, yb - 1.0):
                p.box(cx_ - 0.12, cy_ - 0.12, zz + 0.2, cx_ + 0.12, cy_ + 0.12, zz + 2.6, "BO_Column")
    p.flush()
    u = Acc("UTIL_District_Poles", coll_util)
    for (px, py) in L.POLES:
        zg = L.ground_z(px, py)
        u.cyl(px, py, zg, zg + 7.0, 0.1, "BO_Pole", 8)
        u.box(px - 0.7, py - 0.05, zg + 6.6, px + 0.7, py + 0.05, zg + 6.75, "BO_Pole")
    u.flush()
    g = Acc("PROP_Largo_TreeBench", coll_largo)
    tx, ty = L.LARGO["tree"]
    zt = L.ground_z(tx, ty) + 0.03
    g.cyl(tx, ty, zt, zt + 3.4, 0.2, "BO_TreeTrunk", 8)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=2.0)
    base = len(g.v)
    g.v.extend((v.co.x + tx, v.co.y + ty, v.co.z + zt + 4.4) for v in bm.verts)
    for f in bm.faces:
        g.f.append(tuple(base + v.index for v in f.verts))
        g.fm.append(g.mi("BO_TreeLeaf"))
    bm.free()
    bx, by, bl = L.LARGO["bench"]
    zb = L.ground_z(bx, by) + 0.03
    g.box(bx, by, zb + 0.4, bx + bl, by + 0.45, zb + 0.5, "BO_Wood")
    g.box(bx + 0.2, by + 0.05, zb, bx + 0.45, by + 0.4, zb + 0.4, "BO_Column")
    g.box(bx + bl - 0.45, by + 0.05, zb, bx + bl - 0.2, by + 0.4, zb + 0.4, "BO_Column")
    g.flush()


# ----------------------------------------------------------------------------- main
def main():
    out = Path(B1.arg("--out", str(ROOT / "favela_neighborhood_60x60_stageA_v2.blend"))).resolve()
    base = ROOT / BASE_NAME
    assert base.is_file(), f"approved home file missing: {base}"
    assert out.name != BASE_NAME and out != base, "refusing to overwrite the approved home file"
    assert out.name != "favela_neighborhood_60x60_stageA_v1.blend", "refusing to overwrite the v1 result"
    if Path(bpy.data.filepath).resolve() != base:
        bpy.ops.wm.open_mainfile(filepath=str(base))
    scene = bpy.context.scene
    assert scene.unit_settings.system == "METRIC" and abs(scene.unit_settings.scale_length - 1.0) < 1e-9
    rng = random.Random(SEED)
    report = dict(version="stageA_v2", seed=SEED, size_m=[60, 60], base=str(base), buildings={}, stairs={}, market={})
    dist = bpy.data.collections.new("Favela_District60")
    scene.collection.children.link(dist)
    C = {k: B1.new_coll("D60_" + k, dist) for k in (
        "00_Terrain", "01_Roads_Lanes", "02_Exterior_Stairs", "03_Retaining_Walls_Rails", "04_Buildings",
        "05_Market_Mercadinho", "06_Gathering_Largo", "07_Structural_Props", "08_Signs_PTBR", "09_Utility_Infrastructure",
        "10_Future_Expansion_Markers", "11_Planning_Labels_TopViewOnly", "12_Navigation_Markers", "13_Existing_Block_Root")}
    B1.attach_block(C["13_Existing_Block_Root"])
    build_terrain(C["00_Terrain"])
    build_lanes(C["01_Roads_Lanes"])
    B1.build_stairs(C["02_Exterior_Stairs"], report)
    build_walls(C["03_Retaining_Walls_Rails"])
    access = {}
    for spec in L.BUILDINGS:
        acc_pt, (a, t, nn, ln, door_u) = build_building(spec, C["04_Buildings"], report, rng)
        access[spec["id"]] = acc_pt
        if spec.get("sign"):
            ang = math.atan2(t[1], t[0])
            mx, my = a[0] + t[0] * ln / 2 + nn[0] * 0.12, a[1] + t[1] * ln / 2 + nn[1] * 0.12
            B1.make_text(f"SIGN_{spec['id']}_{spec['sign']}", spec["sign"], (mx, my, report["buildings"][spec["id"]]["base_z"] + 2.6),
                         0.3, C["08_Signs_PTBR"], rot=(math.pi / 2, 0, ang))
    access["M1"] = B1.build_market(C["05_Market_Mercadinho"], C["08_Signs_PTBR"], report)
    for hid, h in L.EXISTING.items():
        if h["door_access"]:
            access[hid] = h["door_access"]
    build_props(C["07_Structural_Props"], C["09_Utility_Infrastructure"], C["06_Gathering_Largo"], report)
    B1.build_markers(C["10_Future_Expansion_Markers"], C["12_Navigation_Markers"], C["11_Planning_Labels_TopViewOnly"], access, report)
    C["11_Planning_Labels_TopViewOnly"].hide_render = True
    C["12_Navigation_Markers"].hide_render = True
    scene["district_size_m"] = 60.0
    scene["stage"] = "A v2 - organic blockout (awaiting approval)"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    rep = out.with_suffix(".layout.json")
    rep.write_text(json.dumps(report, indent=1), encoding="utf-8")
    log(f"saved {out}")
    log(f"report {rep}")


if __name__ == "__main__":
    main()
