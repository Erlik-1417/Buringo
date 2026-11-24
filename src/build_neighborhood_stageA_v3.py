"""Stage A v3 (dense, irregular layout) of the 60 x 60 m favela district blockout (Blender 5.x, bpy).

    blender -b favela_stage1_v10_home.blend --python-exit-code 1 --python src/build_neighborhood_stageA_v3.py -- \
        --out favela_neighborhood_60x60_stageA_v3.blend

Base = the approved v10 home file (its objects are only PARENTED to one empty, mesh data untouched; the base file and the
v1 / v2 results are never overwritten). Layout comes from neighborhood_layout_v3 (generated, deterministic). Real geometry:
a hillside heightfield mesh with street / plaza materials, platform retaining walls + auto stairs, ~70 building clusters made
of convex volumes (shared walls, partial upper floors, roofs, raised entrances with stairs, doors, windows, balconies, tanks),
the Mercadinho, props and navigation / connection markers.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import neighborhood_layout_v3 as L  # noqa: E402
import build_neighborhood_stageA as B1  # noqa: E402
import build_neighborhood_stageA_v2 as V2  # noqa: E402  (geometry helpers only)

B1.L = L  # reused v1 pieces (market, block attach) read the v3 layout
B1.PALETTE["BO_Roof_Tile"] = "#B5603C"
Acc = B1.Acc
log = B1.log
area, ccw, centroid, offset_poly, edge_frame, obox, prism, vol_bbox = (
    V2.area, V2.ccw, V2.centroid, V2.offset_poly, V2.edge_frame, V2.obox, V2.prism, V2.vol_bbox)
SEED = 20261120
BASE_NAME = "favela_stage1_v10_home.blend"


# ----------------------------------------------------------------------------- terrain
GF = 0.15
NF = int(round(L.SIZE / GF))


def fine_street_field():
    """street signed-distance field on the fine (0.15 m) terrain grid, same stamping as the layout's generation grid."""
    sv = [[99.0] * NF for _ in range(NF)]
    sk = [[0] * NF for _ in range(NF)]
    for st in L.STREETS:
        for k in range(len(st.pts) - 1):
            (ax, ay), (bx, by) = st.pts[k], st.pts[k + 1]
            h = st.hw(st.cum[k])
            r = h + 0.5
            i0, i1 = max(0, int((min(ax, bx) - r) / GF)), min(NF - 1, int((max(ax, bx) + r) / GF))
            j0, j1 = max(0, int((min(ay, by) - r) / GF)), min(NF - 1, int((max(ay, by) + r) / GF))
            for i in range(i0, i1 + 1):
                cx = (i + 0.5) * GF
                for j in range(j0, j1 + 1):
                    d = L.seg_dist_pt(cx, (j + 0.5) * GF, ax, ay, bx, by) - h
                    if d < sv[i][j]:
                        sv[i][j] = d
                        sk[i][j] = st.kind
    return sv, sk


def build_terrain(coll):
    n = NF
    G = GF
    verts, faces, fmat, mats = [], [], [], []
    sv, sk = fine_street_field()
    zs = [[L.ground_z(i * G, j * G) for j in range(n + 1)] for i in range(n + 1)]

    def mi(m):
        if m not in mats:
            mats.append(m)
        return mats.index(m)

    for i in range(n + 1):
        for j in range(n + 1):
            verts.append((i * G, j * G, zs[i][j]))
    idx = lambda i, j: i * (n + 1) + j  # noqa: E731
    px0, py0, px1, py1 = L.bbox(L.PLAZA)
    for i in range(n):
        for j in range(n):
            faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
            v, kd = sv[i][j], sk[i][j]
            x, y = (i + 0.5) * G, (j + 0.5) * G
            if px0 <= x <= px1 and py0 <= y <= py1 and L.pip(x, y, L.PLAZA):
                m = "BO_Lane_largo"
            elif v < 0:
                m = ("BO_Lane_road" if v < -0.55 else "BO_Lane_sidewalk") if kd == 1 else "BO_Lane_path"
            else:
                m = "BO_Ground_dirt"
            fmat.append(mi(m))
    base = len(verts)
    perim = [(i, 0) for i in range(n + 1)] + [(n, j) for j in range(1, n + 1)] + [(i, n) for i in range(n - 1, -1, -1)] + [(0, j) for j in range(n - 1, 0, -1)]
    for (i, j) in perim:
        verts.append((i * G, j * G, -2.6))
    m_side = mi("BO_Wall_Concrete")
    for k in range(len(perim)):
        a, b = perim[k], perim[(k + 1) % len(perim)]
        faces.append((idx(*b), idx(*a), base + k, base + (k + 1) % len(perim)))
        fmat.append(m_side)
    faces.append(tuple(base + k for k in range(len(perim) - 1, -1, -1)))
    fmat.append(m_side)
    me = bpy.data.meshes.new("TERRAIN_District_Heightfield")
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(B1.bo_material(m))
    me.update()
    for p, k in zip(me.polygons, fmat):
        p.material_index = k
    ob = bpy.data.objects.new("TERRAIN_District_Zones", me)
    coll.objects.link(ob)
    return ob


# ----------------------------------------------------------------------------- platforms: retaining walls + stairs
def build_platform_walls(coll):
    acc = Acc("WALL_District_Retaining_Rails", coll)
    count = 0
    for p in L.PLATFORMS:
        pts = p.poly
        n = len(pts)
        for e in range(n):
            a, b = pts[e], pts[(e + 1) % n]
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            if ln < 1e-6:
                continue
            t = ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln)
            nin = (-t[1], t[0])    # polygon is CCW -> left of travel is inside
            if V2.area(pts) < 0:
                nin = (-nin[0], -nin[1])
            k = max(1, math.ceil(ln / 1.8))
            for s in range(k):
                s0, s1 = ln * s / k, ln * (s + 1) / k
                off = p.w / 2 + 0.15
                c = []
                for u in (s0, s1):
                    c.append((a[0] + t[0] * u + nin[0] * off, a[1] + t[1] * u + nin[1] * off))
                mid = ((c[0][0] + c[1][0]) / 2, (c[0][1] + c[1][1]) / 2)
                if not (0.3 < mid[0] < L.SIZE - 0.3 and 0.3 < mid[1] < L.SIZE - 0.3):
                    continue
                if any(L.street_val(x, y)[0] < 0.9 for x, y in (c[0], mid, c[1])):
                    continue
                if any(L.GEN.owner[int(min(max(x / L.G, 0), L.NG - 1))][int(min(max(y / L.G, 0), L.NG - 1))] for x, y in (c[0], mid, c[1])):
                    continue
                zz = [L.ground_z(x, y) for x, y in (c[0], mid, c[1])]
                z0, z1 = min(zz) - 0.2, max(zz) + 0.9
                q = [(c[0][0], c[0][1]), (c[1][0], c[1][1]), (c[1][0] + nin[0] * 0.24, c[1][1] + nin[1] * 0.24), (c[0][0] + nin[0] * 0.24, c[0][1] + nin[1] * 0.24)]
                acc.hexa([(x, y, z0) for x, y in q] + [(x, y, z1) for x, y in q], "BO_Wall_Concrete")
                count += 1
    acc.flush()
    return count


def stair_strip(acc, pts, widths, z_lo, z_hi, n, mat="BO_Stair"):
    """n treads along the sampled centre line pts (list of (x, y)), each tread a prism of the path strip."""
    L_cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        L_cum.append(L_cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = L_cum[-1]

    def at(s):
        s = min(max(s, 0.0), total)
        k = 0
        while k < len(L_cum) - 2 and L_cum[k + 1] < s:
            k += 1
        seg = L_cum[k + 1] - L_cum[k]
        t = 0.0 if seg == 0 else (s - L_cum[k]) / seg
        a, b = pts[k], pts[k + 1]
        tx, ty = ((b[0] - a[0]) / seg, (b[1] - a[1]) / seg) if seg else (1.0, 0.0)
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (tx, ty)
    riser = (z_hi - z_lo) / n
    for k in range(n):
        (p0, t0), (p1, t1) = at(total * k / n), at(total * (k + 1) / n)
        w = widths / 2
        quad = [(p0[0] - t0[1] * w, p0[1] + t0[0] * w), (p0[0] + t0[1] * w, p0[1] - t0[0] * w),
                (p1[0] + t1[1] * w, p1[1] - t1[0] * w), (p1[0] - t1[1] * w, p1[1] + t1[0] * w)]
        quad = ccw(quad)
        prism(acc, quad, min(z_lo, z_hi) - 0.7, z_lo + riser * (k + 1), mat)
    return total


def build_stairs(coll, report):
    acc = Acc("STAIR_District_Platforms", coll)
    for (sid, pid, s0, s1) in L.platform_crossings():
        st = L.STREET[sid]
        pl = next(p for p in L.PLATFORMS if p.id == pid)
        sa, sb = max(0.0, s0 - 0.55), min(st.L, s1 + 0.55)
        wa = pl.weight(*st.at(sa)[:2])
        wb = pl.weight(*st.at(sb)[:2])
        if wb < wa:
            sa, sb = sb, sa
        n_pts = max(2, int(abs(sb - sa) / 0.25))
        path = [st.at(sa + (sb - sa) * k / n_pts)[:2] for k in range(n_pts + 1)]
        z_lo, z_hi = L.ground_z(*path[0]), L.ground_z(*path[-1])
        n = max(1, math.ceil((z_hi - z_lo) / 0.18 - 1e-9))
        width = min(2 * st.hw(s0) - 0.1, 2.2)
        run = stair_strip(acc, path, width, z_lo, z_hi, n)
        report["stairs"][f"{sid}_{pid}"] = dict(street=sid, platform=pid, risers=n, riser_m=round((z_hi - z_lo) / n, 4),
                                                 tread_m=round(run / n, 3), width_m=round(width, 2), z_lo=round(z_lo, 3), z_hi=round(z_hi, 3),
                                                 bottom=[round(path[0][0], 2), round(path[0][1], 2)], top=[round(path[-1][0], 2), round(path[-1][1], 2)])
    # market roof stair (from the ring lane up to the Laje do Mercadinho)
    ms = L.MARKET_STAIR
    (xa, ya), (xb, yb) = ms["start"], ms["end"]
    z_lo, z_hi = L.ground_z(xa, ya), L.MARKET["roof_z"]
    n = max(1, math.ceil((z_hi - z_lo) / 0.18 - 1e-9))
    run = stair_strip(acc, [(xa, ya), (xb, yb)], ms["width"], z_lo, z_hi, n)
    report["stairs"]["MKT_roof"] = dict(street=None, platform=None, risers=n, riser_m=round((z_hi - z_lo) / n, 4), tread_m=round(run / n, 3),
                                        width_m=ms["width"], z_lo=round(z_lo, 3), z_hi=round(z_hi, 3), bottom=[xa, ya], top=[xb, yb])
    acc.flush()


# ----------------------------------------------------------------------------- buildings
def gable_quad(acc, poly, z, rise, mat):
    q = list(poly)
    e0 = math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]) + math.hypot(q[3][0] - q[2][0], q[3][1] - q[2][1])
    e1 = math.hypot(q[2][0] - q[1][0], q[2][1] - q[1][1]) + math.hypot(q[0][0] - q[3][0], q[0][1] - q[3][1])
    if e0 < e1:
        q = [q[1], q[2], q[3], q[0]]
    p0, p1, p2, p3 = q
    r1 = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, z + rise)
    r3 = ((p3[0] + p0[0]) / 2, (p3[1] + p0[1]) / 2, z + rise)
    P = lambda p: (p[0], p[1], z)  # noqa: E731
    acc.poly([P(p0), P(p1), r1, r3], mat)
    acc.poly([P(p2), P(p3), r3, r1], mat)
    acc.poly([P(p1), P(p2), r1], mat)
    acc.poly([P(p3), P(p0), r3], mat)
    acc.poly([P(p3), P(p2), P(p1), P(p0)], mat)


def build_building(spec, coll, report, rng):
    bid = spec["id"]
    vols = spec["vols"]
    z0 = spec["z0"]
    poly0 = vols[0]["poly"]
    pts = []
    for gv in (v for v in vols if v["f0"] == 0):
        pg = gv["poly"]
        cx, cy = centroid(pg)
        n0 = len(pg)
        pts += [(x + (cx - x) * 0.02, y + (cy - y) * 0.02) for x, y in pg] + [(cx, cy)]
        pts += [((pg[i][0] + pg[(i + 1) % n0][0]) / 2, (pg[i][1] + pg[(i + 1) % n0][1]) / 2) for i in range(n0)]
    zmin = min(L.ground_z(x, y) for x, y in pts)
    n_st = max(v["f1"] for v in vols)
    fl = [z0]
    hts = spec.get("hts") or ([3.0] + [2.8] * (n_st - 1))
    for h in hts[:n_st]:
        fl.append(fl[-1] + h)
    mass, det = Acc(f"BLD_{bid}_Mass", coll), Acc(f"BLD_{bid}_Details", coll)
    dv, de, dfrac = spec["door"]
    _fa, _ft, front_n, _fl = edge_frame(vols[dv]["poly"], de)
    top_extent = z0
    roofs = []
    for vi, v in enumerate(vols):
        poly = v["poly"]
        assert area(poly) > 0, f"{bid} vol {vi} not CCW"
        wall = f"BO_Wall_{v.get('col', spec['col'])}"
        f0, f1 = v["f0"], v["f1"]
        frame = v.get("kind") == "frame"
        if f0 == 0:
            prism(mass, offset_poly(poly, 0.05), min(zmin, z0 - 0.2) - 0.35, z0 + 0.05, "BO_Foundation")
            body0 = z0
        else:
            prism(mass, offset_poly(poly, 0.06), fl[f0] - 0.02, fl[f0] + 0.2, "BO_Roof_Slab")
            body0 = fl[f0] + 0.2
        body1 = fl[f1]
        if not frame:
            col_up = v.get("col_up")
            if col_up and f1 - f0 >= 2:
                for i in range(f0, f1):
                    prism(mass, poly, body0 if i == f0 else fl[i], fl[i + 1], wall if i == f0 else f"BO_Wall_{col_up}")
            else:
                prism(mass, poly, body0, body1, wall)
            for i in range(f0 + 1, f1):
                prism(mass, offset_poly(poly, 0.06), fl[i] - 0.09, fl[i] + 0.07, "BO_Roof_Slab")
        roof = v["roof"]
        roofs.append(roof)
        if frame:
            ins = offset_poly(poly, -0.28)
            zt = body0
            h = body1 - zt
            cols = list(ins)
            for i in range(len(ins)):
                a, t, nn, ln = edge_frame(ins, i)
                k = max(1, round(ln / 2.6))
                cols += [(a[0] + t[0] * ln * j / k, a[1] + t[1] * ln * j / k) for j in range(1, k)]
            for cx_, cy_ in cols:
                mass.box(cx_ - 0.13, cy_ - 0.13, zt, cx_ + 0.13, cy_ + 0.13, zt + h, "BO_Column")
                mass.box(cx_ - 0.015, cy_ - 0.015, zt + h, cx_ + 0.015, cy_ + 0.015, zt + h + 0.7, "BO_Rail")
            for i in range(len(poly)):
                a, t, nn, ln = edge_frame(poly, i)
                if nn[0] * front_n[0] + nn[1] * front_n[1] > 0.5:
                    continue
                ai, ti, ni, li = edge_frame(ins, i)
                obox(mass, ai, ti, ni, 0.0, li, -0.1, 0.1, zt, zt + 1.1, "BO_Wall_brick")
            top_extent = max(top_extent, zt + h + 0.7)
        elif roof in ("flat", "flat_open"):
            prism(mass, offset_poly(poly, 0.1), body1, body1 + 0.2, "BO_Roof_Slab")
            par = 0.0 if roof == "flat_open" else v.get("par", 0.45)
            pe = v.get("par_edges")
            if par > 0:
                for i in range(len(poly)):
                    if pe is not None and i not in pe:
                        continue
                    a, t, nn, ln = edge_frame(poly, i)
                    obox(mass, a, t, nn, 0.0, ln, -0.14, -0.02, body1 + 0.2, body1 + 0.2 + par, wall)
            top_extent = max(top_extent, body1 + 0.2 + par)
            for (ei, fa, fb, hh) in v.get("rwall", []):          # partial rooftop wall (laundry screen / future room wall)
                a, t, nn, ln = edge_frame(poly, ei)
                obox(mass, a, t, nn, ln * fa, ln * fb, -0.2, -0.08, body1 + 0.2, body1 + 0.2 + hh, wall)
                top_extent = max(top_extent, body1 + 0.2 + hh)
        elif roof == "slab_rebar":            # unfinished concrete roof: bare slab + column stubs with exposed reinforcement
            prism(mass, offset_poly(poly, 0.1), body1, body1 + 0.2, "BO_Roof_Slab")
            ins = offset_poly(poly, -0.3)
            cols = list(ins)
            for i in range(len(ins)):
                a, t, nn, ln = edge_frame(ins, i)
                k = max(1, round(ln / 3.0))
                cols += [(a[0] + t[0] * ln * j / k, a[1] + t[1] * ln * j / k) for j in range(1, k)]
            for cx_, cy_ in cols:
                mass.box(cx_ - 0.13, cy_ - 0.13, body1 + 0.2, cx_ + 0.13, cy_ + 0.13, body1 + 0.75, "BO_Column")
                mass.box(cx_ - 0.015, cy_ - 0.015, body1 + 0.75, cx_ + 0.015, cy_ + 0.015, body1 + 1.45, "BO_Rail")
            top_extent = max(top_extent, body1 + 1.45)
        elif roof.startswith("mono_"):
            hi = roof[-1]
            rise = 1.0
            ep = offset_poly(poly, 0.2)
            bx0, by0, bx1, by1 = vol_bbox(ep)

            def zz(px, py, hi=hi, bx0=bx0, by0=by0, bx1=bx1, by1=by1, base=body1 + 0.2):
                t = {"N": (py - by0) / (by1 - by0), "S": (by1 - py) / (by1 - by0),
                     "E": (px - bx0) / (bx1 - bx0), "W": (bx1 - px) / (bx1 - bx0)}[hi]
                return base + rise * t
            prism(mass, ep, body1, zz, ("BO_Roof_Tile", "BO_Roof_Tile", wall))
            top_extent = max(top_extent, body1 + 0.2 + rise)
        elif roof.startswith("gable_"):
            gable_quad(mass, offset_poly(poly, 0.2), body1, 1.3, "BO_Roof_Tile")
            top_extent = max(top_extent, body1 + 1.3)
        top_extent = max(top_extent, body1)
    # rooftop tank / room (flat roofs only)
    for key, (w, d) in (("tank", (1.2, 1.2)), ("room", (2.0, 2.2))):
        vi = spec.get(key)
        if vi is None:
            continue
        v = vols[vi]
        if v["roof"] not in ("flat", "flat_open", "slab_rebar"):
            continue
        above = [vol_bbox(u["poly"]) for u in vols if u["f0"] >= v["f1"]]
        spot = V2.find_spot(v["poly"], w, d, above, "back_right" if key == "tank" else "back_left")
        if not spot:
            continue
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
    # door + raised-entrance stair
    a, t, nn, ln = edge_frame(vols[dv]["poly"], de)
    door_u = min(max(dfrac * ln, 0.4), ln - 1.4)
    obox(det, a, t, nn, door_u, door_u + 0.95, 0.0, 0.08, z0, z0 + 2.15, "BO_Door")
    aw = spec.get("awning")
    if aw:                                   # modest awning / marquise over the entrance (wall-mounted slab)
        obox(det, a, t, nn, max(0.0, door_u - 0.35), min(ln, door_u + 1.3), 0.0, aw, z0 + 2.3, z0 + 2.42, "BO_Roof_Metal")
    gf = spec["g_front"]
    dz = z0 - gf
    k = max(1, math.ceil(dz / 0.21 - 1e-9))
    for j in range(1, k + 1):
        top = gf + dz * j / k
        obox(det, a, t, nn, door_u - 0.1, door_u + 1.05, 0.25 * (k - j), 0.25 * (k - j + 1) + (0.0 if j < k else 0.02), min(gf, top) - 0.5, top, "BO_Stair")
    access = (a[0] + t[0] * (door_u + 0.47) + nn[0] * 1.0, a[1] + t[1] * (door_u + 0.47) + nn[1] * 1.0)
    shop = spec.get("shop")
    if shop:
        sa, st_, sn, sln = edge_frame(vols[shop[0]]["poly"], shop[1])
        sw = min(3.6, sln * 0.55)
        su = door_u + 1.4 if door_u + 1.4 + sw <= sln - 0.3 else door_u - 0.4 - sw
        su = max(su, 0.3)
        if su + sw < sln - 0.05 and su >= 0:
            obox(det, sa, st_, sn, su, su + sw, 0.0, 0.08, z0 + 0.1, z0 + 2.4, "BO_Shutter")
        else:
            shop = None
    for vi, ei in spec["win"]:
        v = vols[vi]
        if v.get("kind") == "frame":
            continue
        a2, t2, n2, ln2 = edge_frame(v["poly"], ei)
        if ln2 < 1.6:
            continue
        ws = spec.get("wstyle") or {}
        ww, wh, wsp, wskip = ws.get("w", 0.9), ws.get("h", 1.15), ws.get("sp", 2.5), ws.get("skip", 0.12)
        kk = max(1, int(ln2 / wsp))
        bias = ws.get("bias", 0.0)
        for st in range(v["f0"], v["f1"]):
            for j in range(kk):
                ww = ws.get("w", 0.9) * (rng.choice([0.75, 1.0, 1.0, 1.3]) if ws.get("var") else 1.0)
                tpos = ((j + 0.5) / kk) ** (1.0 + bias)
                u = ln2 * tpos - ww / 2 + rng.uniform(-0.25, 0.25)
                u = max(0.25, min(u, ln2 - ww - 0.25))
                if st == 0 and (vi, ei) == (dv, de):
                    if shop:
                        continue
                    if abs((u + 0.45) - (door_u + 0.47)) < 1.5:
                        continue
                if rng.random() < wskip:
                    continue
                sill = ws.get("sill", 1.0) + (0.0 if st == 0 else 0.15)
                hh = wh * (0.85 if st == 0 else 1.0)
                zb = fl[st] + sill
                ox, oy = a2[0] + t2[0] * (u + ww / 2) + n2[0] * 0.3, a2[1] + t2[1] * (u + ww / 2) + n2[1] * 0.3
                if L.ground_z(ox, oy) > zb - 0.05 or zb + hh > fl[st + 1] - 0.25:
                    continue
                obox(det, a2, t2, n2, u, u + ww, 0.0, 0.05, zb, zb + hh, "BO_Window")
    for vi, ei, frac, bw in spec.get("balcony", []):
        v = vols[vi]
        if not (v["f0"] <= 1 < v["f1"]):
            continue
        a2, t2, n2, ln2 = edge_frame(v["poly"], ei)
        if ln2 < bw + 0.6:
            continue
        bu = min(max(frac * ln2 - bw / 2, 0.3), ln2 - 0.3 - bw)
        bz = fl[1]
        obox(det, a2, t2, n2, bu, bu + bw, 0.0, 1.0, bz - 0.15, bz, "BO_Roof_Slab")
        obox(det, a2, t2, n2, bu, bu + bw, 0.94, 1.0, bz, bz + 1.0, "BO_Rail")
        obox(det, a2, t2, n2, bu, bu + 0.06, 0.0, 0.94, bz, bz + 1.0, "BO_Rail")
        obox(det, a2, t2, n2, bu + bw - 0.06, bu + bw, 0.0, 0.94, bz, bz + 1.0, "BO_Rail")
    mass.flush()
    det.flush()
    gb = [vol_bbox(v["poly"]) for v in vols if v["f0"] == 0]
    bb = (min(b[0] for b in gb), min(b[1] for b in gb), max(b[2] for b in gb), max(b[3] for b in gb))
    report["buildings"][bid] = dict(
        name=spec["name"], kind=spec["kind"], prop=spec["prop"], rect=bb, volumes=len(vols),
        storeys=max(v["f1"] for v in vols if v.get("kind") not in ("frame", "room")), storeys_with_unfinished=n_st, colour=spec["col"],
        roofs=roofs, roof="+".join(sorted(set(roofs))), base_z=round(z0, 3), height_m=round(top_extent - z0, 2), tier="-",
        features=[f for f, c in (("shop", shop), ("balcony", spec.get("balcony")), ("tank", spec.get("tank") is not None),
                                 ("room", spec.get("room") is not None), ("setback", any(v.get("kind") == "frame" for v in vols)),
                                 ("partial_upper", len(vols) > 1)) if c],
        rot=0.0, facing="-", door_access=[round(access[0], 2), round(access[1], 2)], door_access_z=round(L.ground_z(*access), 3),
        entrance_risers=k, setback=any(v.get("kind") == "frame" for v in vols), overhang=False)
    return access, (a, t, nn, ln, door_u, shop)


# ----------------------------------------------------------------------------- props, markers
def build_props(coll_props, coll_util, coll_largo, report):
    g = Acc("PROP_Plaza_TreeBench", coll_largo)
    tx, ty = L.PLAZA_TREE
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
    bx, by, bl = L.PLAZA_BENCH
    zb = L.ground_z(bx, by) + 0.03
    g.box(bx, by, zb + 0.4, bx + bl, by + 0.45, zb + 0.5, "BO_Wood")
    g.box(bx + 0.2, by + 0.05, zb, bx + 0.45, by + 0.4, zb + 0.4, "BO_Column")
    g.box(bx + bl - 0.45, by + 0.05, zb, bx + bl - 0.2, by + 0.4, zb + 0.4, "BO_Column")
    g.flush()
    # utility poles along the primary route and the ring (only on free edge cells)
    u = Acc("UTIL_District_Poles", coll_util)
    n_p = 0
    for sid, step, side in (("P", 11.0, -1), ("S1", 15.0, 1)):
        st = L.STREET[sid]
        s = 4.0
        while s < st.L - 2:
            x, y, tx_, ty_ = st.at(s)
            o = st.hw(s) + 0.2
            px, py = x - side * ty_ * o, y + side * tx_ * o
            i, j = int(min(max(px / L.G, 0), L.NG - 1)), int(min(max(py / L.G, 0), L.NG - 1))
            if 1 < px < 59 and 1 < py < 59 and not any(L.GEN.owner[a][b] for a in range(i - 2, i + 3) for b in range(j - 2, j + 3)
                                                      if 0 <= a < L.NG and 0 <= b < L.NG) and not L.OBS[i][j]:
                zg = L.ground_z(px, py)
                u.cyl(px, py, zg, zg + 7.0, 0.1, "BO_Pole", 8)
                u.box(px - 0.5, py - 0.05, zg + 6.6, px + 0.5, py + 0.05, zg + 6.75, "BO_Pole")
                n_p += 1
            s += step
    u.flush()
    return n_p


def build_markers(coll_future, coll_nav, coll_lbl, access, report):
    f = Acc("MARK_Future_Connections", coll_future)
    for cid, (x, y), d, note in L.CONNECTIONS:
        zg = L.ground_z(min(max(x, 0.01), 59.99), min(max(y, 0.01), 59.99)) + 0.25
        ux, uy = {"W": (-1, 0), "E": (1, 0), "N": (0, 1), "S": (0, -1)}[d]
        px, py = -uy, ux
        tip = (x + ux * 2.4, y + uy * 2.4)
        s0 = (x - ux * 0.4, y - uy * 0.4)
        w = 0.25
        f.poly([(s0[0] + px * w, s0[1] + py * w, zg), (x + ux * 1.4 + px * w, y + uy * 1.4 + py * w, zg),
                (x + ux * 1.4 - px * w, y + uy * 1.4 - py * w, zg), (s0[0] - px * w, s0[1] - py * w, zg)], "BO_Marker_Future")
        f.poly([(x + ux * 1.4 + px * 0.8, y + uy * 1.4 + py * 0.8, zg), (tip[0], tip[1], zg),
                (x + ux * 1.4 - px * 0.8, y + uy * 1.4 - py * 0.8, zg)], "BO_Marker_Future")
    obj = f.flush()
    if obj:
        for p in obj.data.polygons:
            if p.normal.z < 0:
                p.flip()
        obj.data.update()

    def empty(name, loc, kind, extra=None):
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "PLAIN_AXES"
        e.empty_display_size = 0.4
        e.location = loc
        e["nav_kind"] = kind
        for k, v in (extra or {}).items():
            e[k] = v
        coll_nav.objects.link(e)
    for cid, (x, y), d, note in L.CONNECTIONS:
        empty(f"NAV_Conn_{cid}", (x, y, L.ground_z(min(max(x, 0.01), 59.99), min(max(y, 0.01), 59.99))), "connection", {"dir": d, "note": note})
    for eid, label, (x, y) in L.EVENTS:
        z = L.MARKET["floor_z"] if eid == "E2" else (L.MARKET["roof_z"] if eid == "E6" else L.ground_z(x, y))
        empty(f"NAV_Event_{eid}", (x, y, z), "event", {"label": label})
    for key, (x, y) in access.items():
        zz = L.MARKET["floor_z"] if key == "M1" else L.ground_z(x, y)
        empty(f"NAV_Door_{key}", (x, y, zz), "door")

    def label(name, body, x, y, z, size, mat="BO_Label"):
        B1.make_text(name, body, (x, y, z), size, coll_lbl, mat, rot=(0, 0, 0), extrude=0.02)
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    label("LBL_M1", "MERCADINHO", (mx0 + mx1) / 2, (my0 + my1) / 2, 32.0, 1.2)
    label("LBL_H1", "CASA DO JOGADOR", 26.7, 21.0, 32.0, 1.0)
    for cid, (x, y), d, note in L.CONNECTIONS:
        lx = {"W": 3.2, "E": 56.8}.get(d, min(max(x + 2.4, 3), 57))
        ly = {"S": 2.4, "N": 57.6}.get(d, min(max(y + 1.4, 2), 58))
        label(f"LBL_{cid}", cid, lx, ly, 32.0, 1.1, "BO_Marker_Future")
    for eid, lab, (x, y) in L.EVENTS:
        label(f"LBL_{eid}", eid, x, y + 0.4, 32.0, 0.9)
    for st in L.STREETS:
        if st.kind <= 2 or st.id in ("A1", "A2", "S8", "S10"):
            x, y, *_ = st.at(st.L * 0.55)
            label(f"LBL_St_{st.id}", st.name, x, y, 32.0, 1.0 if st.kind < 3 else 0.7)


# ----------------------------------------------------------------------------- main
def main():
    out = Path(B1.arg("--out", str(ROOT / "favela_neighborhood_60x60_stageA_v3.blend"))).resolve()
    base = ROOT / BASE_NAME
    assert base.is_file(), f"approved home file missing: {base}"
    assert out.name not in (BASE_NAME, "favela_neighborhood_60x60_stageA_v1.blend", "favela_neighborhood_60x60_stageA_v2.blend"), \
        "refusing to overwrite the approved home file or an earlier Stage A version"
    if Path(bpy.data.filepath).resolve() != base:
        bpy.ops.wm.open_mainfile(filepath=str(base))
    scene = bpy.context.scene
    assert scene.unit_settings.system == "METRIC" and abs(scene.unit_settings.scale_length - 1.0) < 1e-9
    rng = random.Random(SEED)
    report = dict(version="stageA_v3", seed=L.SEED, size_m=[60, 60], base=str(base), buildings={}, stairs={}, market={})
    dist = bpy.data.collections.new("Favela_District60")
    scene.collection.children.link(dist)
    C = {k: B1.new_coll("D60_" + k, dist) for k in (
        "00_Terrain", "01_Roads_Lanes", "02_Exterior_Stairs", "03_Retaining_Walls_Rails", "04_Buildings",
        "05_Market_Mercadinho", "06_Gathering_Largo", "07_Structural_Props", "08_Signs_PTBR", "09_Utility_Infrastructure",
        "10_Future_Expansion_Markers", "11_Planning_Labels_TopViewOnly", "12_Navigation_Markers", "13_Existing_Block_Root")}
    B1.attach_block(C["13_Existing_Block_Root"])
    build_terrain(C["00_Terrain"])
    log(f"terrain built ({NF}x{NF} cells of {GF} m)")
    nw = build_platform_walls(C["03_Retaining_Walls_Rails"])
    build_stairs(C["02_Exterior_Stairs"], report)
    log(f"{nw} retaining wall pieces, {len(report['stairs'])} stairs")
    access = {}
    for spec in L.SPECS:
        acc_pt, (a, t, nn, ln, door_u, shop) = build_building(spec, C["04_Buildings"], report, rng)
        access[spec["id"]] = acc_pt
        if spec.get("sign") and shop:
            sa, st_, sn, sln = edge_frame(spec["vols"][spec["shop"][0]]["poly"], spec["shop"][1])
            ang = math.atan2(st_[1], st_[0])
            mx, my = sa[0] + st_[0] * sln / 2 + sn[0] * 0.12, sa[1] + st_[1] * sln / 2 + sn[1] * 0.12
            B1.make_text(f"SIGN_{spec['id']}", spec["sign"], (mx, my, spec["z0"] + 2.65), 0.3, C["08_Signs_PTBR"], rot=(math.pi / 2, 0, ang))
    log(f"{len(L.SPECS)} buildings built")
    access["M1"] = B1.build_market(C["05_Market_Mercadinho"], C["08_Signs_PTBR"], report)
    for hid, h in L.EXISTING.items():
        if h["door_access"]:
            access[hid] = h["door_access"]
    npoles = build_props(C["07_Structural_Props"], C["09_Utility_Infrastructure"], C["06_Gathering_Largo"], report)
    build_markers(C["10_Future_Expansion_Markers"], C["12_Navigation_Markers"], C["11_Planning_Labels_TopViewOnly"], access, report)
    C["11_Planning_Labels_TopViewOnly"].hide_render = True
    C["12_Navigation_Markers"].hide_render = True
    scene["district_size_m"] = 60.0
    scene["stage"] = "A v3 - dense irregular blockout (awaiting approval)"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    rep = out.with_suffix(".layout.json")
    report["streets"] = {s.id: dict(name=s.name, kind=s.kind, width_m=round(2 * s.hw0, 2), length_m=round(s.L, 1)) for s in L.STREETS}
    report["poles"] = npoles
    rep.write_text(json.dumps(report, indent=1), encoding="utf-8")
    log(f"saved {out}")
    log(f"report {rep}")


if __name__ == "__main__":
    main()
