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
    if kind == "door":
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


def build_alley_props(cols):
    b = Bundle("PROP_Street", cols["16_Street_Props"])
    # Bin and crates kept against the house wall, clear of the doorway
    b.add("Rust_Metal", ("cyl", (2.5, 3.1, 0.45), 0.28, 0.28, 0.9, (0, 0, 0)))
    b.add("Wood_Weathered", ("box", (2.25, 3.2, 0.2), (0.6, 0.5, 0.4), (0, 0, 0)))
    b.add("Wood_Weathered", ("box", (2.3, 3.22, 0.6), (0.55, 0.45, 0.38), (0, 0, 0.08)))
    # Bucket, tyres, loose bricks, concrete block, plastic chair
    b.add("Plastic_White", ("cyl", (9.9, 3.3, 0.15), 0.19, 0.16, 0.3, (0, 0, 0)))
    for z in (0.1, 0.3, 0.5):
        b.add("Tire_Rubber", ("cyl", (13.0, 2.0, z), 0.33, 0.33, 0.2, (0, 0, 0)))
    b.add("Brick_Red", ("box", (9.4, 2.1, 0.035), (0.23, 0.11, 0.07), (0, 0, 0)))
    b.add("Brick_Red", ("box", (9.7, 2.05, 0.035), (0.23, 0.11, 0.07), (0, 0, 0.3)))
    b.add("Brick_Red", ("box", (9.45, 2.0, 0.105), (0.23, 0.11, 0.07), (0, 0, 0.1)))
    b.add("Concrete_Gray", ("box", (6.0, 3.25, 0.1), (0.4, 0.2, 0.2), (0, 0, 0)))
    b.add("Chair_Plastic_Red", ("box", (13.8, 3.25, 0.45), (0.42, 0.42, 0.04), (0, 0, 0)))
    b.add("Chair_Plastic_Red", ("box", (13.8, 3.05, 0.68), (0.42, 0.03, 0.4), (0, 0, 0)))
    for dx, dy in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18)):
        b.add("Chair_Plastic_Red", ("box", (13.8 + dx, 3.25 + dy, 0.225), (0.03, 0.03, 0.45), (0, 0, 0)))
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
    ]
    for cam_name, fname in shots:
        scene.camera = bpy.data.objects[cam_name]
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
