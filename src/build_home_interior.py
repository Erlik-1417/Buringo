"""Player home interior SHELL (no furniture) + the approved changes C1-C6, from docs/PLAYER_HOME_PLAN.md v2.

Non-destructive: opens the approved Pass B file and saves a NEW versioned file.

    blender --background --python-exit-code 1 --python src/build_home_interior.py -- \
        --base favela_stage1_v4_passB.blend --out favela_stage1_v5_home.blend [--render previews/home] [--force]

What it does to BLD_Residential_001 (the player home)
  C1 new kitchen window in the back wall          C4 front door becomes a separate hinged leaf object
  C2 east door 1.80 -> 2.10 m, separate leaf       C5 stair opening in the first-floor slab
  C3 balcony window -> 2.10 m door + barred gate   C6 'Aluga-se quarto' sign board and lettering removed
  + interior: partitions with door openings, wall liner, ground floor screed, L-shaped internal stair.
Walls are rebuilt with the SAME box/bevel/UV functions as src/build_stage1.py (no booleans).
The third level and the roof stay inaccessible. Preview-only bulbs are named FX_* and are never exported.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
import build_stage1 as bs  # noqa: E402
import lookdev_pass_a as la  # noqa: E402
import lookdev_pass_b as lb  # noqa: E402
import player_home_plan as php  # noqa: E402

HERO = "BLD_Residential_001"
W = bs.WALL_T
PT = php.PART_T
DOOR_H = 2.10
TOL = 2e-3

# interior partitions: floor, axis, partition centre, u0, u1, holes [(u0, u1, z0, z1)]  (from the approved plan)
PARTITIONS = [
    ("G", "y", 6.64, 2.22, 4.74, [(3.75, 4.45, 0.0, DOOR_H)]),
    ("G", "x", 4.68, 6.70, 9.78, []),
    ("G", "x", 6.12, 3.82, 5.93, [(4.62, 5.32, 0.0, DOOR_H)]),
    ("G", "y", 5.87, 6.18, 7.78, []),
    ("G", "x", 6.87, 5.93, 8.93, [(6.05, 6.75, 0.0, 1.90)]),   # stair enclosure + under-stair closet opening
    ("F", "x", 5.26, 3.82, 6.86, [(4.40, 5.20, 3.1, 3.1 + DOOR_H)]),
    ("F", "y", 6.92, 4.60, 6.81, [(5.60, 6.40, 3.1, 3.1 + DOOR_H)]),
    ("F", "x", 4.66, 6.98, 9.78, []),
    ("F", "y", 8.16, 2.22, 4.60, [(3.00, 3.70, 3.1, 3.1 + DOOR_H)]),
    ("F", "x", 6.87, 5.93, 9.78, []),
]
BULBS = [("Living", (4.1, 5.2, 2.6)), ("Kitchen", (5.7, 8.0, 2.6)), ("Parents", (3.4, 8.2, 2.6)), ("Bath", (7.0, 4.8, 2.6)),
         ("Hall", (6.5, 4.9, 5.6)), ("Siblings", (3.7, 5.4, 5.6)), ("Protagonist", (5.77, 8.4, 5.6)), ("Storage", (3.4, 9.0, 5.6)),
         ("Stair", (7.35, 7.4, 5.6))]
CAMERAS = [  # name, location, target, lens  (perspective, eye level)
    ("CAM_Home_Living", (2.55, 4.15, 1.6), (6.6, 8.6, 1.2), 16.0),
    ("CAM_Home_Kitchen", (5.0, 6.2, 1.6), (6.6, 9.6, 1.1), 16.0),
    ("CAM_Home_Hall", (5.6, 4.1, 4.7), (7.4, 7.6, 3.5), 16.0),
    ("CAM_Home_Protagonist", (4.95, 9.55, 4.7), (6.6, 7.1, 4.2), 16.0),
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]  # ortho top views clipped at this height


def log(msg):
    print(f"[home] {msg}")


# ----------------------------------------------------------------------------- mesh helpers
def islands(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        out.append(comp)
    return out


def box_inside(lo, hi, box):
    return all(lo[i] >= box[i] - TOL and hi[i] <= box[i + 3] + TOL for i in range(3))


def delete_islands(obj_name, box, expect_min=1):
    """Delete every connected island of obj whose bounding box lies inside box = (x0, y0, z0, x1, y1, z1)."""
    obj = bpy.data.objects[obj_name]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.index_update()
    doomed, n = [], 0
    for comp in islands(bm):
        lo = [min(v.co[i] for v in comp) for i in range(3)]
        hi = [max(v.co[i] for v in comp) for i in range(3)]
        if box_inside(lo, hi, box):
            doomed += comp
            n += 1
    assert n >= expect_min, f"{obj_name}: expected >= {expect_min} islands in {box}, found {n}"
    bmesh.ops.delete(bm, geom=doomed, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    return n


def bevelled_bmesh(items):
    bm = bmesh.new()
    for item in items:
        bs.emit(bm, item)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, offset_type="OFFSET", segments=1, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    return bm


def reproject_uv(mesh):
    """Same world-space box projection as build_stage1.uv_box_project, written into the existing layer."""
    layer = mesh.uv_layers.active
    assert layer is not None, f"{mesh.name}: no UV layer"
    for poly in mesh.polygons:
        n = poly.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv = (co.y, co.z) if axis == 0 else (co.x, co.z) if axis == 1 else (co.x, co.y)


def append_boxes(obj_name, items):
    obj = bpy.data.objects[obj_name]
    tmp = bpy.data.meshes.new("_tmp_append")
    bm = bevelled_bmesh(items)
    bm.to_mesh(tmp)
    bm.free()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.from_mesh(tmp)
    bm.to_mesh(obj.data)
    bm.free()
    bpy.data.meshes.remove(tmp)
    obj.data.update()
    reproject_uv(obj.data)


def new_object(name, items, material, coll, location=(0.0, 0.0, 0.0), bevel=True):
    """New bevelled box-soup object. `items` are in world coordinates; verts are stored relative to `location`."""
    assert name not in bpy.data.objects, f"{name} already exists"
    if bevel:
        bm = bevelled_bmesh(items)
    else:  # flush boxes: coplanar panels around door openings read as one wall (no bevel seams)
        bm = bmesh.new()
        for item in items:
            bs.emit(bm, item)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(mesh)
    bm.free()
    bs.uv_box_project(mesh)  # world-space UVs before moving the origin
    off = Vector(location)
    for v in mesh.vertices:
        v.co -= off
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = off
    coll.objects.link(obj)
    return obj


def wall_boxes(axis, c, o, u0, u1, z0, z1, openings):
    holes = [(ua, ub, za, zb) for _, ua, ub, za, zb in openings]
    mid = c - o * W / 2
    return [("box", bs.ax(axis, 0.5 * (ua + ub), mid, 0.5 * (za + zb)), bs.ax_size(axis, ub - ua, W, zb - za), (0, 0, 0))
            for ua, ub, za, zb in bs.split_rects(u0, u1, z0, z1, holes)]


class Collector:
    def __init__(self):
        self.items = {}

    def add(self, key, item):
        self.items.setdefault(key, []).append(item)


# ----------------------------------------------------------------------------- the six approved changes
def change_exterior(mats, coll):
    done = {}
    # C1 kitchen window: rebuild the ground-floor back wall with the extra opening and dress it like the others
    n = delete_islands(f"{HERO}_Concrete_Gray", (2.0, 10.0 - W, 0.0, 8.0, 10.0, 2.9))
    back = [("win", 3.0, 3.6, 1.2, 1.9), ("win", 5.0, 5.8, 1.1, 2.0)]
    append_boxes(f"{HERO}_Concrete_Gray", wall_boxes("y", 10.0, +1, 2.0, 8.0, 0.0, 2.9, back))
    col = Collector()
    bs.dress_opening(col, "win", "y", 10.0, +1, 5.0, 5.8, 1.1, 2.0)
    col.items.pop("Interior_Dark")  # the pass-3 dark panel is not used any more (real interior behind)
    for key, items in col.items.items():
        append_boxes(f"{HERO}_{key}", items)
    ua, ub, za, zb, d = 5.0, 5.8, 1.1, 2.0, (10.0 - W / 2) + 0.012
    uc, zc, w, h = 0.5 * (ua + ub), 0.5 * (za + zb), ub - ua, zb - za
    sash = [("box", (ua + 0.085, d, zc), (0.03, 0.035, h - 0.14), (0, 0, 0)), ("box", (ub - 0.085, d, zc), (0.03, 0.035, h - 0.14), (0, 0, 0)),
            ("box", (uc, d, zb - 0.085), (w - 0.14, 0.035, 0.03), (0, 0, 0)), ("box", (uc, d, za + 0.085), (w - 0.14, 0.035, 0.03), (0, 0, 0)),
            ("box", (uc, d, zc), (0.045, 0.045, h - 0.14), (0, 0, 0))]
    append_boxes(f"{HERO}_Window_Sash", sash)
    done["C1"] = f"back wall rebuilt ({n} panels replaced), kitchen window 0.80 x 0.90 m dressed"

    # C2 + C3: rebuild both turquoise first-floor walls with 2.10 m doors
    n1 = delete_islands(f"{HERO}_Paint_Turquoise", (2.0, 3.6, 3.1, 8.0, 3.6 + W, 5.9))
    n2 = delete_islands(f"{HERO}_Paint_Turquoise", (8.0 - W, 3.6, 3.1, 8.0, 10.0, 5.9))
    front = [("win", 2.5, 3.5, 3.9, 4.9), ("door", 5.4, 6.5, 3.1, 3.1 + DOOR_H)]
    east = [("door", 5.1, 5.9, 3.1, 3.1 + DOOR_H), ("win", 8.4, 9.4, 3.9, 4.9)]
    append_boxes(f"{HERO}_Paint_Turquoise", wall_boxes("y", 3.6, -1, 2.0, 8.0, 3.1, 5.9, front)
                 + wall_boxes("x", 8.0, +1, 3.6, 10.0, 3.1, 5.9, east))
    # old balcony-window dressing (glass, jambs, bars, sash) goes; a barred gate replaces it
    region = (5.3, 3.3, 3.0, 6.6, 3.9, 5.0)
    removed = {k: delete_islands(f"{HERO}_{k}", region) for k in ("Glass_Dark", "Wood_Weathered", "Rust_Metal", "Window_Sash")}
    gy, x0, x1, z0, z1 = 3.6 + W / 2, 5.42, 6.48, 3.12, 3.1 + DOOR_H - 0.02
    gate = [("box", (0.5 * (x0 + x1), gy, z0 + 0.02), (x1 - x0, 0.04, 0.04), (0, 0, 0)), ("box", (0.5 * (x0 + x1), gy, z1 - 0.02), (x1 - x0, 0.04, 0.04), (0, 0, 0)),
            ("box", (x0 + 0.02, gy, 0.5 * (z0 + z1)), (0.04, 0.04, z1 - z0), (0, 0, 0)), ("box", (x1 - 0.02, gy, 0.5 * (z0 + z1)), (0.04, 0.04, z1 - z0), (0, 0, 0)),
            ("box", (0.5 * (x0 + x1), gy, 4.15), (x1 - x0, 0.03, 0.03), (0, 0, 0))]
    nb = 8
    gate += [("box", (x0 + 0.04 + (i + 1) * (x1 - x0 - 0.08) / (nb + 1), gy, 0.5 * (z0 + z1)), (0.02, 0.02, z1 - z0 - 0.08), (0, 0, 0)) for i in range(nb)]
    new_object(f"{HERO}_Gate_Balcony", gate, mats["M_Metal_Painted_Frame"], coll, location=(x0, gy, z0))
    done["C3"] = f"front first-floor wall rebuilt ({n1} panels), balcony door 2.10 m; removed window dressing {removed}; barred gate added"

    # doors: the pass-3 slabs leave the merged mesh and become separate hinged leaves (pivot on the hinge)
    nd = delete_islands(f"{HERO}_Steel_Door_Blue", (2.0, 3.0, -0.1, 8.1, 10.1, 6.0), expect_min=2)
    blue = mats["M_Metal_Painted_Blue"]
    fy = 3.6 + W / 2
    new_object(f"{HERO}_Door_Front", [("box", (3.45, fy, 1.135), (0.86, 0.05, 2.21), (0, 0, 0))], blue, coll, location=(3.02, fy, 0.03))
    ex = 8.0 - W / 2
    new_object(f"{HERO}_Door_East", [("box", (ex, 5.5, 3.1 + 0.02 + (DOOR_H - 0.04) / 2), (0.05, 0.76, DOOR_H - 0.04), (0, 0, 0))], blue, coll,
               location=(ex, 5.12, 3.12))
    left = len(bpy.data.objects[f"{HERO}_Steel_Door_Blue"].data.polygons)
    if left == 0:
        bpy.data.objects.remove(bpy.data.objects[f"{HERO}_Steel_Door_Blue"])
    done["C2"] = f"east first-floor wall rebuilt ({n2} panels), door 2.10 m with a separate leaf"
    done["C4"] = f"front door is a separate hinged leaf 0.86 x 2.21 m ({nd} merged door slabs removed)"

    # C5 stair opening in the first-floor slab: one slab box becomes four around the opening
    n = delete_islands(f"{HERO}_Concrete_Gray", (2.0, 3.6, 2.9, 8.0, 10.0, 3.1))
    vx0, vy0, vx1, vy1 = php.VOID_F
    slab = [("box", (0.5 * (2.0 + vx0), 6.8, 3.0), (vx0 - 2.0, 6.4, 0.2), (0, 0, 0)),
            ("box", (0.5 * (vx0 + 8.0), 0.5 * (3.6 + vy0), 3.0), (8.0 - vx0, vy0 - 3.6, 0.2), (0, 0, 0)),
            ("box", (0.5 * (vx1 + 8.0), 0.5 * (vy0 + 10.0), 3.0), (8.0 - vx1, 10.0 - vy0, 0.2), (0, 0, 0)),
            ("box", (0.5 * (vx0 + vx1), 0.5 * (vy1 + 10.0), 3.0), (vx1 - vx0, 10.0 - vy1, 0.2), (0, 0, 0))]
    append_boxes(f"{HERO}_Concrete_Gray", slab)
    done["C5"] = f"first-floor slab rebuilt ({n} box -> 4) with a {vx1 - vx0:.2f} x {vy1 - vy0:.2f} m stair opening"

    # C6 sign
    n = delete_islands(f"{HERO}_Sign_Board_Blue", (1.9, 3.4, 5.0, 4.1, 3.7, 5.6))
    bpy.data.objects.remove(bpy.data.objects["SIGN_PTBR_Aluga_se_quarto"])
    done["C6"] = f"'Aluga-se quarto' board ({n}) and lettering object removed"
    return done


# ----------------------------------------------------------------------------- interior
def build_interior(mats, coll, faces):
    summary = {}
    cards = bpy.data.objects.get(f"{HERO}_Interior_Cards")
    if cards is not None:
        bpy.data.objects.remove(cards)  # fake room boxes: replaced by the real interior
    paint = mats["M_Paint_Interior"]

    items = []
    for fl, axis, pc, u0, u1, holes in PARTITIONS:
        z0, z1 = php.FLOORS[fl]
        for ua, ub, za, zb in bs.split_rects(u0, u1, z0, z1, holes):
            items.append(("box", bs.ax(axis, 0.5 * (ua + ub), pc, 0.5 * (za + zb)), bs.ax_size(axis, ub - ua, PT, zb - za), (0, 0, 0)))
    new_object(f"{HERO}_Int_Walls", items, paint, coll, bevel=False)
    summary["partitions"] = len(PARTITIONS)

    # liner: thin painted skin on the inside of the exterior walls, with the planned openings left out
    planned = php.planned_openings(faces)
    qm = la.QuadMesh()
    for f in faces:
        if f["z0"] > 6.0:
            continue
        fl = "G" if f["z0"] < 1.0 else "F"
        z0, z1 = php.FLOORS[fl]
        holes = [(o["u"][0], o["u"][1], max(o["z"][0], z0), o["z"][1]) for o in planned
                 if o["floor"] == fl and o["axis"] == f["axis"] and abs(o["c"] - f["c"]) < 1e-6]
        d = f["c"] - f["o"] * (W + 0.004)
        facing = la.out_vec(f["axis"], -f["o"])
        for ua, ub, za, zb in bs.split_rects(f["u0"] + W, f["u1"] - W, z0, z1, holes):
            qm.quad([la.P(f["axis"], ua, d, za), la.P(f["axis"], ub, d, za), la.P(f["axis"], ub, d, zb), la.P(f["axis"], ua, d, zb)],
                    [(ua, za), (ub, za), (ub, zb), (ua, zb)], facing)
    liner = qm.build(f"{HERO}_Int_Liner", coll, paint, cast_shadow=False)
    summary["liner_quads"] = len(liner.data.polygons)

    # ground floor screed (the house stood on bare terrain)
    new_object(f"{HERO}_Int_Floor", [("box", (5.0, 6.8, 0.01), (6.0 - 2 * W, 6.4 - 2 * W, 0.02), (0, 0, 0))], mats["M_Concrete_Cast"], coll)  # smooth cement screed

    # internal stair: lower flight and landing solid, upper flight as stepped waist (closet below)
    steps = []
    for (x0, y0, x1, y1), h in php.LOWER + [php.LANDING]:
        steps.append(("box", (0.5 * (x0 + x1), 0.5 * (y0 + y1), h / 2), (x1 - x0, y1 - y0, h), (0, 0, 0)))
    waist = php.RISER + 0.15
    for (x0, y0, x1, y1), h in php.UPPER:
        steps.append(("box", (0.5 * (x0 + x1), 0.5 * (y0 + y1), h - waist / 2), (x1 - x0, y1 - y0, waist), (0, 0, 0)))
    new_object(f"{HERO}_Int_Stair", steps, mats["M_Concrete_Cast"], coll)
    summary["stair_steps"] = len(steps)
    return summary


def add_preview_helpers(lighting):
    for name, loc in BULBS:
        ld = bpy.data.lights.new(f"FX_HomeBulb_{name}", "POINT")
        ld.energy, ld.shadow_soft_size = 45.0, 0.06
        ld.shadow_maximum_resolution = 0.02  # coarse: nine bulbs must fit the EEVEE shadow pool
        ld.use_temperature, ld.temperature = True, 3200.0
        ob = bpy.data.objects.new(f"FX_HomeBulb_{name}", ld)
        ob.location = loc
        lighting.objects.link(ob)
    for name, loc, target, lens in CAMERAS:
        cd = bpy.data.cameras.new(name)
        cd.lens, cd.clip_start = lens, 0.05
        ob = bpy.data.objects.new(name, cd)
        ob.location = loc
        ob.rotation_euler = bs.look_rotation(loc, target)
        lighting.objects.link(ob)
    for name, cut_z in CUT_CAMERAS:
        cd = bpy.data.cameras.new(name)
        cd.type, cd.ortho_scale = "ORTHO", 8.4
        cd.clip_start, cd.clip_end = 14.0 - cut_z, 30.0
        ob = bpy.data.objects.new(name, cd)
        ob.location = (5.4, 6.6, 14.0)
        lighting.objects.link(ob)


def render(out_dir, rigs):
    scene = bpy.context.scene
    out_dir.mkdir(parents=True, exist_ok=True)
    la.apply_rig(rigs, "warm")
    scene.eevee.shadow_pool_size = "1024"
    shots = [c[0] for c in CAMERAS] + [c[0] for c in CUT_CAMERAS] + ["CAM_Street_Facade", "CAM_Elevated_3Q"]
    for cam in shots:
        ob = bpy.data.objects[cam]
        scene.camera = ob
        square = ob.data.type == "ORTHO"
        scene.render.resolution_x, scene.render.resolution_y = (1200, 1200) if square else (1600, 900)
        scene.render.filepath = str((out_dir / f"home_{cam.replace('CAM_Home_', '').replace('CAM_', '').lower()}.png").resolve())
        bpy.ops.render.render(write_still=True)
        log(f"rendered {scene.render.filepath}")
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    base = Path(arg("--base", "favela_stage1_v4_passB.blend")).resolve()
    out = Path(arg("--out", "favela_stage1_v5_home.blend")).resolve()
    tex_dir = Path(arg("--textures", "textures")).resolve()
    assert base.is_file(), f"base not found: {base}"
    assert out != base, "refusing to overwrite the base file"
    assert "--force" in argv or not out.exists(), f"{out} exists; pass --force to replace this output"

    bpy.ops.wm.open_mainfile(filepath=str(base))
    log(f"opened {base}")
    faces = lb.record_faces()[HERO]
    report = php.check(faces)
    assert not report["errors"], f"approved plan no longer passes its checks: {report['errors']}"

    mats = {m.name: m for m in bpy.data.materials if m.name.startswith("M_")}
    la.PALETTE["interior_cream"] = "#DCD3BE"
    mats["M_Paint_Interior"] = la.make_textured("M_Paint_Interior", "PlasterPaint", "interior_cream", 1.0, tex_dir)
    coll = bpy.data.collections["03_Residential_Buildings"]

    changes = change_exterior(mats, coll)
    for k in sorted(changes):
        log(f"{k}: {changes[k]}")
    interior = build_interior(mats, coll, faces)
    log(f"interior: {interior}")
    add_preview_helpers(bpy.data.collections["22_Lighting"])

    rigs = lb.rigs_from_file()
    la.apply_rig(rigs, "warm")
    bpy.context.scene.camera = bpy.data.objects["CAM_Street_Facade"]
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    log(f"saved {out}")
    if arg("--render"):
        render(Path(arg("--render")).resolve(), rigs)
    print("HOME_DONE", json.dumps({"out": str(out), "changes": changes, "interior": interior}))


if __name__ == "__main__":
    main()
