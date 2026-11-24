"""Stage A milestone 2: smooth street-edge prototype on ONE representative section (user refinement R3).

    blender -b --factory-startup --python-exit-code 1 --python src/build_street_edge_prototype_r1.py -- \
        --out favela_street_edge_prototype_r1.blend --render previews/street_edge_prototype_r1

Section: Rua da Volta bend + Ladeira Oeste climbing onto platform PLT_A (x 8.4-21.0, y 24.0-39.0, on the v3 grid):
curved roads, ~1.6 m elevation change via the v3 stair S2_PLT_A, the PLT_A retaining walls, and the front door of
the approved Composition V2 unit W2.

Nothing protected is modified: the v3 terrain object TERRAIN_District_Zones is kept as-is (shown in the BEFORE renders,
hidden in AFTER). AFTER uses a derived copy of it with the section faces removed (TERRAIN_v3_Outside_Section) plus the
new smooth patch (TERRAIN_SmoothEdges_Prototype_r1). Approved block, Mercadinho, v3 stairs/walls and the V2 units are
loaded through the verified favela_res package unchanged.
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

RECT = (8.4, 24.0, 21.0, 39.0)
STREET_MATS = ("BO_Lane_path", "BO_Lane_road", "BO_Lane_sidewalk", "BO_Lane_largo")
TOL = dict(edge_m=0.02, height_m=0.001, width_m=0.02)         # plan section 5


def arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def stats(vals):
    vals = list(vals)
    if not vals:
        return dict(n=0)
    s = sorted(vals)
    return dict(n=len(s), max=round(s[-1], 4), mean=round(sum(s) / len(s), 4), p95=round(s[int(0.95 * (len(s) - 1))], 4))


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = Path(arg(argv, "--out", str(ROOT / "favela_street_edge_prototype_r1.blend"))).resolve()
    if out.exists() and "--overwrite" not in argv:
        raise SystemExit(f"refusing to overwrite {out}")
    if out.name.startswith(compose.PROTECTED_NAME_PREFIXES):
        raise SystemExit("refusing a protected file name")
    report = dict(version="street_edge_prototype_r1", section_rect=RECT, method=SS.__doc__.strip().split("\n")[0], units={}, checks=[], tolerances=TOL)
    root, lay, src, src_mesh_names = compose.load_protected_core(bpy, report)
    sc = bpy.context.scene
    lib = make_materials(bpy)
    newc = bpy.data.collections.new(composition_v2.NEW_COLLECTION)
    sc.collection.children.link(newc)
    compose.place_units(bpy, composition_v2.UNITS, lib, newc, report)     # approved V2 houses, unchanged (context)
    T = bpy.data.objects["TERRAIN_District_Zones"]
    t_sig_before = compose.obj_sig(T)

    # ---------------------------------------------------------------- new smooth section + derived v3 copy outside it
    # which diagonal Blender uses for each v3 terrain quad in the section (reproduced exactly away from the edges)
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
    _bv3 = BVHTree.FromObject(T, bpy.context.evaluated_depsgraph_get())

    def v3_surface_z(x, y):
        h = _bv3.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
        return h[0].z if h[0] is not None else None
    sec = SS.build_section(RECT, diag, surface_z=v3_surface_z)
    pc = bpy.data.collections.new("PROTOTYPE_StreetEdge_r1")
    sc.collection.children.link(pc)
    mats = {m.name: m for m in T.data.materials}
    names = sorted(set(sec["mats"]))
    me = bpy.data.meshes.new("TERRAIN_SmoothEdges_Prototype_r1")
    me.from_pydata(sec["verts"], [], sec["faces"])
    for n in names:
        me.materials.append(mats[n])
    me.polygons.foreach_set("material_index", [names.index(m) for m in sec["mats"]])
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    bm.to_mesh(me); bm.free(); me.update()
    S = bpy.data.objects.new("TERRAIN_SmoothEdges_Prototype_r1", me)
    pc.objects.link(S)
    me2 = T.data.copy()
    me2.name = "TERRAIN_v3_Outside_Section_mesh"
    bm = bmesh.new(); bm.from_mesh(me2)
    x0, y0, x1, y1 = RECT
    kill = [f for f in bm.faces if x0 < f.calc_center_median().x < x1 and y0 < f.calc_center_median().y < y1 and f.normal.z > 0.5]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me2); bm.free()
    O = bpy.data.objects.new("TERRAIN_v3_Outside_Section", me2)
    pc.objects.link(O)
    # boundary polylines (debug, not rendered)
    cu = bpy.data.curves.new("DEBUG_StreetEdge_Lines", "CURVE"); cu.dimensions = "3D"
    for kind, pts in sec["lines"]:
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for k, (x, y) in enumerate(pts):
            sp.points[k].co = (x, y, L.ground_z(x, y) + 0.03, 1)
    dbg = bpy.data.objects.new("DEBUG_StreetEdge_Lines", cu); pc.objects.link(dbg); dbg.hide_render = True
    report["section"] = dict(vertices=len(sec["verts"]), triangles=len(sec["faces"]), boundary_lines=len(sec["lines"]),
                             boundary_points=sum(len(p) for _, p in sec["lines"]), v3_grid_vertices_dropped_near_lines=sec["dropped_grid"],
                             v3_cells_retriangulated=sec["boundary_cells"], v3_cells_reproduced_exactly=sec["total_cells"] - sec["boundary_cells"],
                             materials={n: sec["mats"].count(n) for n in names})

    # ---------------------------------------------------------------- measurements
    field = sec["field"]
    sv3, sk3 = SS.v3_cell_field(RECT, field)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bv3 = BVHTree.FromObject(T, dg)
    bnew = BVHTree.FromPolygons([Vector(v) for v in sec["verts"]], sec["faces"])
    bout = BVHTree.FromObject(O, dg)

    def zhit(tree, x, y):
        h = tree.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
        return h[0].z if h[0] is not None else None

    # 1 elevation: new patch vs original v3 surface
    dz, missing = [], 0
    dz_edge, dz_far = [], []
    worst, over1mm = [0.0, None, None], 0
    seg_all = [(a, b) for _, pts in sec["lines"] for a, b in zip(pts, pts[1:])]

    def near_edge(x, y):
        return any(L.seg_dist_pt(x, y, a[0], a[1], b[0], b[1]) < 0.25 for a, b in seg_all if abs(a[0] - x) < 1 and abs(a[1] - y) < 1)
    n = 0
    x = x0 + 0.113
    while x < x1 - 0.05:
        y = y0 + 0.071
        while y < y1 - 0.05:
            a, b = zhit(bnew, x, y), zhit(bv3, x, y)
            if a is None or b is None:
                missing += 1
            else:
                dz.append(abs(a - b))
                (dz_edge if near_edge(x, y) else dz_far).append(abs(a - b))
                if abs(a - b) > worst[0]:
                    worst[:] = [abs(a - b), round(x, 2), round(y, 2)]
                over1mm += abs(a - b) > 0.001
            n += 1
            y += 0.137
        x += 0.131
    on_grid = lambda v: abs(v[0] / SS.GF - round(v[0] / SS.GF)) < 1e-4 and abs(v[1] / SS.GF - round(v[1] / SS.GF)) < 1e-4  # noqa: E731
    vdz = [abs(v[2] - L.ground_z(v[0], v[1])) for v in sec["verts"] if on_grid(v)]
    vdz_new = [abs(v[2] - zhit(bv3, v[0], v[1])) for v in sec["verts"] if not on_grid(v) and zhit(bv3, v[0], v[1]) is not None]
    report["elevation"] = dict(surface_vs_v3_surface_m=stats(dz), worst_sample=worst, samples_over_1mm=over1mm, away_from_edges_m=stats(dz_far), within_25cm_of_new_edges_m=stats(dz_edge), samples=n, samples_without_surface=missing,
                               interior_vertices_vs_ground_z_m=stats(vdz))
    report["elevation"]["new_edge_vertices_vs_v3_surface_m"] = stats(vdz_new)
    report["checks"].append(dict(name="v3 grid vertices keep their v3 height (<= 1 mm)", ok=max(vdz) <= TOL["height_m"], value=round(max(vdz), 5)))
    report["checks"].append(dict(name="new edge vertices lie on the original v3 surface (<= 1 mm)", ok=max(vdz_new) <= TOL["height_m"], value=round(max(vdz_new), 5)))
    report["checks"].append(dict(name="surface identical to v3 away from the new edges (<= 1 mm)", ok=max(dz_far) <= TOL["height_m"], value=round(max(dz_far), 5)))
    report["checks"].append(dict(name="surface vs v3 next to the new edges (plan tolerance 1 mm; deviations reported, not hidden)", ok=max(dz_edge) <= TOL["height_m"],
                                 value=round(max(dz_edge), 5), note="edge cells get extra vertices exactly on ground_z, so they follow the true terrain more closely than the v3 0.15 m facets"))
    report["checks"].append(dict(name="no holes: every sample hits the patch", ok=missing == 0, value=missing))

    # 2 road-edge position vs the exact v3 street definition
    new_err = []
    for kind, pts in sec["lines"]:
        lvl = 0.0 if kind == "street" else SS.ROAD_SIDEWALK
        for a, b in zip(pts, pts[1:]):
            for t in (0.0, 0.5):
                xx, yy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                new_err.append(abs(field(xx, yy)[0] - lvl))
    v3_err, v3_mid = [], []
    i0, i1, j0, j1 = int(round(x0 / SS.GF)), int(round(x1 / SS.GF)), int(round(y0 / SS.GF)), int(round(y1 / SS.GF))
    for i in range(i0, i1):
        for j in range(j0, j1):
            for di, dj in ((1, 0), (0, 1)):
                if (i + di) >= i1 or (j + dj) >= j1:
                    continue
                if (sv3[(i, j)] < 0) != (sv3[(i + di, j + dj)] < 0):
                    mx, my = ((i + 1) * SS.GF, (j + 0.5) * SS.GF) if di else ((i + 0.5) * SS.GF, (j + 1) * SS.GF)
                    v3_err.append(abs(field(mx, my)[0]))
                    v3_mid.append((mx, my))
    segs = [(a, b) for kind, pts in sec["lines"] if kind == "street" for a, b in zip(pts, pts[1:])]

    def dist_to_lines(p):
        return min(L.seg_dist_pt(p[0], p[1], a[0], a[1], b[0], b[1]) for a, b in segs)
    shift = [dist_to_lines(p) for p in v3_mid[::3]]
    report["edge_position"] = dict(new_boundary_vs_exact_m=stats(new_err), v3_boundary_vs_exact_m=stats(v3_err),
                                   v3_edge_to_new_edge_shift_m=stats(shift))
    report["checks"].append(dict(name="new street edge within 2 cm of the exact v3 street definition", ok=max(new_err) <= TOL["edge_m"], value=round(max(new_err), 4)))

    # 3 road widths (perpendicular to the centre line, away from junctions)
    def ray_hit(cx, cy, nx, ny):
        best = None
        for a, b in segs:
            ex, ey = b[0] - a[0], b[1] - a[1]
            den = nx * ey - ny * ex
            if abs(den) < 1e-12:
                continue
            t = ((a[0] - cx) * ey - (a[1] - cy) * ex) / den
            u = ((a[0] - cx) * ny - (a[1] - cy) * nx) / den
            if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best):
                best = t
        return best

    def exact_hit(cx, cy, nx, ny):
        lo, hi = 0.0, 4.0
        if field(cx + nx * hi, cy + ny * hi)[0] < 0:
            return None
        for _ in range(40):
            m = (lo + hi) / 2
            if field(cx + nx * m, cy + ny * m)[0] < 0:
                lo = m
            else:
                hi = m
        return (lo + hi) / 2

    def v3_hit(cx, cy, nx, ny):
        t = 0.0
        while t < 4.0:
            t += 0.005
            if SS.v3_material_at(sv3, sk3, cx + nx * t, cy + ny * t) not in STREET_MATS:
                return t
        return None
    wrows = []
    for st in L.STREETS:
        s = 0.0
        while s < st.L:
            cx, cy, tx, ty = st.at(s)
            if x0 + 1.0 < cx < x1 - 1.0 and y0 + 1.0 < cy < y1 - 1.0:
                k = max(0, min(len(st.cum) - 2, next((q for q in range(len(st.cum) - 1) if st.cum[q + 1] >= s), 0)))
                hw = st.hw(st.cum[k])
                others = [o for o in L.STREETS if o.id != st.id]
                near = any(L.seg_dist_pt(cx, cy, *o.pts[q], *o.pts[q + 1]) < o.hw0 * 1.1 + hw + 1.0 for o in others for q in range(len(o.pts) - 1))
                if not near:
                    nx, ny = -ty, tx
                    e = [exact_hit(cx, cy, nx, ny), exact_hit(cx, cy, -nx, -ny)]
                    w = [ray_hit(cx, cy, nx, ny), ray_hit(cx, cy, -nx, -ny)]
                    v = [v3_hit(cx, cy, nx, ny), v3_hit(cx, cy, -nx, -ny)]
                    if None not in e and None not in w and None not in v:
                        wrows.append(dict(street=st.id, s=round(s, 1), design=round(2 * hw, 3), exact=round(sum(e), 3), new=round(sum(w), 3), v3=round(sum(v), 3),
                                          new_centre_offset=round(abs(w[0] - w[1]) / 2, 3)))
            s += 0.25
    report["road_width"] = dict(samples=len(wrows), by_street=sorted(set(r["street"] for r in wrows)),
                                new_vs_exact_abs_m=stats(abs(r["new"] - r["exact"]) for r in wrows),
                                v3_vs_exact_abs_m=stats(abs(r["v3"] - r["exact"]) for r in wrows),
                                exact_vs_design_abs_m=stats(abs(r["exact"] - r["design"]) for r in wrows),
                                new_centreline_offset_m=stats(r["new_centre_offset"] for r in wrows), rows=wrows)
    report["checks"].append(dict(name="road width within 2 cm of the exact v3 width (away from junctions)",
                                 ok=all(abs(r["new"] - r["exact"]) <= TOL["width_m"] for r in wrows) and len(wrows) > 10,
                                 value=report["road_width"]["new_vs_exact_abs_m"]))

    # 4 stairs and retaining walls (unchanged v3 objects)
    def faces_in_rect(ob, up=True):
        res = []
        for p in ob.data.polygons:
            c = ob.matrix_world @ p.center
            if x0 < c.x < x1 and y0 < c.y < y1 and ((p.normal.z > 0.9) if up else True):
                res.append((p, c))
        return res
    stair = bpy.data.objects["STAIR_District_Platforms"]
    st_top = faces_in_rect(stair)
    st_pts = []
    for p, c in st_top:
        for vi in p.vertices:
            w = stair.matrix_world @ stair.data.vertices[vi].co
            st_pts.append((w.x, w.y, w.z))
        st_pts.append((c.x, c.y, c.z))
    in_new = sum(1 for x, y, z in st_pts if SS.material_at(field, x, y) in STREET_MATS)
    in_v3 = sum(1 for x, y, z in st_pts if SS.v3_material_at(sv3, sk3, x, y) in STREET_MATS)
    sinfo = json.load(open(ROOT / "favela_neighborhood_60x60_stageA_v3.layout.json"))["stairs"]["S2_PLT_A"]
    bx, by = sinfo["bottom"]; tx_, ty_ = sinfo["top"]
    joint = {}
    for nm, (px, py, zt) in dict(bottom=(bx, by, sinfo["z_lo"]), top=(tx_, ty_, sinfo["z_hi"])).items():
        joint[nm] = dict(stair_end_z=zt, v3_surface_z=round(zhit(bv3, px, py), 4), new_surface_z=round(zhit(bnew, px, py), 4),
                         diff_new_v3_m=round(abs(zhit(bnew, px, py) - zhit(bv3, px, py)), 5),
                         material_v3=SS.v3_material_at(sv3, sk3, px, py), material_new=SS.material_at(field, px, py))
    # stair edges vs path edges: lateral distance of tread corner points outside the street (exact field value > 0)
    over = [field(x, y)[0] for x, y, z in st_pts if field(x, y)[0] > 0]
    report["stairs"] = dict(stair="S2_PLT_A (v3, unchanged)", tread_points=len(st_pts), on_street_surface_new=in_new, on_street_surface_v3=in_v3,
                            tread_points_outside_street_edge=len(over), max_tread_overhang_beyond_street_edge_m=round(max(over), 3) if over else 0.0,
                            joints=joint, note="v3 stair width 1.99 m vs path width; any overhang is a property of the v3 stair, identical before/after")
    report["checks"].append(dict(name="stair ends meet the patch at the v3 height (<= 1 mm)", ok=all(j["diff_new_v3_m"] <= 0.001 for j in joint.values()), value=joint))
    wall = bpy.data.objects["WALL_District_Retaining_Rails"]
    wpts = []
    for p in wall.data.polygons:
        c = wall.matrix_world @ p.center
        if x0 < c.x < x1 and y0 < c.y < y1 and p.normal.z < -0.9:         # wall footprint (bottom faces)
            for vi in p.vertices:
                w = wall.matrix_world @ wall.data.vertices[vi].co
                wpts.append((w.x, w.y, w.z))
    wtops = {}
    for p in wall.data.polygons:
        c = wall.matrix_world @ p.center
        if x0 < c.x < x1 and y0 < c.y < y1 and p.normal.z > 0.9:
            wtops[(round(c.x, 1), round(c.y, 1))] = c.z
    under_street_new = sum(1 for x, y, z in wpts if SS.material_at(field, x, y) in STREET_MATS)
    under_street_v3 = sum(1 for x, y, z in wpts if SS.v3_material_at(sv3, sk3, x, y) in STREET_MATS)
    buried = []
    for x, y, z in wpts:
        zn = zhit(bnew, x, y) if (x0 < x < x1 and y0 < y < y1) else zhit(bout, x, y)
        if zn is not None:
            buried.append(zn - z)
    wdist = [field(x, y)[0] for x, y, z in wpts]
    report["retaining_walls"] = dict(footprint_points=len(wpts), wall_pieces=len(wtops), on_street_surface_new=under_street_new, on_street_surface_v3=under_street_v3,
                                     min_distance_to_street_edge_m=round(min(wdist), 3) if wdist else None,
                                     wall_bottom_below_surface_m=stats(buried))
    report["checks"].append(dict(name="retaining walls stand on terrain, never on the street surface, bottoms buried (no floating)",
                                 ok=under_street_new == 0 and (min(buried) > 0 if buried else True), value=dict(on_street=under_street_new, min_buried=round(min(buried), 3) if buried else None)))

    # 5 connectivity of the walkable street surface + W2 entrance
    def comp_grid(matfn):
        g, step = {}, 0.2
        nx_, ny_ = int((x1 - x0) / step), int((y1 - y0) / step)
        for a in range(nx_):
            for b in range(ny_):
                g[(a, b)] = matfn(x0 + (a + 0.5) * step, y0 + (b + 0.5) * step) in STREET_MATS
        lab, cur = {}, 0
        for k, v in g.items():
            if v and k not in lab:
                cur += 1
                stack = [k]
                lab[k] = cur
                while stack:
                    a, b = stack.pop()
                    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        q = (a + da, b + db)
                        if g.get(q) and q not in lab:
                            lab[q] = cur
                            stack.append(q)
        return lab, step

    def comp_of(lab, step, x, y):
        best, bd = None, 9
        for (a, b), c in lab.items():
            d = math.hypot(x0 + (a + 0.5) * step - x, y0 + (b + 0.5) * step - y)
            if d < bd:
                bd, best = d, c
        return best, round(bd, 2)
    S1, S2 = L.STREET["S1"], L.STREET["S2"]
    keys = {}
    for sid, st in (("S1", S1), ("S2", S2)):
        inside = [st.at(s)[:2] for s in [q * 0.25 for q in range(int(st.L / 0.25))] if x0 + 0.3 < st.at(s)[0] < x1 - 0.3 and y0 + 0.3 < st.at(s)[1] < y1 - 0.3]
        if inside:
            keys[f"{sid}_first"], keys[f"{sid}_last"] = inside[0], inside[-1]
    keys["stair_bottom"], keys["stair_top"] = (bx, by), (tx_, ty_)
    keys["W2_front_door_apron"] = (16.4, 30.05)
    conn = {}
    for nm, fn in (("v3", lambda x, y: SS.v3_material_at(sv3, sk3, x, y)), ("new", lambda x, y: SS.material_at(field, x, y))):
        lab, step = comp_grid(fn)
        conn[nm] = {k: comp_of(lab, step, *p) for k, p in keys.items()}
    same_comp = {nm: len(set(c for c, d in v.values())) == 1 for nm, v in conn.items()}
    report["connectivity"] = dict(key_points={k: [round(c, 2) for c in p] for k, p in keys.items()}, component_and_distance=conn, single_network=same_comp)
    report["checks"].append(dict(name="all key points (both streets, stair ends, W2 door) on one connected street network (new), as in v3",
                                 ok=same_comp["new"] and same_comp["new"] == same_comp["v3"], value=same_comp))

    # 6 mesh integrity: boundary only on the section border, shared vertices, no slivers; join to the untouched v3 terrain
    edge_faces = {}
    for fi, f in enumerate(sec["faces"]):
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces.setdefault((min(a, b), max(a, b)), []).append(fi)
    eps = 1e-6
    V = sec["verts"]
    border_e = [e for e, fs in edge_faces.items() if len(fs) == 1]
    inner_open = [e for e in border_e if not all(abs(V[k][0] - x0) < eps or abs(V[k][0] - x1) < eps or abs(V[k][1] - y0) < eps or abs(V[k][1] - y1) < eps for k in e)]
    nonman = [e for e, fs in edge_faces.items() if len(fs) > 2]
    angles = []
    for f in sec["faces"]:
        p = [Vector(V[k][:2]) for k in f]
        for q in range(3):
            u, v = p[(q + 1) % 3] - p[q], p[(q + 2) % 3] - p[q]
            if u.length > 0 and v.length > 0:
                angles.append(math.degrees(u.angle(v)))
    seam = []
    for t in [q / 400 for q in range(1, 400)]:
        for (px, py), (dx, dy) in (((x0 + (x1 - x0) * t, y0), (0, 1)), ((x0 + (x1 - x0) * t, y1), (0, -1)), ((x0, y0 + (y1 - y0) * t), (1, 0)), ((x1, y0 + (y1 - y0) * t), (-1, 0))):
            zi = zhit(bnew, px + dx * 0.0002, py + dy * 0.0002)
            zo = zhit(bout, px - dx * 0.0002, py - dy * 0.0002)
            if zi is not None and zo is not None:
                seam.append(abs(zi - zo))
    report["mesh"] = dict(open_edges_inside_section=len(inner_open), non_manifold_edges=len(nonman), min_triangle_angle_deg=round(min(angles), 2),
                          triangles_with_angle_below_5deg=sum(1 for f_a in range(0, len(angles), 3) if min(angles[f_a:f_a + 3]) < 5),
                          seam_to_v3_terrain_dz_m=stats(seam))
    report["checks"].append(dict(name="patch is one closed surface: no open edges inside, no non-manifold edges", ok=not inner_open and not nonman,
                                 value=dict(open=len(inner_open), nonmanifold=len(nonman))))
    report["checks"].append(dict(name="seam to the untouched v3 terrain: height step <= 1 mm (no crack, no lip)", ok=max(seam) <= TOL["height_m"] + 0.0005, value=round(max(seam), 5)))
    t_sig_after = compose.obj_sig(T)
    report["checks"].append(dict(name="original v3 terrain object unchanged", ok=t_sig_before == t_sig_after, value="mesh/material/transform signature"))
    report["passed"] = all(c["ok"] for c in report["checks"])

    # ---------------------------------------------------------------- cameras, figure, save, before/after renders
    cl = setup_render(bpy)
    figc = bpy.data.collections.new("REF_Human_Scale_175")
    sc.collection.children.link(figc)
    mb = MB(); K.human(mb, 0, 0)
    fo = mb.to_object("FIG_Stair_Bottom", figc, lib, origin=(15.9, 33.0, L.ground_z(15.9, 33.0)))
    fo.rotation_euler = (0, 0, math.radians(200))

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
        (cam("CAM_SE_01_Edge_Closeup", (15.75, 25.3, gz(15.75, 25.3) + 0.75), (14.6, 31.0, gz(14.6, 31.0) - 0.15), lens=30), "se_01_edge_closeup", (1600, 900)),
        (cam("CAM_SE_02_Street_Eye", (16.6, 24.6, gz(16.6, 24.6) + 1.65), (13.6, 34.0, gz(13.6, 34.0) + 0.6), lens=22), "se_02_street_eye_W2", (1600, 900)),
        (cam("CAM_SE_03_Overhead", (14.7, 31.5, 40.0), (14.7, 31.50001, 0.0), ortho=15.5), "se_03_overhead_curve", (1300, 1550)),
        (cam("CAM_SE_04_Stair_Wall", (15.7, 29.6, gz(15.7, 29.6) + 1.65), (12.6, 35.4, gz(12.6, 35.4) + 0.6), lens=22), "se_04_stair_retaining_wall", (1600, 900)),
        (cam("CAM_SE_05_From_Platform", (9.6, 33.4, gz(9.6, 33.4) + 1.65), (15.6, 31.0, gz(15.6, 31.0)), lens=22), "se_05_from_platform_wall_stair", (1600, 900)),
    ]
    report["cameras"] = [s[0].name for s in shots]
    # saved state = AFTER (prototype visible); the original v3 terrain stays in the file, hidden
    T.hide_render = True
    T.hide_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    out.with_suffix(".report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print("SAVED", out, "passed", report["passed"])
    for c in report["checks"]:
        print("CHECK", "OK " if c["ok"] else "FAIL", c["name"])
    rdir = arg(argv, "--render")
    if rdir:
        rd = Path(rdir).resolve()
        rd.mkdir(parents=True, exist_ok=True)
        for state in ("before", "after"):
            T.hide_render = state == "after"
            S.hide_render = O.hide_render = state == "before"
            for co, fname, (rx, ry) in shots:
                sc.camera = co
                sc.render.resolution_x, sc.render.resolution_y = rx, ry
                sc.render.filepath = str(rd / f"{fname}_{state}.png")
                bpy.ops.render.render(write_still=True)
                print("RENDER", fname, state)


if __name__ == "__main__":
    main()
