"""Stage A milestone 2 extension: street-edge prototype r2 (shading, topology cleanup, Rua Principal sidewalk).

    blender -b --factory-startup --python-exit-code 1 --python src/build_street_edge_prototype_r2.py -- \
        --out favela_street_edge_prototype_r2.blend --render previews/street_edge_prototype_r2

Two sections (both on the v3 0.15 m grid):
  A  Rua da Volta bend + Ladeira Oeste stair onto PLT_A + retaining walls + W2 door   (same as r1)
  B  Rua Principal road / sidewalk + the Rua da Volta junction + the S2 bar door      (new)
Three render states from identical cameras:
  before    original v3 terrain (TERRAIN_District_Zones, untouched)
  after_r1  r1 method (flat shading, no cleanup, no street-type switch lines)
  after_r2  r2 method: junction-aware lines, region materials, safe sliver welds, smooth custom normals from the
            analytic ground_z gradient (vertex positions unchanged by the normals)
Outside the sections the AFTER states use a derived copy of the v3 terrain with both sections removed (flat).
Nothing protected is modified; r1 files and the r1 part of street_surface.py are unchanged.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from favela_res import compose  # noqa: E402
from favela_res.core import L, MB, K  # noqa: E402
from favela_res.materials import make_materials  # noqa: E402
from favela_res.render import setup_render  # noqa: E402
from favela_res.data import composition_v2  # noqa: E402
from favela_res import street_surface as SS  # noqa: E402

SECTIONS = dict(A=dict(rect=(8.4, 24.0, 21.0, 39.0), name="Rua da Volta bend, Ladeira Oeste stair onto PLT_A, retaining walls, W2 door"),
                B=dict(rect=(13.5, 6.6, 25.5, 13.8), name="Rua Principal road/sidewalk, Rua da Volta junction, S2 bar door"))
STREET_MATS = ("BO_Lane_path", "BO_Lane_road", "BO_Lane_sidewalk", "BO_Lane_largo")
TOL = dict(edge_m=0.02, height_m=0.001, width_m=0.02)


def arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def stats(vals):
    s = sorted(vals)
    if not s:
        return dict(n=0)
    return dict(n=len(s), max=round(s[-1], 4), mean=round(sum(s) / len(s), 4), p95=round(s[int(0.95 * (len(s) - 1))], 4))


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = Path(arg(argv, "--out", str(ROOT / "favela_street_edge_prototype_r2.blend"))).resolve()
    if out.exists() and "--overwrite" not in argv:
        raise SystemExit(f"refusing to overwrite {out}")
    if out.name.startswith(compose.PROTECTED_NAME_PREFIXES) or out.name.startswith("favela_street_edge_prototype_r1"):
        raise SystemExit("refusing a protected / earlier prototype file name")
    report = dict(version="street_edge_prototype_r2", sections={k: v for k, v in SECTIONS.items()}, units={}, checks=[], tolerances=TOL,
                  weld_limits=dict(along_line_m=SS.WELD_ALONG_LINE, to_grid_m=SS.WELD_TO_GRID))
    root, lay, src, src_mesh_names = compose.load_protected_core(bpy, report)
    sc = bpy.context.scene
    lib = make_materials(bpy)
    newc = bpy.data.collections.new(composition_v2.NEW_COLLECTION)
    sc.collection.children.link(newc)
    compose.place_units(bpy, composition_v2.UNITS, lib, newc, report)
    T = bpy.data.objects["TERRAIN_District_Zones"]
    t_sig0 = compose.obj_sig(T)
    mats = {m.name: m for m in T.data.materials}
    NV = int(round(L.SIZE / SS.GF)) + 1
    T.data.calc_loop_triangles()
    diag = {}
    for lt in T.data.loop_triangles:
        vs = list(lt.vertices)
        if max(vs) >= NV * NV:
            continue
        ij = [(v // NV, v % NV) for v in vs]
        i_, j_ = min(a for a, b in ij), min(b for a, b in ij)
        if (i_, j_) in diag:
            continue
        if (i_, j_) in ij and (i_ + 1, j_ + 1) in ij:
            diag[(i_, j_)] = 0
        elif (i_ + 1, j_) in ij and (i_, j_ + 1) in ij:
            diag[(i_, j_)] = 1
    bpy.context.view_layer.update()
    bv3 = BVHTree.FromObject(T, bpy.context.evaluated_depsgraph_get())

    def zhit(tree, x, y):
        h = tree.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
        return h[0].z if h[0] is not None else None
    sz = lambda x, y: zhit(bv3, x, y)  # noqa: E731
    pc = bpy.data.collections.new("PROTOTYPE_StreetEdge_r2")
    sc.collection.children.link(pc)

    def make_obj(name, sec):
        names = sorted(set(sec["mats"]))
        me = bpy.data.meshes.new(name)
        me.from_pydata(sec["verts"], [], [tuple(f) for f in sec["faces"]])
        for n in names:
            me.materials.append(mats[n])
        me.polygons.foreach_set("material_index", [names.index(m) for m in sec["mats"]])
        bm = bmesh.new(); bm.from_mesh(me)
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
        bm.to_mesh(me); bm.free(); me.update()
        ob = bpy.data.objects.new(name, me)
        pc.objects.link(ob)
        return ob

    def coords_hash(me):
        co = [0.0] * (len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        return hash(tuple(round(c, 6) for c in co))
    built, objs = {}, {}
    for key, sd in SECTIONS.items():
        r1 = SS.build_section(sd["rect"], diag, surface_z=sz)
        r2 = SS.build_section_v2(sd["rect"], diag, sz, weld=True)
        built[key] = dict(r1=r1, r2=r2)
        objs[(key, "r1")] = make_obj(f"TERRAIN_{key}_r1_method_flat", r1)
        o2 = make_obj(f"TERRAIN_{key}_r2_clean_smooth", r2)
        h0 = coords_hash(o2.data)
        me = o2.data
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        loop_n = []
        for p in me.polygons:
            for li in p.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                loop_n.append(SS.terrain_normal(v.x, v.y))
        me.normals_split_custom_set(loop_n)
        me.update()
        report.setdefault("shading", {})[key] = dict(method="custom split normals = analytic ground_z gradient; vertex positions untouched",
                                                     vertex_coords_unchanged_by_normals=coords_hash(me) == h0, loops=len(loop_n))
        objs[(key, "r2")] = o2
    # derived v3 copy without the two sections (flat, as v3)
    me2 = T.data.copy()
    me2.name = "TERRAIN_v3_Outside_Sections_mesh"
    bm = bmesh.new(); bm.from_mesh(me2)
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.z > 0.5 and any(r[0] < c.x < r[2] and r[1] < c.y < r[3] for r in (s["rect"] for s in SECTIONS.values())):
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me2); bm.free()
    O = bpy.data.objects.new("TERRAIN_v3_Outside_Sections", me2)
    pc.objects.link(O)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bout = BVHTree.FromObject(O, dg)

    # ---------------------------------------------------------------- measurements
    def measure(key, variant):
        sd = SECTIONS[key]
        x0, y0, x1, y1 = sd["rect"]
        sec = built[key][variant]
        field = sec["field"]
        sv3, sk3 = SS.v3_cell_field(sd["rect"], field)
        V, F, MT = sec["verts"], [tuple(f) for f in sec["faces"]], sec["mats"]
        bnew = BVHTree.FromPolygons([Vector(v) for v in V], F)
        m = {}
        dz, over, worst = [], 0, [0, None, None]
        x = x0 + 0.113
        while x < x1 - 0.05:
            y = y0 + 0.071
            while y < y1 - 0.05:
                a, b = zhit(bnew, x, y), zhit(bv3, x, y)
                if a is not None and b is not None:
                    dz.append(abs(a - b))
                    over += abs(a - b) > 0.001
                    if abs(a - b) > worst[0]:
                        worst = [round(abs(a - b), 5), round(x, 2), round(y, 2)]
                y += 0.137
            x += 0.131
        m["elevation_vs_v3_m"] = dict(stats(dz), samples_over_1mm=over, worst=worst)
        # material boundary edges of the final mesh vs the exact definition
        ef = {}
        for fi, f in enumerate(F):
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                ef.setdefault((min(a, b), max(a, b)), []).append(fi)
        errs = {"street_edge": [], "road_sidewalk": [], "type_switch": []}
        segs = {"street_edge": [], "road_sidewalk": []}
        for (a, b), fs in ef.items():
            if len(fs) != 2 or MT[fs[0]] == MT[fs[1]]:
                continue
            pair = {MT[fs[0]], MT[fs[1]]}
            pa, pb = V[a], V[b]
            for t in (0.0, 0.5, 1.0):
                px, py = pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t
                s1, so = SS.field_split(field, px, py)
                if "BO_Ground_dirt" in pair:
                    errs["street_edge"].append(abs(min(s1, so)))
                elif pair == {"BO_Lane_road", "BO_Lane_sidewalk"}:
                    errs["road_sidewalk"].append(abs(s1 - SS.ROAD_SIDEWALK))
                else:
                    errs["type_switch"].append(abs(s1 - so) / 2)
            if "BO_Ground_dirt" in pair:
                segs["street_edge"].append((pa[:2], pb[:2]))
            elif pair == {"BO_Lane_road", "BO_Lane_sidewalk"}:
                segs["road_sidewalk"].append((pa[:2], pb[:2]))
        m["boundary_vs_exact_m"] = {k: stats(v) for k, v in errs.items() if v}
        # v3 grid equivalents
        v3e = {"street_edge": [], "road_sidewalk": []}
        i0, i1, j0, j1 = int(round(x0 / SS.GF)), int(round(x1 / SS.GF)), int(round(y0 / SS.GF)), int(round(y1 / SS.GF))
        for i in range(i0, i1 - 1):
            for j in range(j0, j1 - 1):
                for di, dj in ((1, 0), (0, 1)):
                    ma = SS.v3_material_at(sv3, sk3, (i + 0.5) * SS.GF, (j + 0.5) * SS.GF)
                    mb = SS.v3_material_at(sv3, sk3, (i + di + 0.5) * SS.GF, (j + dj + 0.5) * SS.GF)
                    if ma == mb:
                        continue
                    mx, my = ((i + 1) * SS.GF, (j + 0.5) * SS.GF) if di else ((i + 0.5) * SS.GF, (j + 1) * SS.GF)
                    s1, so = SS.field_split(field, mx, my)
                    if "BO_Ground_dirt" in (ma, mb):
                        v3e["street_edge"].append(abs(min(s1, so)))
                    elif {ma, mb} == {"BO_Lane_road", "BO_Lane_sidewalk"}:
                        v3e["road_sidewalk"].append(abs(s1 - SS.ROAD_SIDEWALK))
        m["v3_boundary_vs_exact_m"] = {k: stats(v) for k, v in v3e.items() if v}

        def ray_hit(sl, cx, cy, nx, ny):
            best = None
            for a, b in sl:
                ex, ey = b[0] - a[0], b[1] - a[1]
                den = nx * ey - ny * ex
                if abs(den) < 1e-12:
                    continue
                t = ((a[0] - cx) * ey - (a[1] - cy) * ex) / den
                u = ((a[0] - cx) * ny - (a[1] - cy) * nx) / den
                if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best):
                    best = t
            return best

        def exact_hit(fn, cx, cy, nx, ny):
            lo, hi = 0.0, 4.0
            if fn(cx + nx * hi, cy + ny * hi) < 0:
                return None
            for _ in range(40):
                mid = (lo + hi) / 2
                if fn(cx + nx * mid, cy + ny * mid) < 0:
                    lo = mid
                else:
                    hi = mid
            return (lo + hi) / 2

        def v3_hit(okset, cx, cy, nx, ny):
            t = 0.0
            while t < 4.0:
                t += 0.005
                if SS.v3_material_at(sv3, sk3, cx + nx * t, cy + ny * t) not in okset:
                    return t
            return None
        rows = []
        for st in L.STREETS:
            s = 0.0
            while s < st.L:
                cx, cy, tx, ty = st.at(s)
                if x0 + 1.0 < cx < x1 - 1.0 and y0 + 1.0 < cy < y1 - 1.0:
                    k = next((q for q in range(len(st.cum) - 1) if st.cum[q + 1] >= s), 0)
                    hw = st.hw(st.cum[k])
                    near = any(L.seg_dist_pt(cx, cy, *o.pts[q], *o.pts[q + 1]) < o.hw0 * 1.1 + hw + 1.0 for o in L.STREETS if o.id != st.id for q in range(len(o.pts) - 1))
                    if not near:
                        nx, ny = -ty, tx
                        row = dict(street=st.id, s=round(s, 2), design=round(2 * hw, 3))
                        ex = [exact_hit(lambda x, y: min(SS.field_split(field, x, y)), cx, cy, d * nx, d * ny) for d in (1, -1)]
                        nw = [ray_hit(segs["street_edge"], cx, cy, d * nx, d * ny) for d in (1, -1)]
                        vw = [v3_hit(STREET_MATS, cx, cy, d * nx, d * ny) for d in (1, -1)]
                        if None not in ex + nw + vw:
                            row.update(exact=round(sum(ex), 3), new=round(sum(nw), 3), v3=round(sum(vw), 3))
                            if st.kind == 1:        # sidewalks: street edge minus road line, each side
                                er = [exact_hit(lambda x, y: SS.field_split(field, x, y)[0] - SS.ROAD_SIDEWALK, cx, cy, d * nx, d * ny) for d in (1, -1)]
                                nr = [ray_hit(segs["road_sidewalk"], cx, cy, d * nx, d * ny) for d in (1, -1)]
                                vr = [v3_hit(("BO_Lane_road",), cx, cy, d * nx, d * ny) for d in (1, -1)]
                                if None not in er + nr + vr:
                                    row.update(sidewalk_exact=[round(ex[q] - er[q], 3) for q in (0, 1)], sidewalk_new=[round(nw[q] - nr[q], 3) for q in (0, 1)],
                                               sidewalk_v3=[round(vw[q] - vr[q], 3) for q in (0, 1)], road_exact=round(sum(er), 3), road_new=round(sum(nr), 3), road_v3=round(sum(vr), 3))
                            rows.append(row)
                s += 0.25
        m["street_width"] = dict(samples=len(rows), streets=sorted(set(r["street"] for r in rows)),
                                 new_vs_exact_abs_m=stats(abs(r["new"] - r["exact"]) for r in rows),
                                 v3_vs_exact_abs_m=stats(abs(r["v3"] - r["exact"]) for r in rows))
        sw = [r for r in rows if "sidewalk_new" in r]
        if sw:
            m["sidewalk_width"] = dict(samples=len(sw), nominal_m=-SS.ROAD_SIDEWALK,
                                       new_vs_exact_abs_m=stats(abs(a - b) for r in sw for a, b in zip(r["sidewalk_new"], r["sidewalk_exact"])),
                                       v3_vs_exact_abs_m=stats(abs(a - b) for r in sw for a, b in zip(r["sidewalk_v3"], r["sidewalk_exact"])),
                                       road_carriageway_new_vs_exact_abs_m=stats(abs(r["road_new"] - r["road_exact"]) for r in sw),
                                       road_carriageway_v3_vs_exact_abs_m=stats(abs(r["road_v3"] - r["road_exact"]) for r in sw),
                                       exact_sidewalk_range_m=[min(min(r["sidewalk_exact"]) for r in sw), max(max(r["sidewalk_exact"]) for r in sw)])
        # mesh integrity + seam
        border_open = [e for e, fs in ef.items() if len(fs) == 1]
        eps = 1e-5
        inner_open = [e for e in border_open if not all(abs(V[k][0] - x0) < eps or abs(V[k][0] - x1) < eps or abs(V[k][1] - y0) < eps or abs(V[k][1] - y1) < eps for k in e)]
        seam = []
        for t in [q / 300 for q in range(1, 300)]:
            for (px, py), (dx, dy) in (((x0 + (x1 - x0) * t, y0), (0, 1)), ((x0 + (x1 - x0) * t, y1), (0, -1)), ((x0, y0 + (y1 - y0) * t), (1, 0)), ((x1, y0 + (y1 - y0) * t), (-1, 0))):
                zi, zo = zhit(bnew, px + dx * 2e-4, py + dy * 2e-4), zhit(bout, px - dx * 2e-4, py - dy * 2e-4)
                if zi is not None and zo is not None:
                    seam.append(abs(zi - zo))
        P2 = [(v[0], v[1]) for v in V]
        m["mesh"] = dict(vertices=len(V), triangles=len(F), open_edges_inside=len(inner_open), non_manifold=sum(1 for fs in ef.values() if len(fs) > 2),
                         thin=SS.thin_stats(P2, F), seam_dz_m=stats(seam))
        if variant == "r2":
            m["mesh"]["thin_before_cleanup"] = sec["thin_before"]
            m["mesh"]["welds"] = sec["welds"]
            m["mesh"]["slivers_labelled_from_neighbours"] = sec["relabelled_isolated_faces"]
        # connectivity of the street surface between key points
        mat_fn = (lambda x, y: SS.material_at_v2(field, x, y)) if variant == "r2" else (lambda x, y: SS.material_at(field, x, y))
        pts = dict(sd.get("keys", {}))
        if key == "A":
            pts.update(S1_s=(14.4, 25.0), S1_n=(16.2, 33.4), S2_w=(9.8, 37.8), stair_bottom=(14.8, 33.95), stair_top=(12.31, 35.8), W2_door=(16.4, 30.05))
        else:
            pts.update(P_w=(14.0, 10.3), P_e=(24.8, 9.85), S1_n=(14.35, 13.3), S2_bar_door=(17.9, 8.2), S2_house_door=(15.55, 8.2))
        step = 0.2
        g = {(a, b): mat_fn(x0 + (a + 0.5) * step, y0 + (b + 0.5) * step) in STREET_MATS for a in range(int((x1 - x0) / step)) for b in range(int((y1 - y0) / step))}
        lab, cur = {}, 0
        for kk, vv in g.items():
            if vv and kk not in lab:
                cur += 1
                stack = [kk]
                lab[kk] = cur
                while stack:
                    a, b = stack.pop()
                    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        q = (a + da, b + db)
                        if g.get(q) and q not in lab:
                            lab[q] = cur
                            stack.append(q)
        comp = {}
        for nm, (px, py) in pts.items():
            best = min(((math.hypot(x0 + (a + 0.5) * step - px, y0 + (b + 0.5) * step - py), c) for (a, b), c in lab.items()), default=(None, None))
            comp[nm] = [best[1], round(best[0], 2) if best[0] is not None else None]
        m["connectivity"] = dict(points=comp, single_network=len(set(c for c, d in comp.values())) == 1, max_door_to_street_m=max(d for c, d in comp.values()))
        return m
    for key in SECTIONS:
        report[key] = {v: measure(key, v) for v in ("r1", "r2")}
        r2 = report[key]["r2"]
        report["checks"] += [
            dict(name=f"{key}: r2 surface heights = v3 (<= 1 mm everywhere)", ok=r2["elevation_vs_v3_m"]["max"] <= TOL["height_m"], value=r2["elevation_vs_v3_m"]),
            dict(name=f"{key}: r2 boundaries within 2 cm of the exact v3 definition", ok=all(v["max"] <= TOL["edge_m"] for v in r2["boundary_vs_exact_m"].values()), value=r2["boundary_vs_exact_m"]),
            dict(name=f"{key}: r2 street widths within 2 cm of exact", ok=r2["street_width"]["new_vs_exact_abs_m"].get("max", 1) <= TOL["width_m"], value=r2["street_width"]["new_vs_exact_abs_m"]),
            dict(name=f"{key}: r2 closed surface, no non-manifold edges, seam <= 1 mm", ok=r2["mesh"]["open_edges_inside"] == 0 and r2["mesh"]["non_manifold"] == 0 and r2["mesh"]["seam_dz_m"]["max"] <= 0.0012, value={k: r2["mesh"][k] for k in ("open_edges_inside", "non_manifold", "seam_dz_m")}),
            dict(name=f"{key}: r2 street network connected (all key points), as v3", ok=r2["connectivity"]["single_network"], value=r2["connectivity"]),
            dict(name=f"{key}: r2 thin triangles reduced vs r1 method", ok=r2["mesh"]["thin"]["below_5deg"] < report[key]["r1"]["mesh"]["thin"]["below_5deg"], value=dict(r1=report[key]["r1"]["mesh"]["thin"], r2=r2["mesh"]["thin"])),
            dict(name=f"{key}: shading normals did not move any vertex", ok=report["shading"][key]["vertex_coords_unchanged_by_normals"], value=True)]
        if "sidewalk_width" in r2:
            report["checks"].append(dict(name=f"{key}: r2 sidewalk and carriageway widths within 2 cm of exact", ok=r2["sidewalk_width"]["new_vs_exact_abs_m"]["max"] <= TOL["width_m"] and r2["sidewalk_width"]["road_carriageway_new_vs_exact_abs_m"]["max"] <= TOL["width_m"], value=r2["sidewalk_width"]))
    # stairs / walls (section A) against r2
    secA = built["A"]["r2"]
    bA = BVHTree.FromPolygons([Vector(v) for v in secA["verts"]], [tuple(f) for f in secA["faces"]])
    sinfo = json.load(open(ROOT / "favela_neighborhood_60x60_stageA_v3.layout.json"))["stairs"]["S2_PLT_A"]
    joints = {nm: round(abs(zhit(bA, *p) - zhit(bv3, *p)), 5) for nm, p in dict(bottom=sinfo["bottom"], top=sinfo["top"]).items()}
    stair = bpy.data.objects["STAIR_District_Platforms"]
    xA0, yA0, xA1, yA1 = SECTIONS["A"]["rect"]
    tp = []
    for p in stair.data.polygons:
        c = stair.matrix_world @ p.center
        if xA0 < c.x < xA1 and yA0 < c.y < yA1 and p.normal.z > 0.9:
            tp += [(stair.matrix_world @ stair.data.vertices[vi].co).xy for vi in p.vertices] + [c.xy]
    on_street = sum(1 for v in tp if SS.material_at_v2(secA["field"], v.x, v.y) in STREET_MATS)
    wall = bpy.data.objects["WALL_District_Retaining_Rails"]
    wp = [wall.matrix_world @ wall.data.vertices[vi].co for p in wall.data.polygons if p.normal.z < -0.9
          and xA0 < (wall.matrix_world @ p.center).x < xA1 and yA0 < (wall.matrix_world @ p.center).y < yA1 for vi in p.vertices]
    buried = [zhit(bA, w.x, w.y) - w.z for w in wp if zhit(bA, w.x, w.y) is not None]
    report["A_stairs_walls_r2"] = dict(stair_joint_dz_m=joints, stair_tread_points_on_street=f"{on_street}/{len(tp)}",
                                       wall_points_on_street=sum(1 for w in wp if SS.material_at_v2(secA["field"], w.x, w.y) in STREET_MATS),
                                       wall_bottom_below_surface_m=stats(buried))
    report["checks"].append(dict(name="A: stair ends at v3 height, treads on street, walls on terrain and buried",
                                 ok=max(joints.values()) <= 0.001 and on_street == len(tp) and report["A_stairs_walls_r2"]["wall_points_on_street"] == 0 and min(buried) > 0,
                                 value=report["A_stairs_walls_r2"]))
    report["checks"].append(dict(name="original v3 terrain object unchanged", ok=compose.obj_sig(T) == t_sig0, value="signature"))
    report["passed"] = all(c["ok"] for c in report["checks"])

    # ---------------------------------------------------------------- cameras, save, renders (3 states)
    cl = setup_render(bpy)
    figc = bpy.data.collections.new("REF_Human_Scale_175")
    sc.collection.children.link(figc)
    for nm, (x, y, rot) in dict(FIG_A_Stair=(15.9, 33.0, 200), FIG_B_Sidewalk=(19.2, 11.75, 270), FIG_B_Bar=(17.2, 8.35, 0)).items():
        mb = MB(); K.human(mb, 0, 0)
        fo = mb.to_object(nm, figc, lib, origin=(x, y, L.ground_z(x, y)))
        fo.rotation_euler = (0, 0, math.radians(rot))

    def gz(x, y):
        return L.ground_z(x, y)

    def cam(name, loc, tgt, lens=24, ortho=None):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 400
        if ortho:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cl.objects.link(co)
        return co
    shots = [
        (cam("CAM_A1_Edge_Closeup", (15.75, 25.3, gz(15.75, 25.3) + 0.75), (14.6, 31.0, gz(14.6, 31.0) - 0.15), lens=30), "A1_edge_closeup", (1600, 900)),
        (cam("CAM_A2_Street_Eye_W2", (16.6, 24.6, gz(16.6, 24.6) + 1.65), (13.6, 34.0, gz(13.6, 34.0) + 0.6), lens=22), "A2_street_eye_W2", (1600, 900)),
        (cam("CAM_A3_Ramp_Shading_Eye", (15.6, 30.4, gz(15.6, 30.4) + 1.65), (11.2, 33.6, gz(11.2, 33.6) + 0.2), lens=26), "A3_ramp_shading_eye", (1600, 900)),
        (cam("CAM_A4_Stair_Wall_Eye", (15.7, 29.6, gz(15.7, 29.6) + 1.65), (12.6, 35.4, gz(12.6, 35.4) + 0.6), lens=22), "A4_stair_retaining_wall_eye", (1600, 900)),
        (cam("CAM_A5_Overhead", (14.7, 31.5, 40.0), (14.7, 31.50001, 0.0), ortho=15.5), "A5_overhead", (1300, 1550)),
        (cam("CAM_B1_Sidewalk_Eye_West", (23.6, 11.4, gz(23.6, 11.4) + 1.65), (14.6, 10.6, gz(14.6, 10.6) + 0.3), lens=24), "B1_sidewalk_eye_to_junction", (1600, 900)),
        (cam("CAM_B2_Curb_Closeup", (24.6, 8.55, gz(24.6, 8.55) + 0.8), (16.5, 9.1, gz(16.5, 9.1) - 0.1), lens=30), "B2_sidewalk_edge_closeup", (1600, 900)),
        (cam("CAM_B3_From_Bar_Door_Eye", (17.6, 8.3, gz(17.6, 8.3) + 1.65), (16.0, 13.6, gz(16.0, 13.6) + 0.4), lens=22), "B3_from_bar_door_eye", (1600, 900)),
        (cam("CAM_B4_Overhead", (19.5, 10.2, 40.0), (19.5, 10.20001, 0.0), ortho=12.3), "B4_overhead", (1600, 960)),
    ]
    report["cameras"] = [s[0].name for s in shots]
    states = dict(before=[T], after_r1=[O] + [objs[(k, "r1")] for k in SECTIONS], after_r2=[O] + [objs[(k, "r2")] for k in SECTIONS])
    allt = set([T, O] + list(objs.values()))

    def show(state):
        for ob in allt:
            ob.hide_render = ob.hide_viewport = ob not in states[state]
    show("after_r2")
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    out.with_suffix(".report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print("SAVED", out, "passed", report["passed"])
    for c in report["checks"]:
        print("CHECK", "OK " if c["ok"] else "FAIL", c["name"])
    rdir = arg(argv, "--render")
    if rdir:
        rd = Path(rdir).resolve()
        rd.mkdir(parents=True, exist_ok=True)
        only = arg(argv, "--only")
        for state in states:
            show(state)
            for co, fname, (rx, ry) in shots:
                if only and only not in fname:
                    continue
                sc.camera = co
                sc.render.resolution_x, sc.render.resolution_y = rx, ry
                sc.render.filepath = str(rd / f"{fname}_{state}.png")
                bpy.ops.render.render(write_still=True)
                print("RENDER", fname, state)


if __name__ == "__main__":
    main()
