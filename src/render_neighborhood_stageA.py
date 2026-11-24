"""Renders the Stage A previews from the REAL Blender scene (EEVEE).

    blender -b favela_neighborhood_60x60_stageA_v1.blend --python-exit-code 1 --python src/render_neighborhood_stageA.py -- \
        --out previews/neighborhood_stageA [--only A1_Aerial,TopDown]
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import importlib  # noqa: E402


def arg(flag, default=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return argv[argv.index(flag) + 1] if flag in argv else default


# --layout v2 selects neighborhood_layout_v2 (camera definitions); default keeps the v1 behaviour
L = importlib.import_module({"v2": "neighborhood_layout_v2", "v3": "neighborhood_layout_v3", "v4": "neighborhood_layout_v4", "v5": "neighborhood_layout_v5", "v6": "neighborhood_layout_v6"}.get(arg("--layout"), "neighborhood_layout"))
PREFIX = arg("--prefix", "stageA")


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def get_cam(name, loc, target, lens, ortho=None):
    cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, cd)
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.1, 400
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    else:
        cd.type = "PERSP"
    look_at(ob, target)
    return ob


def setup(scene, rig):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    ee = scene.eevee
    ee.taa_render_samples = 48
    ee.use_shadows = True
    ee.use_raytracing = False
    ee.use_fast_gi = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    for s in ("SUN_Warm", "SUN_Neutral"):
        o = bpy.data.objects[s]
        o.hide_render = (s != f"SUN_{rig.capitalize()}")
    scene.world = bpy.data.worlds[f"WORLD_{rig.capitalize()}"]
    for o in bpy.data.objects:
        if o.name.startswith("FX_"):
            o.hide_render = True


def shadows(on):
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.use_shadow = on


def set_coll(name, hide_render):
    for c in bpy.data.collections:
        if c.name == name:
            c.hide_render = hide_render
            c.hide_viewport = hide_render


def outlines(scene, on):
    """Freestyle outlines (top view only) so that building footprints separate from the paving."""
    scene.render.use_freestyle = on
    vl = bpy.context.view_layer
    vl.use_freestyle = on
    if not on:
        return
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("outline")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_by_visibility = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("outline")
    ls.linestyle.thickness = 1.6
    ls.linestyle.color = (0.05, 0.05, 0.05)
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 1.2


def render(scene, cam, path, res):
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f"[render] {path}")


def main():
    out = Path(arg("--out", str(ROOT / "previews" / "neighborhood_stageA"))).resolve()
    out.mkdir(parents=True, exist_ok=True)
    only = set((arg("--only") or "").split(",")) - {""}
    scene = bpy.context.scene
    res = (1600, 900)
    jobs = []
    for name, (loc, tgt, lens) in L.CAMERAS.items():
        jobs.append((name, get_cam("CAM_" + name, loc, tgt, lens), "warm", res, False))
    jobs.append(("TopDown", get_cam("CAM_TopDown", (30, 30, 150), (30, 30, 0), 50, ortho=68.0), "neutral", (1800, 1800), True))
    for name, cam, rig, r, top in jobs:
        if only and name not in only:
            continue
        setup(scene, rig)
        shadows(not top)
        outlines(scene, top)
        set_coll("D60_11_Planning_Labels_TopViewOnly", not top)
        set_coll("D60_10_Future_Expansion_Markers", False)
        render(scene, cam, out / f"{PREFIX}_{name}.png", r)


if __name__ == "__main__":
    main()
