"""Composition orchestration. Follows build_composition_test_v2.main() step by step (same order of object creation):
authoritative V10.1 block -> v3 layout objects -> materials -> units -> figures -> measured heights -> cables ->
checks -> render setup + cameras -> save (new file only) -> report -> EEVEE renders -> protected-vs-new map."""
import hashlib
import json
import math
from pathlib import Path

from .core import K, MB, L, H, COMP, AUTH_HOME, AUTH_MD5, V3_FILE, V3_OBJECTS
from .materials import make_materials
from .unit import build_unit
from .site import to_world, unit_ffl, obj_sig, world_rect
from .services import v3_poles, cable
from . import checks
from .render import setup_render, make_cameras, comparison_render

PROTECTED_NAME_PREFIXES = ("favela_stage1", "favela_neighborhood_60x60", "favela_neighborhood_composition_test_")


def load_protected_core(bpy, report):
    """Open the authoritative V10.1 file (checksum verified), move the block as Stage A v3 did, append v3 layout objects."""
    assert hashlib.md5(AUTH_HOME.read_bytes()).hexdigest() == AUTH_MD5, "authoritative V10.1 home file checksum mismatch"
    bpy.ops.wm.open_mainfile(filepath=str(AUTH_HOME))
    sc = bpy.context.scene
    src = {ob.name: obj_sig(ob) for ob in bpy.data.objects}
    src_mesh_names = [n for n, s in src.items() if s["type"] == "MESH"]
    blk_coll = bpy.data.collections.new("PROTECTED_Stage1_Block_Root")
    sc.collection.children.link(blk_coll)
    root = bpy.data.objects.new("BLOCK_Existing_Root", None)
    root.empty_display_type = "ARROWS"
    root.location = L.BLOCK_OFFSET
    root["note"] = "Approved V10.1 home + houses 2-4, moved as in Stage A v3; mesh data untouched."
    blk_coll.objects.link(root)
    for ob in list(bpy.data.objects):
        if ob is root or ob.type == "CAMERA" or ob.name.startswith(("SUN_", "FX_Haze")):
            continue
        if ob.parent is None:
            ob.parent = root
    for ob in bpy.data.objects:
        if ob.name.startswith(("FX_Haze", "FX_HomeBulb")) or ob.type == "LIGHT":
            ob.hide_render = True
    lay = bpy.data.collections.new("PROTECTED_StageA_v3_Layout")
    sc.collection.children.link(lay)
    with bpy.data.libraries.load(str(V3_FILE), link=False) as (dsrc, ddst):
        missing = [n for n in V3_OBJECTS if n not in dsrc.objects]
        ddst.objects = [n for n in V3_OBJECTS if n in dsrc.objects]
    assert not missing, missing
    v3objs = []
    for ob in ddst.objects:
        lay.objects.link(ob)
        v3objs.append(ob.name)
    report["v3_layout_objects"] = {n: obj_sig(bpy.data.objects[n]) for n in v3objs}
    return root, lay, src, src_mesh_names


def place_units(bpy, units, lib, newc, report):
    footprints, infos, roots = {}, {}, {}
    for u in units:
        ffl = unit_ffl(u)
        gz = lambda x, y, u=u, ffl=ffl: L.ground_z(*to_world(u, x, y)) - ffl  # noqa: E731
        c, info = build_unit(u, gz)
        cc = bpy.data.collections.new(f"NEW_{u['id']}")
        newc.children.link(cc)
        r = bpy.data.objects.new(f"NEW_{u['id']}_Root", None)
        r.location = (u["origin"][0], u["origin"][1], ffl)
        r.rotation_euler = (0, 0, math.radians(u["theta"]))
        cc.objects.link(r)
        for comp in COMP:
            ob = c[comp].to_object(f"NEW_{u['id']}_{comp}", cc, lib)
            if ob:
                ob.parent = r
                ob.location = (0, 0, 0)
        if u.get("sign"):
            sg = u["sign"]
            cu = bpy.data.curves.new(f"SIGN_{u['id']}", "FONT")
            cu.body = sg["text"]
            cu.size = 0.26
            cu.extrude = 0.01
            to = bpy.data.objects.new(f"NEW_{u['id']}_Sign_PTBR", cu)
            to.data.materials.append(lib["Sign_Text"])
            cc.objects.link(to)
            to.parent = r
            to.location = (sg["x"] + 0.08, -0.09, sg["z"] + 0.07)
            to.rotation_euler = (math.radians(90), 0, 0)
        top = len(u["floors"]) * H
        infos[u["id"]], roots[u["id"]] = info, r
        footprints[u["id"]] = world_rect(u, (0, 0, u["W"], u["D"]))
        report["units"][u["id"]] = dict(label=u["label"], logic=u["logic"], family=u.get("family"), use=u.get("use", "home"),
                                         width_m=u["W"], depth_m=u["D"], storeys=len(u["floors"]),
                                         ground_floor_m2=round(u["W"] * u["D"], 1),
                                         gross_floor_m2=round(sum((r_[2] - r_[0]) * (r_[3] - r_[1]) for r_ in info["rects"]), 1),
                                         ffl_world_m=ffl, roof_top_m=round(top, 2),
                                         party_sides=list(u["party"]), floor_rects=info["rects"], ext_stair=info.get("ext_stair"),
                                         door_steps=info["door_steps"], openings=len(info["openings"]),
                                         ext_stair_world=world_rect(u, info["ext_stair_strip"]) if "ext_stair_strip" in info else None)
    return footprints, infos, roots


def place_figures(bpy, figures, figc, lib, report):
    """figures: [(name, x, y, z_rule, rot_deg)]; z_rule None -> v3 ground, ("abs", z), ("unit_level", uid, level)."""
    for name, x, y, zr, rot in figures:
        mb = MB()
        K.human(mb, 0, 0)
        z = L.ground_z(x, y)
        if zr and zr[0] == "abs":
            z = zr[1]
        elif zr and zr[0] == "unit_level":
            z = report["units"][zr[1]]["ffl_world_m"] + zr[2] * H
        o = mb.to_object(name, figc, lib, origin=(x, y, z))
        o.rotation_euler = (0, 0, math.radians(rot))


def measure_heights(bpy, units, infos, report):
    from mathutils import Vector
    bpy.context.view_layer.update()
    for u in units:
        cc = bpy.data.collections[f"NEW_{u['id']}"]
        zmax = max((ob.matrix_world @ Vector(cn)).z for ob in cc.objects if ob.type in ("MESH", "FONT") for cn in ob.bound_box)
        rep = report["units"][u["id"]]
        rep["measured_max_height_above_ffl_m"] = round(zmax - rep["ffl_world_m"], 2)
        if "tank_tower_local" in infos[u["id"]]:
            rep["tank_tower_world"] = [round(v, 2) for v in to_world(u, *infos[u["id"]]["tank_tower_local"])]


def route_cables(bpy, units, infos, footprints, newc, lib, report, area):
    """Pole-to-pole along the v3 poles near the area, then pole (or an already fed house) to each meter bracket,
    choosing the nearest source whose catenary clears every roof."""
    cab = bpy.data.collections.new("NEW_Service_Cables")
    newc.children.link(cab)
    poles = [p_ for p_ in v3_poles() if area[0] - 6 <= p_[1] <= area[2] + 6 and area[1] - 6 <= p_[2] <= area[3] + 6]
    util = bpy.data.objects["UTIL_District_Poles"]
    uv = [util.matrix_world @ v.co for v in util.data.vertices]
    found = sum(1 for _, px, py, _z in poles if any(abs(v.x - px) < 0.15 and abs(v.y - py) < 0.15 for v in uv))
    report["v3_poles_reproduced"] = dict(in_area=len(poles), matched_to_v3_mesh=found)
    ncab = 0
    for sid in ("P", "S1"):
        seq = [p_ for p_ in poles if p_[0] == sid]
        for a, b in zip(seq, seq[1:]):
            if math.dist(a[1:3], b[1:3]) < 20:
                cable(bpy, cab, f"CABLE_Pole_{sid}_{ncab}", (a[1], a[2], a[3]), (b[1], b[2], b[3]), lib["Cable"])
                ncab += 1
    obst = []
    for u in units:
        rep = report["units"][u["id"]]
        obst.append((u["id"], footprints[u["id"]], rep["ffl_world_m"] + rep["measured_max_height_above_ffl_m"]))
    for hid, e in L.EXISTING.items():
        x0, y0, x1, y1 = e["rect"]
        obst.append((hid, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], L.BLOCK_OFFSET[2] + 10.0))
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    obst.append(("M1", [(mx0, my0), (mx1, my0), (mx1, my1), (mx0, my1)], 5.0))

    def clear(a, b, own):
        d = math.dist(a[:2], b[:2])
        sag = 0.25 + 0.025 * d
        for i in range(1, 40):
            t = i / 40
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            z = a[2] + (b[2] - a[2]) * t - 4 * sag * t * (1 - t)
            for oid, poly, ztop in obst:
                if oid == own and math.dist((x, y), b[:2]) < 0.6:
                    continue
                if L.pip(x, y, poly) and z < ztop + 0.3:
                    return False
        return True
    brackets = {}
    for u in units:
        info = infos[u["id"]]
        if "bracket_local" in info:
            bx, by = to_world(u, info["bracket_local"][0], info["bracket_local"][1])
            brackets[u["id"]] = (bx, by, report["units"][u["id"]]["ffl_world_m"] + info["bracket_local"][2])
    order = sorted(brackets, key=lambda k: min(math.dist(p_[1:3], brackets[k][:2]) for p_ in poles))
    fed = {}
    for uid in order:
        b = brackets[uid]
        cands = [("pole " + p_[0], (p_[1], p_[2], p_[3] - 0.25)) for p_ in poles] + [("house " + k, brackets[k]) for k in fed]
        cands.sort(key=lambda c_: math.dist(c_[1][:2], b[:2]))
        for src_name, a in cands:
            if math.dist(a[:2], b[:2]) < 22 and clear(a, b, uid):
                cable(bpy, cab, f"CABLE_{uid}_Service", a, b, lib["Cable"])
                fed[uid] = src_name
                ncab += 1
                break
        report["units"][uid]["service_cable"] = fed.get(uid, "none (no clear route)")
    report["service_cables"] = ncab


def build(bpy, data, out, render_dir=None, only=None, overwrite=False, version="favela_res"):
    out = Path(out).resolve()
    if out.exists() and not overwrite:
        raise SystemExit(f"refusing to overwrite existing {out}")
    if out.resolve() in (AUTH_HOME.resolve(), V3_FILE.resolve()) or out.name.startswith(PROTECTED_NAME_PREFIXES):
        raise SystemExit("refusing to write to an approved, historical or composition-test file name")
    report = dict(version=version, data=data.__name__, source_home=str(AUTH_HOME), source_home_md5=AUTH_MD5, source_layout=str(V3_FILE),
                  test_area_xy=data.TEST_AREA, units={}, checks=[])
    root, lay, src, src_mesh_names = load_protected_core(bpy, report)
    sc = bpy.context.scene
    lib = make_materials(bpy)
    newc = bpy.data.collections.new(data.NEW_COLLECTION)
    sc.collection.children.link(newc)
    figc = bpy.data.collections.new("REF_Human_Scale_175")
    sc.collection.children.link(figc)
    footprints, infos, roots = place_units(bpy, data.UNITS, lib, newc, report)
    place_figures(bpy, data.FIGURES, figc, lib, report)
    measure_heights(bpy, data.UNITS, infos, report)
    route_cables(bpy, data.UNITS, infos, footprints, newc, lib, report, data.TEST_AREA)
    bpy.context.view_layer.update()
    checks.protected_block(bpy, root, src, src_mesh_names, report)
    checks.site_and_units(data.UNITS, footprints, report, data.TEST_AREA)
    report["passed"] = all(c_["ok"] for c_ in report["checks"])
    cl = setup_render(bpy)
    shots = make_cameras(bpy, cl, data.CAMERAS, report)
    sc.render.film_transparent = False
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    out.with_suffix(".report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print("SAVED", out, "passed", report["passed"])
    if render_dir:
        rd = Path(render_dir).resolve()
        rd.mkdir(parents=True, exist_ok=True)
        for co, fname in shots:
            if only and only not in fname:
                continue
            sc.camera = co
            sc.render.filepath = str(rd / fname)
            bpy.ops.render.render(write_still=True)
            print("RENDER", fname)
        if not only or "06" in only:
            comparison_render(bpy, rd, root, lay, newc, figc, data.COMPARE_CAMERA, data.COMPARE_FILE)
    if not report["passed"]:
        print("FAILED CHECKS", [c_ for c_ in report["checks"] if not c_["ok"]])
    return report
