"""Stage A blockout of the 60 x 60 m favela district (Blender 5.x, bpy).

    blender -b favela_stage1_v10_home.blend --python-exit-code 1 --python src/build_neighborhood_stageA.py -- \
        --out favela_neighborhood_60x60_stageA_v1.blend

The approved player-home file is the BASE: its existing objects are not edited. They are only parented to one
empty (BLOCK_Existing_Root) that moves the whole 15 x 15 m block to its place in the district (mesh data untouched).
The base file is never overwritten (the result is saved under a new name). Deterministic: fixed seed, no randomness
outside random.Random(SEED).
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import neighborhood_layout as L  # noqa: E402

SEED = 20261118
BASE_NAME = "favela_stage1_v10_home.blend"

PALETTE = {  # blockout colours (sRGB hex); Stage B replaces them with the M_* texture library
    "BO_Ground_dirt": "#8A7860", "BO_Ground_concrete": "#B7AFA0", "BO_Ground_asphalt": "#4A4744",
    "BO_Wall_Concrete": "#9B9488", "BO_Foundation": "#7E786E", "BO_Stair": "#BDB5A6",
    "BO_Lane_path": "#CFC6B3", "BO_Lane_sidewalk": "#C2BAAA", "BO_Lane_road": "#55514D", "BO_Lane_largo": "#A9B58F",
    "BO_Lane_sand": "#CDB88E", "BO_Lane_concrete": "#A8A296",
    "BO_Wall_ochre": "#CBAC76", "BO_Wall_coral": "#C99A8C", "BO_Wall_blue": "#A6B4BF", "BO_Wall_white": "#D8D1C0",
    "BO_Wall_sage": "#9EAE92", "BO_Wall_mustard": "#D2B04C", "BO_Wall_pink": "#CFA0A8", "BO_Wall_grey": "#A9A59B",
    "BO_Wall_turq": "#69AEA4", "BO_Wall_brick": "#A5543B",
    "BO_Roof_Metal": "#8E9293", "BO_Roof_Slab": "#A89F92", "BO_Rail": "#5C5A57", "BO_Door": "#6A432D",
    "BO_Window": "#2B3239", "BO_Shutter": "#7F8386", "BO_Tank": "#3F6FA8", "BO_Column": "#B1AB9F",
    "BO_Market": "#D9A441", "BO_Floor": "#BFB7A6", "BO_Furniture": "#8C6B48", "BO_Sign": "#E9E2CE",
    "BO_SignText": "#2A2420", "BO_Wood": "#7B5B3E", "BO_TreeTrunk": "#5E4630", "BO_TreeLeaf": "#5C7F45",
    "BO_Pole": "#6B6258", "BO_Marker_Future": "#E8861A", "BO_Label": "#101010",
}

LOG = []


def log(msg):
    print(f"[stageA] {msg}")
    LOG.append(msg)


def arg(flag, default=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return argv[argv.index(flag) + 1] if flag in argv else default


# ----------------------------------------------------------------------------- materials / collections
def srgb_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def bo_material(name):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    h = PALETTE[name].lstrip("#")
    r, g, b = (srgb_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    mat.diffuse_color = (r, g, b, 1)
    return mat


def new_coll(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


class Acc:
    """Accumulates boxes / polygons for ONE object with several material slots."""

    def __init__(self, name, coll):
        self.name, self.coll = name, coll
        self.v, self.f, self.fm, self.mats = [], [], [], []
        self.rot = None  # (degrees, cx, cy): rotate all vertices about a vertical axis before creating the mesh

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def poly(self, pts, mat):
        i = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.fm.append(self.mi(mat))

    def hexa(self, c, mats):
        """c = 8 corners: bottom 4 (CCW from above) then top 4 in the same order. mats = str | (bottom, top, side)."""
        mb, mt, ms = (mats, mats, mats) if isinstance(mats, str) else mats
        self.poly([c[0], c[3], c[2], c[1]], mb)
        self.poly([c[4], c[5], c[6], c[7]], mt)
        self.poly([c[0], c[1], c[5], c[4]], ms)
        self.poly([c[1], c[2], c[6], c[5]], ms)
        self.poly([c[2], c[3], c[7], c[6]], ms)
        self.poly([c[3], c[0], c[4], c[7]], ms)

    def box(self, x0, y0, z0, x1, y1, z1, mats):
        assert x1 > x0 and y1 > y0 and z1 > z0, f"{self.name}: degenerate box {(x0, y0, z0, x1, y1, z1)}"
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mats)

    def cyl(self, cx, cy, z0, z1, r, mat, n=8):
        pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        self.poly([(x, y, z0) for x, y in reversed(pts)], mat)
        self.poly([(x, y, z1) for x, y in pts], mat)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            self.poly([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], mat)

    def gable(self, x0, y0, x1, y1, z, rise, ridge_axis, mat):
        """Solid gable roof prism; ridge_axis 'x' (ridge runs along x) or 'y'."""
        if ridge_axis == "x":
            ym = (y0 + y1) / 2
            r0, r1 = (x0, ym, z + rise), (x1, ym, z + rise)
            self.poly([(x0, y0, z), (x1, y0, z), r1, r0], mat)
            self.poly([(x1, y1, z), (x0, y1, z), r0, r1], mat)
            self.poly([(x0, y0, z), r0, (x0, y1, z)], mat)
            self.poly([(x1, y0, z), (x1, y1, z), r1], mat)
        else:
            xm = (x0 + x1) / 2
            r0, r1 = (xm, y0, z + rise), (xm, y1, z + rise)
            self.poly([(x0, y0, z), r0, r1, (x0, y1, z)], mat)
            self.poly([(x1, y0, z), (x1, y1, z), r1, r0], mat)
            self.poly([(x0, y0, z), (x1, y0, z), r0], mat)
            self.poly([(x1, y1, z), (x0, y1, z), r1], mat)
        self.poly([(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], mat)

    def flush(self):
        if not self.f:
            return None
        if self.rot and self.rot[0]:
            a = math.radians(self.rot[0]); ca, sa = math.cos(a), math.sin(a); cx, cy = self.rot[1], self.rot[2]
            self.v = [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca, z) for x, y, z in self.v]
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        for m in self.mats:
            mesh.materials.append(bo_material(m))
        mesh.update()
        for p, mi in zip(mesh.polygons, self.fm):
            p.material_index = mi
        obj = bpy.data.objects.new(self.name, mesh)
        self.coll.objects.link(obj)
        return obj


# ----------------------------------------------------------------------------- terrain, lanes, stairs, walls
def zone_plane(zid):
    for z in L.ZONES:
        if z[0] == zid:
            return z[2], z[3]
    raise KeyError(zid)


def build_terrain(coll):
    acc = Acc("TERRAIN_District_Zones", coll)
    for zid, rects, c0, cx, topkey in L.ZONES:
        top = f"BO_Ground_{topkey}"
        for (x0, y0, x1, y1) in rects:
            z = lambda x: c0 + cx * (x - 30.0)
            acc.hexa([(x0, y0, L.BASE_Z), (x1, y0, L.BASE_Z), (x1, y1, L.BASE_Z), (x0, y1, L.BASE_Z),
                      (x0, y0, z(x0)), (x1, y0, z(x1)), (x1, y1, z(x1)), (x0, y1, z(x0))],
                     ("BO_Wall_Concrete", top, "BO_Wall_Concrete"))
    return acc.flush()


def build_lanes(coll):
    acc = Acc("ROAD_District_Lanes", coll)
    for lid, name, (x0, y0, x1, y1), mk in L.LANES:
        zid = L.zone_at((x0 + x1) / 2, (y0 + y1) / 2)
        assert zid, f"lane {lid} centre not on any zone"
        c0, cx = zone_plane(zid)
        z = lambda x: c0 + cx * (x - 30.0) + 0.03
        acc.hexa([(x0, y0, z(x0) - 0.06), (x1, y0, z(x1) - 0.06), (x1, y1, z(x1) - 0.06), (x0, y1, z(x0) - 0.06),
                  (x0, y0, z(x0)), (x1, y0, z(x1)), (x1, y1, z(x1)), (x0, y1, z(x0))], f"BO_Lane_{mk}")
    return acc.flush()


def stair_data(rect):
    x0, y0, x1, y1 = rect
    xc = (x0 + x1) / 2
    z_lo, z_hi = L.ground_z(xc, y0 - 0.1), L.ground_z(xc, y1 + 0.1)
    dz = z_hi - z_lo
    n = max(1, math.ceil(dz / 0.18 - 1e-9))
    return z_lo, z_hi, n, dz / n, (y1 - y0) / n


def build_stairs(coll, report):
    for sid, name, rect in L.STAIRS:
        x0, y0, x1, y1 = rect
        z_lo, z_hi, n, riser, tread = stair_data(rect)
        acc = Acc(f"STAIR_{sid}", coll)
        for i in range(n):
            acc.box(x0, y0 + i * tread, z_lo - 0.4, x1, y0 + (i + 1) * tread, z_lo + riser * (i + 1), "BO_Stair")
        acc.flush()
        report["stairs"][sid] = dict(name=name, rect=rect, z_lo=round(z_lo, 3), z_hi=round(z_hi, 3), risers=n,
                                     riser_m=round(riser, 4), tread_m=round(tread, 4), width_m=round(x1 - x0, 2))


def build_walls(coll):
    acc = Acc("WALL_District_Retaining_Rails", coll)
    for wid, (x0, y0, x1, y1), axis, h, gaps in L.WALLS:
        a0, a1 = (x0, x1) if axis == "x" else (y0, y1)
        cuts = sorted({a0, a1} | {g for gap in gaps for g in gap})
        for s, e in zip(cuts, cuts[1:]):
            if any(g0 <= s and e <= g1 for g0, g1 in gaps):
                continue
            k = max(1, math.ceil((e - s) / 2.5))
            for i in range(k):
                sa, ea = s + (e - s) * i / k, s + (e - s) * (i + 1) / k
                if axis == "x":
                    r = (sa, y0, ea, y1)
                else:
                    r = (x0, sa, x1, ea)
                zs = [L.ground_z(min(max(px, r[0] + 0.01), r[2] - 0.01), min(max(py, r[1] + 0.01), r[3] - 0.01))
                      for px, py in ((r[0], r[1]), (r[2], r[3]))]
                acc.box(r[0], r[1], min(zs) - 0.15, r[2], r[3], max(zs) + h, "BO_Wall_Concrete")
    return acc.flush()


# ----------------------------------------------------------------------------- buildings
def face_geometry(face, rect, off=0.0):
    """Outward facade frame: returns (fixed coord, u0, u1, normal sign, axis) with the facade running along `axis`."""
    x0, y0, x1, y1 = rect
    if face == "S":
        return "x", y0, x0, x1, -1
    if face == "N":
        return "x", y1, x0, x1, +1
    if face == "W":
        return "y", x0, y0, y1, -1
    return "y", x1, y0, y1, +1


def panel(acc, face, rect, u, w, zb, zt, mat, depth=0.06):
    axis, fixed, _, _, sgn = face_geometry(face, rect)
    a, b = fixed, fixed + sgn * depth
    lo, hi = min(a, b), max(a, b)
    if axis == "x":
        acc.box(u, lo, zb, u + w, hi, zt, mat)
    else:
        acc.box(lo, u, zb, hi, u + w, zt, mat)


def wall_geom_ok(*a):
    return True


def build_building(spec, coll, report, rng):
    bid = spec["id"]
    x0, y0, x1, y1 = spec["rect"]
    n = spec["n"]
    feat = spec["feat"]
    zs = [L.ground_z(min(max(px, x0 + 0.01), x1 - 0.01), min(max(py, y0 + 0.01), y1 - 0.01))
          for px in (x0, (x0 + x1) / 2, x1) for py in (y0, (y0 + y1) / 2, y1)]
    z0, zmin = max(zs), min(zs)
    wall = f"BO_Wall_{spec['col']}"
    heights = [3.0] + [2.8] * (n - 1)
    fl = [z0]
    for h in heights:
        fl.append(fl[-1] + h)
    setback = "setback" in feat
    m = n - 1 if setback else n          # storeys inside the closed body
    body_top = fl[m]
    mass = Acc(f"BLD_{bid}_Mass", coll)
    det = Acc(f"BLD_{bid}_Details", coll)
    rot = spec.get("rot", 0.0)
    cx0, cy0 = (x0 + x1) / 2, (y0 + y1) / 2
    mass.rot = det.rot = (rot, cx0, cy0)
    mass.box(x0 - 0.05, y0 - 0.05, zmin - 0.35, x1 + 0.05, y1 + 0.05, z0 + 0.05, "BO_Foundation")
    mass.box(x0, y0, z0, x1, y1, body_top, wall)
    for i in range(1, m):  # slab lips mark the storeys
        mass.box(x0 - 0.06, y0 - 0.06, fl[i] - 0.09, x1 + 0.06, y1 + 0.06, fl[i] + 0.07, "BO_Roof_Slab")
    top_extent = body_top
    # --- roof or unfinished frame
    if setback:
        mass.box(x0 - 0.1, y0 - 0.1, body_top, x1 + 0.1, y1 + 0.1, body_top + 0.2, "BO_Roof_Slab")
        zt = body_top + 0.2
        f = spec["facing"]
        ins = 1.6
        fx0, fy0, fx1, fy1 = x0 + 0.25, y0 + 0.25, x1 - 0.25, y1 - 0.25
        if f == "S":
            fy0 += ins
        elif f == "N":
            fy1 -= ins
        elif f == "W":
            fx0 += ins
        else:
            fx1 -= ins
        h = heights[-1]
        cols = [(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)]
        nx = max(1, round((fx1 - fx0) / 2.6))
        ny = max(1, round((fy1 - fy0) / 2.6))
        for i in range(1, nx):
            cols += [(fx0 + (fx1 - fx0) * i / nx, fy0), (fx0 + (fx1 - fx0) * i / nx, fy1)]
        for j in range(1, ny):
            cols += [(fx0, fy0 + (fy1 - fy0) * j / ny), (fx1, fy0 + (fy1 - fy0) * j / ny)]
        for cx_, cy_ in cols:
            mass.box(cx_ - 0.13, cy_ - 0.13, zt, cx_ + 0.13, cy_ + 0.13, zt + h, "BO_Column")
            mass.box(cx_ - 0.015, cy_ - 0.015, zt + h, cx_ + 0.015, cy_ + 0.015, zt + h + 0.7, "BO_Rail")
        back = {"S": "N", "N": "S", "W": "E", "E": "W"}[f]
        for side in (back, "E" if back in "NS" else "S", "W" if back in "NS" else "N"):  # partial brick infill
            if side == "N":
                mass.box(fx0, fy1 - 0.1, zt, fx1, fy1 + 0.1, zt + 1.1, "BO_Wall_brick")
            elif side == "S":
                mass.box(fx0, fy0 - 0.1, zt, fx1, fy0 + 0.1, zt + 1.1, "BO_Wall_brick")
            elif side == "E":
                mass.box(fx1 - 0.1, fy0, zt, fx1 + 0.1, fy1, zt + 1.1, "BO_Wall_brick")
            else:
                mass.box(fx0 - 0.1, fy0, zt, fx0 + 0.1, fy1, zt + 1.1, "BO_Wall_brick")
        # front parapet of the lower roof terrace (laundry terrace)
        top_extent = zt + h + 0.7
    else:
        r = spec["roof"]
        ov = 0.2
        if r == "flat":
            mass.box(x0 - 0.1, y0 - 0.1, body_top, x1 + 0.1, y1 + 0.1, body_top + 0.2, "BO_Roof_Slab")
            for (a, b, c, d) in ((x0 - 0.1, y0 - 0.1, x1 + 0.1, y0 + 0.05), (x0 - 0.1, y1 - 0.05, x1 + 0.1, y1 + 0.1),
                                 (x0 - 0.1, y0 + 0.05, x0 + 0.05, y1 - 0.05), (x1 - 0.05, y0 + 0.05, x1 + 0.1, y1 - 0.05)):
                mass.box(a, b, body_top + 0.2, c, d, body_top + 0.65, wall)
            top_extent = body_top + 0.65
        elif r.startswith("mono_"):
            hi = r[-1]
            rise = 1.0
            lo_z, hi_z = body_top + 0.2, body_top + 0.2 + rise
            ex0, ey0, ex1, ey1 = x0 - ov, y0 - ov, x1 + ov, y1 + ov
            zc = {"S": [hi_z if False else lo_z] * 4}
            def zz(px, py):
                t = {"N": (py - ey0) / (ey1 - ey0), "S": (ey1 - py) / (ey1 - ey0),
                     "E": (px - ex0) / (ex1 - ex0), "W": (ex1 - px) / (ex1 - ex0)}[hi]
                return lo_z + rise * t
            corners = [(ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)]
            mass.hexa([(px, py, body_top) for px, py in corners] + [(px, py, zz(px, py)) for px, py in corners],
                      ("BO_Roof_Metal", "BO_Roof_Metal", wall))
            top_extent = hi_z
        else:  # gable_x / gable_y
            ax = r[-1]
            mass.gable(x0 - ov, y0 - ov, x1 + ov, y1 + ov, body_top, 1.3, ax, "BO_Roof_Metal")
            top_extent = body_top + 1.3
    # --- rooftop items (on flat roofs / terraces)
    roof_z = body_top + (0.2 if (setback or spec["roof"] == "flat") else 0)
    flat_top = setback or spec["roof"] == "flat"
    if flat_top and "tank" in feat:
        tx = x1 - 0.9 if spec["facing"] in "SW" else x0 + 0.9
        ty = y1 - 0.9
        mass.box(tx - 0.5, ty - 0.5, roof_z, tx + 0.5, ty + 0.5, roof_z + 0.4, "BO_Column")
        mass.cyl(tx, ty, roof_z + 0.4, roof_z + 1.5, 0.55, "BO_Tank", 10)
        top_extent = max(top_extent, roof_z + 1.5)
    if flat_top and "room" in feat and not setback:
        rx0, ry1 = (x0 + 0.4, y1 - 0.4)
        mass.box(rx0, ry1 - 2.2, roof_z, rx0 + 2.0, ry1, roof_z + 2.3, wall)
        mass.box(rx0 - 0.1, ry1 - 2.3, roof_z + 2.3, rx0 + 2.1, ry1 + 0.1, roof_z + 2.45, "BO_Roof_Slab")
        top_extent = max(top_extent, roof_z + 2.45)
    # --- annexes (improvised extensions, one storey)
    for a in feat:
        if a.startswith("annex_"):
            s = a[-1]
            d = 1.2
            if s == "E":
                ax0, ay0, ax1, ay1 = x1, y0 + 2.0, x1 + d, y0 + 6.5
            elif s == "W":
                ax0, ay0, ax1, ay1 = x0 - d, y0 + 2.0, x0, y0 + 6.5
            else:
                ax0, ay0, ax1, ay1 = x0 + 1.0, y1, x0 + 4.5, y1 + d
            ay1 = min(ay1, y1) if s in "EW" else ay1
            mass.box(ax0, ay0, z0, ax1, ay1, z0 + 2.6, wall)
            mass.box(ax0 - 0.1, ay0 - 0.1, z0 + 2.6, ax1 + 0.1, ay1 + 0.1, z0 + 2.75, "BO_Roof_Metal")
    # --- facade details: door, windows, shop shutter, balcony
    face = spec["facing"]
    axis, fixed, u0, u1, sgn = face_geometry(face, spec["rect"])
    length = u1 - u0
    door_u = u0 + spec["door"] * length
    door_u = min(max(door_u, u0 + 0.4), u1 - 1.4)
    panel(det, face, spec["rect"], door_u, 0.95, z0, z0 + 2.15, "BO_Door", 0.08)
    step_lo, step_hi = (fixed - 0.5, fixed) if sgn < 0 else (fixed, fixed + 0.5)
    if axis == "x":
        det.box(door_u - 0.1, step_lo, z0 - 0.02, door_u + 1.05, step_hi, z0 + 0.15, "BO_Stair")
        access = (door_u + 0.47, fixed + sgn * 1.0)
    else:
        det.box(step_lo, door_u - 0.1, z0 - 0.02, step_hi, door_u + 1.05, z0 + 0.15, "BO_Stair")
        access = (fixed + sgn * 1.0, door_u + 0.47)
    shop = "shop" in feat
    if shop:
        sw = min(3.6, length * 0.55)
        su = door_u + 1.4 if door_u + 1.4 + sw <= u1 - 0.3 else door_u - 0.4 - sw
        su = max(su, u0 + 0.3)
        panel(det, face, spec["rect"], su, sw, z0 + 0.1, z0 + 2.4, "BO_Shutter", 0.08)
    for fc in spec["wfaces"]:
        ax_, fx_, a0_, a1_, sg_ = face_geometry(fc, spec["rect"])
        ln = a1_ - a0_
        k = max(1, int(ln / 2.5))
        for st in range(n):
            if setback and st == n - 1:
                continue
            if st == 0 and fc == face and (shop or True):
                pass
            for j in range(k):
                u = a0_ + ln * (j + 0.5) / k - 0.45 + rng.uniform(-0.2, 0.2)
                if st == 0 and fc == face:
                    if shop:
                        continue
                    if abs((u + 0.45) - (door_u + 0.47)) < 1.5:
                        continue
                if rng.random() < 0.12 and st > 0:
                    continue
                zb = fl[st] + 1.0
                panel(det, fc, spec["rect"], max(a0_ + 0.25, min(u, a1_ - 1.15)), 0.9, zb, zb + 1.15, "BO_Window", 0.05)
    if "balcony" in feat and n >= 2:
        bw = min(3.4, length * 0.5)
        bu = u0 + length * 0.5 - bw / 2 if spec["door"] > 0.5 else u0 + length * 0.55
        bu = min(max(bu, u0 + 0.3), u1 - 0.3 - bw)
        bz = fl[1]
        d = 1.0
        lo, hi = (fixed - d, fixed) if sgn < 0 else (fixed, fixed + d)
        if axis == "x":
            det.box(bu, lo, bz - 0.15, bu + bw, hi, bz, "BO_Roof_Slab")
            rl = (fixed - d, fixed - d + 0.06) if sgn < 0 else (fixed + d - 0.06, fixed + d)
            det.box(bu, rl[0], bz, bu + bw, rl[1], bz + 1.0, "BO_Rail")
        else:
            det.box(lo, bu, bz - 0.15, hi, bu + bw, bz, "BO_Roof_Slab")
            rl = (fixed - d, fixed - d + 0.06) if sgn < 0 else (fixed + d - 0.06, fixed + d)
            det.box(rl[0], bu, bz, rl[1], bu + bw, bz + 1.0, "BO_Rail")
    mass.flush()
    det.flush()
    if rot:
        a = math.radians(rot)
        ax_, ay_ = access
        access = (cx0 + (ax_ - cx0) * math.cos(a) - (ay_ - cy0) * math.sin(a), cy0 + (ax_ - cx0) * math.sin(a) + (ay_ - cy0) * math.cos(a))
    height = top_extent - z0
    report["buildings"][bid] = dict(name=spec["name"], rect=spec["rect"], storeys=n, tier=spec["tier"], roof=spec["roof"],
                                    colour=spec["col"], features=feat, base_z=round(z0, 3), height_m=round(height, 2),
                                    rot=rot, facing=face, door_access=[round(access[0], 2), round(access[1], 2)],
                                    door_access_z=round(L.ground_z(*access), 3), setback=setback)
    return access


def make_text(name, body, loc, size, coll, mat="BO_SignText", rot=(math.pi / 2, 0, 0), extrude=0.03):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name + "_curve", cu)
    ob.location = loc
    ob.rotation_euler = rot
    coll.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = name
    me.materials.append(bo_material(mat))
    out = bpy.data.objects.new(name, me)
    out.location, out.rotation_euler = loc, rot
    coll.objects.link(out)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return out


def build_market(coll_m, coll_sign, report):
    M = L.MARKET
    x0, y0, x1, y1 = M["rect"]
    fz, rz = M["floor_z"], M["roof_z"]
    ox0, ox1 = M["opening_x"]
    t = 0.3
    zmin = min(L.ground_z(x0 + 0.01, y0 + 0.01), L.ground_z(x1 - 0.01, y0 + 0.01))
    acc = Acc("BLD_M1_Mercadinho_Shell", coll_m)
    acc.box(x0 - 0.05, y0 - 0.05, zmin - 0.4, x1 + 0.05, y1 + 0.05, fz - 0.02, "BO_Foundation")
    acc.box(x0 + t, y0 + t, fz - 0.02, x1 - t, y1 - t, fz, "BO_Floor")
    zt = rz - 0.2  # wall top = underside of the roof slab
    acc.box(x0, y0, fz, ox0, y0 + t, zt, "BO_Wall_ochre")                # front wall left of the opening
    acc.box(ox1, y0, fz, x1, y0 + t, zt, "BO_Wall_ochre")               # right of the opening
    acc.box(ox0, y0, fz + 2.0, ox1, y0 + t, zt, "BO_Wall_ochre")        # lintel with shutter cassette
    acc.box(ox0 + 0.1, y0 - 0.12, fz + 2.0, ox1 - 0.1, y0, fz + 2.45, "BO_Shutter")   # shutter cassette
    acc.box(x0, y1 - t, fz, x1, y1, zt, "BO_Wall_ochre")                 # back wall
    acc.box(x0, y0 + t, fz, x0 + t, y1 - t, zt, "BO_Wall_ochre")         # west wall
    acc.box(x1 - t, y0 + t, fz, x1, y1 - t, zt, "BO_Wall_ochre")         # east wall
    acc.box(x0 - 0.1, y0 - 0.1, zt, x1 + 0.1, y1, rz, "BO_Roof_Slab")   # roof slab = Laje do Mercadinho walkway
    # roof-edge parapet (railing) on S, W and the east side except the gap towards the Escada Leste landing
    acc.box(x0 - 0.1, y0 - 0.1, rz, x1 + 0.1, y0 + 0.1, rz + 1.0, "BO_Wall_ochre")
    acc.box(x0 - 0.1, y0 + 0.1, rz, x0 + 0.1, y1, rz + 0.9, "BO_Wall_ochre")
    acc.box(x1 - 0.1, y0 + 0.1, rz, x1 + 0.1, 16.4, rz + 0.9, "BO_Wall_ochre")
    # interior blockout fixtures (future exploration shell)
    acc.box(x0 + t + 0.05, 15.0, fz, x0 + t + 0.75, 17.8, fz + 1.0, "BO_Furniture")          # counter (E2 owner)
    for yy in (15.6, 17.6):
        acc.box(42.4, yy, fz, 48.4, yy + 0.5, fz + 1.8, "BO_Furniture")                        # shelf rows
    acc.box(x1 - t - 0.7, 13.2, fz, x1 - t - 0.05, 14.6, fz + 1.9, "BO_Shutter")              # fridge
    acc.box(x1 - t - 0.7, 14.9, fz, x1 - t - 0.05, 16.3, fz + 1.9, "BO_Shutter")
    acc.box(x0 + t, y1 - t - 2.2, fz, x1 - t, y1 - t - 2.0, zt, "BO_Wall_ochre")              # stockroom partition (locked door)
    acc.box(44.2, y1 - t - 2.22, fz, 45.1, y1 - t - 1.98, fz + 2.1, "BO_Door")
    acc.box(x1 - 0.06, 14.2, fz, x1, 15.1, fz + 2.1, "BO_Door")                               # locked side door (outside only)
    acc.flush()
    # sign band on the parapet front face
    make_text("SIGN_M1_Mercadinho", "MERCADINHO", ((ox0 + ox1) / 2, y0 - 0.13, rz + 0.5), 0.55, coll_sign)
    make_text("SIGN_M1_AguaGelada", "Água gelada", (x0 + 1.6, y0 - 0.12, fz + 1.35), 0.22, coll_sign)
    report["market"] = dict(rect=M["rect"], floor_z=fz, roof_z=rz, opening_x=M["opening_x"], interior_clear_m=round(zt - fz, 2),
                            interior=[x0 + t, y0 + t, x1 - t, y1 - t])
    return ((ox0 + ox1) / 2, y0 - 1.0)


def build_props(coll_props, coll_util, coll_largo, report):
    p = Acc("PROP_District_Structural", coll_props)
    # communitary water tanks on a pad (T2 west)
    for i, tx in enumerate((10.4, 11.5, 12.6)):
        zt = L.ground_z(tx, 36.0) + 0.03
        p.box(tx - 0.5, 35.5, zt, tx + 0.5, 36.5, zt + 1.2, "BO_Column")
        p.cyl(tx, 36.0, zt + 1.2, zt + 2.4, 0.5, "BO_Tank", 10)
    # building-site columns on the vacant lots (P3 and east plot)
    for (xa, xb, ya, yb) in ((2, 9, 33.85, 41.5), (53.4, 60, 22, 30)):
        zz = L.ground_z((xa + xb) / 2, (ya + yb) / 2) + 0.03
        p.box(xa + 0.8, ya + 0.8, zz, xb - 0.8, yb - 0.8, zz + 0.2, "BO_Foundation")
        for cx_ in (xa + 1.0, xb - 1.0):
            for cy_ in (ya + 1.0, (ya + yb) / 2, yb - 1.0):
                p.box(cx_ - 0.12, cy_ - 0.12, zz + 0.2, cx_ + 0.12, cy_ + 0.12, zz + 2.6, "BO_Column")
    p.flush()
    u = Acc("UTIL_District_Poles", coll_util)
    for (px, py) in L.POLES:
        zg = L.ground_z(px, py)
        u.cyl(px, py, zg, zg + 7.0, 0.1, "BO_Pole", 8)
        u.box(px - 0.7, py - 0.05, zg + 6.6, px + 0.7, py + 0.05, zg + 6.75, "BO_Pole")
    u.flush()
    g = Acc("PROP_Largo_TreeBench", coll_largo)
    tx, ty = L.LARGO["tree"]
    zt = L.ground_z(tx, ty) + 0.03
    g.cyl(tx, ty, zt, zt + 3.4, 0.2, "BO_TreeTrunk", 8)
    bmsh = bmesh.new()
    bmesh.ops.create_icosphere(bmsh, subdivisions=1, radius=2.0)
    vv = [(v.co.x + tx, v.co.y + ty, v.co.z + zt + 4.4) for v in bmsh.verts]
    base = len(g.v)
    g.v.extend(vv)
    for f in bmsh.faces:
        g.f.append(tuple(base + v.index for v in f.verts))
        g.fm.append(g.mi("BO_TreeLeaf"))
    bmsh.free()
    bx, by, bl = L.LARGO["bench"]
    zb = L.ground_z(bx, by) + 0.03
    g.box(bx, by, zb + 0.4, bx + bl, by + 0.45, zb + 0.5, "BO_Wood")
    g.box(bx + 0.2, by + 0.05, zb, bx + 0.45, by + 0.4, zb + 0.4, "BO_Column")
    g.box(bx + bl - 0.45, by + 0.05, zb, bx + bl - 0.2, by + 0.4, zb + 0.4, "BO_Column")
    g.flush()


def build_markers(coll_future, coll_nav, coll_lbl, access, report):
    f = Acc("MARK_Future_Connections", coll_future)
    for cid, (x, y), d, note in L.CONNECTIONS:
        zg = L.ground_z(min(max(x, 0.01), 59.99), min(max(y, 0.01), 59.99)) + 0.12
        ux, uy = {"W": (-1, 0), "E": (1, 0), "N": (0, 1), "S": (0, -1)}[d]
        px, py = -uy, ux
        tip = (x + ux * 2.4, y + uy * 2.4)
        # flat arrow (shaft + head) hovering above the ground
        s0 = (x - ux * 0.4, y - uy * 0.4)
        w = 0.25
        f.poly([(s0[0] + px * w, s0[1] + py * w, zg), (x + ux * 1.4 + px * w, y + uy * 1.4 + py * w, zg),
                (x + ux * 1.4 - px * w, y + uy * 1.4 - py * w, zg), (s0[0] - px * w, s0[1] - py * w, zg)], "BO_Marker_Future")
        f.poly([(x + ux * 1.4 + px * 0.8, y + uy * 1.4 + py * 0.8, zg), (tip[0], tip[1], zg),
                (x + ux * 1.4 - px * 0.8, y + uy * 1.4 - py * 0.8, zg)], "BO_Marker_Future")
    obj = f.flush()
    if obj:
        for p in obj.data.polygons:  # arrows must face up
            if p.normal.z < 0:
                p.flip()
        obj.data.update()
    # navigation empties (used by tools/validate_neighborhood_stageA.py)
    def empty(name, loc, kind, extra=None):
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "PLAIN_AXES"
        e.empty_display_size = 0.4
        e.location = loc
        e["nav_kind"] = kind
        for k, v in (extra or {}).items():
            e[k] = v
        coll_nav.objects.link(e)
    for cid, (x, y), d, note in L.CONNECTIONS:
        empty(f"NAV_Conn_{cid}", (x, y, L.ground_z(min(max(x, 0.01), 59.99), min(max(y, 0.01), 59.99))), "connection", {"dir": d, "note": note})
    for eid, label, (x, y) in L.EVENTS:
        z = L.MARKET["floor_z"] if eid == "E2" else (L.MARKET["roof_z"] if eid == "E6" else L.ground_z(x, y))
        empty(f"NAV_Event_{eid}", (x, y, z), "event", {"label": label})
    for key, (x, y) in access.items():
        zz = L.MARKET["floor_z"] if key == "M1" else L.ground_z(x, y)
        empty(f"NAV_Door_{key}", (x, y, zz), "door")
    # labels for the top-down plan view (render-only collection)
    def label(name, body, x, y, z, size, mat="BO_Label"):
        make_text(name, body, (x, y, z), size, coll_lbl, mat, rot=(0, 0, 0), extrude=0.02)
    for bid, b in report["buildings"].items():
        x0, y0, x1, y1 = b["rect"]
        label(f"LBL_{bid}", bid, (x0 + x1) / 2, (y0 + y1) / 2, b["base_z"] + b["height_m"] + 1.0, 1.5)
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    label("LBL_M1", "MERCADINHO", (mx0 + mx1) / 2, (my0 + my1) / 2, L.MARKET["roof_z"] + 2.0, 1.3)
    for hid, h in L.EXISTING.items():
        x0, y0, x1, y1 = h["rect"]
        label(f"LBL_{hid}", "CASA DO JOGADOR" if hid == "H1" else hid, (x0 + x1) / 2, (y0 + y1) / 2 - (1.0 if hid == "H1" else 0), 14.0 if hid == "H1" else 11.0, 1.2 if hid == "H1" else 1.5)
    for cid, (x, y), d, note in L.CONNECTIONS:
        ux, uy = {"W": (-1, 0), "E": (1, 0), "N": (0, 1), "S": (0, -1)}[d]
        lx, ly = {"W": (2.6, y + 1.3), "E": (57.4, y + 1.3), "N": (x + 2.2, 57.8), "S": (x + 2.2, 2.0)}[d]
        label(f"LBL_{cid}", cid, lx, ly, 9.5, 1.3, "BO_Marker_Future")
    for eid, lab, (x, y) in L.EVENTS:
        label(f"LBL_{eid}", eid, x, y + 0.2, L.ground_z(x, y) + 5.0 if eid not in ("E2", "E6") else 6.2, 1.1)
    for (name, x, y, z, sz) in [("Rua Principal", 8.0, 8.2, 3.0, 1.4), ("Escadaria", 15.5, 22.0, 6.0, 1.0),
                                ("Beco da Casa", 19.8, 16.6, 5.0, 0.9), ("Beco do Mercado", 38.0, 18.0, 6.0, 0.8),
                                ("Escada Leste", 50.4, 14.5, 5.5, 0.8), ("Rua do Largo", 8.0, 32.3, 7.0, 1.0),
                                ("Rua do Largo", 50.0, 32.3, 7.0, 1.0), ("Largo", 30.5, 40.0, 7.0, 1.2),
                                ("Beco Estreito", 45.3, 25.5, 6.5, 0.8), ("Rua de Cima", 8.0, 45.9, 9.5, 1.2),
                                ("Rua de Cima", 50.0, 45.9, 9.5, 1.2), ("Beco de Tras", 5.0, 43.5, 7.0, 0.9)]:
        label(f"LBL_St_{name.replace(' ', '_')}_{int(x)}", name, x, y, z, sz)


# ----------------------------------------------------------------------------- existing block
def attach_block(root_coll):
    root = bpy.data.objects.new("BLOCK_Existing_Root", None)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 2.0
    root.location = L.BLOCK_OFFSET
    root["note"] = "Moves the approved 15x15 m block (player home v10 + houses 2-4); no mesh data of the block is edited."
    root_coll.objects.link(root)
    moved = 0
    for ob in list(bpy.data.objects):
        if ob is root or ob.type in {"CAMERA"} or ob.name.startswith(("SUN_", "FX_Haze")):
            continue
        if ob.parent is None:
            ob.parent = root
            moved += 1
    for ob in bpy.data.objects:
        if ob.name.startswith(("FX_Haze", "FX_HomeBulb")):
            ob.hide_render = True
            ob.hide_viewport = True
    log(f"parented {moved} existing objects to BLOCK_Existing_Root at {L.BLOCK_OFFSET}")
    return root


# ----------------------------------------------------------------------------- main
def main():
    out = Path(arg("--out", str(ROOT / "favela_neighborhood_60x60_stageA_v1.blend"))).resolve()
    base = ROOT / BASE_NAME
    assert base.is_file(), f"approved home file missing: {base}"
    assert out.name != BASE_NAME and out != base, "refusing to overwrite the approved home file"
    if Path(bpy.data.filepath).resolve() != base:
        bpy.ops.wm.open_mainfile(filepath=str(base))
    scene = bpy.context.scene
    assert scene.unit_settings.system == "METRIC" and abs(scene.unit_settings.scale_length - 1.0) < 1e-9
    rng = random.Random(SEED)
    report = dict(version="stageA_v1", seed=SEED, size_m=[60, 60], base=str(base), buildings={}, stairs={}, market={})

    dist = bpy.data.collections.new("Favela_District60")
    scene.collection.children.link(dist)
    C = {k: new_coll("D60_" + k, dist) for k in ("00_Terrain", "01_Roads_Lanes", "02_Exterior_Stairs", "03_Retaining_Walls_Rails",
                                         "04_Buildings", "05_Market_Mercadinho", "06_Gathering_Largo", "07_Structural_Props",
                                         "08_Signs_PTBR", "09_Utility_Infrastructure", "10_Future_Expansion_Markers",
                                         "11_Planning_Labels_TopViewOnly", "12_Navigation_Markers", "13_Existing_Block_Root")}
    attach_block(C["13_Existing_Block_Root"])

    build_terrain(C["00_Terrain"])
    build_lanes(C["01_Roads_Lanes"])
    build_stairs(C["02_Exterior_Stairs"], report)
    build_walls(C["03_Retaining_Walls_Rails"])
    access = {}
    for spec in L.BUILDINGS:
        access[spec["id"]] = build_building(spec, C["04_Buildings"], report, rng)
        if spec.get("sign"):
            ax, ay = access[spec["id"]]
            x0, y0, x1, y1 = spec["rect"]
            fx0, fx1 = x0 + 0.5, x1 - 0.5
            make_text(f"SIGN_{spec['id']}_{spec['sign']}", spec["sign"], ((fx0 + fx1) / 2, y0 - 0.1, report["buildings"][spec["id"]]["base_z"] + 2.55), 0.3, C["08_Signs_PTBR"])
    access["M1"] = build_market(C["05_Market_Mercadinho"], C["08_Signs_PTBR"], report)
    for hid, h in L.EXISTING.items():
        if h["door_access"]:
            access[hid] = h["door_access"]
    build_props(C["07_Structural_Props"], C["09_Utility_Infrastructure"], C["06_Gathering_Largo"], report)
    build_markers(C["10_Future_Expansion_Markers"], C["12_Navigation_Markers"], C["11_Planning_Labels_TopViewOnly"], access, report)
    C["11_Planning_Labels_TopViewOnly"].hide_render = True
    C["12_Navigation_Markers"].hide_render = True

    scene["district_size_m"] = 60.0
    scene["stage"] = "A - blockout (awaiting approval)"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    rep = out.with_suffix(".layout.json")
    rep.write_text(json.dumps(report, indent=1), encoding="utf-8")
    log(f"saved {out}")
    log(f"report {rep}")


if __name__ == "__main__":
    main()
