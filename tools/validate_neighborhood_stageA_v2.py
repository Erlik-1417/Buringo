"""Structural / navigation checks for the Stage A v2 (organic) neighbourhood blockout. Run INSIDE Blender:

    blender -b favela_neighborhood_60x60_stageA_v2.blend --python-exit-code 1 --python tools/validate_neighborhood_stageA.py -- \
        --base favela_stage1_v10_home.blend --out previews/neighborhood_stageA_v2/validation_stageA_v2.json

Checks: extents, building count/variation, approved-home preservation (mesh fingerprints + transforms against the
untouched base file), footprint overlaps / home keep-out, stair geometry, and a 3-D walkability flood fill built from
ray casts (0.25 m grid, step <= 0.30 m, headroom >= 1.8 m) from the home's doorstep to every door, event, connection,
the market interior and the market roof; plus measured clear width along each lane centre-line.
"""
import collections
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import neighborhood_layout_v2 as L  # noqa: E402

CELL = 0.25
N = int(60 / CELL)
STEP_MAX = 0.30
HEADROOM = 1.8
FAIL, WARN, INFO = [], [], {}


def arg(flag, default=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return argv[argv.index(flag) + 1] if flag in argv else default


def check(cond, msg):
    if not cond:
        FAIL.append(msg)
    return cond


# ----------------------------------------------------------------------------- geometry helpers
def rect_poly(rect, rot=0.0):
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca)
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def sat_overlap(p, q, tol=0.0):
    """Separating-axis test for convex polygons; returns penetration depth (>0 overlap) or <= 0 gap (min over axes)."""
    best = 1e9
    for poly in (p, q):
        for i in range(len(poly)):
            ax, ay = poly[i][1] - poly[(i + 1) % len(poly)][1], poly[(i + 1) % len(poly)][0] - poly[i][0]
            ln = math.hypot(ax, ay)
            ax, ay = ax / ln, ay / ln
            pa = [x * ax + y * ay for x, y in p]
            pb = [x * ax + y * ay for x, y in q]
            ov = min(max(pa), max(pb)) - max(min(pa), min(pb))
            best = min(best, ov)
    return best


# ----------------------------------------------------------------------------- 1. preservation
def fingerprint_mesh(me):
    s = 0.0
    for v in me.vertices:
        s += v.co.x * 1.0 + v.co.y * 3.1 + v.co.z * 7.3
    return (len(me.vertices), len(me.polygons), round(s, 4), [m.name if m else None for m in me.materials])


def check_home_preserved(base_path):
    with bpy.data.libraries.load(str(base_path), link=True) as (src, dst):
        dst.objects = list(src.objects)
    linked = [o for o in bpy.data.objects if o.library]
    diffs, n_ok = [], 0
    ox, oy, oz = L.BLOCK_OFFSET
    for lo in linked:
        cur = bpy.data.objects.get(lo.name)
        if cur is None:
            diffs.append(f"{lo.name}: missing")
            continue
        if lo.type == "MESH":
            if fingerprint_mesh(lo.data) != fingerprint_mesh(cur.data):
                diffs.append(f"{lo.name}: mesh data differs")
                continue
        ml, mc = lo.matrix_basis, cur.matrix_basis
        if any(abs(ml[i][j] - mc[i][j]) > 1e-6 for i in range(4) for j in range(4)):
            diffs.append(f"{lo.name}: local transform differs")
            continue
        if cur.parent is not None:
            if cur.parent.name != "BLOCK_Existing_Root":
                diffs.append(f"{lo.name}: unexpected parent {cur.parent.name}")
                continue
            mw = (cur.parent.matrix_world @ cur.matrix_parent_inverse @ cur.matrix_basis).translation - lo.matrix_basis.translation
            if (mw - Vector((ox, oy, oz))).length > 1e-5:
                diffs.append(f"{lo.name}: world offset {tuple(round(v, 4) for v in mw)}")
                continue
        elif not lo.name.startswith(("CAM_", "SUN_", "FX_Haze")):
            diffs.append(f"{lo.name}: not attached to the block root")
            continue
        n_ok += 1
    names = [lo.name for lo in linked]
    for lo in linked:  # drop the linked copies again
        bpy.data.objects.remove(lo)
    return dict(objects_compared=len(names), identical=n_ok, differences=diffs)


# ----------------------------------------------------------------------------- 2. navigation
SKIP = ("Cable", "Fabric", "Glass", "Decals", "Interior_Cards", "Haze", "SIGN_", "Sign_Text", "FX_", "CAM_", "LBL_", "MARK_")
COLLIDE_COLLS = tuple("D60_" + n for n in ("00_Terrain", "01_Roads_Lanes", "02_Exterior_Stairs", "03_Retaining_Walls_Rails", "04_Buildings",
                                           "05_Market_Mercadinho", "06_Gathering_Largo", "07_Structural_Props", "09_Utility_Infrastructure"))


def collision_objects():
    objs = []
    for c in bpy.data.collections:
        if c.name in COLLIDE_COLLS:
            objs += [o for o in c.objects if o.type == "MESH"]
    block = bpy.data.objects["BLOCK_Existing_Root"]
    for o in bpy.data.objects:
        if o.parent is block and o.type == "MESH" and not any(s in o.name for s in SKIP) and \
                o.name.startswith(("BLD_", "TERRAIN_", "PROP_Street", "PROP_Passage", "ALLEY_Pavement")):
            objs.append(o)
    return objs


def build_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    verts, tris = [], []
    for o in objs:
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        mw = o.matrix_world
        base = len(verts)
        verts.extend(tuple(mw @ v.co) for v in me.vertices)
        tris.extend((base + t.vertices[0], base + t.vertices[1], base + t.vertices[2]) for t in me.loop_triangles)
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(verts, tris), len(tris)


def scan(bvh):
    down = Vector((0, 0, -1))
    cols = {}
    for i in range(N):
        x = (i + 0.5) * CELL
        for j in range(N):
            y = (j + 0.5) * CELL
            origin = Vector((x, y, 60.0))
            hits = []
            for _ in range(14):
                h = bvh.ray_cast(origin, down)
                if h[0] is None:
                    break
                hits.append((h[0].z, h[1].z))
                origin = Vector((x, y, h[0].z - 1e-3))
            nodes = []
            for k, (z, nz) in enumerate(hits):
                if nz < 0.7:
                    continue
                above = hits[k - 1][0] if k > 0 else 1e9
                if above - z >= HEADROOM:
                    nodes.append(z)
            if nodes:
                cols[(i, j)] = nodes
    return cols


def flood(cols, seeds):
    comp = {}
    cid = 0
    for seed in seeds:
        if seed in comp:
            continue
        cid += 1
        stack = [seed]
        comp[seed] = cid
        while stack:
            i, j, k = stack.pop()
            z = cols[(i, j)][k]
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = cols.get((i + di, j + dj))
                if not nb:
                    continue
                for k2, z2 in enumerate(nb):
                    if abs(z2 - z) <= STEP_MAX and (i + di, j + dj, k2) not in comp:
                        comp[(i + di, j + dj, k2)] = cid
                        stack.append((i + di, j + dj, k2))
    return comp


def node_at(cols, x, y, z, tol=0.45):
    i, j = min(N - 1, max(0, int(x / CELL))), min(N - 1, max(0, int(y / CELL)))
    best = None
    for di in (0, -1, 1):
        for dj in (0, -1, 1):
            for k, zz in enumerate(cols.get((i + di, j + dj), [])):
                d = abs(zz - z) + 0.15 * (abs(di) + abs(dj))
                if abs(zz - z) <= tol and (best is None or d < best[0]):
                    best = (d, (i + di, j + dj, k))
    return best[1] if best else None


def measure_widths(bvh, cols):
    out = {}
    for rid, pts in L.ROUTES:
        widths = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            ln = math.hypot(bx - ax, by - ay)
            dx, dy = (bx - ax) / ln, (by - ay) / ln
            nx, ny = -dy, dx
            for s in range(int(ln) + 1):
                x, y = ax + dx * s, ay + dy * s
                z = L.ground_z(min(max(x, .01), 59.99), min(max(y, .01), 59.99))
                nd = node_at(cols, x, y, z + 0.0, 0.8)
                if nd is None:
                    continue
                zz = cols[(nd[0], nd[1])][nd[2]] + 1.0
                o = Vector((x, y, zz))
                dl = bvh.ray_cast(o, Vector((nx, ny, 0)), 8.0)[3]
                dr = bvh.ray_cast(o, Vector((-nx, -ny, 0)), 8.0)[3]
                widths.append(round((dl if dl else 8.0) + (dr if dr else 8.0), 2))
        if widths:
            out[rid] = dict(min=min(widths), median=sorted(widths)[len(widths) // 2], max=max(widths), samples=len(widths))
    return out


# ----------------------------------------------------------------------------- main
def main():
    base = Path(arg("--base", str(ROOT / "favela_stage1_v10_home.blend"))).resolve()
    out = Path(arg("--out", str(ROOT / "previews" / "neighborhood_stageA_v2" / "validation_stageA_v2.json"))).resolve()
    layout_json = Path(bpy.data.filepath).with_suffix(".layout.json")
    report = json.loads(layout_json.read_text(encoding="utf-8")) if layout_json.is_file() else {}
    sc = bpy.context.scene
    check(sc.unit_settings.system == "METRIC" and abs(sc.unit_settings.scale_length - 1) < 1e-9, "units are not metric 1 unit = 1 m")

    # extents of the district (terrain zones)
    terr = bpy.data.objects["TERRAIN_District_Zones"]
    xs = [v.co.x for v in terr.data.vertices]
    ys = [v.co.y for v in terr.data.vertices]
    zs = [v.co.z for v in terr.data.vertices]
    INFO["extent_m"] = dict(x=[min(xs), max(xs)], y=[min(ys), max(ys)], z_top=[round(min(zs), 2), round(max(zs), 2)])
    check(abs(min(xs)) < 1e-6 and abs(max(xs) - 60) < 1e-6 and abs(min(ys)) < 1e-6 and abs(max(ys) - 60) < 1e-6, "terrain is not exactly 60 x 60 m")
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is None and not o.name.startswith(("MARK_", "FX_")):
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                if not (-0.5 <= w.x <= 60.5 and -0.5 <= w.y <= 60.5):
                    FAIL.append(f"{o.name}: outside the 60 x 60 m district at {tuple(round(v, 1) for v in w)}")
                    break

    # buildings
    bl = [o for o in bpy.data.objects if o.name.startswith("BLD_R") and o.name.endswith("_Mass")]
    existing = [f"BLD_Residential_00{i}" for i in range(1, 5)]
    n_bld = len(bl) + 1 + len(existing)  # new + market + existing four
    INFO["buildings_total"] = n_bld
    INFO["buildings_new_residential"] = len(bl)
    INFO["buildings_existing_block"] = 4
    INFO["market"] = 1
    check(15 <= n_bld <= 20, f"building count {n_bld} outside 15-20")
    bdata = report.get("buildings", {})
    INFO["storeys"] = dict(collections.Counter(b["storeys"] for b in bdata.values()))
    INFO["roof_types"] = dict(collections.Counter(r for b in bdata.values() for r in b["roofs"]))
    INFO["volumes_total"] = sum(b["volumes"] for b in bdata.values())
    INFO["volumes_per_building"] = {k: b["volumes"] for k, b in bdata.items()}
    INFO["with_cantilever_overhang"] = [k for k, b in bdata.items() if b.get("overhang")]
    INFO["wall_colours"] = dict(collections.Counter(b["colour"] for b in bdata.values()))
    INFO["tiers"] = dict(collections.Counter(b["tier"] for b in bdata.values()))
    INFO["with_setback_unfinished_top"] = [k for k, b in bdata.items() if b.get("setback")]
    INFO["with_balcony"] = [k for k, b in bdata.items() if "balcony" in b["features"]]
    INFO["height_range_m"] = [min(b["height_m"] for b in bdata.values()), max(b["height_m"] for b in bdata.values())]

    # footprints: every convex volume of every building, pairwise between different buildings
    vols = []  # (building id, kind, polygon)
    for b in L.BUILDINGS:
        for k, v in enumerate(b["vols"]):
            vols.append((b["id"], "new", v["poly"], v["f0"]))
    vols.append(("M1", "market", rect_poly(L.MARKET["rect"]), 0))
    for hid, h in L.EXISTING.items():
        vols.append((hid, "existing", rect_poly(h["rect"]), 0))
    min_gap, bad = {}, []
    for a in range(len(vols)):
        for b in range(a + 1, len(vols)):
            ia, ib = vols[a][0], vols[b][0]
            if ia == ib:
                continue
            d = sat_overlap(vols[a][2], vols[b][2])
            if d > 0.001:
                bad.append(f"{ia} x {ib} overlap {d:.2f} m")
            elif d > -3.0:
                key = f"{ia}-{ib}"
                min_gap[key] = min(min_gap.get(key, 9), round(-d, 2))
    check(not bad, f"footprint overlaps: {bad}")
    INFO["closest_building_gaps_m"] = dict(sorted(min_gap.items(), key=lambda kv: kv[1])[:14])
    INFO["attached_pairs_gap_0"] = sorted(k for k, g in min_gap.items() if g <= 0.02)
    hk = rect_poly(L.HOME_KEEPOUT)
    intr = sorted({v[0] for v in vols if v[1] != "existing" and sat_overlap(v[2], hk) > 0.001})
    check(not intr, f"new buildings inside the home keep-out zone: {intr}")
    out_of = sorted({v[0] for v in vols for x, y in v[2] if not (0 <= x <= 60 and 0 <= y <= 60)})
    check(not out_of, f"volumes outside the 60 x 60 m boundary: {out_of}")
    for sid, name, rect in L.STAIRS:
        for v in vols:
            d = sat_overlap(rect_poly(rect), v[2])
            if d > 0.001:
                FAIL.append(f"stair {sid} overlaps building {v[0]} by {d:.2f} m")
    # lane edges and wall centre lines must not run through a ground-floor volume
    ground = [(v[0], v[2]) for v in vols if v[3] == 0]

    def seg_pts(pl, step=0.4):
        for (ax, ay), (bx, by) in zip(pl, pl[1:]):
            ln = math.hypot(bx - ax, by - ay)
            for s in range(max(1, int(ln / step)) + 1):
                t = s / max(1, int(ln / step))
                yield ax + (bx - ax) * t, ay + (by - ay) * t

    clash = {}
    for lane in L.LANES:
        pts = []
        if lane[0] == "h":
            _, lid, _n, pl, a, b, _m = lane
            pts = [(x, y + a + 0.05) for x, y in seg_pts(pl)] + [(x, y + b - 0.05) for x, y in seg_pts(pl)]
        elif lane[0] == "v":
            _, lid, _n, pl, hw, _m = lane
            pts = [(x + hw - 0.05, y) for x, y in seg_pts(pl)] + [(x - hw + 0.05, y) for x, y in seg_pts(pl)]
        else:
            lid, pts = lane[1], list(lane[3])
        for x, y in pts:
            for bid, poly in ground:
                if L._pip(x, y, poly):
                    clash.setdefault(lid, set()).add(bid)
    for wid, pl, side, h, gaps in L.WALLS:
        for x, y in seg_pts(pl):
            if any(g[0] <= x <= g[2] and g[1] <= y <= g[3] for g in gaps):
                continue
            for bid, poly in ground:
                if L._pip(x, y, poly):
                    clash.setdefault(wid, set()).add(bid)
    check(not clash, f"lanes/walls run through buildings: { {k: sorted(v) for k, v in clash.items()} }")
    INFO["home_keepout_box"] = [round(v, 2) for v in L.HOME_KEEPOUT]

    # stairs
    st_rep = report.get("stairs", {})
    bad_st = [f"{k}: riser {v['riser_m']} tread {v['tread_m']}" for k, v in st_rep.items() if v["riser_m"] > 0.185 or v["tread_m"] < 0.27]
    check(not bad_st, f"stairs out of comfort range: {bad_st}")
    INFO["stairs"] = dict(count=len(st_rep), max_riser_m=max(v["riser_m"] for v in st_rep.values()),
                          min_tread_m=min(v["tread_m"] for v in st_rep.values()),
                          min_width_m=min(v["width_m"] for v in st_rep.values()))

    # home preserved
    pres = check_home_preserved(base)
    INFO["home_preservation"] = pres
    check(not pres["differences"], f"approved block differs from base file: {pres['differences'][:5]}")
    check(pres["objects_compared"] >= 100, "too few base objects compared")

    # navigation
    objs = collision_objects()
    bvh, ntri = build_bvh(objs)
    INFO["nav_collision"] = dict(objects=len(objs), triangles=ntri)
    cols = scan(bvh)
    all_nodes = [(i, j, k) for (i, j), zl in cols.items() for k in range(len(zl))]
    seed = node_at(cols, 25.45, 16.7, 2.4)
    check(seed is not None, "no walkable node at the player home's doorstep")
    comp = flood(cols, [seed]) if seed else {}
    reach = {n for n in comp}
    INFO["nav_nodes_total"] = len(all_nodes)
    INFO["nav_nodes_reachable_from_home_door"] = len(reach)
    targets = {}
    for o in bpy.data.objects:
        if o.get("nav_kind"):
            targets[o.name] = (o.location.x, o.location.y, o.location.z)
    results, missing = {}, []
    for name, (x, y, z) in sorted(targets.items()):
        nd = node_at(cols, min(max(x, .1), 59.9), min(max(y, .1), 59.9), z, 0.6)
        ok = nd is not None and nd in reach
        results[name] = "reachable" if ok else ("no-walkable-node" if nd is None else "NOT-REACHABLE")
        if not ok:
            missing.append(f"{name} ({results[name]})")
    INFO["nav_targets"] = results
    check(not missing, f"unreachable targets from the home doorstep: {missing}")
    # market interior + roof
    mi = node_at(cols, 44.0, 15.0, L.MARKET["floor_z"], 0.3)
    mr = node_at(cols, 44.0, 17.0, L.MARKET["roof_z"], 0.3)
    check(mi in reach, "market interior not reachable")
    check(mr in reach, "market roof walkway (Laje) not reachable")
    INFO["market_interior_reachable"] = mi in reach
    INFO["market_roof_reachable"] = mr in reach
    # other large walkable islands at ground level
    allcomp = flood(cols, all_nodes)
    sizes = collections.Counter(allcomp.values())
    mainid = comp[seed] if seed else None
    reach_ids = {allcomp[n] for n in reach} if reach else set()
    islands = []
    for cid, cnt in sizes.items():
        if cid in reach_ids or cnt < 160:
            continue
        pts = [n for n, c in allcomp.items() if c == cid]
        cx = sum(p[0] for p in pts) / len(pts) * CELL
        cy = sum(p[1] for p in pts) / len(pts) * CELL
        cz = sum(cols[(p[0], p[1])][p[2]] for p in pts) / len(pts)
        islands.append(dict(cells=cnt, area_m2=round(cnt * CELL * CELL, 1), centre=[round(cx, 1), round(cy, 1), round(cz, 2)],
                            at_ground=abs(cz - L.ground_z(min(max(cx, .01), 59.99), min(max(cy, .01), 59.99))) < 1.2))
    INFO["walkable_islands_not_connected_to_home"] = islands
    INFO["reachable_area_m2"] = round(len(reach) * CELL * CELL, 1)
    for isl in islands:
        if isl["at_ground"]:
            WARN.append(f"ground-level walkable island not connected to the home: {isl}")
    # redundancy: block one stair at a time (all nodes in its footprint, +-0.3 m) and re-test the key destinations
    def blocked_nodes(stair_ids):
        rects = [r for sid, _n, r in L.STAIRS if sid in stair_ids]
        return {(i, j, k) for (i, j), zl in cols.items() for k in range(len(zl))
                if any(r[0] - 0.3 <= (i + 0.5) * CELL <= r[2] + 0.3 and r[1] - 0.05 <= (j + 0.5) * CELL <= r[3] + 0.05 for r in rects)}

    def reach_without(stair_ids, dests):
        bl = blocked_nodes(stair_ids)
        sub = {k: v for k, v in cols.items()}
        comp2 = {}
        stack = [seed]
        comp2[seed] = 1
        while stack:
            i, j, k = stack.pop()
            z = cols[(i, j)][k]
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for k2, z2 in enumerate(cols.get((i + di, j + dj), [])):
                    n2 = (i + di, j + dj, k2)
                    if abs(z2 - z) <= STEP_MAX and n2 not in comp2 and n2 not in bl:
                        comp2[n2] = 1
                        stack.append(n2)
        res = {}
        for d in dests:
            x, y, z = targets[d]
            nd = node_at(cols, min(max(x, .1), 59.9), min(max(y, .1), 59.9), z, 0.6)
            res[d] = nd in comp2
        return res

    scen = {
        "without ST01 (Escadaria 1): street + market reachable via the Beco do Mercado": (["ST01"], ["NAV_Event_E5", "NAV_Event_E8", "NAV_Conn_C1", "NAV_Door_M1"]),
        "without ST04 (Beco do Mercado): street reachable via the Escadaria": (["ST04"], ["NAV_Event_E5", "NAV_Door_M1", "NAV_Conn_C2"]),
        "without ST02 (Escadaria 2): Largo reachable via the Escada do Largo": (["ST02"], ["NAV_Event_E3", "NAV_Door_R14", "NAV_Conn_C5"]),
        "without ST07 (Escada do Largo): Largo reachable via the Escadaria": (["ST07"], ["NAV_Event_E3", "NAV_Door_R14", "NAV_Conn_C6"]),
        "without ST05 (Beco do Mercado sup.): east terrace + market roof via the Escada Leste": (["ST05"], ["NAV_Event_E6", "NAV_Door_R09", "NAV_Event_E7"]),
        "without ST06 (Escada Leste): east terrace + market roof via the Beco do Mercado": (["ST06"], ["NAV_Event_E6", "NAV_Door_R09", "NAV_Event_E7"]),
        "without ST03 (Escadaria 3): upper street via the Beco Estreito / Escada Alto Leste": (["ST03"], ["NAV_Conn_C9", "NAV_Door_R19", "NAV_Conn_C7"]),
    }
    red = {}
    for name, (blk, dests) in scen.items():
        r = reach_without(blk, dests)
        red[name] = r
        if not all(r.values()):
            WARN.append(f"single route only: {name} -> {[d for d, ok in r.items() if not ok]}")
    INFO["redundancy_single_stair_closed"] = {k: ("OK" if all(v.values()) else v) for k, v in red.items()}
    widths = measure_widths(bvh, cols)
    INFO["lane_clear_width_m"] = widths
    for rid, w in widths.items():
        if w["min"] < 0.9:
            WARN.append(f"lane '{rid}' narrower than 0.9 m somewhere (min {w['min']})")
    # ground-level dead ends: nodes reachable only through a single route are not analysed; connections cover the edges
    res = dict(failures=FAIL, warnings=WARN, info=INFO, status="PASS" if not FAIL else "FAIL")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print("VALIDATION", res["status"], f"failures={len(FAIL)} warnings={len(WARN)}")
    for f in FAIL:
        print("  FAIL", f)
    for w in WARN:
        print("  WARN", w)
    print("  report", out)
    if FAIL:
        sys.exit(1)


main()
