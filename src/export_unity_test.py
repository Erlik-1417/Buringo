"""Export the hero slice of the approved Pass B scene for the first Unity URP import test.

Read-only on the .blend: test objects are added in memory and the file is never saved.

    blender --background --python-exit-code 1 --python src/export_unity_test.py -- \
        --base favela_stage1_v4_passB.blend --out export/unity_test

Writes
    <out>/Favela_HeroSlice.fbx         hero house + alley terrain/props/decals + test objects (meshes only)
    <out>/favela_unity_data.json       materials (derived from the actual node trees), expected object sizes,
                                       axis markers, sun/ambient/fog and camera data, all in Blender coordinates
Test objects (export only):
    TEST_Origin, TEST_Axis_X/Y/Z   0.1 m cubes at (0,0,0), (1,0,0), (0,1,0), (0,0,1)  -> axis mapping
    TEST_RefCube_1m                1.000 m cube                                          -> scale
    TEST_PlayerCapsule_1_8m        1.8 m tall, r = 0.3 m capsule in the alley            -> player scale / clearance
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
import lookdev_pass_a as la  # noqa: E402

HERO = "BLD_Residential_001_"
EXTRA = ["SIGN_PTBR_Aluga_se_quarto", "SIGN_PTBR_Entrada", "TERRAIN_Stage1_Pavement_Worn",
         "TERRAIN_Stage1_Concrete_Gray", "TERRAIN_Stage1_Dirt_Ground", "ALLEY_Decals_001"]
NO_COLLIDER_SUFFIX = ("_Decals", "_Interior_Cards", "_Window_Sash", "_Glass_Dark")
NO_COLLIDER_PARTS = ("_Fabric_", "Cable")  # laundry and electrical cables: visual only
CAMERAS = {
    "hero": ["CAM_Street_Facade", "CAM_Eye_Alley_East", "CAM_Hero_Detail"],
    "full": ["CAM_Street_Facade", "CAM_Eye_Alley_East", "CAM_Hero_Detail", "CAM_Eye_House2",
             "CAM_Eye_Side_Passage", "CAM_Block_Overview"],
}
FBX_NAME = {"hero": "Favela_HeroSlice.fbx", "full": "Favela_Stage1_Block.fbx", "home": "Favela_PlayerHome.fbx"}
CAMERAS["home"] = []  # the walk-test scene builds its own cameras
# home scope: moving door leaves (hinge = object origin) and the direction each swings, in Blender coordinates
DOORS = {"BLD_Residential_001_Door_Front": (0.0, 1.0, 0.0), "BLD_Residential_001_Door_East": (-1.0, 0.0, 0.0)}
VISUAL_ONLY_SUFFIX = ("_Decals", "_Window_Sash", "_Glass_Dark", "_Int_Liner", "_Interior_Cards")
VISUAL_ONLY_PARTS = ("_Fabric_", "Cable", "SIGN_", "ALLEY_Decals")
UNITY_SUN_INTENSITY = 1.6  # starting value for Unity; NOT calibrated against Blender's 3.6 W/m2


def log(msg):
    print(f"[export] {msg}")


def lin_to_srgb_hex(rgb):
    def enc(c):
        c = max(0.0, min(1.0, c))
        return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(enc(c) * 255):02X}" for c in rgb[:3])


def material_spec(mat):
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    spec = {"name": mat.name, "surface": "opaque", "baseMap": "", "normalMap": "", "maskMap": "",
            "colorHex": "#FFFFFF", "tiling": [1.0, 1.0], "smoothness": 0.5, "metallic": 0.0, "alpha": 1.0}
    images = {n.image.name: n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image}
    for name in images:
        if name.endswith("_BaseColor.png"):
            spec["baseMap"] = name
        elif name.endswith("_Normal.png"):
            spec["normalMap"] = name
        elif name.endswith("_Mask.png"):
            spec["maskMap"] = name
    mapping = next((n for n in nt.nodes if n.type == "MAPPING"), None)
    if mapping is not None:
        s = mapping.inputs["Scale"].default_value
        spec["tiling"] = [round(s[0], 5), round(s[1], 5)]
    tint = next((n for n in nt.nodes if n.type == "VECT_MATH" and n.operation == "MULTIPLY"), None)
    if tint is not None:
        spec["colorHex"] = lin_to_srgb_hex(tint.inputs[1].default_value)
    elif not bsdf.inputs["Base Color"].is_linked:
        spec["colorHex"] = lin_to_srgb_hex(bsdf.inputs["Base Color"].default_value)
    if not spec["maskMap"]:
        spec["smoothness"] = round(1.0 - bsdf.inputs["Roughness"].default_value, 3)
        spec["metallic"] = round(bsdf.inputs["Metallic"].default_value, 3)
    alpha_in = bsdf.inputs["Alpha"]
    if alpha_in.is_linked:
        src = alpha_in.links[0].from_node
        spec["surface"] = "cutout" if src.type == "MATH" else "transparent"
    elif alpha_in.default_value < 0.999:
        spec["surface"] = "transparent"
        spec["alpha"] = round(alpha_in.default_value, 3)
    return spec


def world_bbox(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return [round(hi[i] - lo[i], 5) for i in range(3)], [round((hi[i] + lo[i]) / 2, 5) for i in range(3)]


def add_test_cube(name, center, size, mat, coll):
    me = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size + center[0], v.co.y * size + center[1], v.co.z * size + center[2]))
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name="UVMap")
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    return obj


def add_capsule(name, base, height, radius, mat, coll):
    me = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=radius)
    for v in bm.verts:
        z = v.co.z + radius + (height - 2 * radius if v.co.z > 1e-6 else 0.0)
        v.co = Vector((v.co.x + base[0], v.co.y + base[1], z + base[2]))
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name="UVMap")
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    return obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    base = Path(argv[argv.index("--base") + 1] if "--base" in argv else "favela_stage1_v4_passB.blend").resolve()
    out = Path(argv[argv.index("--out") + 1] if "--out" in argv else "export/unity_test").resolve()
    scope = argv[argv.index("--scope") + 1] if "--scope" in argv else "full"
    assert scope in FBX_NAME, f"--scope must be one of {list(FBX_NAME)}"
    if "--fbx-name" in argv:   # versioned FBX name (e.g. Favela_PlayerHome_v6.fbx) so earlier Unity models are never overwritten
        FBX_NAME[scope] = argv[argv.index("--fbx-name") + 1]
    assert base.is_file(), f"base not found: {base}"
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(base))
    log(f"opened {base} (will NOT be saved)")

    if scope == "home":  # player home (shell + interior + doors) and the ground it stands on; no neighbours
        scene_objs = [o for o in bpy.data.objects if o.type == "MESH" and
                      (o.name.startswith(HERO) or o.name.startswith("TERRAIN_Stage1_") or o.name == "SIGN_PTBR_Entrada")]
    elif scope == "hero":
        scene_objs = [o for o in bpy.data.objects if o.type == "MESH" and
                      (o.name.startswith(HERO) or o.name in EXTRA or o.name.startswith("PROP_Street_"))]
    else:  # whole approved 15 x 15 m block; Blender-only preview helpers (FX_*) are never exported
        scene_objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("FX_")]
    log(f"scope={scope}: {len(scene_objs)} scene objects")
    # objects intentionally removed in later versions (e.g. the 'Aluga-se quarto' sign in v5) are skipped; terrain must exist
    missing = [n for n in EXTRA if n not in bpy.data.objects]
    assert not [n for n in missing if n.startswith("TERRAIN_")], f"missing export objects: {missing}"
    if missing:
        log(f"skipping objects absent from this file: {missing}")

    test_coll = bpy.data.collections.new("23_Export_TestObjects")
    bpy.context.scene.collection.children.link(test_coll)
    probe_mat = bpy.data.materials["M_Plastic_OffWhite"]
    markers = {"TEST_Origin": (0, 0, 0), "TEST_Axis_X": (1, 0, 0), "TEST_Axis_Y": (0, 1, 0), "TEST_Axis_Z": (0, 0, 1)}
    tests = [add_test_cube(n, c, 0.1, probe_mat, test_coll) for n, c in markers.items()]
    capsule_base = (5.0, 2.6, 0.03)
    if scope != "home":
        tests.append(add_test_cube("TEST_RefCube_1m", (1.0, 12.5, 0.5), 1.0, probe_mat, test_coll))
        tests.append(add_capsule("TEST_PlayerCapsule_1_8m", capsule_base, 1.8, 0.3, probe_mat, test_coll))
    export_objs = scene_objs + tests

    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in export_objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = export_objs[0]
    fbx = out / FBX_NAME[scope]
    for stale in out.glob("*.fbx"):  # one FBX per export folder, so Unity never imports an old slice
        if stale != fbx:
            stale.unlink()
    bpy.ops.export_scene.fbx(
        filepath=str(fbx), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=True,
        mesh_smooth_type="FACE", use_mesh_modifiers=True, use_custom_props=False,
        path_mode="STRIP", embed_textures=False, add_leaf_bones=False, bake_anim=False)
    assert fbx.is_file(), "FBX export failed"
    log(f"exported {len(export_objs)} objects -> {fbx} ({fbx.stat().st_size} bytes)")

    mats = sorted({m.name for o in export_objs for m in o.data.materials if m})
    objects = []
    for o in export_objs:
        dims, center = world_bbox(o)
        collider = (not o.name.startswith(("SIGN_", "TEST_Axis", "TEST_Origin", "TEST_PlayerCapsule", "ALLEY_Decals"))
                    and not o.name.endswith(NO_COLLIDER_SUFFIX)
                    and not any(p in o.name for p in NO_COLLIDER_PARTS))
        role = ("door" if o.name in DOORS else
                "visual" if (o.name.startswith(("TEST_Axis", "TEST_Origin")) or o.name.endswith(VISUAL_ONLY_SUFFIX)
                             or any(x in o.name for x in VISUAL_ONLY_PARTS)) else "static")
        door = ({"hinge": [round(v, 5) for v in o.matrix_world.translation], "swing": list(DOORS[o.name])}
                if role == "door" else None)
        objects.append({"name": o.name, "role": role, "door": door, "dims": dims, "center": center, "collider": collider,
                        "polygons": len(o.data.polygons),
                        "materials": [m.name for m in o.data.materials if m]})

    rig = la.RIGS["warm"]
    sun = bpy.data.objects["SUN_Warm"]
    sun_dir = sun.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    cams = []
    for name in CAMERAS[scope]:
        cam = bpy.data.objects[name]
        q = cam.matrix_world.to_quaternion()
        cams.append({"name": name, "loc": list(cam.matrix_world.translation),
                     "forward": list(q @ Vector((0, 0, -1))), "up": list(q @ Vector((0, 1, 0))),
                     "lens": cam.data.lens, "sensor": cam.data.sensor_width})
    textures = sorted(p.name for p in (base.parent / "textures").glob("T_*.png"))
    data = {
        "fbx": fbx.name, "source_blend": base.name, "scope": scope,
        "materials": [material_spec(bpy.data.materials[n]) for n in mats],
        "objects": objects,
        "markers": [{"name": n, "loc": list(c)} for n, c in markers.items()],
        "capsule": {"base": list(capsule_base), "height": 1.8, "radius": 0.3},
        "sunDir": [round(v, 6) for v in sun_dir], "sunTempK": rig["sun_temp"], "sunIntensity": UNITY_SUN_INTENSITY,
        "ambientSky": rig["sky"], "ambientEquator": rig["equator"], "ambientGround": rig["ground"],
        "ambientScale": rig["ambient"], "fogColor": rig["haze_color"], "fogDensity": rig["haze_density"],
        "cameras": cams, "textures": textures,
    }
    (out / "favela_unity_data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    log(f"data: {len(mats)} materials, {len(objects)} objects, {len(cams)} cameras, {len(textures)} textures")
    print("EXPORT_DONE", json.dumps({"fbx": str(fbx), "objects": len(export_objs), "materials": len(mats),
                                     "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in export_objs)}))


if __name__ == "__main__":
    main()
