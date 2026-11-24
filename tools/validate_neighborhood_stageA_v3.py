"""Structural / navigation checks for the Stage A v3 (dense, irregular) neighbourhood blockout. Run INSIDE Blender:

    blender -b favela_neighborhood_60x60_stageA_v3.blend --python-exit-code 1 --python tools/validate_neighborhood_stageA_v3.py -- \
        --base favela_stage1_v10_home.blend --out previews/neighborhood_stageA_v3/validation_stageA_v3.json

Checks: extents; building count / density / variation; shared-wall (touching) vs alley relationships and overlaps between
buildings (convex footprint SAT + exact polygon distance); keep-outs (home block, streets); stairs; approved-home
preservation against the untouched base file; 3-D walkability flood fill built from ray casts (0.25 m grid, step <= 0.30 m,
headroom >= 1.8 m, WALLS BLOCK horizontal movement) from the home doorstep to every building door, event, connection, the
market interior / roof, both ends of every stair and along every street; loop redundancy; measured clear lane widths.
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
import neighborhood_layout_v3 as L  # noqa: E402
if "--variant" in sys.argv and sys.argv[sys.argv.index("--variant") + 1] == "v4":
    import neighborhood_layout_v4  # noqa: E402,F401  (patches L.SPECS with the corrected massing)
VARIANT = sys.argv[sys.argv.index("--variant") + 1] if "--variant" in sys.argv else "v3"
if VARIANT == "v5":
    import neighborhood_layout_v5 as V5  # noqa: E402  (patches L.SPECS with the refined massing)
if VARIANT == "v6":
    import neighborhood_layout_v6 as V6  # noqa: E402  (patches L.SPECS / GEN with the proportion-corrected massing)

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



def L_offset(poly, d):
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


def rect_poly(rect):
    x0, y0, x1, y1 = rect
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ----------------------------------------------------------------------------- preservation (same method as v1/v2)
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
        if lo.type == "MESH" and fingerprint_mesh(lo.data) != fingerprint_mesh(cur.data):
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
    for lo in linked:
        bpy.data.objects.remove(lo)
    return dict(objects_compared=len(names), identical=n_ok, differences=diffs)


def check_market_unchanged(v5_path):
    with bpy.data.libraries.load(str(v5_path), link=True) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(("BLD_M1", "SIGN_M1"))]
    linked = [o for o in bpy.data.objects if o.library]
    diffs = []
    for lo in linked:
        cur = bpy.data.objects.get(lo.name)
        if cur is None:
            diffs.append(f"{lo.name}: missing")
        elif lo.type == "MESH" and fingerprint_mesh(lo.data) != fingerprint_mesh(cur.data):
            diffs.append(f"{lo.name}: mesh differs")
        elif any(abs(lo.matrix_basis[i][j] - cur.matrix_basis[i][j]) > 1e-6 for i in range(4) for j in range(4)):
            diffs.append(f"{lo.name}: transform differs")
    n = len(linked)
    for lo in linked:
        bpy.data.objects.remove(lo)
    return dict(objects_compared=n, differences=diffs)


# ----------------------------------------------------------------------------- navigation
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
            origin = Vector((x, y, 70.0))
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


class Walk:
    def __init__(self, bvh, cols):
        self.bvh, self.cols = bvh, cols
        self.cache = {}

    def blocked(self, a, b):
        key = (a, b) if a <= b else (b, a)
        if key in self.cache:
            return self.cache[key]
        (i, j, k), (i2, j2, k2) = a, b
        za, zb = self.cols[(i, j)][k], self.cols[(i2, j2)][k2]
        ox, oy = (i + 0.5) * CELL, (j + 0.5) * CELL
        dx, dy = (i2 - i) * CELL, (j2 - j) * CELL
        ln = math.hypot(dx, dy)
        z = max(za, zb) + 0.55
        hit = self.bvh.ray_cast(Vector((ox, oy, z)), Vector((dx / ln, dy / ln, 0)), ln)
        r = hit[0] is not None
        self.cache[key] = r
        return r

    def flood(self, seeds, blocked_nodes=frozenset()):
        comp = set()
        stack = []
        for s in seeds:
            if s is not None and s not in blocked_nodes:
                comp.add(s)
                stack.append(s)
        while stack:
            i, j, k = stack.pop()
            z = self.cols[(i, j)][k]
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = self.cols.get((i + di, j + dj))
                if not nb:
                    continue
                for k2, z2 in enumerate(nb):
                    n2 = (i + di, j + dj, k2)
                    if abs(z2 - z) <= STEP_MAX and n2 not in comp and n2 not in blocked_nodes and not self.blocked((i, j, k), n2):
                        comp.add(n2)
                        stack.append(n2)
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
            if ln < 0.2:
                continue
            dx, dy = (bx - ax) / ln, (by - ay) / ln
            nx, ny = -dy, dx
            for s in range(int(ln) + 1):
                x, y = ax + dx * s, ay + dy * s
                nd = node_at(cols, x, y, L.ground_z(min(max(x, .01), 59.99), min(max(y, .01), 59.99)), 0.8)
                if nd is None:
                    continue
                zz = cols[(nd[0], nd[1])][nd[2]] + 1.0
                o = Vector((x, y, zz))
                dl = bvh.ray_cast(o, Vector((nx, ny, 0)), 6.0)[3]
                dr = bvh.ray_cast(o, Vector((-nx, -ny, 0)), 6.0)[3]
                widths.append(round((dl if dl else 6.0) + (dr if dr else 6.0), 2))
        if widths:
            out[rid] = dict(min=min(widths), median=sorted(widths)[len(widths) // 2], max=max(widths), samples=len(widths))
    return out


# ----------------------------------------------------------------------------- main
def main():
    base = Path(arg("--base", str(ROOT / "favela_stage1_v10_home.blend"))).resolve()
    out = Path(arg("--out", str(ROOT / "previews" / "neighborhood_stageA_v3" / "validation_stageA_v3.json"))).resolve()
    layout_json = Path(bpy.data.filepath).with_suffix(".layout.json")
    report = json.loads(layout_json.read_text(encoding="utf-8")) if layout_json.is_file() else {}
    sc = bpy.context.scene
    check(sc.unit_settings.system == "METRIC" and abs(sc.unit_settings.scale_length - 1) < 1e-9, "units are not metric 1 unit = 1 m")

    terr = bpy.data.objects["TERRAIN_District_Zones"]
    xs = [v.co.x for v in terr.data.vertices]
    ys = [v.co.y for v in terr.data.vertices]
    zs = [v.co.z for v in terr.data.vertices]
    INFO["extent_m"] = dict(x=[min(xs), max(xs)], y=[min(ys), max(ys)], z=[round(min(zs), 2), round(max(zs), 2)])
    check(abs(min(xs)) < 1e-6 and abs(max(xs) - 60) < 1e-6 and abs(min(ys)) < 1e-6 and abs(max(ys) - 60) < 1e-6, "terrain is not exactly 60 x 60 m")
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is None and not o.name.startswith(("MARK_", "FX_")):
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                if not (-0.5 <= w.x <= 60.5 and -0.5 <= w.y <= 60.5):
                    FAIL.append(f"{o.name}: outside the 60 x 60 m district at {tuple(round(v, 1) for v in w)}")
                    break

    # ---- buildings: count, variation, density
    bl = [o for o in bpy.data.objects if o.name.startswith("BLD_B") and o.name.endswith("_Mass")]
    n_new = len(bl)
    INFO["buildings_total"] = n_new + 1 + 4
    INFO["buildings_new"] = n_new
    INFO["buildings_existing_block"] = 4
    check(n_new == len(L.SPECS), "building meshes differ from the layout specs")
    bdata = report.get("buildings", {})
    INFO["storeys"] = dict(sorted(collections.Counter(b["storeys"] for b in bdata.values()).items()))
    INFO["roof_types"] = dict(collections.Counter(r for b in bdata.values() for r in b["roofs"]))
    INFO["wall_colours"] = dict(collections.Counter(b["colour"] for b in bdata.values()))
    INFO["kinds"] = dict(collections.Counter(b["kind"] for b in bdata.values()))
    INFO["volumes_total"] = sum(b["volumes"] for b in bdata.values())
    INFO["with_partial_upper_floor"] = sum(1 for b in bdata.values() if "partial_upper" in b["features"])
    INFO["with_unfinished_top"] = sum(1 for b in bdata.values() if b.get("setback"))
    INFO["with_balcony"] = sum(1 for b in bdata.values() if "balcony" in b["features"])
    INFO["raised_entrances_2plus_risers"] = sum(1 for b in bdata.values() if b.get("entrance_risers", 1) >= 2)
    INFO["height_range_m"] = [min(b["height_m"] for b in bdata.values()), max(b["height_m"] for b in bdata.values())]
    INFO["property_groups"] = len({b["prop"] for b in bdata.values()})
    cov = sum(1 for i in range(L.NG) for j in range(L.NG) if L.GEN.owner[i][j])
    INFO["building_coverage_pct_of_60x60"] = round(100.0 * cov / (L.NG * L.NG), 1)
    street_cells = sum(1 for i in range(L.NG) for j in range(L.NG) if L.SV[i][j] < 0)
    INFO["street_pct_of_60x60"] = round(100.0 * street_cells / (L.NG * L.NG), 1)

    # ---- footprint relations (convex ground footprints; exact polygon distance)
    foot = [(s["id"], "new", v["poly"]) for s in L.SPECS for v in s["vols"] if v["f0"] == 0]
    foot.append(("M1", "market", rect_poly(L.MARKET["rect"])))
    for hid, h in L.EXISTING.items():
        foot.append((hid, "existing", rect_poly(h["rect"])))
    touching, alleys, bad = [], [], []
    for a in range(len(foot)):
        for b in range(a + 1, len(foot)):
            pa, pb = foot[a][2], foot[b][2]
            ba, bb = L.bbox(pa), L.bbox(pb)
            if ba[0] > bb[2] + 1.5 or bb[0] > ba[2] + 1.5 or ba[1] > bb[3] + 1.5 or bb[1] > ba[3] + 1.5:
                continue
            if foot[a][0] == foot[b][0]:
                continue                 # volumes of one attached residence
            if foot[a][1] == "existing" and foot[b][1] == "existing":
                continue                 # approved block: not ours to judge
            d = L.poly_dist(pa, pb)
            key = f"{foot[a][0]}-{foot[b][0]}"
            if d < 0:
                bad.append(f"{key} overlap {L.sat_pen(pa, pb):.2f} m")
            elif d <= 0.04:
                touching.append(key)
            elif d < 0.75:
                bad.append(f"{key} sliver gap {d:.2f} m")
            elif d < 1.6:
                alleys.append((d, key))
    check(not bad, f"building relation errors: {bad[:12]}")
    INFO["shared_wall_pairs"] = len(touching)
    INFO["narrow_alley_pairs_0.75_to_1.6m"] = len(alleys)
    INFO["narrowest_alleys_m"] = [(round(d, 2), k) for d, k in sorted(alleys)[:8]]
    INFO["upper_volumes_inside_footprint"] = all(L.pip(*L.centroid(v["poly"]), s["vols"][0]["poly"]) for s in L.SPECS for v in s["vols"][1:])
    hk = rect_poly(L.HOME_KEEPOUT)
    blk = rect_poly((21.4, 13.4, 37.6, 29.6))
    intr = [f[0] for f in foot if f[1] != "existing" and (L.sat_pen(f[2], hk) > 0 or (f[1] == "new" and L.sat_pen(f[2], blk) > 0))]
    check(not intr, f"buildings inside the home keep-out / block margin: {intr}")
    out_of = sorted({s["id"] for s in L.SPECS for v in s["vols"] for x, y in v["poly"] if not (0 <= x <= 60 and 0 <= y <= 60)})
    check(not out_of, f"volumes outside the 60 x 60 m boundary: {out_of}")
    # streets must stay clear of every ground footprint
    clash = collections.Counter()
    for st in L.STREETS:
        s = 0.0
        while s <= st.L:
            x, y, tx, ty = st.at(s)
            hw = st.hw(s)
            for off in (-hw + 0.1, 0.0, hw - 0.1):
                px, py = x - ty * off, y + tx * off
                for fid, kind, poly in foot:
                    if L.pip(px, py, poly):
                        clash[f"{st.id}:{fid}"] += 1
            s += 0.5
    check(not clash, f"streets run through buildings: {dict(list(clash.items())[:10])}")
    mkt = L.MARKET["rect"]
    INFO["market_rect"] = list(mkt)

    # ---- support of upper volumes (no floating masses) and unchanged footprints / doors (v5 vs locked v4)
    unsupported = []
    for sp in L.SPECS:
        lowfoot = L_offset(sp["vols"][0]["poly"], 0.55)
        for vi, v in enumerate(sp["vols"][1:], 1):
            if v["f0"] <= 0:
                continue
            lower = [u for u in sp["vols"] if u["f1"] == v["f0"] or (u["f0"] < v["f0"] < u["f1"] + 1)]
            ok_any = any(all(L.pip(x, y, L_offset(u["poly"], 0.55)) for x, y in v["poly"]) for u in lower) or all(L.pip(x, y, lowfoot) for x, y in v["poly"])
            if not ok_any:
                unsupported.append(f"{sp['id']}:vol{vi}")
    check(not unsupported, f"upper volumes not supported by the volume below: {unsupported}")
    INFO["upper_volumes_supported"] = not unsupported
    if VARIANT == "v6":
        import math as _m
        bad_dim, cake = [], []
        for sp in L.SPECS:
            gv = [v for v in sp["vols"] if v["f0"] == 0]
            A = sum(L.area(v["poly"]) for v in gv)
            main = gv[0]["poly"]
            e_ = [_m.hypot(main[(i + 1) % 4][0] - main[i][0], main[(i + 1) % 4][1] - main[i][1]) for i in range(4)] if len(main) == 4 else [3, 3, 3, 3]
            mind = min((e_[0] + e_[2]) / 2, (e_[1] + e_[3]) / 2)
            nclosed = max(v["f1"] for v in sp["vols"] if v.get("kind") not in ("frame", "room"))
            if A < 13.5 or mind < 2.8 or (nclosed >= 2 and (A < 20 or mind < 3.3)) or (nclosed >= 3 and (A < 40 or mind < 5.0)):
                bad_dim.append(f"{sp['id']} area {A:.0f} min {mind:.1f} storeys {nclosed}")
            allup = [v for v in sp["vols"] if v["f0"] > 0 and v.get("kind") != "room"]
            if len(allup) >= 2:
                cake.append(sp["id"])
            for v in allup:
                if v.get("kind") == "frame":
                    continue
                below = [u for u in sp["vols"] if u["f1"] == v["f0"] and u is not v]
                if below and V6.shared_edges(v["poly"], below[0]["poly"]) < 2:
                    cake.append(sp["id"])
        check(not bad_dim, f"implausible building dimensions: {bad_dim}")
        check(not cake, f"wedding-cake stacks remain: {sorted(set(cake))}")
        INFO["v6_buildings_before"] = len(V6.V5_SPECS)
        INFO["v6_buildings_after"] = len(L.SPECS)
        INFO["v6_ground_masses_after"] = sum(1 for sp in L.SPECS for v in sp["vols"] if v["f0"] == 0)
        INFO["v6_merged_masses"] = len(V6.LOG["merged"])
        INFO["v6_removed_masses"] = len(V6.LOG["removed"])
        gareas = sorted(sum(L.area(v["poly"]) for v in sp["vols"] if v["f0"] == 0) for sp in L.SPECS)
        INFO["v6_ground_area_min_median_max_m2"] = [round(gareas[0], 1), round(gareas[len(gareas) // 2], 1), round(gareas[-1], 1)]
        mk = check_market_unchanged(ROOT / "favela_neighborhood_60x60_stageA_v5.blend")
        INFO["market_vs_v5"] = mk
        check(not mk["differences"], f"market differs from v5: {mk['differences'][:4]}")
    if VARIANT == "v5":
        moved = [sid for sid, poly in V5.V4_FOOT.items() if [tuple(round(c, 6) for c in p) for p in poly] !=
                 [tuple(round(c, 6) for c in p) for p in next(s_ for s_ in L.SPECS if s_["id"] == sid)["vols"][0]["poly"]]]
        check(not moved, f"ground footprints changed against v4: {moved}")
        door_diff = [a["id"] for a, b in zip(V5.V4_SPECS, L.SPECS) if (a["door"], a["access"], a["z0"] if False else a["g_front"]) != (b["door"], b["access"], b["g_front"])]
        check(not door_diff, f"entrance positions changed against v4: {door_diff}")
        INFO["v5_ground_footprints_identical_to_v4"] = not moved
        INFO["v5_entrances_identical_to_v4"] = not door_diff
        INFO["v5_modified_buildings"] = len(V5.MODIFIED)
        INFO["v5_awnings"] = sum(1 for s_ in L.SPECS if s_.get("awning"))

    # ---- stairs
    st_rep = report.get("stairs", {})
    bad_st = [f"{k}: riser {v['riser_m']} tread {v['tread_m']}" for k, v in st_rep.items() if v["riser_m"] > 0.185 or v["tread_m"] < 0.27]
    check(not bad_st, f"stairs out of comfort range: {bad_st}")
    INFO["stairs"] = dict(count=len(st_rep), max_riser_m=max(v["riser_m"] for v in st_rep.values()),
                          min_tread_m=min(v["tread_m"] for v in st_rep.values()), min_width_m=min(v["width_m"] for v in st_rep.values()))
    ent = [b["entrance_risers"] for b in bdata.values()]
    INFO["entrance_stairs_risers_max"] = max(ent)

    # ---- home preserved
    pres = check_home_preserved(base)
    INFO["home_preservation"] = pres
    check(not pres["differences"], f"approved block differs from base file: {pres['differences'][:5]}")
    check(pres["objects_compared"] >= 100, "too few base objects compared")

    # ---- navigation
    objs = collision_objects()
    bvh, ntri = build_bvh(objs)
    INFO["nav_collision"] = dict(objects=len(objs), triangles=ntri)
    cols = scan(bvh)
    walk = Walk(bvh, cols)
    all_nodes = [(i, j, k) for (i, j), zl in cols.items() for k in range(len(zl))]
    seed = node_at(cols, 25.45, 16.7, 2.4)
    check(seed is not None, "no walkable node at the player home's doorstep")
    reach = walk.flood([seed]) if seed else set()
    INFO["nav_nodes_total"] = len(all_nodes)
    INFO["nav_nodes_reachable_from_home_door"] = len(reach)
    INFO["reachable_area_m2"] = round(len(reach) * CELL * CELL, 1)
    targets = {}
    for o in bpy.data.objects:
        if o.get("nav_kind"):
            targets[o.name] = (o.location.x, o.location.y, o.location.z)
    results, missing = {}, []
    for name, (x, y, z) in sorted(targets.items()):
        nd = node_at(cols, min(max(x, .1), 59.9), min(max(y, .1), 59.9), z, 0.7)
        ok = nd is not None and nd in reach
        results[name] = "reachable" if ok else ("no-walkable-node" if nd is None else "NOT-REACHABLE")
        if not ok:
            missing.append(f"{name} ({results[name]})")
    INFO["nav_targets_total"] = len(results)
    INFO["nav_targets_reachable"] = sum(1 for v in results.values() if v == "reachable")
    INFO["nav_targets_failed"] = {k: v for k, v in results.items() if v != "reachable"}
    check(not missing, f"unreachable targets from the home doorstep: {missing[:20]}")
    INFO["doors_reachable"] = sum(1 for k, v in results.items() if k.startswith("NAV_Door_") and v == "reachable")
    INFO["doors_total"] = sum(1 for k in results if k.startswith("NAV_Door_"))
    mi = node_at(cols, 44.0, 15.0, L.MARKET["floor_z"], 0.3)
    mr = node_at(cols, 44.0, 17.0, L.MARKET["roof_z"], 0.3)
    check(mi in reach, "market interior not reachable")
    check(mr in reach, "market roof walkway (Laje) not reachable")
    INFO["market_interior_reachable"] = mi in reach
    INFO["market_roof_reachable"] = mr in reach
    # stairs: both ends reachable
    bad_ends = []
    for k, v in st_rep.items():
        for end in ("bottom", "top"):
            x, y = v[end]
            z = v["z_lo"] if end == "bottom" else v["z_hi"]
            nd = node_at(cols, x, y, z, 0.6)
            if nd is None or nd not in reach:
                bad_ends.append(f"{k}:{end}")
    check(not bad_ends, f"stair ends not reachable: {bad_ends}")
    INFO["stairs_both_ends_reachable"] = not bad_ends
    # streets: every centre-line sample walkable and reachable
    bad_samples = collections.Counter()
    n_samples = 0
    for st in L.STREETS:
        s = 1.0
        while s < st.L - 0.5:
            x, y, *_ = st.at(s)
            n_samples += 1
            nd = node_at(cols, min(max(x, .1), 59.9), min(max(y, .1), 59.9), L.ground_z(min(max(x, .01), 59.99), min(max(y, .01), 59.99)), 0.9)
            if nd is None or nd not in reach:
                bad_samples[st.id] += 1
            s += 1.5
    INFO["street_centreline_samples"] = n_samples
    INFO["street_centreline_unreachable"] = dict(bad_samples)
    check(not bad_samples, f"street centre-line cells not walkable / reachable: {dict(bad_samples)}")
    # large ground-level islands that are not connected (ignore terrain under buildings)
    allcomp = {}
    cid = 0
    for n in all_nodes:
        if n in allcomp or n in reach:
            continue
        comp = walk.flood([n])
        cid += 1
        for m in comp:
            allcomp[m] = cid
    sizes = collections.Counter(allcomp.values())
    islands = []
    for c, cnt in sizes.items():
        if cnt < 200:
            continue
        pts = [m for m, cc in allcomp.items() if cc == c]
        cx = sum(p[0] for p in pts) / len(pts) * CELL
        cy = sum(p[1] for p in pts) / len(pts) * CELL
        cz = sum(cols[(p[0], p[1])][p[2]] for p in pts) / len(pts)
        inside = any(L.pip(cx, cy, f[2]) for f in foot)
        at_ground = abs(cz - L.ground_z(min(max(cx, .01), 59.99), min(max(cy, .01), 59.99))) < 1.0
        islands.append(dict(area_m2=round(cnt * CELL * CELL, 1), centre=[round(cx, 1), round(cy, 1), round(cz, 2)], inside_building=inside, at_ground=at_ground))
        if at_ground and not inside:
            WARN.append(f"ground-level walkable island not connected to the home: {islands[-1]}")
    INFO["islands_not_connected"] = len(islands)
    INFO["islands_ground_level_outside_buildings"] = sum(1 for i in islands if i["at_ground"] and not i["inside_building"])
    # loop redundancy: close the ring at two places (disc r = 1.6 m), exits must stay reachable
    st = L.STREET["S1"]
    exits = [k for k in targets if k.startswith(("NAV_Conn_", "NAV_Event_E3", "NAV_Event_E7", "NAV_Door_M1", "NAV_Event_E9", "NAV_Event_E10"))]
    red = {}
    for frac in (0.18, 0.40, 0.62, 0.85):
        x, y, *_ = st.at(st.L * frac)
        blocked = {(i, j, k) for (i, j), zl in cols.items() for k in range(len(zl))
                   if math.hypot((i + 0.5) * CELL - x, (j + 0.5) * CELL - y) <= 1.6}
        comp2 = walk.flood([seed], blocked)
        lost = []
        for d in exits:
            tx, ty, tz = targets[d]
            nd = node_at(cols, min(max(tx, .1), 59.9), min(max(ty, .1), 59.9), tz, 0.7)
            if nd not in comp2:
                lost.append(d)
        red[f"ring closed at {round(x, 1)},{round(y, 1)} (S1 {int(frac * 100)}%)"] = "OK" if not lost else lost
        if lost:
            WARN.append(f"single route only when the ring is closed at ({x:.1f},{y:.1f}): {lost}")
    INFO["redundancy_ring_closure"] = red
    widths = measure_widths(bvh, cols)
    INFO["lane_clear_width_m"] = widths
    narrow = {k: v["min"] for k, v in widths.items() if v["min"] < 1.0}
    if narrow:
        WARN.append(f"lane clear width < 1.0 m somewhere: {narrow}")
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
