"""Stage 1 pilot: one hero favela house and a narrow alley in a 15 x 15 m block.

Units: 1 Blender unit = 1 m, Z up. The street/alley lies on the -Y side of the hero house.

Run in Blender (background):
    blender --background --factory-startup --python-exit-code 1 --python src/build_stage1.py -- --out favela_stage1.blend --render previews

Or from the Blender MCP console:
    ns = {"__name__": "build_stage1"}; exec(open(path, encoding="utf-8").read(), ns); ns["build"](out, render_dir)

Deterministic: fixed seed, no dependence on the current selection. Only the --out file and
the optional render folder are written. The script starts from an empty scene (File > New
equivalent) and never opens or overwrites favela.blend.

Notes:
- Geometry is real mesh data (boxes, cylinders, cable segments) with box-projected UVs.
- Materials are procedural node trees. They do NOT transfer to Unity URP through FBX;
  baked BaseColor/Normal/Metallic-Smoothness/AO maps are a later step.
"""

import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

SEED = 20260115
WALL_T = 0.22

# ---------------------------------------------------------------- materials

MAT_NOISY = {
    # name: (base rgb, roughness, metallic, noise scale, grime amount, bump strength, use brick)
    "Brick_Red": dict(base=(0.56, 0.27, 0.17), rough=0.88, metal=0.0, scale=4.0, grime=0.35, bump=0.30, brick=True),
    "Concrete_Gray": dict(base=(0.50, 0.49, 0.46), rough=0.90, metal=0.0, scale=5.0, grime=0.40, bump=0.12),
    "Plaster_Old_White": dict(base=(0.74, 0.71, 0.64), rough=0.92, metal=0.0, scale=6.0, grime=0.45, bump=0.08),
    "Paint_Turquoise": dict(base=(0.27, 0.56, 0.53), rough=0.75, metal=0.0, scale=6.0, grime=0.35, bump=0.08),
    "Corrugated_Metal": dict(base=(0.42, 0.45, 0.46), rough=0.50, metal=0.65, scale=8.0, grime=0.40, bump=0.25),
    "Rust_Metal": dict(base=(0.38, 0.20, 0.10), rough=0.80, metal=0.35, scale=6.0, grime=0.30, bump=0.15),
    "Galvanized_Steel": dict(base=(0.60, 0.62, 0.64), rough=0.32, metal=1.0, scale=10.0, grime=0.20, bump=0.05),
    "Wood_Weathered": dict(base=(0.36, 0.26, 0.17), rough=0.85, metal=0.0, scale=8.0, grime=0.30, bump=0.30),
    "Steel_Door_Blue": dict(base=(0.18, 0.30, 0.42), rough=0.55, metal=0.40, scale=8.0, grime=0.40, bump=0.10),
    "Pavement_Worn": dict(base=(0.42, 0.41, 0.39), rough=0.90, metal=0.0, scale=3.0, grime=0.50, bump=0.12),
    "Paint_Yellow_Dirty": dict(base=(0.72, 0.60, 0.28), rough=0.80, metal=0.0, scale=6.0, grime=0.45, bump=0.08),
    "Paint_Pink_Weathered": dict(base=(0.74, 0.47, 0.46), rough=0.80, metal=0.0, scale=6.0, grime=0.40, bump=0.08),
    "Paint_Blue_Faded": dict(base=(0.33, 0.45, 0.62), rough=0.78, metal=0.0, scale=6.0, grime=0.40, bump=0.08),
    "Dirt_Ground": dict(base=(0.32, 0.26, 0.19), rough=0.95, metal=0.0, scale=2.0, grime=0.30, bump=0.25),
}

MAT_FLAT = {
    # name: (rgb, roughness, metallic)
    "Glass_Dark": ((0.30, 0.38, 0.40), 0.04, 0.6),
    "Interior_Dark": ((0.07, 0.06, 0.05), 0.95, 0.0),
    "Plastic_White": ((0.78, 0.78, 0.74), 0.40, 0.0),
    "Cable_Black": ((0.02, 0.02, 0.02), 0.50, 0.0),
    "Tire_Rubber": ((0.05, 0.05, 0.05), 0.70, 0.0),
    "Chair_Plastic_Red": ((0.70, 0.12, 0.10), 0.40, 0.0),
    "Fabric_Red": ((0.60, 0.12, 0.12), 0.95, 0.0),
    "Fabric_Blue": ((0.15, 0.25, 0.50), 0.95, 0.0),
    "Sign_Board_Blue": ((0.12, 0.30, 0.52), 0.60, 0.0),
    "Sign_Text_Cream": ((0.95, 0.92, 0.82), 0.50, 0.0),
    "Sign_Text_Dark": ((0.08, 0.06, 0.05), 0.60, 0.0),
    "Sign_Board_Red": ((0.55, 0.13, 0.10), 0.60, 0.0),
    "Plastic_Blue": ((0.10, 0.25, 0.55), 0.45, 0.0),
    "Fabric_Yellow": ((0.80, 0.65, 0.20), 0.95, 0.0),
}

MAT = {}


def _rgba_sockets(node, direction):
    sockets = node.inputs if direction == "in" else node.outputs
    return [s for s in sockets if s.type == "RGBA"]


def make_noisy_material(name, spec):
    base = spec["base"]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = spec["metal"]

    coord = nodes.new("ShaderNodeTexCoord")
    scale = spec["scale"]

    n_big = nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = scale
    n_big.inputs["Detail"].default_value = 8.0
    links.new(coord.outputs["Object"], n_big.inputs["Vector"])

    n_fine = nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = scale * 4.0
    n_fine.inputs["Detail"].default_value = 6.0
    links.new(coord.outputs["Object"], n_fine.inputs["Vector"])

    n_grime = nodes.new("ShaderNodeTexNoise")
    n_grime.inputs["Scale"].default_value = scale * 0.6
    n_grime.inputs["Detail"].default_value = 4.0
    links.new(coord.outputs["Object"], n_grime.inputs["Vector"])

    if spec.get("brick"):
        brick = nodes.new("ShaderNodeTexBrick")
        brick.inputs["Color1"].default_value = (*[min(1.0, c * 1.05) for c in base], 1.0)
        brick.inputs["Color2"].default_value = (*[c * 0.78 for c in base], 1.0)
        brick.inputs["Mortar"].default_value = (0.45, 0.43, 0.40, 1.0)
        brick.inputs["Scale"].default_value = 2.2
        brick.inputs["Row Height"].default_value = 0.15
        brick.inputs["Brick Width"].default_value = 0.5
        brick.inputs["Mortar Size"].default_value = 0.02
        brick.inputs["Mortar Smooth"].default_value = 0.1
        # Blender's brick node is 2D in x/y only, so walls facing -Y showed no courses.
        # Feed it (x + y, z): courses follow height on every face, joints vary along each wall.
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(coord.outputs["Object"], sep.inputs["Vector"])
        add_xy = nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        links.new(sep.outputs["X"], add_xy.inputs[0])
        links.new(sep.outputs["Y"], add_xy.inputs[1])
        comb = nodes.new("ShaderNodeCombineXYZ")
        links.new(add_xy.outputs["Value"], comb.inputs["X"])
        links.new(sep.outputs["Z"], comb.inputs["Y"])
        links.new(comb.outputs["Vector"], brick.inputs["Vector"])
        color_src = brick.outputs["Color"]
        height_src = brick.outputs["Fac"]
    else:
        var = nodes.new("ShaderNodeMix")
        var.data_type = "RGBA"
        var.blend_type = "MIX"
        v_in = _rgba_sockets(var, "in")
        v_in[0].default_value = (*[c * 0.80 for c in base], 1.0)
        v_in[1].default_value = (*[min(1.0, c * 1.12) for c in base], 1.0)
        links.new(n_big.outputs["Fac"], var.inputs["Factor"])
        color_src = _rgba_sockets(var, "out")[0]
        height_src = n_fine.outputs["Fac"]

    grime_map = nodes.new("ShaderNodeMapRange")
    grime_map.inputs["From Min"].default_value = 0.45
    grime_map.inputs["From Max"].default_value = 0.75
    grime_map.inputs["To Min"].default_value = 0.0
    grime_map.inputs["To Max"].default_value = spec["grime"]
    links.new(n_grime.outputs["Fac"], grime_map.inputs["Value"])

    grime_mix = nodes.new("ShaderNodeMix")
    grime_mix.data_type = "RGBA"
    grime_mix.blend_type = "MIX"
    g_in = _rgba_sockets(grime_mix, "in")
    g_in[1].default_value = (0.16, 0.14, 0.11, 1.0)
    links.new(grime_map.outputs["Result"], grime_mix.inputs["Factor"])
    links.new(color_src, g_in[0])
    links.new(_rgba_sockets(grime_mix, "out")[0], bsdf.inputs["Base Color"])

    rough_map = nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = spec["rough"] * 0.80
    rough_map.inputs["To Max"].default_value = min(1.0, spec["rough"] * 1.15)
    links.new(n_fine.outputs["Fac"], rough_map.inputs["Value"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = spec["bump"]
    bump.inputs["Distance"].default_value = 0.05
    links.new(height_src, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_flat_material(name, rgb, rough, metal):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def make_materials():
    for name, spec in MAT_NOISY.items():
        MAT[name] = make_noisy_material(name, spec)
    for name, (rgb, rough, metal) in MAT_FLAT.items():
        MAT[name] = make_flat_material(name, rgb, rough, metal)


# ---------------------------------------------------------------- geometry

def emit(bm, item):
    """Append one primitive to a bmesh.

    ('box', center, size, rot_xyz) | ('cyl', center, r_bottom, r_top, depth, rot_xyz)
    | ('seg', p0, p1, radius)
    """
    kind = item[0]
    if kind == "box":
        _, c, s, rot = item
        rmat = Euler(rot).to_matrix()
        c = Vector(c)
        corners = []
        for x in (-0.5, 0.5):
            for y in (-0.5, 0.5):
                for z in (-0.5, 0.5):
                    p = Vector((x * s[0], y * s[1], z * s[2]))
                    corners.append(bm.verts.new(rmat @ p + c))
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([corners[i] for i in f])
        return

    n0 = len(bm.verts)
    if kind == "cyl":
        _, c, r1, r2, depth, rot = item
        rmat = Euler(rot).to_matrix()
        mid = Vector(c)
    elif kind == "seg":
        _, p0, p1, radius = item
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        depth = d.length
        rmat = Vector((0.0, 0.0, 1.0)).rotation_difference(d).to_matrix()
        mid = (p0 + p1) * 0.5
        r1 = r2 = radius
    else:
        raise ValueError(f"unknown primitive {kind}")

    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10,
                          radius1=r1, radius2=r2, depth=depth)
    for v in list(bm.verts)[n0:]:
        v.co = rmat @ v.co + mid


def uv_box_project(mesh, scale=1.0):
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        n = poly.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if axis == 0:
                u, v = co.y, co.z
            elif axis == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uv_layer.data[li].uv = (u * scale, v * scale)


class Bundle:
    """Collects primitives per material key and writes one mesh object per key."""

    def __init__(self, prefix, collection):
        self.prefix = prefix
        self.collection = collection
        self.items = defaultdict(list)

    def add(self, key, item):
        self.items[key].append(item)

    def flush(self):
        objects = []
        for key, items in self.items.items():
            bm = bmesh.new()
            for item in items:
                emit(bm, item)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            # Subtle edge bevel so edges catch light (no bevel on pure seams is needed at this scale)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, offset_type="OFFSET",
                            segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
            mesh = bpy.data.meshes.new(f"{self.prefix}_{key}_mesh")
            bm.to_mesh(mesh)
            bm.free()
            uv_box_project(mesh)
            mesh.materials.append(MAT[key])
            obj = bpy.data.objects.new(f"{self.prefix}_{key}", mesh)
            self.collection.objects.link(obj)
            objects.append(obj)
        return objects


def ax(axis, u, d, z):
    """Map (u along the face, d = depth, z) to world xyz. axis 'y': face on plane y=const, u=x."""
    return (u, d, z) if axis == "y" else (d, u, z)


def ax_size(axis, uw, dd, hz):
    return (uw, dd, hz) if axis == "y" else (dd, uw, hz)


def split_rects(u0, u1, z0, z1, holes):
    """Split a face rectangle into solid rectangles that leave `holes` empty.

    holes: (ua, ub, za, zb). Each hole must lie fully inside the face.
    """
    zs = {z0, z1}
    for _, _, za, zb in holes:
        for z in (za, zb):
            if z0 < z < z1:
                zs.add(z)
    zs = sorted(zs)
    out = []
    for za, zb in zip(zs[:-1], zs[1:]):
        mid = 0.5 * (za + zb)
        cuts = sorted(h for h in holes if h[2] <= mid <= h[3])
        cur = u0
        for ua, ub, _, _ in cuts:
            if ua > cur + 1e-6:
                out.append((cur, ua, za, zb))
            cur = max(cur, ub)
        if cur < u1 - 1e-6:
            out.append((cur, u1, za, zb))
    return out


def dress_opening(b, kind, axis, c, o, ua, ub, za, zb):
    mid = c - o * WALL_T / 2
    uc, zc = 0.5 * (ua + ub), 0.5 * (za + zb)
    w, h = ub - ua, zb - za
    if kind == "shutter":
        # closed roll-up shop shutter: sheet, horizontal ribs, bottom rail and padlock
        b.add("Corrugated_Metal", ("box", ax(axis, uc, mid, zc), ax_size(axis, w - 0.04, 0.03, h - 0.02), (0, 0, 0)))
        ribs = int((h - 0.2) / 0.1)
        for i in range(ribs):
            b.add("Corrugated_Metal", ("box", ax(axis, uc, mid + o * 0.025, za + 0.15 + i * 0.1),
                                       ax_size(axis, w - 0.06, 0.02, 0.04), (0, 0, 0)))
        b.add("Rust_Metal", ("box", ax(axis, uc, mid + o * 0.03, za + 0.06), ax_size(axis, w - 0.04, 0.04, 0.08), (0, 0, 0)))
        b.add("Galvanized_Steel", ("box", ax(axis, uc, mid + o * 0.06, za + 0.12), ax_size(axis, 0.07, 0.03, 0.09), (0, 0, 0)))
        return
    if kind in ("door", "door_wood"):
        if kind == "door_wood":
            b.add("Wood_Weathered", ("box", ax(axis, uc, mid, zc), ax_size(axis, w - 0.04, 0.05, h - 0.02), (0, 0, 0)))
            for k in range(1, 4):  # plank battens
                b.add("Wood_Weathered", ("box", ax(axis, ua + k * w / 4.0, mid + o * 0.03, zc),
                                         ax_size(axis, 0.02, 0.012, h - 0.1), (0, 0, 0)))
            b.add("Rust_Metal", ("box", ax(axis, ub - 0.12, mid + o * 0.04, za + 1.0), ax_size(axis, 0.04, 0.04, 0.14), (0, 0, 0)))
        else:
            b.add("Steel_Door_Blue", ("box", ax(axis, uc, mid, zc), ax_size(axis, w - 0.04, 0.05, h - 0.02), (0, 0, 0)))
        b.add("Concrete_Gray", ("box", ax(axis, uc, c + o * 0.05, za + 0.02), ax_size(axis, w + 0.14, 0.10, 0.04), (0, 0, 0)))
        return
    # window: dark glass set mid-wall, concrete sill, rusted bars on the street side
    fd = 0.05  # frame depth, centred in the wall
    b.add("Glass_Dark", ("box", ax(axis, uc, mid, zc), ax_size(axis, w - 0.12, 0.02, h - 0.12), (0, 0, 0)))
    b.add("Interior_Dark", ("box", ax(axis, uc, mid + o * 0.25, zc), ax_size(axis, w - 0.12, 0.02, h - 0.12), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", ax(axis, ua + 0.035, mid, zc), ax_size(axis, 0.07, fd, h), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", ax(axis, ub - 0.035, mid, zc), ax_size(axis, 0.07, fd, h), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", ax(axis, uc, mid, zb - 0.035), ax_size(axis, w, fd, 0.07), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", ax(axis, uc, mid, za + 0.035), ax_size(axis, w, fd, 0.07), (0, 0, 0)))
    b.add("Concrete_Gray", ("box", ax(axis, uc, c + o * 0.05, za - 0.025), ax_size(axis, w + 0.12, 0.10, 0.05), (0, 0, 0)))
    d = c + o * 0.05
    count = max(2, int((w - 0.08) / 0.11) + 1)
    for i in range(count):
        u = ua + 0.05 + i * ((w - 0.1) / (count - 1))
        b.add("Rust_Metal", ("box", ax(axis, u, d, zc), ax_size(axis, 0.025, 0.025, h - 0.02), (0, 0, 0)))
    for zf in (za + 0.10, zb - 0.10):
        b.add("Rust_Metal", ("box", ax(axis, uc, d, zf), ax_size(axis, w - 0.02, 0.025, 0.025), (0, 0, 0)))


def face(b, key, axis, c, o, u0, u1, z0, z1, openings=()):
    """Solid wall panel with openings.

    axis 'y': wall on plane y=c (u runs along x). axis 'x': plane x=c (u runs along y).
    o: outward normal sign (-1 or +1) along the axis. The wall body lies inward from c.
    openings: list of (kind, ua, ub, za, zb) with kind in {'win', 'door'}.
    """
    holes = [(ua, ub, za, zb) for _, ua, ub, za, zb in openings]
    mid = c - o * WALL_T / 2
    for ua, ub, za, zb in split_rects(u0, u1, z0, z1, holes):
        uw, hz = ub - ua, zb - za
        b.add(key, ("box", ax(axis, 0.5 * (ua + ub), mid, 0.5 * (za + zb)), ax_size(axis, uw, WALL_T, hz), (0, 0, 0)))
    for kind, ua, ub, za, zb in openings:
        dress_opening(b, kind, axis, c, o, ua, ub, za, zb)


def sag_points(p0, p1, sag, n):
    p0, p1 = Vector(p0), Vector(p1)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(p0.lerp(p1, t) - Vector((0.0, 0.0, sag * 4.0 * t * (1.0 - t))))
    return pts


def add_cable(b, p0, p1, sag, radius=0.012, n=10):
    pts = sag_points(p0, p1, sag, n)
    for a, c in zip(pts[:-1], pts[1:]):
        b.add("Cable_Black", ("seg", tuple(a), tuple(c), radius))


def text_obj(name, body, size, x_center, z_center, y, coll, mat_name):
    """Engraved-free pt-BR sign text as real mesh (converted from a font curve)."""
    curve = bpy.data.curves.new(name + "_curve", "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.004
    obj = bpy.data.objects.new(name, curve)
    obj.location = (x_center, y, z_center)
    obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    coll.objects.link(obj)
    obj.data.materials.append(MAT[mat_name])
    with bpy.context.temp_override(active_object=obj, selected_editable_objects=[obj]):
        bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.data.objects[name]
    width = mesh_obj.dimensions.x
    height = mesh_obj.dimensions.y
    mesh_obj.location = (x_center - width / 2.0, y, z_center - height / 2.0)
    return mesh_obj


def look_rotation(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- scene parts

def reset_scene():
    bpy.ops.wm.read_homefile(use_empty=True)


def make_collections():
    scene = bpy.context.scene
    root = bpy.data.collections.new("Favela_Stage1")
    scene.collection.children.link(root)
    names = ["00_Terrain", "02_Alleyways", "03_Residential_Buildings", "16_Street_Props",
             "17_Electrical_Network", "19_Signage_PTBR", "22_Lighting"]
    cols = {}
    for n in names:
        c = bpy.data.collections.new(n)
        root.children.link(c)
        cols[n] = c
    return cols


def build_terrain(cols):
    b = Bundle("TERRAIN_Stage1", cols["00_Terrain"])
    b.add("Dirt_Ground", ("box", (7.5, 7.5, -0.1), (15.0, 15.0, 0.2), (0, 0, 0)))
    b.add("Pavement_Worn", ("box", (7.5, 2.6, 0.015), (15.0, 2.0, 0.03), (0, 0, 0)))
    b.add("Concrete_Gray", ("box", (7.5, 1.2, 0.7), (15.0, 0.8, 1.4), (0, 0, 0)))
    b.add("Concrete_Gray", ("box", (7.5, 1.2, 1.45), (15.0, 0.84, 0.1), (0, 0, 0)))
    # Side passage (between hero stair and house 2) and back passage (behind hero and house 2)
    b.add("Pavement_Worn", ("box", (9.7, 7.1, 0.012), (1.4, 7.0, 0.024), (0, 0, 0)))
    b.add("Pavement_Worn", ("box", (6.0, 10.8, 0.012), (8.0, 1.6, 0.024), (0, 0, 0)))
    b.add("Pavement_Worn", ("box", (12.6, 9.9, 0.012), (4.4, 1.4, 0.024), (0, 0, 0)))
    # Open drainage gutter along the side passage
    b.add("Concrete_Gray", ("box", (10.3, 7.1, 0.03), (0.12, 7.0, 0.06), (0, 0, 0)))
    b.flush()


def build_hero_house(cols):
    X0, X1, Y0, Y1 = 2.0, 8.0, 3.6, 10.0
    b = Bundle("BLD_Residential_001", cols["03_Residential_Buildings"])

    # Ground floor 0..2.9 (street face in exposed brick)
    face(b, "Brick_Red", "y", Y0, -1, X0, X1, 0.0, 2.9,
         [("door", 3.0, 3.9, 0.0, 2.25), ("win", 4.5, 5.5, 1.0, 2.1), ("win", 6.6, 7.0, 2.2, 2.55)])
    face(b, "Concrete_Gray", "y", Y1, +1, X0, X1, 0.0, 2.9, [("win", 3.0, 3.6, 1.2, 1.9)])
    face(b, "Brick_Red", "x", X0, -1, Y0, Y1, 0.0, 2.9, [("win", 7.0, 7.4, 1.5, 1.9)])
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 0.0, 2.9)

    # Slab 2.9..3.1
    b.add("Concrete_Gray", ("box", (5.0, 6.8, 3.0), (6.0, 6.4, 0.2), (0, 0, 0)))

    # First storey 3.1..5.9 (painted, partly faded)
    face(b, "Paint_Turquoise", "y", Y0, -1, X0, X1, 3.1, 5.9,
         [("win", 2.5, 3.5, 3.9, 4.9), ("win", 5.4, 6.5, 3.1, 4.9)])
    face(b, "Plaster_Old_White", "y", Y1, +1, X0, X1, 3.1, 5.9, [("win", 6.0, 6.6, 4.0, 4.7)])
    face(b, "Plaster_Old_White", "x", X0, -1, Y0, Y1, 3.1, 5.9, [("win", 7.0, 8.0, 3.9, 4.9)])
    face(b, "Paint_Turquoise", "x", X1, +1, Y0, Y1, 3.1, 5.9,
         [("door", 5.1, 5.9, 3.1, 4.9), ("win", 8.4, 9.4, 3.9, 4.9)])

    # Exposed frame columns at the painted storey's corners (also covers the wall-end overlap)
    corner_columns(b, X0, X1, Y0, Y1, 3.1, 5.9, s=0.25, proud=0.01)

    # Roof slab over the first storey 5.9..6.1 (west half becomes a terrace)
    b.add("Concrete_Gray", ("box", (5.0, 6.8, 6.0), (6.0, 6.4, 0.2), (0, 0, 0)))

    # Unfinished second storey, east half only, raw brick
    face(b, "Brick_Red", "y", Y0, -1, 5.0, X1, 6.1, 8.6, [("win", 5.8, 6.8, 6.7, 7.7)])
    face(b, "Brick_Red", "y", Y1, +1, 5.0, X1, 6.1, 8.6, [("win", 6.6, 7.4, 6.7, 7.7)])
    face(b, "Brick_Red", "x", 5.0, -1, Y0, Y1, 6.1, 8.6)
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 6.1, 8.6, [("win", 7.6, 8.6, 6.7, 7.7)])

    # Second roof slab and corrugated shed roof (sloped to the street)
    b.add("Concrete_Gray", ("box", (6.5, 6.8, 8.7), (3.0, 6.4, 0.2), (0, 0, 0)))
    tilt = 0.08
    rmat = Euler((tilt, 0.0, 0.0)).to_matrix()
    sheet_c = Vector((6.5, 6.8, 9.25))
    b.add("Corrugated_Metal", ("box", tuple(sheet_c), (3.3, 7.0, 0.04), (tilt, 0, 0)))
    for k in range(13):
        lx = -1.5 + k * 0.25
        rc = sheet_c + rmat @ Vector((lx, 0.0, 0.045))
        b.add("Corrugated_Metal", ("box", tuple(rc), (0.06, 7.0, 0.05), (tilt, 0, 0)))
    for px, py in ((5.2, 4.0), (7.8, 4.0), (5.2, 9.6), (7.8, 9.6)):
        b.add("Galvanized_Steel", ("box", (px, py, 8.9), (0.12, 0.12, 0.2), (0, 0, 0)))

    # Rebar stubs for a future floor on the terrace
    for px, py in ((2.2, 3.8), (2.2, 9.8), (4.9, 9.8)):
        b.add("Rust_Metal", ("box", (px, py, 6.55), (0.03, 0.03, 0.9), (0, 0, 0)))

    # Rooftop water tank on steel stand (terrace, west)
    tx, ty = 3.3, 8.0
    for dx, dy in ((-0.35, -0.35), (0.35, -0.35), (-0.35, 0.35), (0.35, 0.35)):
        b.add("Galvanized_Steel", ("box", (tx + dx, ty + dy, 6.6), (0.07, 0.07, 1.0), (0, 0, 0)))
    b.add("Plastic_White", ("cyl", (tx, ty, 7.05), 0.6, 0.6, 0.9, (0, 0, 0)))

    # Satellite dish on a mast
    b.add("Galvanized_Steel", ("box", (3.6, 9.2, 6.6), (0.06, 0.06, 1.0), (0, 0, 0)))
    b.add("Plastic_White", ("cyl", (3.6, 9.2, 7.25), 0.05, 0.42, 0.16, (0.5, 0, 0)))

    # Front drainpipe from the terrace edge to the ground
    b.add("Galvanized_Steel", ("cyl", (2.06, Y0 - 0.06, 3.05), 0.05, 0.05, 6.1, (0, 0, 0)))

    # Balcony on the first storey: concrete slab, corbels, pickets, laundry
    b.add("Concrete_Gray", ("box", (6.4, 3.15, 3.04), (2.4, 0.9, 0.12), (0, 0, 0)))
    for cx in (5.4, 7.4):
        b.add("Concrete_Gray", ("box", (cx, 3.25, 2.9), (0.14, 0.7, 0.2), (0, 0, 0)))
    for i in range(25):
        b.add("Galvanized_Steel", ("box", (5.2 + i * 0.1, 2.72, 3.6), (0.03, 0.03, 1.0), (0, 0, 0)))
    b.add("Galvanized_Steel", ("box", (6.4, 2.72, 4.1), (2.4, 0.05, 0.05), (0, 0, 0)))
    b.add("Galvanized_Steel", ("box", (5.22, 3.15, 3.6), (0.04, 0.9, 1.0), (0, 0, 0)))
    b.add("Galvanized_Steel", ("box", (7.58, 3.15, 3.6), (0.04, 0.9, 1.0), (0, 0, 0)))
    b.add("Fabric_Red", ("box", (5.9, 2.9, 3.8), (0.45, 0.01, 0.55), (0, 0, 0)))
    b.add("Fabric_Blue", ("box", (6.5, 2.9, 3.8), (0.40, 0.01, 0.60), (0, 0, 0)))

    # Exterior stair in the gap east of the house, from the ground to the first-storey landing
    rise = 3.1 / 17.0
    for i in range(17):
        h = (i + 1) * rise
        yc = 10.4 - 0.14 - i * 0.28
        b.add("Concrete_Gray", ("box", (8.55, yc, h / 2.0), (0.9, 0.28, h), (0, 0, 0)))
    b.add("Concrete_Gray", ("box", (8.55, 5.34, 1.55), (0.9, 0.68, 3.1), (0, 0, 0)))

    def rail_top(y):
        return 1.08 + (10.26 - y) * (2.92 / 5.26)

    for i in range(17):
        h = (i + 1) * rise
        yc = 10.4 - 0.14 - i * 0.28
        top = rail_top(yc)
        b.add("Galvanized_Steel", ("box", (8.96, yc, 0.5 * (h + top)), (0.04, 0.04, top - h), (0, 0, 0)))
    b.add("Galvanized_Steel", ("seg", (8.96, 10.26, 1.08), (8.96, 5.0, rail_top(5.0)), 0.025))

    # Junction boxes, meter box and cable entries
    b.add("Plastic_White", ("box", (2.6, Y0 - 0.05, 1.6), (0.2, 0.1, 0.3), (0, 0, 0)))
    b.add("Plastic_White", ("box", (4.6, Y0 - 0.05, 5.5), (0.2, 0.1, 0.25), (0, 0, 0)))

    # Sign boards: "Aluga-se quarto" above the window, "Entrada" over the door
    b.add("Sign_Board_Blue", ("box", (3.0, Y0 - 0.02, 5.3), (2.0, 0.04, 0.4), (0, 0, 0)))
    b.add("Sign_Board_Blue", ("box", (3.45, Y0 - 0.02, 2.47), (0.9, 0.04, 0.22), (0, 0, 0)))
    b.flush()

    text_obj("SIGN_PTBR_Aluga_se_quarto", "Aluga-se quarto", 0.2, 3.0, 5.3, Y0 - 0.045,
             cols["19_Signage_PTBR"], "Sign_Text_Cream")
    text_obj("SIGN_PTBR_Entrada", "Entrada", 0.14, 3.45, 2.47, Y0 - 0.045,
             cols["19_Signage_PTBR"], "Sign_Text_Cream")


def corner_columns(b, x0, x1, y0, y1, z0, z1, s=0.25, proud=0.025):
    """Exposed concrete frame columns at the four corners, standing slightly proud of the walls."""
    off = s / 2.0 - proud
    for cx, cy in ((x0 + off, y0 + off), (x1 - off, y0 + off), (x0 + off, y1 - off), (x1 - off, y1 - off)):
        b.add("Concrete_Gray", ("box", (cx, cy, 0.5 * (z0 + z1)), (s, s, z1 - z0), (0, 0, 0)))


def rebar_stubs(b, x, y, z0, h=0.8):
    """Four bent starter bars left out of a column top for a future storey."""
    for i, (dx, dy) in enumerate(((-0.07, -0.07), (0.07, -0.07), (-0.07, 0.07), (0.07, 0.07))):
        hh = h * (0.8 + 0.1 * ((i * 3) % 4))
        b.add("Rust_Metal", ("box", (x + dx, y + dy, z0 + hh / 2.0), (0.02, 0.02, hh), (0.03 * (i - 1.5), 0.02 * (1.5 - i), 0)))


def corrugated_sheet(b, center, size_x, size_y, tilt, key="Corrugated_Metal"):
    """Tilted corrugated roof sheet with raised ribs running down the slope (rotation about X)."""
    rmat = Euler((tilt, 0.0, 0.0)).to_matrix()
    c = Vector(center)
    b.add(key, ("box", tuple(c), (size_x, size_y, 0.035), (tilt, 0, 0)))
    n = int(size_x / 0.22)
    for k in range(n + 1):
        lx = -size_x / 2.0 + 0.03 + k * (size_x - 0.06) / n
        rc = c + rmat @ Vector((lx, 0.0, 0.04))
        b.add(key, ("box", tuple(rc), (0.06, size_y, 0.05), (tilt, 0, 0)))
    return rmat


def water_tank(b, x, y, z, key="Plastic_Blue"):
    """Polyethylene tank (caixa d'agua) on a small brick plinth, with lid and feed pipe."""
    b.add("Brick_Red", ("box", (x, y, z + 0.15), (1.1, 1.1, 0.3), (0, 0, 0)))
    b.add(key, ("cyl", (x, y, z + 0.72), 0.48, 0.56, 0.84, (0, 0, 0)))
    b.add(key, ("cyl", (x, y, z + 1.17), 0.58, 0.50, 0.06, (0, 0, 0)))
    b.add(key, ("cyl", (x, y, z + 1.23), 0.2, 0.16, 0.06, (0, 0, 0)))
    b.add("Galvanized_Steel", ("cyl", (x + 0.6, y, z + 0.45), 0.02, 0.02, 0.9, (0, 0, 0)))


def build_house_2(cols):
    """Two storeys: dirty-yellow ground floor with a closed shop shutter, raw brick upper storey,
    exposed concrete frame, partial parapet and a blue water tank. Footprint 4.4 x 5.6 m."""
    X0, X1, Y0, Y1 = 10.4, 14.8, 3.6, 9.2
    b = Bundle("BLD_Residential_002", cols["03_Residential_Buildings"])

    face(b, "Paint_Yellow_Dirty", "y", Y0, -1, X0, X1, 0.0, 2.8,
         [("shutter", 11.0, 13.0, 0.0, 2.3), ("door_wood", 13.5, 14.3, 0.0, 2.1)])
    face(b, "Paint_Yellow_Dirty", "x", X0, -1, Y0, Y1, 0.0, 2.8, [("win", 6.0, 6.8, 1.2, 2.0)])
    face(b, "Concrete_Gray", "x", X1, +1, Y0, Y1, 0.0, 2.8)
    face(b, "Brick_Red", "y", Y1, +1, X0, X1, 0.0, 2.8,
         [("door_wood", 11.2, 12.0, 0.0, 2.1), ("win", 13.0, 13.8, 1.1, 2.0)])

    # Floor slab with a small overhang
    b.add("Concrete_Gray", ("box", (12.6, 6.4, 2.9), (4.6, 5.8, 0.2), (0, 0, 0)))

    face(b, "Brick_Red", "y", Y0, -1, X0, X1, 3.0, 5.7,
         [("win", 11.0, 12.0, 3.9, 4.9), ("win", 13.2, 14.2, 3.9, 4.9)])
    face(b, "Brick_Red", "x", X0, -1, Y0, Y1, 3.0, 5.7,
         [("win", 4.6, 5.4, 3.9, 4.8), ("win", 7.4, 8.2, 3.9, 4.8)])
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 3.0, 5.7)
    face(b, "Brick_Red", "y", Y1, +1, X0, X1, 3.0, 5.7, [("win", 12.0, 13.0, 3.9, 4.9)])

    corner_columns(b, X0, X1, Y0, Y1, 0.0, 5.7)
    # Ring beam / roof slab
    b.add("Concrete_Gray", ("box", (12.6, 6.4, 5.8), (4.5, 5.7, 0.2), (0, 0, 0)))

    # Unfinished parapet: complete on the street side, stepping down along the west side
    face(b, "Brick_Red", "y", Y0, -1, X0, X1, 5.9, 6.5)
    face(b, "Brick_Red", "x", X0, -1, Y0, 6.4, 5.9, 6.5)
    face(b, "Brick_Red", "x", X0, -1, 6.4, 7.4, 5.9, 6.2)
    for cx, cy in ((X0 + 0.1, Y0 + 0.1), (X1 - 0.1, Y0 + 0.1), (X0 + 0.1, Y1 - 0.1), (X1 - 0.1, Y1 - 0.1)):
        rebar_stubs(b, cx, cy, 5.9 if cy > 6 else 6.5, 0.7)

    water_tank(b, 13.7, 8.1, 5.9)
    # Loose bricks and a cement-bag stack on the roof
    for i in range(5):
        b.add("Brick_Red", ("box", (11.2 + 0.25 * (i % 3), 8.4 + 0.13 * (i // 3), 5.935 + 0.07 * (i // 3)),
                            (0.23, 0.11, 0.07), (0, 0, 0.1 * i)))
    b.add("Plastic_White", ("box", (11.3, 7.6, 5.98), (0.6, 0.4, 0.16), (0, 0, 0.2)))
    b.add("Plastic_White", ("box", (11.35, 7.62, 6.13), (0.6, 0.4, 0.14), (0, 0, -0.1)))

    # Improvised awning over the residential door, on two steel struts
    corrugated_sheet(b, (13.9, 3.18, 2.42), 1.3, 0.9, 0.25, key="Rust_Metal")
    for sx in (13.35, 14.45):
        b.add("Galvanized_Steel", ("seg", (sx, Y0, 2.2), (sx, 2.8, 2.3), 0.015))

    # Drainpipe at the SW corner, junction/meter boxes, exterior lamp
    b.add("Galvanized_Steel", ("cyl", (X0 + 0.32, Y0 - 0.06, 2.95), 0.045, 0.045, 5.9, (0, 0, 0)))
    b.add("Plastic_White", ("box", (10.8, Y0 - 0.05, 5.3), (0.2, 0.1, 0.25), (0, 0, 0)))
    b.add("Plastic_White", ("box", (13.25, Y0 - 0.05, 1.5), (0.22, 0.1, 0.32), (0, 0, 0)))
    b.add("Galvanized_Steel", ("box", (12.0, Y0 - 0.12, 2.95), (0.12, 0.24, 0.06), (0, 0, 0)))

    # Sign boards (pt-BR): shop name above the shutter and a "Fechado" card on it
    b.add("Sign_Board_Red", ("box", (12.0, Y0 - 0.02, 2.56), (2.0, 0.04, 0.32), (0, 0, 0)))
    b.add("Plastic_White", ("box", (12.0, Y0 + 0.055, 1.5), (0.62, 0.02, 0.22), (0, 0, 0.0)))
    b.flush()

    text_obj("SIGN_PTBR_Armarinho", "Armarinho", 0.2, 12.0, 2.56, Y0 - 0.045,
             cols["19_Signage_PTBR"], "Sign_Text_Cream")
    text_obj("SIGN_PTBR_Fechado", "Fechado", 0.12, 12.0, 1.5, Y0 + 0.04,
             cols["19_Signage_PTBR"], "Sign_Text_Dark")


def build_house_3(cols):
    """Single storey, weathered pink, mono-pitch corrugated roof on timber purlins.
    Footprint 6.0 x 3.2 m, behind the hero house."""
    X0, X1, Y0, Y1 = 2.0, 8.0, 11.6, 14.8
    b = Bundle("BLD_Residential_003", cols["03_Residential_Buildings"])

    face(b, "Paint_Pink_Weathered", "y", Y0, -1, X0, X1, 0.0, 2.7,
         [("win", 2.6, 3.6, 1.0, 2.0), ("door_wood", 4.4, 5.3, 0.0, 2.1), ("win", 6.2, 7.4, 1.0, 2.0)])
    face(b, "Plaster_Old_White", "x", X0, -1, Y0, Y1, 0.0, 2.7, [("win", 12.8, 13.6, 1.2, 2.0)])
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 0.0, 2.7, [("win", 12.6, 13.4, 1.2, 2.0)])
    face(b, "Concrete_Gray", "y", Y1, +1, X0, X1, 0.0, 2.7)
    corner_columns(b, X0, X1, Y0, Y1, 0.0, 2.7, s=0.22, proud=0.015)
    # North upstand carrying the high side of the roof
    face(b, "Brick_Red", "y", Y1, +1, X0, X1, 2.7, 3.3)

    # Sloping gable infill on both side walls (rotated wall segment, 2.7 m south -> 3.3 m north)
    tilt = math.atan(0.6 / 3.2)
    wedge_len = 3.2 / math.cos(tilt)
    for wx, key in ((X0 + WALL_T / 2, "Plaster_Old_White"), (X1 - WALL_T / 2, "Brick_Red")):
        b.add(key, ("box", (wx, 13.2, 2.643), (WALL_T, wedge_len, 0.7), (tilt, 0, 0)))

    # Purlins and roof sheet with overhang
    rmat = Euler((tilt, 0.0, 0.0)).to_matrix()
    roof_c = Vector((5.0, 13.1, 3.14))
    for ly in (-1.7, -0.6, 0.6, 1.7):
        pc = roof_c + rmat @ Vector((0.0, ly, -0.075))
        b.add("Wood_Weathered", ("box", tuple(pc), (6.5, 0.07, 0.1), (tilt, 0, 0)))
    corrugated_sheet(b, tuple(roof_c), 6.7, 4.1, tilt)
    # Bricks and a tyre weighing the sheets down
    for lx, ly in ((-2.6, -1.2), (-0.4, 0.9), (1.9, -0.3), (2.7, 1.4)):
        pc = roof_c + rmat @ Vector((lx, ly, 0.1))
        b.add("Brick_Red", ("box", tuple(pc), (0.23, 0.11, 0.07), (tilt, 0, 0.4 * lx)))
    pc = roof_c + rmat @ Vector((0.8, -1.0, 0.16))
    b.add("Tire_Rubber", ("cyl", tuple(pc), 0.33, 0.33, 0.2, (tilt, 0, 0)))
    # Rusty replacement patch sheet
    pc = roof_c + rmat @ Vector((-1.6, 0.4, 0.07))
    b.add("Rust_Metal", ("box", tuple(pc), (1.1, 1.6, 0.02), (tilt, 0, 0.05)))

    # Door step, bench, junction box, gas cylinder nook
    b.add("Concrete_Gray", ("box", (4.85, Y0 - 0.2, 0.06), (1.2, 0.4, 0.12), (0, 0, 0)))
    for bx in (6.35, 7.25):
        b.add("Concrete_Gray", ("box", (bx, Y0 - 0.2, 0.2), (0.2, 0.3, 0.4), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", (6.8, Y0 - 0.2, 0.43), (1.3, 0.32, 0.05), (0, 0, 0)))
    b.add("Plastic_White", ("box", (7.75, Y0 - 0.05, 2.45), (0.2, 0.1, 0.25), (0, 0, 0)))
    b.add("Galvanized_Steel", ("cyl", (2.12, Y0 - 0.06, 1.35), 0.04, 0.04, 2.7, (0, 0, 0)))

    b.add("Sign_Board_Blue", ("box", (3.1, Y0 - 0.02, 2.34), (1.3, 0.04, 0.28), (0, 0, 0)))
    b.flush()

    text_obj("SIGN_PTBR_Vende_se_gelo", "Vende-se gelo", 0.13, 3.1, 2.34, Y0 - 0.045,
             cols["19_Signage_PTBR"], "Sign_Text_Cream")


def build_house_4(cols):
    """Narrow three-level house: white plaster ground floor, faded blue first storey with a
    brick-parapet balcony, and a third level still under construction. Footprint 4.8 x 4.2 m."""
    X0, X1, Y0, Y1 = 10.0, 14.8, 10.6, 14.8
    b = Bundle("BLD_Residential_004", cols["03_Residential_Buildings"])

    face(b, "Plaster_Old_White", "y", Y0, -1, X0, X1, 0.0, 2.8,
         [("door", 10.6, 11.5, 0.0, 2.2), ("win", 12.4, 13.6, 1.0, 2.1)])
    face(b, "Plaster_Old_White", "x", X0, -1, Y0, Y1, 0.0, 2.8, [("win", 12.4, 13.2, 1.2, 2.0)])
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 0.0, 2.8)
    face(b, "Brick_Red", "y", Y1, +1, X0, X1, 0.0, 2.8)
    b.add("Concrete_Gray", ("box", (12.4, 12.7, 2.9), (4.9, 4.3, 0.2), (0, 0, 0)))

    face(b, "Paint_Blue_Faded", "y", Y0, -1, X0, X1, 3.0, 5.7,
         [("door_wood", 11.0, 11.9, 3.0, 5.1), ("win", 12.8, 13.8, 3.9, 4.9)])
    face(b, "Paint_Blue_Faded", "x", X0, -1, Y0, Y1, 3.0, 5.7, [("win", 12.0, 13.0, 3.9, 4.9)])
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 3.0, 5.7, [("win", 12.2, 13.0, 4.0, 4.8)])
    face(b, "Brick_Red", "y", Y1, +1, X0, X1, 3.0, 5.7)
    b.add("Concrete_Gray", ("box", (12.4, 12.7, 5.8), (4.9, 4.3, 0.2), (0, 0, 0)))

    corner_columns(b, X0, X1, Y0, Y1, 0.0, 5.7)
    # Third level under construction: columns, two walls part-built, starter bars
    corner_columns(b, X0, X1, Y0, Y1, 5.9, 7.6, proud=0.0)
    face(b, "Brick_Red", "y", Y1, +1, X0, X1, 5.9, 7.1, [])
    face(b, "Brick_Red", "x", X1, +1, Y0, Y1, 5.9, 6.8, [])
    face(b, "Brick_Red", "x", X0, -1, 12.6, Y1, 5.9, 6.5, [])
    for cx, cy in ((X0 + 0.125, Y0 + 0.125), (X1 - 0.125, Y0 + 0.125), (X0 + 0.125, Y1 - 0.125), (X1 - 0.125, Y1 - 0.125)):
        rebar_stubs(b, cx, cy, 7.6, 0.8)
    # Brick pallet, sand heap stand-in (cement bags), leaning sheet, dish
    for i in range(12):
        b.add("Brick_Red", ("box", (11.0 + 0.24 * (i % 3), 13.6 + 0.12 * ((i // 3) % 2), 5.935 + 0.07 * (i // 6)),
                            (0.23, 0.11, 0.07), (0, 0, 0)))
    b.add("Plastic_White", ("box", (13.4, 11.4, 5.98), (0.6, 0.4, 0.16), (0, 0, 0.3)))
    b.add("Corrugated_Metal", ("box", (14.45, 12.4, 6.5), (0.03, 1.6, 1.2), (0, -0.2, 0)))
    b.add("Galvanized_Steel", ("box", (10.4, 11.0, 6.4), (0.05, 0.05, 1.0), (0, 0, 0)))
    b.add("Plastic_White", ("cyl", (10.4, 10.95, 7.0), 0.05, 0.4, 0.15, (0.6, 0, 0.3)))

    # Balcony: slab, corbels, low brick parapet with concrete coping, laundry over the edge
    b.add("Concrete_Gray", ("box", (11.45, 10.2, 2.94), (1.8, 0.8, 0.12), (0, 0, 0)))
    for cx in (10.75, 12.15):
        b.add("Concrete_Gray", ("box", (cx, 10.3, 2.8), (0.14, 0.6, 0.18), (0, 0, 0)))
    b.add("Brick_Red", ("box", (11.45, 9.855, 3.45), (1.8, 0.11, 0.9), (0, 0, 0)))
    b.add("Brick_Red", ("box", (10.605, 10.2, 3.45), (0.11, 0.8, 0.9), (0, 0, 0)))
    b.add("Brick_Red", ("box", (12.295, 10.2, 3.45), (0.11, 0.8, 0.9), (0, 0, 0)))
    b.add("Concrete_Gray", ("box", (11.45, 9.855, 3.92), (1.86, 0.15, 0.04), (0, 0, 0)))
    b.add("Fabric_Yellow", ("box", (11.2, 9.79, 3.62), (0.5, 0.012, 0.55), (0, 0, 0)))
    b.add("Fabric_Blue", ("box", (11.85, 9.79, 3.68), (0.4, 0.012, 0.45), (0, 0, 0)))

    # Drainpipe, meter box, door step
    b.add("Galvanized_Steel", ("cyl", (X1 - 0.3, Y0 - 0.06, 2.95), 0.045, 0.045, 5.9, (0, 0, 0)))
    b.add("Plastic_White", ("box", (11.85, Y0 - 0.05, 1.5), (0.22, 0.1, 0.32), (0, 0, 0)))
    b.add("Concrete_Gray", ("box", (11.05, Y0 - 0.18, 0.05), (1.1, 0.36, 0.1), (0, 0, 0)))
    b.flush()


def build_passage_details(cols):
    """Clothesline across the side passage and small clutter kept against walls."""
    b = Bundle("PROP_Passage", cols["16_Street_Props"])
    add_cable(b, (8.0, 8.8, 5.3), (10.4, 8.8, 5.3), sag=0.08, radius=0.006, n=6)
    for x, key, w, h in ((8.7, "Fabric_Red", 0.45, 0.6), (9.3, "Plastic_White", 0.5, 0.45), (9.9, "Fabric_Blue", 0.4, 0.65)):
        b.add(key, ("box", (x, 8.8, 5.24 - h / 2.0), (w, 0.012, h), (0, 0, 0)))
    # Gas cylinder and crate by house 2's back door; buckets by house 3
    b.add("Rust_Metal", ("cyl", (12.3, 9.4, 0.3), 0.16, 0.16, 0.6, (0, 0, 0)))
    b.add("Galvanized_Steel", ("cyl", (12.3, 9.4, 0.65), 0.06, 0.05, 0.1, (0, 0, 0)))
    b.add("Wood_Weathered", ("box", (14.3, 9.5, 0.2), (0.6, 0.45, 0.4), (0, 0, 0.1)))
    b.add("Plastic_Blue", ("cyl", (2.5, 11.3, 0.16), 0.19, 0.15, 0.32, (0, 0, 0)))
    b.add("Plastic_White", ("cyl", (2.95, 11.35, 0.16), 0.19, 0.15, 0.32, (0, 0, 0)))
    # Concrete blocks stacked against the hero house's back wall
    for i in range(4):
        b.add("Concrete_Gray", ("box", (3.2 + 0.42 * (i % 2), 10.14, 0.1 + 0.2 * (i // 2)), (0.39, 0.19, 0.19), (0, 0, 0)))
    b.flush()


def build_alley_props(cols):
    b = Bundle("PROP_Street", cols["16_Street_Props"])
    # Bin and crates kept against the house wall, clear of the doorway
    b.add("Rust_Metal", ("cyl", (2.5, 3.1, 0.45), 0.28, 0.28, 0.9, (0, 0, 0)))
    b.add("Wood_Weathered", ("box", (2.25, 3.2, 0.2), (0.6, 0.5, 0.4), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", (2.3, 3.22, 0.6), (0.55, 0.45, 0.38), (0, 0, 0.08)))
    # Bucket, tyres, loose bricks, concrete block, plastic chair
    b.add("Plastic_White", ("cyl", (10.7, 3.35, 0.15), 0.19, 0.16, 0.3, (0, 0, 0)))
    for z in (0.1, 0.3, 0.5):
        b.add("Tire_Rubber", ("cyl", (13.0, 2.0, z), 0.33, 0.33, 0.2, (0, 0, 0)))
    b.add("Brick_Red", ("box", (9.4, 2.1, 0.035), (0.23, 0.11, 0.07), (0, 0, 0)))
    b.add("Brick_Red", ("box", (9.7, 2.05, 0.035), (0.23, 0.11, 0.07), (0, 0, 0.3)))
    b.add("Brick_Red", ("box", (9.45, 2.0, 0.105), (0.23, 0.11, 0.07), (0, 0, 0.1)))
    b.add("Concrete_Gray", ("box", (6.0, 3.25, 0.1), (0.4, 0.2, 0.2), (0, 0, 0)))
    b.add("Chair_Plastic_Red", ("box", (14.6, 3.25, 0.45), (0.42, 0.42, 0.04), (0, 0, 0)))
    b.add("Chair_Plastic_Red", ("box", (14.6, 3.05, 0.68), (0.42, 0.03, 0.4), (0, 0, 0)))
    for dx, dy in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18)):
        b.add("Chair_Plastic_Red", ("box", (14.6 + dx, 3.25 + dy, 0.225), (0.03, 0.03, 0.45), (0, 0, 0)))
    # Utility poles on the south side of the alley, with cross-arms
    for px in (0.6, 14.4):
        b.add("Concrete_Gray", ("box", (px, 1.25, 3.6), (0.22, 0.22, 7.2), (0, 0, 0)))
        b.add("Concrete_Gray", ("box", (px, 1.25, 6.45), (1.2, 0.12, 0.12), (0, 0, 0)))
    b.flush()


def build_electrical(cols):
    b = Bundle("PROP_Electrical", cols["17_Electrical_Network"])
    # Pole-to-pole cable bundle across the alley with sag
    for dy, dz in ((-0.05, 0.0), (0.0, 0.0), (0.05, 0.0)):
        add_cable(b, (0.6, 1.25 + dy, 6.35 + dz), (14.4, 1.25 + dy, 6.35 + dz), sag=0.9, n=14)
    # Pole to house junction boxes, two drops
    add_cable(b, (0.6, 1.25, 6.35), (4.6, 3.52, 5.5), sag=0.3, n=8)
    add_cable(b, (0.6, 1.25, 6.2), (2.7, 3.52, 5.4), sag=0.25, n=8)
    # East pole to house 2, then on to house 4 and house 3
    add_cable(b, (14.4, 1.25, 6.35), (10.8, 3.55, 5.3), sag=0.3, n=8)
    add_cable(b, (14.4, 1.25, 6.2), (14.5, 3.55, 5.4), sag=0.15, n=6)
    add_cable(b, (10.45, 9.1, 5.5), (10.05, 10.65, 5.3), sag=0.12, n=5)
    add_cable(b, (8.0, 9.8, 5.6), (7.8, 11.55, 2.62), sag=0.25, n=8)
    add_cable(b, (10.0, 11.0, 5.2), (7.9, 11.6, 2.65), sag=0.2, n=8)
    b.flush()


def build_scene_lighting_and_cameras(cols):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World_Afternoon")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.70, 0.86, 1.0)
    bg.inputs[1].default_value = 1.0
    scene.world = world

    sun_data = bpy.data.lights.new("SUN_Afternoon", "SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(1.5)
    sun = bpy.data.objects.new("SUN_Afternoon", sun_data)
    sun.rotation_euler = (math.radians(60.0), 0.0, math.radians(25.0))
    cols["22_Lighting"].objects.link(sun)

    cams = {}

    def make_cam(name, loc, target=None, lens=35.0, ortho=None):
        cam_data = bpy.data.cameras.new(name)
        if ortho:
            cam_data.type = "ORTHO"
            cam_data.ortho_scale = ortho
        else:
            cam_data.lens = lens
        cam = bpy.data.objects.new(name, cam_data)
        cam.location = loc
        cam.rotation_euler = look_rotation(loc, target) if target else (0.0, 0.0, 0.0)
        cols["22_Lighting"].objects.link(cam)
        cams[name] = cam
        return cam

    # Eye height ~1.65 m inside the alley
    # Whole hero facade (8.8 m tall) from the south side of the alley block, camera level at 4.4 m,
    # 20 mm lens at ~10.4 m distance. Eye-level shots are separate.
    make_cam("CAM_Street_Facade", (5.0, -6.0, 4.4), target=(5.0, 6.0, 4.4), lens=20.0)
    make_cam("CAM_Eye_Alley_East", (4.6, 1.7, 1.65), target=(4.6, 5.0, 3.0), lens=24.0)
    make_cam("CAM_Eye_Alley_West", (0.9, 1.7, 1.65), target=(5.0, 4.0, 2.8), lens=24.0)
    make_cam("CAM_Elevated_3Q", (-3.5, -4.0, 9.0), target=(5.0, 6.0, 3.0), lens=40.0)
    make_cam("CAM_Block_Overview", (-8.0, -10.0, 15.0), target=(7.5, 7.0, 2.5), lens=28.0)
    make_cam("CAM_Block_Overview_NE", (24.0, 25.0, 14.0), target=(7.5, 8.0, 2.5), lens=28.0)
    make_cam("CAM_Eye_Alley_Long", (0.4, 2.7, 1.65), target=(14.0, 3.3, 2.8), lens=20.0)
    make_cam("CAM_Eye_House2", (9.2, 1.75, 1.65), target=(12.8, 3.6, 2.6), lens=18.0)
    make_cam("CAM_Eye_Side_Passage", (9.7, 2.3, 1.65), target=(9.75, 9.5, 2.9), lens=18.0)
    make_cam("CAM_Eye_Back_Passage", (9.6, 10.75, 1.65), target=(3.5, 11.5, 1.8), lens=18.0)
    make_cam("CAM_Eye_House4", (8.6, 9.6, 1.65), target=(12.0, 10.6, 3.2), lens=18.0)
    make_cam("CAM_Top_Ortho", (7.5, 7.5, 40.0), target=(7.5, 7.5, 0.0), ortho=17.0)
    scene.camera = cams["CAM_Street_Facade"]


def render_previews(render_dir):
    scene = bpy.context.scene
    render_dir.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    for engine in ("BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    shots = [
        ("CAM_Street_Facade", "stage1_street_facade.png"),
        ("CAM_Eye_Alley_East", "stage1_eye_alley_east.png"),
        ("CAM_Eye_Alley_West", "stage1_eye_alley_west.png"),
        ("CAM_Elevated_3Q", "stage1_elevated_3q.png"),
        ("CAM_Top_Ortho", "stage1_top_ortho.png"),
        ("CAM_Block_Overview", "stage1_block_overview.png"),
        ("CAM_Block_Overview_NE", "stage1_block_overview_ne.png"),
        ("CAM_Eye_Alley_Long", "stage1_eye_alley_long.png"),
        ("CAM_Eye_House2", "stage1_eye_house2.png"),
        ("CAM_Eye_Side_Passage", "stage1_eye_side_passage.png"),
        ("CAM_Eye_Back_Passage", "stage1_eye_back_passage.png"),
        ("CAM_Eye_House4", "stage1_eye_house4.png"),
    ]
    for cam_name, fname in shots:
        scene.camera = bpy.data.objects[cam_name]
        square = bpy.data.objects[cam_name].data.type == "ORTHO"
        scene.render.resolution_x = 1200 if square else 1600
        scene.render.resolution_y = 1200 if square else 900
        scene.render.filepath = str(render_dir / fname)
        bpy.ops.render.render(write_still=True)


def build(out_path, render_dir=None):
    out_path = Path(out_path)
    random.seed(SEED)
    reset_scene()
    make_materials()
    cols = make_collections()
    build_terrain(cols)
    build_hero_house(cols)
    build_house_2(cols)
    build_house_3(cols)
    build_house_4(cols)
    build_passage_details(cols)
    build_alley_props(cols)
    build_electrical(cols)
    build_scene_lighting_and_cameras(cols)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path.resolve()))
    if render_dir is not None:
        render_previews(Path(render_dir))
    counts = {
        "objects": len(bpy.data.objects),
        "meshes": sum(1 for o in bpy.data.objects if o.type == "MESH"),
        "materials": len(bpy.data.materials),
        "saved": str(out_path.resolve()),
    }
    print("STAGE1_BUILD", counts)
    return counts


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--out") + 1] if "--out" in argv else "favela_stage1.blend"
    render = argv[argv.index("--render") + 1] if "--render" in argv else None
    build(out, render)


if __name__ == "__main__":
    main()
