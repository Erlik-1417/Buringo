"""Pass A look development: hero house (BLD_Residential_001) + its alley, stylized-realism benchmark.

Non-destructive: opens the pass-3 baseline, applies Pass A in memory and saves a NEW versioned file.
The baseline is never written. Houses 2-4 keep their pass-3 materials and geometry.

    blender --background --python-exit-code 1 --python src/lookdev_pass_a.py -- \
        --base favela_stage1.blend --out favela_stage1_v3_passA.blend --textures textures \
        [--render previews/passA] [--rigs warm,neutral] [--force]

What it does
  1. URP-ready materials (M_*): image textures through UV (BaseColor sRGB, Normal, Mask R=metal G=AO A=smooth),
     a small palette applied as Base Color tint. No procedural noise, no vertex colours.
  2. Window fix: the pass-3 'Interior_Dark' panel sat 14 cm OUTSIDE the wall (dress_opening used mid + o*0.25),
     covering glass and bars. For the hero house it is replaced by recessed room boxes + curtain cards;
     glass becomes non-metallic and semi-transparent; sashes/mullions are added.
  3. Localized weathering as decal quads (one atlas, one material): ground grime, sill runoff, slab drips,
     peeled paint, damp, cracks, rust streaks, floor dirt at wall bases.
  4. Two light rigs, reproducible in URP: directional sun + Gradient ambient (sky/equator/ground) + fog-like haze.
  5. Writes textures/material_manifest_passA.json with the Unity URP/Lit settings per material.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SEED = 20261115
HERO = "BLD_Residential_001"
WALL_T = 0.22  # must match src/build_stage1.py

# ---------------------------------------------------------------- palette (sRGB hex; Unity colour pickers use sRGB)
PALETTE = {
    "turquoise_faded": "#7DB3AA",
    "offwhite_aged": "#E6DFCF",
    "frame_offwhite": "#E2DACA",
    "steel_blue": "#5D7F96",
    "plastic_offwhite": "#D9D5CA",
    "white": "#FFFFFF",
}

# texture set name, tile size in metres (u, v): Unity tiling = 1 / tile
TEX_TILE = {
    "BrickCeramic": (1.22, 1.23),
    "PlasterPaint": (2.0, 2.0),
    "ConcreteCast": (2.0, 2.0),
    "ConcreteGround": (3.0, 3.0),
    "DirtGround": (2.0, 2.0),
    "MetalPainted": (1.0, 1.0),
    "MetalRust": (0.5, 0.5),
    "MetalGalvanized": (1.0, 1.0),
    "WoodWeathered": (1.0, 1.0),
}

# material name: (texture set, tint key, normal strength)
TEXTURED = {
    "M_Brick_Ceramic": ("BrickCeramic", "white", 1.0),
    "M_Paint_Turquoise": ("PlasterPaint", "turquoise_faded", 1.0),
    "M_Paint_OffWhite": ("PlasterPaint", "offwhite_aged", 1.0),
    "M_Concrete_Cast": ("ConcreteCast", "white", 1.0),
    "M_Concrete_Ground": ("ConcreteGround", "white", 1.0),
    "M_Dirt_Ground": ("DirtGround", "white", 1.0),
    "M_Metal_Painted_Blue": ("MetalPainted", "steel_blue", 1.0),
    "M_Metal_Painted_Frame": ("MetalPainted", "frame_offwhite", 1.0),
    "M_Metal_Rust": ("MetalRust", "white", 1.0),
    "M_Metal_Galvanized": ("MetalGalvanized", "white", 1.0),
    "M_Wood_Weathered": ("WoodWeathered", "white", 1.0),
}

# old pass-3 material -> new material, applied ONLY to the objects listed in SCOPE
REMAP = {
    "Brick_Red": "M_Brick_Ceramic",
    "Concrete_Gray": "M_Concrete_Cast",
    "Corrugated_Metal": "M_Metal_Galvanized",
    "Galvanized_Steel": "M_Metal_Galvanized",
    "Glass_Dark": "M_Glass_Window",
    "Paint_Turquoise": "M_Paint_Turquoise",
    "Plaster_Old_White": "M_Paint_OffWhite",
    "Plastic_White": "M_Plastic_OffWhite",
    "Rust_Metal": "M_Metal_Rust",
    "Sign_Board_Blue": "M_Metal_Painted_Blue",
    "Steel_Door_Blue": "M_Metal_Painted_Blue",
    "Wood_Weathered": "M_Metal_Painted_Frame",  # hero 'wood' = window jambs only -> painted steel frames
    "Pavement_Worn": "M_Concrete_Ground",
    "Dirt_Ground": "M_Dirt_Ground",
}
ALLEY_REMAP = dict(REMAP, Wood_Weathered="M_Wood_Weathered")  # alley crates stay wood

SCOPE_HERO_PREFIX = HERO + "_"
SCOPE_ALLEY = ["TERRAIN_Stage1_Pavement_Worn", "TERRAIN_Stage1_Concrete_Gray", "TERRAIN_Stage1_Dirt_Ground",
               "PROP_Street_Concrete_Gray", "PROP_Street_Rust_Metal", "PROP_Street_Wood_Weathered",
               "PROP_Street_Plastic_White", "PROP_Street_Brick_Red"]

# Hero openings, copied from build_hero_house() in src/build_stage1.py (pass 3).
# (axis, c, o, kind, ua, ub, za, zb): axis 'y' -> wall plane y=c, u runs along x; 'x' -> plane x=c, u along y.
HERO_OPENINGS = [
    ("y", 3.6, -1, "door", 3.0, 3.9, 0.0, 2.25), ("y", 3.6, -1, "win", 4.5, 5.5, 1.0, 2.1),
    ("y", 3.6, -1, "win", 6.6, 7.0, 2.2, 2.55), ("y", 10.0, 1, "win", 3.0, 3.6, 1.2, 1.9),
    ("x", 2.0, -1, "win", 7.0, 7.4, 1.5, 1.9),
    ("y", 3.6, -1, "win", 2.5, 3.5, 3.9, 4.9), ("y", 3.6, -1, "win", 5.4, 6.5, 3.1, 4.9),
    ("y", 10.0, 1, "win", 6.0, 6.6, 4.0, 4.7), ("x", 2.0, -1, "win", 7.0, 8.0, 3.9, 4.9),
    ("x", 8.0, 1, "door", 5.1, 5.9, 3.1, 4.9), ("x", 8.0, 1, "win", 8.4, 9.4, 3.9, 4.9),
    ("y", 3.6, -1, "win", 5.8, 6.8, 6.7, 7.7), ("y", 10.0, 1, "win", 6.6, 7.4, 6.7, 7.7),
    ("x", 8.0, 1, "win", 7.6, 8.6, 6.7, 7.7),
]
# storeys: (z floor, z ceiling, x range, y range) of the hero shell
STOREYS = [(0.0, 2.9, (2.0, 8.0), (3.6, 10.0)), (3.1, 5.9, (2.0, 8.0), (3.6, 10.0)),
           (6.1, 8.6, (5.0, 8.0), (3.6, 10.0))]

RENDER_CAMERAS = ["CAM_Street_Facade", "CAM_Eye_Alley_East", "CAM_Eye_Alley_West", "CAM_Eye_Alley_Long",
                  "CAM_Elevated_3Q", "CAM_Hero_Detail"]

# Light rigs. sun_rot: Euler XYZ in degrees (X = 90 - elevation). Ambient = Unity 'Gradient' environment lighting.
RIGS = {
    "warm": dict(sun_temp=4300.0, sun_energy=3.6, sun_angle=2.0, sun_rot=(65.0, 0.0, -55.0),
                 sky="#6F8FB8", equator="#B8AEA8", ground="#8A7E70", ambient=0.85, camera_sky=1.25,
                 haze_density=0.006, haze_color="#E9D3B6"),
    "neutral": dict(sun_temp=5800.0, sun_energy=3.4, sun_angle=2.0, sun_rot=(38.0, 0.0, -35.0),
                    sky="#8FA6C2", equator="#C2C2BF", ground="#7A746C", ambient=0.9, camera_sky=1.2,
                    haze_density=0.0, haze_color="#DADADA"),
}


# ---------------------------------------------------------------- utilities

def log(msg):
    print(f"[passA] {msg}")


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, alpha=None):
    h = h.lstrip("#")
    rgb = tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))
    return rgb + ((alpha,) if alpha is not None else ())


def load_image(path, noncolor=False, packed_alpha=False):
    assert path.is_file(), f"missing texture {path}; run src/gen_textures_passA.py first"
    img = bpy.data.images.load(str(path.resolve()), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
    if packed_alpha:
        img.alpha_mode = "CHANNEL_PACKED"
    return img


# ---------------------------------------------------------------- materials

MANIFEST = {}


def new_material(name):
    assert name not in bpy.data.materials, f"material {name} already exists in the base file"
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def make_textured(name, tex, tint_key, normal_strength, tex_dir):
    mat, nt, bsdf = new_material(name)
    tu, tv = TEX_TILE[tex]
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0 / tu, 1.0 / tv, 1.0)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])

    def img_node(suffix, noncolor, packed=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = load_image(tex_dir / f"T_{tex}_{suffix}.png", noncolor, packed)
        nt.links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        return n

    base, mask, nrm = img_node("BaseColor", False), img_node("Mask", True, True), img_node("Normal", True)
    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = hex_lin(PALETTE[tint_key])
    nt.links.new(base.outputs["Color"], tint.inputs[0])
    nt.links.new(tint.outputs["Vector"], bsdf.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(mask.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    rough = nt.nodes.new("ShaderNodeMath")
    rough.operation = "SUBTRACT"
    rough.inputs[0].default_value = 1.0
    nt.links.new(mask.outputs["Alpha"], rough.inputs[1])
    nt.links.new(rough.outputs["Value"], bsdf.inputs["Roughness"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = normal_strength
    nt.links.new(nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    MANIFEST[name] = {
        "shader": "Universal Render Pipeline/Lit", "surface": "Opaque",
        "base_map": f"T_{tex}_BaseColor.png (sRGB)", "base_color_hex": PALETTE[tint_key],
        "normal_map": f"T_{tex}_Normal.png (Normal map, OpenGL)",
        "metallic_map": f"T_{tex}_Mask.png (linear; R metallic, A smoothness; Source = Metallic Alpha)",
        "occlusion_map": f"T_{tex}_Mask.png (linear; G read as occlusion)",
        "tiling": [round(1.0 / tu, 4), round(1.0 / tv, 4)], "uv": "UVMap, 1 UV unit = 1 m (box projected)",
    }
    return mat


def make_flat(name, hex_color, rough, metal=0.0, alpha=None):
    mat, nt, bsdf = new_material(name)
    bsdf.inputs["Base Color"].default_value = hex_lin(hex_color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    surface = "Opaque"
    if alpha is not None:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "BLENDED"
        surface = f"Transparent (alpha {alpha})"
    MANIFEST[name] = {"shader": "Universal Render Pipeline/Lit", "surface": surface,
                      "base_color_hex": hex_color, "smoothness": round(1.0 - rough, 2), "metallic": metal}
    return mat


def make_atlas(name, file_name, tex_dir, clip, rough):
    mat, nt, bsdf = new_material(name)
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = load_image(tex_dir / file_name)
    img.interpolation = "Linear"
    nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if clip:
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.5
        nt.links.new(img.outputs["Alpha"], gt.inputs[0])
        nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
        mat.surface_render_method = "DITHERED"
        surface = "Opaque + Alpha Clipping 0.5"
    else:
        nt.links.new(img.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.surface_render_method = "BLENDED"
        surface = "Transparent, Alpha blend (or URP Decal Projector with Decal renderer feature)"
    MANIFEST[name] = {"shader": "Universal Render Pipeline/Lit", "surface": surface,
                      "base_map": f"{file_name} (sRGB, alpha = transparency)", "smoothness": round(1.0 - rough, 2)}
    return mat


def build_materials(tex_dir):
    mats = {}
    for name, (tex, tint, ns) in TEXTURED.items():
        mats[name] = make_textured(name, tex, tint, ns, tex_dir)
    mats["M_Plastic_OffWhite"] = make_flat("M_Plastic_OffWhite", PALETTE["plastic_offwhite"], 0.5)
    mats["M_Glass_Window"] = make_flat("M_Glass_Window", "#26302F", 0.06, 0.0, alpha=0.35)
    mats["M_Interior_Atlas"] = make_atlas("M_Interior_Atlas", "T_InteriorAtlas_BaseColor.png", tex_dir, True, 0.9)
    mats["M_Decal_Atlas"] = make_atlas("M_Decal_Atlas", "T_DecalAtlas_BaseColor.png", tex_dir, False, 0.9)
    return mats


def remap_materials(mats):
    changed = []
    targets = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(SCOPE_HERO_PREFIX)]
    targets += [bpy.data.objects[n] for n in SCOPE_ALLEY]
    for obj in targets:
        table = REMAP if obj.name.startswith(SCOPE_HERO_PREFIX) else ALLEY_REMAP
        for i, mat in enumerate(obj.data.materials):
            old = mat.name if mat else None
            if old in table:
                obj.data.materials[i] = mats[table[old]]
                changed.append((obj.name, old, table[old]))
    return changed


# ---------------------------------------------------------------- simple quad-mesh builder

class QuadMesh:
    def __init__(self):
        self.verts, self.faces, self.uvs = [], [], []

    def quad(self, pts, uvs, facing):
        pts = [Vector(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[3] - pts[0])
        if n.dot(Vector(facing)) < 0:
            pts, uvs = pts[::-1], uvs[::-1]
        i = len(self.verts)
        self.verts += [tuple(p) for p in pts]
        self.faces.append((i, i + 1, i + 2, i + 3))
        self.uvs.append(list(uvs))

    def box(self, center, size):
        """Axis-aligned box with world-space box-projected UVs (1 UV = 1 m), like build_stage1.uv_box_project."""
        cx, cy, cz = center
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        x0, x1, y0, y1, z0, z1 = cx - hx, cx + hx, cy - hy, cy + hy, cz - hz, cz + hz
        faces = [
            ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), "xz"),
            ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), "xz"),
            ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0), "yz"),
            ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), "yz"),
            ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1), "xy"),
            ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), "xy"),
        ]
        for pts, facing, plane in faces:
            idx = {"x": 0, "y": 1, "z": 2}
            uvs = [(p[idx[plane[0]]], p[idx[plane[1]]]) for p in pts]
            self.quad(pts, uvs, facing)

    def build(self, name, collection, material, cast_shadow=True):
        assert self.faces, f"{name}: no faces"
        assert name not in bpy.data.objects, f"{name} already exists"
        mesh = bpy.data.meshes.new(name + "_mesh")
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="UVMap")
        for f_i, poly in enumerate(mesh.polygons):
            for k, li in enumerate(poly.loop_indices):
                layer.data[li].uv = self.uvs[f_i][k]
        mesh.validate()
        mesh.materials.append(material)
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.visible_shadow = cast_shadow
        return obj


def P(axis, u, d, z):
    return (u, d, z) if axis == "y" else (d, u, z)


def out_vec(axis, o):
    return (0, o, 0) if axis == "y" else (o, 0, 0)


# ---------------------------------------------------------------- windows

def storey_of(za):
    for st in STOREYS:
        if st[0] - 0.01 <= za <= st[1]:
            return st
    raise AssertionError(f"no storey for z={za}")


def build_windows(mats, coll, rng):
    sash, interior = QuadMesh(), QuadMesh()
    room_cells = [(0, 0), (1, 0)]
    curtain_cells = [(0, 1), (1, 1), None]
    count = 0
    for axis, c, o, kind, ua, ub, za, zb in HERO_OPENINGS:
        if kind != "win":
            continue
        count += 1
        w, h = ub - ua, zb - za
        uc, zc = 0.5 * (ua + ub), 0.5 * (za + zb)
        mid = c - o * WALL_T / 2
        # sash ring just inside the 7 cm jamb, plus mullion/transom (janela de correr)
        d = mid + o * 0.012
        ring = 0.03
        sash.box(P(axis, ua + 0.085, d, zc), _sz(axis, ring, 0.035, h - 0.14))
        sash.box(P(axis, ub - 0.085, d, zc), _sz(axis, ring, 0.035, h - 0.14))
        sash.box(P(axis, uc, d, zb - 0.085), _sz(axis, w - 0.14, 0.035, ring))
        sash.box(P(axis, uc, d, za + 0.085), _sz(axis, w - 0.14, 0.035, ring))
        if w >= 0.75:
            sash.box(P(axis, uc, d, zc), _sz(axis, 0.045, 0.045, h - 0.14))
        if h >= 1.5:
            sash.box(P(axis, uc, d, zb - 0.5), _sz(axis, w - 0.14, 0.04, 0.04))

        # room box behind the opening (inside the house shell)
        z0f, z1f, xr, yr = storey_of(za)
        lo, hi = (xr if axis == "y" else yr)
        lo, hi = lo + WALL_T + 0.01, hi - WALL_T - 0.01
        r_u0, r_u1 = max(lo, ua - 0.35), min(hi, ub + 0.35)
        r_z0, r_z1 = max(z0f + 0.01, za - 0.6), min(z1f - 0.01, zb + 0.4)
        d_in = c - o * (WALL_T - 0.02)
        d_back = c - o * (WALL_T + 1.0)
        cx, cy = room_cells[rng.randrange(2)]
        inset = 0.01
        back_uv = [(cx * 0.5 + 0.04 * 0.5 + inset, cy * 0.5 + inset), ((cx + 1) * 0.5 - inset, cy * 0.5 + inset),
                   ((cx + 1) * 0.5 - inset, (cy + 1) * 0.5 - inset), (cx * 0.5 + 0.04 * 0.5 + inset, (cy + 1) * 0.5 - inset)]
        dark = (cx * 0.5 + 0.008, cy * 0.5 + 0.25)
        dark_uv = [dark] * 4
        toward = out_vec(axis, o)
        interior.quad([P(axis, r_u0, d_back, r_z0), P(axis, r_u1, d_back, r_z0),
                       P(axis, r_u1, d_back, r_z1), P(axis, r_u0, d_back, r_z1)], back_uv, toward)
        for uu, sign in ((r_u0, 1), (r_u1, -1)):  # side walls face into the box
            interior.quad([P(axis, uu, d_in, r_z0), P(axis, uu, d_back, r_z0),
                           P(axis, uu, d_back, r_z1), P(axis, uu, d_in, r_z1)], dark_uv,
                          (sign, 0, 0) if axis == "y" else (0, sign, 0))
        for zz, sign in ((r_z0, 1), (r_z1, -1)):
            interior.quad([P(axis, r_u0, d_in, zz), P(axis, r_u1, d_in, zz),
                           P(axis, r_u1, d_back, zz), P(axis, r_u0, d_back, zz)], dark_uv, (0, 0, sign))
        cur = curtain_cells[rng.randrange(3)]
        if cur is not None:
            ccx, ccy = cur
            d_c = c - o * 0.155
            interior.quad([P(axis, ua - 0.02, d_c, za - 0.02), P(axis, ub + 0.02, d_c, za - 0.02),
                           P(axis, ub + 0.02, d_c, zb + 0.02), P(axis, ua - 0.02, d_c, zb + 0.02)],
                          [(ccx * 0.5 + inset, ccy * 0.5 + inset), ((ccx + 1) * 0.5 - inset, ccy * 0.5 + inset),
                           ((ccx + 1) * 0.5 - inset, (ccy + 1) * 0.5 - inset), (ccx * 0.5 + inset, (ccy + 1) * 0.5 - inset)],
                          toward)
    o_sash = sash.build(f"{HERO}_Window_Sash", coll, mats["M_Metal_Painted_Frame"])
    o_int = interior.build(f"{HERO}_Interior_Cards", coll, mats["M_Interior_Atlas"], cast_shadow=False)
    return count, o_sash, o_int


def _sz(axis, uw, dd, hz):
    return (uw, dd, hz) if axis == "y" else (dd, uw, hz)


# ---------------------------------------------------------------- decals

CELL = {"runoff": (0, 0), "band": (1, 0), "peel": (2, 0), "damp": (3, 0),
        "floor": (0, 1), "crack": (1, 1), "patch": (2, 1), "rust": (3, 1)}


def cell_uv(cell, flip_u=False):
    cx, cy = CELL[cell]
    iu, iv = 0.002, 0.004
    u0, u1 = cx / 4 + iu, (cx + 1) / 4 - iu
    v0, v1 = cy / 2 + iv, (cy + 1) / 2 - iv
    if flip_u:
        u0, u1 = u1, u0
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def wall_decal(qm, axis, c, o, ua, ub, za, zb, cell, flip_u=False, off=0.004):
    d = c + o * off
    qm.quad([P(axis, ua, d, za), P(axis, ub, d, za), P(axis, ub, d, zb), P(axis, ua, d, zb)],
            cell_uv(cell, flip_u), out_vec(axis, o))


def wall_band(qm, axis, c, o, u0, u1, za, zb, cell, seg=2.0, gaps=()):
    """Horizontal band split into <= seg m segments, skipping (ga, gb) gaps such as doorways."""
    spans, cur = [], u0
    for ga, gb in sorted(gaps):
        if ga > cur:
            spans.append((cur, ga))
        cur = max(cur, gb)
    if cur < u1:
        spans.append((cur, u1))
    for a, b in spans:
        n = max(1, math.ceil((b - a) / seg))
        for i in range(n):
            wall_decal(qm, axis, c, o, a + (b - a) * i / n, a + (b - a) * (i + 1) / n, za, zb, cell)


def floor_strip(qm, x0, x1, y_wall, y_far, z, seg=2.0):
    """Dirt strip on the ground, strongest (v=0) at y_wall."""
    n = max(1, math.ceil((x1 - x0) / seg))
    cx, cy = CELL["floor"]
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        uv = [(cx / 4 + 0.002, cy / 2 + 0.004), ((cx + 1) / 4 - 0.002, cy / 2 + 0.004),
              ((cx + 1) / 4 - 0.002, (cy + 1) / 2 - 0.004), (cx / 4 + 0.002, (cy + 1) / 2 - 0.004)]
        qm.quad([(a, y_wall, z), (b, y_wall, z), (b, y_far, z), (a, y_far, z)], uv, (0, 0, 1))


def build_hero_decals(rng):
    qm = QuadMesh()
    # 1. ground-contact grime on the hero walls (door gap kept clear)
    wall_band(qm, "y", 3.6, -1, 2.0, 8.0, 0.0, 0.55, "band", gaps=[(3.0, 3.9)])
    wall_band(qm, "x", 2.0, -1, 3.6, 10.0, 0.0, 0.5, "band")
    wall_band(qm, "y", 10.0, 1, 2.0, 8.0, 0.0, 0.5, "band")
    # splash line on the raw-brick top storey where it meets the terrace slab
    wall_band(qm, "y", 3.6, -1, 5.0, 8.0, 6.1, 6.4, "band")
    # 2. runoff under every sill (rust streak on raw-brick upper storey with rusty bars)
    for axis, c, o, kind, ua, ub, za, zb in HERO_OPENINGS:
        if kind != "win":
            continue
        floor_z = storey_of(za)[0]
        length = min(0.95, za - 0.08 - floor_z)
        if length < 0.25:
            continue
        w = ub - ua
        cell = "rust" if za > 6.0 else ("rust" if rng.random() < 0.3 else "runoff")
        wall_decal(qm, axis, c, o, ua + 0.08 * w, ub - 0.08 * w, za - 0.06 - length, za - 0.06, cell,
                   flip_u=rng.random() < 0.5)
    # 3. drip streaks under slab edges, positions chosen clear of openings and sign boards
    for x in (2.35, 4.15, 5.95, 7.55):
        L = rng.uniform(0.45, 0.75)
        wall_decal(qm, "y", 3.6, -1, x - 0.22, x + 0.22, 2.9 - L, 2.88, "runoff", flip_u=rng.random() < 0.5)
    for x in (4.45, 7.2):
        L = rng.uniform(0.5, 0.8)
        wall_decal(qm, "y", 3.6, -1, x - 0.25, x + 0.25, 5.9 - L, 5.88, "runoff")
    for x in (5.4, 7.4):
        wall_decal(qm, "y", 3.6, -1, x - 0.2, x + 0.2, 8.6 - rng.uniform(0.4, 0.6), 8.58, "runoff")
    for y in (4.6, 7.9, 9.3):
        wall_decal(qm, "x", 2.0, -1, y - 0.25, y + 0.25, 5.9 - rng.uniform(0.5, 0.8), 5.88, "runoff")
    # 4. peeled paint on the painted storey (shows grey plaster, brick where it spalled deeper)
    wall_decal(qm, "y", 3.6, -1, 3.85, 4.4, 3.25, 3.75, "peel")
    wall_decal(qm, "y", 3.6, -1, 6.85, 7.55, 5.05, 5.55, "peel", flip_u=True)
    wall_decal(qm, "x", 8.0, 1, 6.3, 6.9, 3.35, 3.85, "peel")
    wall_decal(qm, "x", 2.0, -1, 4.2, 4.9, 5.0, 5.55, "peel", flip_u=True)
    # 5. rising damp and a stain near the meter box
    wall_decal(qm, "y", 3.6, -1, 5.7, 6.6, 0.0, 0.75, "damp")
    wall_decal(qm, "x", 2.0, -1, 8.2, 9.3, 0.0, 0.8, "damp")
    wall_decal(qm, "y", 3.6, -1, 2.35, 2.85, 1.25, 1.95, "patch")
    # 6. settlement cracks from window corners on the painted plaster
    wall_decal(qm, "y", 3.6, -1, 3.45, 3.85, 4.85, 5.08, "crack")
    wall_decal(qm, "x", 2.0, -1, 8.0, 8.35, 3.35, 3.85, "crack", flip_u=True)
    return qm


def build_alley_decals(rng):
    qm = QuadMesh()
    # retaining wall, alley-side face (plane y = 1.6, facing +y), coping at 1.4-1.5
    wall_band(qm, "y", 1.6, 1, 0.0, 15.0, 0.0, 0.5, "band", seg=2.5)
    for x in (1.6, 3.9, 6.8, 9.1, 11.7, 13.4):
        L = rng.uniform(0.55, 1.1)
        wall_decal(qm, "y", 1.6, 1, x - 0.28, x + 0.28, 1.38 - L, 1.38, "runoff", flip_u=rng.random() < 0.5)
    for x0, x1 in ((2.6, 3.7), (8.0, 9.4)):
        wall_decal(qm, "y", 1.6, 1, x0, x1, 0.0, 0.85, "damp")
    wall_decal(qm, "y", 1.6, 1, 5.3, 5.7, 0.55, 1.3, "crack")
    wall_decal(qm, "y", 1.6, 1, 12.4, 12.75, 0.4, 1.15, "crack", flip_u=True)
    # dirt collecting at the base of both alley walls (pavement top at z = 0.03)
    floor_strip(qm, 0.0, 15.0, 1.6, 1.95, 0.034, seg=2.5)
    floor_strip(qm, 2.0, 8.0, 3.6, 3.22, 0.034)
    return qm


# ---------------------------------------------------------------- lighting

def world_for(rig_name, rig):
    name = f"WORLD_{rig_name.capitalize()}"
    assert name not in bpy.data.worlds, f"{name} already exists"
    world = bpy.data.worlds.new(name)
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    rng_ = nt.nodes.new("ShaderNodeMapRange")
    rng_.inputs["From Min"].default_value = -1.0
    rng_.inputs["From Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], rng_.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.40, hex_lin(rig["ground"], 1.0)
    els[1].position, els[1].color = 0.80, hex_lin(rig["sky"], 1.0)
    mid = els.new(0.51)
    mid.color = hex_lin(rig["equator"], 1.0)
    nt.links.new(rng_.outputs["Result"], ramp.inputs["Fac"])
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    # ambient strength for lighting; camera rays see a slightly brighter sky
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["A"].default_value = rig["ambient"]
    mix.inputs["B"].default_value = rig["camera_sky"]
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def build_light_rigs(cols):
    lighting = cols["22_Lighting"]
    old = bpy.data.objects.get("SUN_Afternoon")
    if old is not None:
        lighting.objects.unlink(old)
        bpy.data.objects.remove(old)
    rigs = {}
    for name, rig in RIGS.items():
        ld = bpy.data.lights.new(f"SUN_{name.capitalize()}", "SUN")
        ld.use_temperature = True
        ld.temperature = rig["sun_temp"]
        ld.color = (1.0, 1.0, 1.0)
        ld.energy = rig["sun_energy"]
        ld.angle = math.radians(rig["sun_angle"])
        sun = bpy.data.objects.new(f"SUN_{name.capitalize()}", ld)
        sun.rotation_euler = tuple(math.radians(a) for a in rig["sun_rot"])
        lighting.objects.link(sun)
        rigs[name] = {"sun": sun, "world": world_for(name, rig), "rig": rig}

    # Preview-only haze volume (Unity: URP fog). Not an export asset.
    qm = QuadMesh()
    qm.box((7.5, 7.5, 12.0), (70.0, 70.0, 26.0))
    haze_mat = bpy.data.materials.new("FX_Haze_Volume")
    haze_mat.use_nodes = True
    nt = haze_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = hex_lin(RIGS["warm"]["haze_color"], 1.0)
    vol.inputs["Density"].default_value = RIGS["warm"]["haze_density"]
    vol.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    haze = qm.build("FX_Haze_PreviewOnly", lighting, haze_mat, cast_shadow=False)
    haze["export"] = False
    rigs["_haze"] = haze
    return rigs


def apply_rig(rigs, name):
    scene = bpy.context.scene
    for key, r in rigs.items():
        if key.startswith("_"):
            continue
        r["sun"].hide_render = key != name
        r["sun"].hide_viewport = key != name
    scene.world = rigs[name]["world"]
    rigs["_haze"].hide_render = rigs[name]["rig"]["haze_density"] <= 0.0
    rigs["_haze"].hide_viewport = rigs["_haze"].hide_render
    log(f"rig '{name}' active")


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    ee = scene.eevee
    ee.taa_render_samples = 64
    ee.use_shadows = True
    ee.use_raytracing = True
    ee.ray_tracing_method = "SCREEN"
    ee.use_fast_gi = True
    ee.use_volumetric_shadows = True
    ee.volumetric_tile_size = "4"
    ee.volumetric_samples = 64
    ee.volumetric_end = 80.0
    vs = scene.view_settings
    vs.view_transform = "AgX"
    vs.exposure = 0.0
    chosen = None
    for look in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Base Contrast"):
        try:
            vs.look = look
            chosen = look
            break
        except TypeError:
            continue
    log(f"view transform AgX, look={chosen or vs.look}")


def add_detail_camera(cols):
    name = "CAM_Hero_Detail"
    if name in bpy.data.objects:
        return
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = 26.0
    cam = bpy.data.objects.new(name, cam_data)
    loc, target = Vector((4.3, 1.75, 2.0)), Vector((3.7, 3.6, 3.45))
    cam.location = loc
    cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    cols["22_Lighting"].objects.link(cam)


def render_rig(rigs, name, render_dir, cameras):
    scene = bpy.context.scene
    apply_rig(rigs, name)
    render_dir.mkdir(parents=True, exist_ok=True)
    for cam in cameras:
        scene.camera = bpy.data.objects[cam]
        short = cam.replace("CAM_", "").lower()
        scene.render.filepath = str((render_dir / f"passA_{name}_{short}.png").resolve())
        bpy.ops.render.render(write_still=True)
        log(f"rendered {scene.render.filepath}")


# ---------------------------------------------------------------- main

def collections_by_name():
    need = ["00_Terrain", "02_Alleyways", "03_Residential_Buildings", "22_Lighting"]
    cols = {n: bpy.data.collections[n] for n in need}
    return cols


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    base = Path(arg("--base", "favela_stage1.blend")).resolve()
    out = Path(arg("--out", "favela_stage1_v3_passA.blend")).resolve()
    tex_dir = Path(arg("--textures", "textures")).resolve()
    render_dir = Path(arg("--render")).resolve() if arg("--render") else None
    rigs_to_render = arg("--rigs", "warm,neutral").split(",")
    assert base.is_file(), f"base file not found: {base}"
    assert out != base, "refusing to overwrite the base file; choose a new --out"
    assert "--force" in argv or not out.exists(), f"{out} exists; pass --force to replace this Pass A output"

    bpy.ops.wm.open_mainfile(filepath=str(base))
    log(f"opened base {base}")
    rng = random.Random(SEED)
    cols = collections_by_name()

    mats = build_materials(tex_dir)
    changed = remap_materials(mats)
    log(f"remapped {len(changed)} material slots on hero + alley objects")

    bugged = bpy.data.objects.get(f"{HERO}_Interior_Dark")
    assert bugged is not None, "expected pass-3 hero Interior_Dark object"
    bpy.data.objects.remove(bugged)
    log("removed hero Interior_Dark (panel sat 14 cm outside the wall)")
    for name in (f"{HERO}_Glass_Dark",):
        bpy.data.objects[name].visible_shadow = False
    n_win, _, _ = build_windows(mats, cols["03_Residential_Buildings"], rng)
    log(f"windows rebuilt: {n_win} (sashes, room boxes, curtain cards)")

    hero_dec = build_hero_decals(rng).build(f"{HERO}_Decals", cols["03_Residential_Buildings"],
                                            mats["M_Decal_Atlas"], cast_shadow=False)
    alley_dec = build_alley_decals(rng).build("ALLEY_Decals_001", cols["02_Alleyways"],
                                              mats["M_Decal_Atlas"], cast_shadow=False)
    log(f"decals: hero {len(hero_dec.data.polygons)} quads, alley {len(alley_dec.data.polygons)} quads")

    rigs = build_light_rigs(cols)
    setup_render()
    add_detail_camera(cols)
    apply_rig(rigs, "warm")
    bpy.context.scene.camera = bpy.data.objects["CAM_Street_Facade"]

    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    log(f"saved {out}")

    manifest = {"pass": "A", "seed": SEED, "palette_srgb": PALETTE, "materials": MANIFEST,
                "light_rigs": {k: v for k, v in RIGS.items()},
                "notes": ["Ambient = Unity Environment Lighting 'Gradient' (sky/equator/ground).",
                          "Sun temperature in Kelvin; enable 'Lights Use Color Temperature' in URP project settings.",
                          "Haze is preview-only in Blender; recreate with URP fog.",
                          "Decal quads cast no shadows; interior cards cast no shadows; glass casts no shadows."]}
    (tex_dir / "material_manifest_passA.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if render_dir is not None:
        cameras = arg("--cams").split(",") if arg("--cams") else RENDER_CAMERAS
        for name in rigs_to_render:
            render_rig(rigs, name.strip(), render_dir, cameras)
        apply_rig(rigs, "warm")
    print("PASS_A_DONE", json.dumps({"out": str(out), "materials_new": len(MANIFEST),
                                     "slots_remapped": len(changed), "windows": n_win}))


if __name__ == "__main__":
    main()
