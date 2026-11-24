"""Player home v10: 7.40 x 7.40 m, open ground floor without bedroom, pantry under the (unchanged) stair, bathroom beyond it.

Non-destructive: opens the untouched v5 file (same reproducible pipeline as v7-v9) and saves a NEW file; v5-v9 are never written.

    blender --background --python-exit-code 1 --python src/build_home_v10.py -- --base favela_stage1_v5_home.blend --out favela_stage1_v10_home.blend [--render previews/home_v10] [--force]

Data: src/home_v10_layout.py. Shell procedure as v7-v9 (west wall x 0.60, back wall y 11.00), v9 fixes kept (window reveals,
partitions into slabs, ring beam, slab lips, flush columns). Preview-only labels and the section camera never reach the saved file.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
import build_home_interior as bhi  # noqa: E402  (mesh helpers; its main() is not run)
import build_stage1 as bs  # noqa: E402
import home_v10_layout as L  # noqa: E402
import lookdev_pass_a as la  # noqa: E402
import lookdev_pass_b as lb  # noqa: E402

HERO = "BLD_Residential_001"
W = L.WALL_T
PT = L.PART_T
X0N, Y0N, X1N, Y1N = L.OUTER   # new outer rectangle
OLD_X0, OLD_Y1 = 2.0, 10.0
TOL = 2e-3


def log(msg):
    print(f"[v10] {msg}")


# ----------------------------------------------------------------------------- island helpers (bbox based, same idea as v5)
def _islands(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.index_update()
    return bm, bhi.islands(bm)


def _bbox(comp):
    return [min(v.co[i] for v in comp) for i in range(3)], [max(v.co[i] for v in comp) for i in range(3)]


def _inside(lo, hi, box):
    return all(lo[i] >= box[i] - TOL and hi[i] <= box[i + 3] + TOL for i in range(3))


def remove_islands(name, box, min_dz=0.0, expect_min=0):
    """Delete the islands of `name` whose bounding box lies inside box = (x0, y0, z0, x1, y1, z1) (and is at least min_dz tall)."""
    obj = bpy.data.objects[name]
    bm, comps = _islands(obj)
    doomed, n = [], 0
    for comp in comps:
        lo, hi = _bbox(comp)
        if _inside(lo, hi, box) and hi[2] - lo[2] >= min_dz:
            doomed += comp
            n += 1
    assert n >= expect_min, f"{name}: expected >= {expect_min} islands in {box}, found {n}"
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context="VERTS")
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    return n


def move_islands(name, box, delta, expect_min=0):
    obj = bpy.data.objects[name]
    bm, comps = _islands(obj)
    n = 0
    for comp in comps:
        lo, hi = _bbox(comp)
        if _inside(lo, hi, box):
            for v in comp:
                v.co += Vector(delta)
            n += 1
    assert n >= expect_min, f"{name}: expected >= {expect_min} islands to move in {box}, found {n}"
    if n:
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    return n


class Parts:
    """Collects wall / dressing primitives per material key, then appends them to the existing hero objects."""

    def __init__(self):
        self.items = {}

    def add(self, key, item):
        self.items.setdefault(key, []).append(item)

    def wall(self, key, axis, c, o, u0, u1, z0, z1, openings=()):
        holes = [(ua, ub, za, zb) for _, ua, ub, za, zb in openings]
        mid = c - o * W / 2
        for ua, ub, za, zb in bs.split_rects(u0, u1, z0, z1, holes):
            self.add(key, ("box", bs.ax(axis, 0.5 * (ua + ub), mid, 0.5 * (za + zb)), bs.ax_size(axis, ub - ua, W, zb - za), (0, 0, 0)))
        for kind, ua, ub, za, zb in openings:
            tmp = bs.Bundle.__new__(bs.Bundle)
            tmp.items = {}
            tmp.add = lambda k, it, d=tmp.items: d.setdefault(k, []).append(it)
            bs.dress_opening(tmp, kind, axis, c, o, ua, ub, za, zb)
            for k, its in tmp.items.items():
                if k == "Interior_Dark":
                    continue   # real interior behind the windows now
                for it in its:
                    self.add(k, it)
            if kind == "win":
                self.sash(axis, c, o, ua, ub, za, zb)

    def sash(self, axis, c, o, ua, ub, za, zb):
        d = (c - o * W / 2) + o * 0.012
        uc, zc, w, h = 0.5 * (ua + ub), 0.5 * (za + zb), ub - ua, zb - za
        sz = lambda uw, hz: bs.ax_size(axis, uw, 0.035, hz)  # noqa: E731
        for it in (("box", bs.ax(axis, ua + 0.085, d, zc), sz(0.03, h - 0.14), (0, 0, 0)), ("box", bs.ax(axis, ub - 0.085, d, zc), sz(0.03, h - 0.14), (0, 0, 0)),
                   ("box", bs.ax(axis, uc, d, zb - 0.085), sz(w - 0.14, 0.03), (0, 0, 0)), ("box", bs.ax(axis, uc, d, za + 0.085), sz(w - 0.14, 0.03), (0, 0, 0)),
                   ("box", bs.ax(axis, uc, d, zc), sz(0.045, h - 0.14), (0, 0, 0))):
            self.add("Window_Sash", it)

    def flush(self):
        for key, items in self.items.items():
            bhi.append_boxes(f"{HERO}_{key}", items)
        return {k: len(v) for k, v in self.items.items()}


def openings_for(floor, axis, c):
    return [(kind, ua, ub, za, zb) for fl, ax_, cc, o, ua, ub, za, zb, kind, _ in L.OPENINGS if fl == floor and ax_ == axis and abs(cc - c) < 1e-6]



def push_back_house3():
    """Compress house 3 in depth: y' = L.h3_map(y) (its back edge stays). Props at its facade move with it; the passage pavement follows."""
    out = {}
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("BLD_Residential_003_")]:
        assert ob.matrix_world.is_identity or all(abs(ob.matrix_world[i][j] - (1.0 if i == j else 0.0)) < 1e-6 for i in range(3) for j in range(3)), ob.name
        oy = ob.matrix_world.translation.y
        n = 0
        for v in ob.data.vertices:
            wy = v.co.y + oy
            if wy >= L.H3_Y0 - 1e-6:
                v.co.y = L.h3_map(wy) - oy
                n += 1
        ob.data.update()
        out[ob.name.replace("BLD_Residential_003_", "")] = n
    # props / signs standing at the old facade (y 11.0 .. 11.65): translated (not scaled) by the facade shift at their centre
    moved = {}
    for name in ("SIGN_PTBR_Vende_se_gelo", "PROP_Passage_Plastic_Blue", "PROP_Passage_Plastic_White", "ALLEY_Decals_002"):
        obj = bpy.data.objects[name]
        if not obj.matrix_world.is_identity:   # e.g. the text sign: a rotated object, moved as a whole
            ys = [(obj.matrix_world @ Vector(c)).y for c in obj.bound_box]
            assert L.H3_Y0 <= min(ys) and max(ys) <= 11.66, f"{name} is not a facade prop: y {min(ys):.2f}..{max(ys):.2f}"
            cyy = 0.5 * (min(ys) + max(ys))
            obj.location.y += L.h3_map(cyy) - cyy
            moved[name] = "object"
            continue
        bm, comps = _islands(obj)
        k = 0
        for comp in comps:
            lo, hi = _bbox(comp)
            if lo[1] >= 10.99 and hi[1] <= 11.66 and lo[0] >= 1.5 and hi[0] <= 8.5:
                cyy = 0.5 * (lo[1] + hi[1])
                dy = L.h3_map(cyy) - cyy if cyy >= L.H3_Y0 else L.h3_map(hi[1]) - hi[1]
                for v in comp:
                    v.co.y += dy
                k += 1
        if k:
            bm.to_mesh(obj.data)
            obj.data.update()
        bm.free()
        moved[name] = k
    out["moved_props"] = moved
    # passage pavement strip (x 2..10, y 10..11.6 in v5): now spans from the new hero back wall to the new house 3 facade
    pav = bpy.data.objects["TERRAIN_Stage1_Pavement_Worn"]
    bm, comps = _islands(pav)
    hit = 0
    for comp in comps:
        lo, hi = _bbox(comp)
        if abs(lo[0] - 2.0) < 0.05 and abs(hi[0] - 10.0) < 0.05 and abs(lo[1] - 10.0) < 0.05 and abs(hi[1] - 11.6) < 0.05:
            for v in comp:
                v.co.y = Y1N if v.co.y < 10.8 else L.h3_map(11.6)
            hit += 1
    assert hit == 1, f"passage pavement island not found ({hit})"
    bm.to_mesh(pav.data)
    pav.data.update()
    bm.free()
    out["pavement"] = hit
    return out

# ----------------------------------------------------------------------------- shell
def rebuild_shell(coll, mats):
    done = {}
    C = f"{HERO}_Concrete_Gray"
    # 1. remove everything that belongs to the old west wall and old back wall (walls, window dressing, columns, decals, rebar stubs)
    west_zone = (1.9, 3.55, -0.1, 2.3, 10.1, 8.7)
    north_zone = (1.9, 9.7, -0.1, 8.1, 10.12, 8.7)
    removed = {}
    for key in ("Brick_Red", "Concrete_Gray", "Plaster_Old_White", "Paint_Turquoise", "Glass_Dark", "Wood_Weathered", "Rust_Metal", "Window_Sash",
                "Decals", "Plastic_White", "Galvanized_Steel", "Steel_Door_Blue"):
        name = f"{HERO}_{key}"
        if name not in bpy.data.objects:
            continue
        removed[key] = remove_islands(name, west_zone) + remove_islands(name, north_zone)
    done["removed_islands"] = removed
    # 2. slabs and the roof sheet are rebuilt for the new footprint
    n_floor = remove_islands(C, (1.9, 3.5, 2.85, 8.001, 10.1, 3.15), min_dz=0.15, expect_min=1)
    n_roof = remove_islands(C, (1.9, 3.5, 5.85, 8.001, 10.1, 6.15), min_dz=0.15, expect_min=1)
    n_roof2 = remove_islands(C, (4.9, 3.5, 8.55, 8.001, 10.1, 8.85), min_dz=0.15, expect_min=1)
    n_sheet = remove_islands(f"{HERO}_Corrugated_Metal", (4.8, 3.2, 8.9, 8.2, 10.4, 9.7), expect_min=10)
    done["slabs"] = (n_floor, n_roof, n_roof2, n_sheet)
    # drain pipe at the old front-left corner, roof posts and rebar are re-placed
    done["drainpipe"] = move_islands(f"{HERO}_Galvanized_Steel", (1.99, 3.4, -0.1, 2.15, 3.62, 6.3), (X0N - OLD_X0 + 0.0, 0, 0), expect_min=1)
    done["posts"] = move_islands(f"{HERO}_Galvanized_Steel", (4.9, 9.4, 8.7, 8.0, 9.8, 9.1), (0, Y1N - OLD_Y1, 0), expect_min=2)

    # 3. new walls
    P = Parts()
    ground, first, second = (0.0, 2.9), (3.1, 5.9), (6.1, 8.6)
    # front strips west of the old front wall (same materials as the front facade)
    strip = lambda fl: [o for o in openings_for(fl, "y", 3.6) if o[1] >= X0N and o[2] <= OLD_X0]  # noqa: E731  (new windows in the extension strip only)
    P.wall("Brick_Red", "y", 3.6, -1, X0N, OLD_X0, *ground, strip("G"))
    P.wall("Paint_Turquoise", "y", 3.6, -1, X0N, OLD_X0, *first, strip("F"))
    # west wall
    P.wall("Brick_Red", "x", X0N, -1, 3.6, Y1N, *ground, openings_for("G", "x", X0N))
    P.wall("Plaster_Old_White", "x", X0N, -1, 3.6, Y1N, *first, openings_for("F", "x", X0N))
    # back wall (+ unfinished second storey, east half)
    P.wall("Concrete_Gray", "y", Y1N, +1, X0N, 8.0, *ground, openings_for("G", "y", Y1N))
    P.wall("Plaster_Old_White", "y", Y1N, +1, X0N, 8.0, *first, openings_for("F", "y", Y1N))
    P.wall("Brick_Red", "y", Y1N, +1, 5.0, 8.0, *second, [("win", 6.6, 7.4, 6.7, 7.7)])
    # extensions of the east wall and of the second-storey west wall toward the new back wall
    done["east_ground_wall_removed"] = remove_islands(f"{HERO}_Brick_Red", (7.7, 3.5, -0.1, 8.01, 10.1, 2.95), expect_min=1)
    done["east_decals_under_new_window"] = remove_islands(f"{HERO}_Decals", (7.9, 4.0, 0.9, 8.1, 5.0, 2.2))
    P.wall("Brick_Red", "x", 8.0, +1, 3.6, Y1N, *ground, openings_for("G", "x", 8.0))   # whole east ground wall with the new kitchen window
    P.wall("Paint_Turquoise", "x", 8.0, +1, OLD_Y1, Y1N, *first, [o for o in openings_for("F", "x", 8.0) if o[1] >= OLD_Y1 - 1e-6])   # v8 bug: built without its window
    P.wall("Brick_Red", "x", 8.0, +1, OLD_Y1, Y1N, *second)
    P.wall("Brick_Red", "x", 5.0, -1, OLD_Y1, Y1N, *second)
    # slabs
    vx0, vy0, vx1, vy1 = L.VOID_F
    cx, cy = 0.5 * (X0N + 8.0), 0.5 * (Y0N + Y1N)
    P.add("Concrete_Gray", ("box", (0.5 * (X0N + vx0), cy, 3.0), (vx0 - X0N, Y1N - Y0N, 0.2), (0, 0, 0)))                      # west of the opening
    P.add("Concrete_Gray", ("box", (0.5 * (vx0 + 8.0), 0.5 * (Y0N + vy0), 3.0), (8.0 - vx0, vy0 - Y0N, 0.2), (0, 0, 0)))        # south of it
    P.add("Concrete_Gray", ("box", (0.5 * (vx1 + 8.0), 0.5 * (vy0 + Y1N), 3.0), (8.0 - vx1, Y1N - vy0, 0.2), (0, 0, 0)))        # east strip (wall line)
    P.add("Concrete_Gray", ("box", (0.5 * (vx0 + vx1), 0.5 * (vy1 + Y1N), 3.0), (vx1 - vx0, Y1N - vy1, 0.2), (0, 0, 0)))        # north of it
    P.add("Concrete_Gray", ("box", (cx, cy, 6.0), (8.0 - X0N, Y1N - Y0N, 0.2), (0, 0, 0)))                                     # roof over the first storey
    P.add("Concrete_Gray", ("box", (6.5, cy, 8.7), (3.0, Y1N - Y0N, 0.2), (0, 0, 0)))                                          # second roof slab
    # slab lips (v9): the slab edge projects L.SLAB_LIP beyond the north (and, for the roof, east) wall faces. With the edge flush to the
    # outer wall face, the coarse Unity sun shadow map put the slab's shadow boundary exactly on the inner wall top -> saw-tooth light
    # leak in the north rooms. The east lip of the first-floor slab is omitted: the exterior stair runs along that face.
    lip = L.SLAB_LIP
    for zc in (3.0, 6.0):
        P.add("Concrete_Gray", ("box", (0.5 * (X0N + 8.0 + lip), Y1N + lip / 2, zc), (8.0 + lip - X0N, lip, 0.2), (0, 0, 0)))
    P.add("Concrete_Gray", ("box", (8.0 + lip / 2, 0.5 * (Y0N + Y1N), 6.0), (lip, Y1N - Y0N, 0.2), (0, 0, 0)))
    # exposed frame columns of the painted storey (the old front-left column stays as the visible seam of the extension)
    s, off = L.WALL_T, L.WALL_T / 2   # v9: flush with both wall faces (v8 columns stood 2-3 cm proud of the inner face)
    for px, py in ((X0N + off, Y0N + off), (8.0 - off, Y1N - off), (X0N + off, Y1N - off), (OLD_X0 + off, Y0N + off)):
        P.add("Concrete_Gray", ("box", (px, py, 4.5), (s, s, 2.8), (0, 0, 0)))
    # rebar stubs for a future floor on the terrace (re-placed at the new corners)
    for px, py in ((X0N + 0.2, Y0N + 0.2), (X0N + 0.2, Y1N - 0.2), (4.9, Y1N - 0.2)):
        P.add("Rust_Metal", ("box", (px, py, 6.55), (0.03, 0.03, 0.9), (0, 0, 0)))
    # corrugated shed roof over the unfinished storey, lengthened to the new back wall
    import math
    tilt = 0.08
    rmat = Euler((tilt, 0.0, 0.0)).to_matrix()
    sheet_c = Vector((6.5, cy, 9.25))
    sheet_len = Y1N - Y0N + 0.6
    P.add("Corrugated_Metal", ("box", tuple(sheet_c), (3.3, sheet_len, 0.04), (tilt, 0, 0)))
    for k in range(13):
        rc = sheet_c + rmat @ Vector((-1.5 + k * 0.25, 0.0, 0.045))
        P.add("Corrugated_Metal", ("box", tuple(rc), (0.06, sheet_len, 0.05), (tilt, 0, 0)))
    done["added"] = P.flush()
    # concrete blocks stacked against the old back wall follow it north
    done["blocks"] = move_islands("PROP_Passage_Concrete_Gray", (3.0, 10.0, 0.0, 3.9, 10.3, 0.5), (0, Y1N - OLD_Y1, 0), expect_min=1)
    # ground decals against the old back wall follow it north
    done["ground_decals"] = move_islands("ALLEY_Decals_002", (1.9, 9.95, 0.0, 8.1, 10.35, 0.1), (0, Y1N - OLD_Y1, 0), expect_min=3)
    # house 3 (behind the hero house) is compressed in depth so the back passage keeps ~0.9 m; things standing at its facade follow it
    done["house3"] = push_back_house3()
    # cables: the drop from the hero's north-east corner to house 3 and the cable from the east (house 4 side) to house 3's corner are re-strung
    cab = "PROP_Electrical_Cable_Black"
    obj = bpy.data.objects[cab]
    bm, comps = _islands(obj)
    doomed, east_start, n = [], None, 0
    for comp in comps:
        lo, hi = _bbox(comp)
        if _inside(lo, hi, (7.7, 9.6, 2.5, 10.4, 11.65, 5.7)):
            doomed += comp
            n += 1
            for v in comp:
                if v.co.x > 9.0 and (east_start is None or v.co.y < east_start.y):
                    east_start = v.co.copy()
    assert n >= 12 and east_start is not None, f"expected the two cables near the hero's north-east corner, found {n} islands"
    bmesh.ops.delete(bm, geom=doomed, context="VERTS")
    bm.to_mesh(obj.data)
    obj.data.update()
    bm.free()
    segs = []
    for a, b, sag in (((8.02, Y1N + 0.02, 5.6), (7.8, L.h3_map(11.55), 2.62), 0.25), (tuple(east_start), (7.9, L.h3_map(11.56), 2.64), 0.3)):
        pts = bs.sag_points(a, b, sag, 10)
        segs += [("seg", tuple(p), tuple(q), 0.012) for p, q in zip(pts[:-1], pts[1:])]
    bhi.append_boxes(cab, segs)
    done["cables_restrung"] = {"removed_islands": n, "east_start": [round(c, 3) for c in east_start]}
    return done


# ----------------------------------------------------------------------------- interior

def ring_beams():
    """Painted concrete ring beam under each slab along the inner wall faces (overlaps wall and slab), skipped over the stair."""
    bh, bd = L.BEAM
    x0, y0, x1, y1 = L.INNER
    vx0, vy0, vx1, vy1 = L.VOID_F
    out = []
    for fl, (fz0, fz1) in L.FLOORS.items():
        za, zb = fz1 - bh, fz1 + 0.08
        runs = [("y", y0, x0, x1, +1), ("y", y1, x0, x1, -1), ("x", x0, y0, y1, +1), ("x", x1, y0, y1, -1)]
        for axis, c, u0, u1, inward in runs:
            spans = [(u0, u1)]
            if fl == "G" and axis == "x" and c == x1:
                spans = [(u0, vy0)]                     # upper flight runs along the east wall
            if fl == "G" and axis == "y" and c == y1:
                spans = [(u0, L.LOWER[0][0][0])]        # lower flight + landing along the back wall
            for a, b in spans:
                mid = c + inward * bd / 2
                out.append(("box", bs.ax(axis, 0.5 * (a + b), mid, 0.5 * (za + zb)), bs.ax_size(axis, b - a, bd, zb - za), (0, 0, 0)))
    return out


def door_casings():
    """Wooden casing around every interior doorway (outside the clear opening, 15 mm proud of both wall faces)."""
    cw, t = 0.06, PT + 0.03
    out = []
    holes = [(fl, ax_, c, ua, ub, L.FLOORS[fl][0], L.DOOR_H) for fl, ax_, c, _u0, _u1, hs in L.PARTITIONS for ua, ub in hs]
    if L.PANTRY_WALL:
        pf, pa, pc_, _a, _b, _top, ph, phh = L.PANTRY_WALL
        holes += [(pf, pa, pc_, ua, ub, L.FLOORS[pf][0], phh) for ua, ub in ph]
    for fl, axis, c, ua, ub, z0, h in holes:
        for u in (ua - cw / 2, ub + cw / 2):
            out.append(("box", bs.ax(axis, u, c, z0 + (h + cw) / 2), bs.ax_size(axis, cw, t, h + cw), (0, 0, 0)))
        out.append(("box", bs.ax(axis, 0.5 * (ua + ub), c, z0 + h + cw / 2), bs.ax_size(axis, ub - ua, t, cw), (0, 0, 0)))
    return out

def build_interior(mats, coll):
    for n in ("Int_Walls", "Int_Liner", "Int_Floor", "Int_Stair"):
        bpy.data.objects.remove(bpy.data.objects[f"{HERO}_{n}"])
    paint = mats["M_Paint_Interior"]
    items = []
    for fl, axis, pc, u0, u1, holes in L.PARTITIONS:
        z0, z1 = L.FLOORS[fl]
        z1 += L.SLAB_OVERLAP   # into the slab above: no coplanar seam for light to leak through
        hs = [(ua, ub, z0, z0 + L.DOOR_H) for ua, ub in holes]
        for ua, ub, za, zb in bs.split_rects(u0, u1, z0, z1, hs):
            items.append(("box", bs.ax(axis, 0.5 * (ua + ub), pc, 0.5 * (za + zb)), bs.ax_size(axis, ub - ua, PT, zb - za), (0, 0, 0)))
    if L.PANTRY_WALL:
        pf, pa, pc_, pu0, pu1, ptop, pholes, phh = L.PANTRY_WALL
        for ua, ub, za, zb in bs.split_rects(pu0, pu1, 0.0, ptop, [(a_, b_, 0.0, phh) for a_, b_ in pholes]):
            items.append(("box", bs.ax(pa, 0.5 * (ua + ub), pc_, 0.5 * (za + zb)), bs.ax_size(pa, ub - ua, PT, zb - za), (0, 0, 0)))
    items += ring_beams()
    bhi.new_object(f"{HERO}_Int_Walls", items, paint, coll, bevel=False)
    casings = door_casings()
    bhi.append_boxes(f"{HERO}_Wood_Weathered", casings)

    # liner: thin painted skin on the inside of the exterior walls with the openings left out
    qm = la.QuadMesh()
    inner = {("y", L.INNER[1]): (-1, L.INNER[0], L.INNER[2]), ("y", L.INNER[3]): (+1, L.INNER[0], L.INNER[2]),
             ("x", L.INNER[0]): (-1, L.INNER[1], L.INNER[3]), ("x", L.INNER[2]): (+1, L.INNER[1], L.INNER[3])}
    outer_c = {("y", L.INNER[1]): L.OUTER[1], ("y", L.INNER[3]): L.OUTER[3], ("x", L.INNER[0]): L.OUTER[0], ("x", L.INNER[2]): L.OUTER[2]}
    for (axis, cin), (o, u0, u1) in inner.items():
        cout = outer_c[(axis, cin)]
        for fl in ("G", "F"):
            z0, z1 = L.FLOORS[fl]
            holes = [(ua, ub, max(za, z0), zb) for f2, a2, cc, _o, ua, ub, za, zb, _k, _s in L.OPENINGS if f2 == fl and a2 == axis and abs(cc - cout) < 1e-6]
            d = cin - o * 0.004
            facing = la.out_vec(axis, -o)
            for ua, ub, za, zb in bs.split_rects(u0, u1, z0, z1, holes):
                qm.quad([la.P(axis, ua, d, za), la.P(axis, ub, d, za), la.P(axis, ub, d, zb), la.P(axis, ua, d, zb)],
                        [(ua, za), (ub, za), (ub, zb), (ua, zb)], facing)
            # window reveals (v9): inner half of each jamb, sill and head painted like the room (v8 showed the exterior paint there)
            d0, d1 = cin, cin + o * L.WALL_T / 2
            un = "x" if axis == "y" else "y"
            for f2, a2, cc, _o, ua, ub, za, zb, kind, _s in L.OPENINGS:
                if f2 != fl or a2 != axis or abs(cc - cout) > 1e-6 or kind != "win":
                    continue
                e = 0.003
                for u, sgn in ((ua + e, +1), (ub - e, -1)):
                    qm.quad([la.P(axis, u, d0, za), la.P(axis, u, d1, za), la.P(axis, u, d1, zb), la.P(axis, u, d0, zb)],
                            [(d0, za), (d1, za), (d1, zb), (d0, zb)], la.out_vec(un, sgn))
                for z, sgn in ((za + e, +1), (zb - e, -1)):
                    qm.quad([la.P(axis, ua, d0, z), la.P(axis, ub, d0, z), la.P(axis, ub, d1, z), la.P(axis, ua, d1, z)],
                            [(ua, d0), (ub, d0), (ub, d1), (ua, d1)], (0, 0, sgn))
    qm.build(f"{HERO}_Int_Liner", coll, paint, cast_shadow=False)

    bhi.new_object(f"{HERO}_Int_Floor", [("box", (0.5 * (L.INNER[0] + L.INNER[2]), 0.5 * (L.INNER[1] + L.INNER[3]), 0.01),
                                          (L.INNER[2] - L.INNER[0], L.INNER[3] - L.INNER[1], 0.02), (0, 0, 0))], mats["M_Concrete_Cast"], coll)

    steps = []
    for (x0, y0, x1, y1), h in L.LOWER + [L.LANDING]:
        steps.append(("box", (0.5 * (x0 + x1), 0.5 * (y0 + y1), h / 2), (x1 - x0, y1 - y0, h), (0, 0, 0)))
    waist = L.RISER + 0.15
    for (x0, y0, x1, y1), h in L.UPPER:
        steps.append(("box", (0.5 * (x0 + x1), 0.5 * (y0 + y1), h - waist / 2), (x1 - x0, y1 - y0, waist), (0, 0, 0)))
    bhi.new_object(f"{HERO}_Int_Stair", steps, mats["M_Concrete_Cast"], coll)
    return {"partition_boxes": len(items), "stair_steps": len(steps)}


def swap_preview_helpers(lighting):
    for ob in [o for o in bpy.data.objects if o.name.startswith(("FX_HomeBulb_", "CAM_Home_"))]:
        data = ob.data
        bpy.data.objects.remove(ob)
        if data.users == 0:
            (bpy.data.lights if isinstance(data, bpy.types.Light) else bpy.data.cameras).remove(data)
    for name, loc in L.BULBS:
        ld = bpy.data.lights.new(f"FX_HomeBulb_{name}", "POINT")
        ld.energy, ld.shadow_soft_size = 45.0, 0.06
        ld.shadow_maximum_resolution = 0.02
        ld.use_temperature, ld.temperature = True, 3200.0
        ob = bpy.data.objects.new(f"FX_HomeBulb_{name}", ld)
        ob.location = loc
        lighting.objects.link(ob)
    for name, loc, target, lens in L.CAMERAS:
        cd = bpy.data.cameras.new(name)
        cd.lens, cd.clip_start = lens, 0.05
        ob = bpy.data.objects.new(name, cd)
        ob.location = loc
        ob.rotation_euler = bs.look_rotation(loc, target)
        lighting.objects.link(ob)
    cd = bpy.data.cameras.new("CAM_Home_Section")       # vertical section through stair / pantry / bathroom, seen from the west
    cd.type, cd.ortho_scale = "ORTHO", 8.4
    cd.clip_start, cd.clip_end = L.SECTION_X + 6.0, 40.0
    ob = bpy.data.objects.new("CAM_Home_Section", cd)
    ob.location = (-6.0, 0.5 * (L.OUTER[1] + L.OUTER[3]), 3.1)
    ob.rotation_euler = bs.look_rotation(tuple(ob.location), (8.0, ob.location.y, 3.1))
    lighting.objects.link(ob)
    for name, cut_z in L.CUT_CAMERAS:
        cd = bpy.data.cameras.new(name)
        cd.type, cd.ortho_scale = "ORTHO", L.CUT_SCALE
        cd.clip_start, cd.clip_end = 14.0 - cut_z, 30.0
        ob = bpy.data.objects.new(name, cd)
        ob.location = (L.CUT_CENTER[0], L.CUT_CENTER[1], 14.0)
        lighting.objects.link(ob)


def _labels(cam):
    """Temporary preview labels (deleted right after the render, never saved)."""
    mat = bpy.data.materials.get("PREVIEW_Label") or bpy.data.materials.new("PREVIEW_Label")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.95, 0.75, 1.0)
    em.inputs["Strength"].default_value = 3.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    made = []
    for entry in L.LABELS.get(cam, []):
        text, (a, b) = entry[0], entry[1]
        cu = bpy.data.curves.new(f"LBL_{text}", "FONT")
        cu.body, cu.align_x, cu.align_y = text, "CENTER", "CENTER"
        cu.size = entry[2] if len(entry) > 2 else (0.20 if cam == "CAM_Home_Section" else 0.24)
        cu.extrude = 0.004
        ob = bpy.data.objects.new(f"LBL_{text}", cu)
        ob.data.materials.append(mat)
        ob.visible_shadow = False   # preview annotation only: no sun shadow on the floor
        if cam == "CAM_Home_Section":
            ob.location = (L.SECTION_X + 0.03, a, b)
            ob.rotation_euler = (math.radians(90), 0.0, math.radians(-90))
        else:
            cut_z = dict(L.CUT_CAMERAS)[cam]
            ob.location = (a, b, cut_z - 0.40)   # below the ring beam (which starts 0.26 m under the slab)
        bpy.context.scene.collection.objects.link(ob)
        made.append(ob)
    if cam in ("CAM_Home_Cut_Ground", "CAM_Home_Cut_First", "CAM_Home_Entrance"):
        fm = bpy.data.materials.get("PREVIEW_Furniture") or bpy.data.materials.new("PREVIEW_Furniture")
        fm.diffuse_color = (0.42, 0.52, 0.60, 1.0)
        fm.use_nodes = True
        bsdf = fm.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.42, 0.52, 0.60, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.8
        for fl, items in L.FURN.items():
            z0 = L.FLOORS[fl][0] + 0.02
            for room, label, (x0, y0, x1, y1) in items:
                h = next(v for k, v in sorted(L.FURN_HEIGHT.items(), key=lambda kv: -len(kv[0])) if label.startswith(k))
                me = bpy.data.meshes.new(f"FURN_{label}")
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1.0)
                for v in bm.verts:
                    v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
                    v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
                    v.co.z = z0 + (v.co.z + 0.5) * h
                bm.to_mesh(me)
                bm.free()
                me.materials.append(fm)
                ob = bpy.data.objects.new(f"LBL_FURN_{label}", me)
                bpy.context.scene.collection.objects.link(ob)
                made.append(ob)
    return made


def render(out_dir, rigs, shots):
    scene = bpy.context.scene
    out_dir.mkdir(parents=True, exist_ok=True)
    la.apply_rig(rigs, "warm")
    scene.eevee.shadow_pool_size = "1024"
    for cam in shots:
        ob = bpy.data.objects[cam]
        scene.camera = ob
        square = ob.data.type == "ORTHO"
        scene.render.resolution_x, scene.render.resolution_y = (1200, 1200) if square else (1600, 900)
        scene.render.filepath = str((out_dir / f"home_v10_{cam.replace('CAM_Home_', '').replace('CAM_', '').lower()}.png").resolve())
        labels = _labels(cam)
        try:
            bpy.ops.render.render(write_still=True)
        finally:
            for lb_ in labels:
                data = lb_.data
                bpy.data.objects.remove(lb_)
                (bpy.data.curves if isinstance(data, bpy.types.Curve) else bpy.data.meshes).remove(data)
        log(f"rendered {scene.render.filepath}")
    for mn in ("PREVIEW_Label", "PREVIEW_Furniture"):
        lm = bpy.data.materials.get(mn)
        if lm is not None and lm.users == 0:
            bpy.data.materials.remove(lm)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    base = Path(arg("--base", "favela_stage1_v5_home.blend")).resolve()
    out = Path(arg("--out", "favela_stage1_v10_home.blend")).resolve()
    tex_dir = Path(arg("--textures", "textures")).resolve()
    assert base.is_file(), f"base not found: {base}"
    assert out != base, "refusing to overwrite the base file"
    assert "--force" in argv or not out.exists(), f"{out} exists; pass --force to replace this output"

    bpy.ops.wm.open_mainfile(filepath=str(base))
    log(f"opened {base}")
    mats = {m.name: m for m in bpy.data.materials if m.name.startswith("M_")}
    assert "M_Paint_Interior" in mats and "M_Concrete_Cast" in mats, "v5 interior materials missing"
    coll = bpy.data.collections["03_Residential_Buildings"]

    shell = rebuild_shell(coll, mats)
    log(f"shell: {json.dumps(shell)}")
    interior = build_interior(mats, coll)
    log(f"interior: {interior}")
    swap_preview_helpers(bpy.data.collections["22_Lighting"])

    rigs = lb.rigs_from_file()
    la.apply_rig(rigs, "warm")
    bpy.context.scene.camera = bpy.data.objects["CAM_Street_Facade"]
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    log(f"saved {out}")
    if arg("--render"):
        shots = ["CAM_Home_Cut_Ground", "CAM_Home_Entrance", "CAM_Home_Section", "CAM_Home_Cut_First"]   # previews A-D
        render(Path(arg("--render")).resolve(), rigs, shots)
    print("HOME_V10_DONE", json.dumps({"out": str(out), "shell": shell, "interior": interior}))


if __name__ == "__main__":
    main()
