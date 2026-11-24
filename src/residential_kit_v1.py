"""Residential kit v1: small, independent geometry kernel for favela house prototypes (1 unit = 1 m, +Z up).

Independent of the Stage A v3-v6 neighbourhood patch chain. Pure python for the geometry (MB = mesh builder); bpy is only
needed in MB.to_object(). All coordinates are LOCAL to a building origin (x = width along the street, y = depth away from
the street, front facade exterior face at y = y0, street side = -y).

Architectural constants (Brazilian self-built practice, metric):
  exterior wall 0.15 m (9-14 cm ceramic block + render), clear storey height 2.80 m, slab 0.15 m (laje),
  doors 0.80-0.90 x 2.10 m, windows head 2.10 m above floor, sills 1.00-1.10 m (bathroom 1.50 m).
"""
import math

WALL_T = 0.15
CLEAR = 2.80
SLAB = 0.15
HEAD = 2.10

# opening catalogue: width, sill (above floor), head (above floor), kind
OPEN = {
    "door":   dict(w=0.90, sill=0.0, head=HEAD, kind="door"),
    "door80": dict(w=0.80, sill=0.0, head=HEAD, kind="door"),
    "win":    dict(w=1.20, sill=1.00, head=HEAD, kind="win"),
    "win_l":  dict(w=1.50, sill=1.00, head=HEAD, kind="win"),
    "win_s":  dict(w=1.00, sill=1.10, head=HEAD, kind="win"),
    "bath":   dict(w=0.60, sill=1.50, head=HEAD, kind="win"),
}


class MB:
    """Mesh builder: closed solids appended into one vertex/face list with per-face material names."""

    def __init__(self):
        self.v, self.f, self.m, self.mats = [], [], [], []

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def poly(self, verts, faces, mat):
        o = len(self.v)
        self.v.extend(verts)
        i = self._mi(mat)
        for fc in faces:
            self.f.append([o + k for k in fc])
            self.m.append(i)

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
            return
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
                  [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat)

    def hexa(self, b4, t4, mat):
        """8-vertex solid: b4 / t4 = bottom / top quads in matching order (normals fixed later)."""
        self.poly(list(b4) + list(t4), [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)

    def prism_x(self, x0, x1, pts, mat):
        """Convex polygon given in (y, z), extruded along x from x0 to x1 (gable triangles, trapezoids)."""
        n = len(pts)
        verts = [(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]
        faces = [list(range(n))[::-1], list(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.poly(verts, faces, mat)

    def slope(self, x0, x1, ya, za, yb, zb, t, mat):
        """Plate between two (y, z) points spanning x0..x1, thickness t below the given top line."""
        self.hexa([(x0, ya, za - t), (x1, ya, za - t), (x1, yb, zb - t), (x0, yb, zb - t)],
                  [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], mat)

    def cyl(self, cx, cy, z0, z1, r, mat, n=20):
        ring = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
        faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.poly(verts, faces, mat)

    def sphere(self, cx, cy, cz, r, mat, seg=16, rings=10):
        verts = [(cx, cy, cz - r)]
        for j in range(1, rings):
            a = math.pi * j / rings - math.pi / 2
            for i in range(seg):
                b = 2 * math.pi * i / seg
                verts.append((cx + r * math.cos(a) * math.cos(b), cy + r * math.cos(a) * math.sin(b), cz + r * math.sin(a)))
        verts.append((cx, cy, cz + r))
        top = len(verts) - 1
        faces = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
        for j in range(rings - 2):
            a0, a1 = 1 + j * seg, 1 + (j + 1) * seg
            faces += [(a0 + i, a0 + (i + 1) % seg, a1 + (i + 1) % seg, a1 + i) for i in range(seg)]
        last = 1 + (rings - 2) * seg
        faces += [(last + i, last + (i + 1) % seg, top) for i in range(seg)]
        self.poly(verts, faces, mat)

    def to_object(self, name, coll, matlib, origin=(0, 0, 0), parent=None):
        import bpy
        import bmesh
        if not self.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(matlib[m])
        me.polygons.foreach_set("material_index", self.m)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        coll.objects.link(ob)
        if parent is not None:
            ob.parent = parent
            ob.location = (origin[0] - parent.location[0], origin[1] - parent.location[1], origin[2] - parent.location[2])
        return ob


# ------------------------------------------------------------------ walls and openings
def _B(mb, axis, u0, u1, c0, c1, z0, z1, mat):
    if axis == "x":
        mb.box(u0, c0, z0, u1, c1, z1, mat)
    else:
        mb.box(c0, u0, z0, c1, u1, z1, mat)


def wall(mb, axis, a0, a1, c0, c1, z0, z1, mat, holes=()):
    """Straight wall along `axis` (u from a0 to a1, thickness c0..c1, height z0..z1) with real rectangular holes.
    holes: list of (u0, u1, zs, zh) absolute."""
    cur = a0
    for u0, u1, zs, zh in sorted(holes):
        _B(mb, axis, cur, u0, c0, c1, z0, z1, mat)
        if zs > z0 + 1e-4:
            _B(mb, axis, u0, u1, c0, c1, z0, zs, mat)
        if zh < z1 - 1e-4:
            _B(mb, axis, u0, u1, c0, c1, zh, z1, mat)
        cur = u1
    _B(mb, axis, cur, a1, c0, c1, z0, z1, mat)


def fill(mo, axis, u0, u1, c0, c1, out, zs, zh, kind, st):
    """Frame, glass / door leaf, sill, grille and optional lintel for one opening.
    out = -1 / +1: side of the exterior face along the c axis. st: style dict (frame, door, grille, lintel...)."""
    fr = st.get("frame", "Frame_White")
    ext = c0 if out < 0 else c1
    cm = ext - out * 0.06            # frame sits 6 cm behind the exterior face (visible reveal)
    fd = 0.035
    _B(mo, axis, u0, u0 + 0.05, cm - fd, cm + fd, zs, zh, fr)
    _B(mo, axis, u1 - 0.05, u1, cm - fd, cm + fd, zs, zh, fr)
    _B(mo, axis, u0, u1, cm - fd, cm + fd, zh - 0.05, zh, fr)
    if kind == "win":
        _B(mo, axis, u0, u1, cm - fd, cm + fd, zs, zs + 0.05, fr)
        _B(mo, axis, u0 + 0.05, u1 - 0.05, cm - 0.006, cm + 0.006, zs + 0.05, zh - 0.05, "Glass")
        if u1 - u0 >= 0.95:            # sliding sash meeting stile
            um = (u0 + u1) / 2
            _B(mo, axis, um - 0.025, um + 0.025, cm - fd, cm + fd, zs, zh, fr)
        # projecting concrete sill
        _B(mo, axis, u0 - 0.05, u1 + 0.05, ext + out * 0.05, ext - out * 0.04, zs - 0.04, zs, "Concrete_Sill")
        if st.get("grille"):
            gc = ext + out * 0.025
            n = max(2, int(round((u1 - u0) / 0.12)))
            for i in range(1, n):
                u = u0 + (u1 - u0) * i / n
                _B(mo, axis, u - 0.008, u + 0.008, gc - 0.008, gc + 0.008, zs + 0.02, zh - 0.02, "Grille")
            for z in (zs + 0.04, (zs + zh) / 2, zh - 0.04):
                _B(mo, axis, u0 - 0.02, u1 + 0.02, gc - 0.01, gc + 0.01, z - 0.012, z + 0.012, "Grille")
    else:
        dm = st.get("door", "Door_Wood")
        if u1 - u0 > 1.8:                  # wide opening = steel roll-up shutter (shop / bar front), housing box on top
            _B(mo, axis, u0 + 0.05, u1 - 0.05, cm - 0.02, cm + 0.02, zs, zh - 0.05, "Shutter_Steel")
            z = zs + 0.1
            while z < zh - 0.1:
                _B(mo, axis, u0 + 0.06, u1 - 0.06, cm - out * 0.03, cm - out * 0.02, z, z + 0.02, "Shutter_Steel")
                z += 0.10
            _B(mo, axis, u0, u1, ext + out * 0.12, ext - out * 0.0, zh - 0.02, zh + 0.22, "Shutter_Steel")
            return
        _B(mo, axis, u0 + 0.05, u1 - 0.05, cm - 0.02, cm + 0.02, zs, zh - 0.05, dm)
        if dm.startswith("Door_Metal"):    # pressed-steel door: two horizontal ribs + grilled vision panel
            for z in (zs + 0.45, zs + 1.25):
                _B(mo, axis, u0 + 0.10, u1 - 0.10, cm - out * 0.03, cm - out * 0.02, z, z + 0.04, dm)
            _B(mo, axis, u0 + 0.18, u1 - 0.18, cm - out * 0.025, cm - out * 0.015, zs + 1.45, zs + 1.85, "Glass")
        # handle
        uh = u1 - 0.14
        _B(mo, axis, uh - 0.06, uh + 0.04, cm - out * 0.05, cm - out * 0.02, zs + 1.0, zs + 1.03, "Grille")
    if st.get("lintel"):                 # visible concrete lintel in fair-faced brick
        _B(mo, axis, u0 - 0.15, u1 + 0.15, c0 - 0.008, c1 + 0.008, zh, zh + 0.10, "Concrete")


def storey_walls(mw, mo, x0, y0, x1, y1, z0, z1, mats, openings, ffl, style, t=WALL_T, sides=("front", "back", "left", "right")):
    """Four (or fewer) exterior walls of one storey. mats: side -> material. openings: side -> [(u, key)] with u measured
    from the wall start (x0 for front/back, y0 for left/right). Opening z values are relative to `ffl`.
    style: dict (frame, door, grille, lintel) with optional style["sides"][side] overrides.
    Grilles are only fitted to ground-floor windows (ffl < 1 m). Returns opening records for the report."""
    rec = []
    defs = {
        "front": ("x", x0, x1, y0, y0 + t, -1, x0),
        "back": ("x", x0, x1, y1 - t, y1, +1, x0),
        "left": ("y", y0 + (t if "front" in sides else 0), y1 - (t if "back" in sides else 0), x0, x0 + t, -1, y0),
        "right": ("y", y0 + (t if "front" in sides else 0), y1 - (t if "back" in sides else 0), x1 - t, x1, +1, y0),
    }
    for side in sides:
        axis, a0, a1, c0, c1, out, ustart = defs[side]
        st = dict(style)
        st.update(style.get("sides", {}).get(side, {}))
        holes = []
        for u, key in openings.get(side, []):
            o = OPEN[key]
            hu0, hu1 = ustart + u, ustart + u + o["w"]
            assert a0 - 1e-6 <= hu0 and hu1 <= a1 + 1e-6, (side, u, key, a0, a1)
            holes.append((hu0, hu1, ffl + o["sill"], ffl + o["head"]))
            s2 = dict(st)
            s2["grille"] = bool(st.get("grille")) and o["kind"] == "win" and ffl < 1.0
            fill(mo, axis, hu0, hu1, c0, c1, out, ffl + o["sill"], ffl + o["head"], o["kind"], s2)
            rec.append(dict(side=side, key=key, w=o["w"], h=round(o["head"] - o["sill"], 2), sill=o["sill"], floor_z=round(ffl, 3)))
        wall(mw, axis, a0, a1, c0, c1, z0, z1, mats[side], holes)
    return rec


def parapet(mb, x0, y0, x1, y1, z0, h, mats, sides=("front", "back", "left", "right"), t=0.12, cap="Concrete"):
    defs = {
        "front": ("x", x0, x1, y0, y0 + t), "back": ("x", x0, x1, y1 - t, y1),
        "left": ("y", y0 + t, y1 - t, x0, x0 + t), "right": ("y", y0 + t, y1 - t, x1 - t, x1),
    }
    for s in sides:
        axis, a0, a1, c0, c1 = defs[s]
        wall(mb, axis, a0, a1, c0, c1, z0, z0 + h, mats[s] if isinstance(mats, dict) else mats)
        if cap:
            _B(mb, axis, a0, a1, c0 - 0.025, c1 + 0.025, z0 + h, z0 + h + 0.04, cap)


def railing(mb, axis, a0, a1, c, z0, h=1.0, mat="Metal_Dark", post=1.2):
    _B(mb, axis, a0, a1, c - 0.025, c + 0.025, z0 + h - 0.04, z0 + h, mat)
    _B(mb, axis, a0, a1, c - 0.015, c + 0.015, z0 + 0.08, z0 + 0.11, mat)
    n = max(1, int(math.ceil((a1 - a0) / post)))
    for i in range(n + 1):
        u = a0 + (a1 - a0) * i / n
        _B(mb, axis, max(a0, u - 0.02), min(a1, u + 0.02), c - 0.02, c + 0.02, z0, z0 + h, mat)
    nb = int((a1 - a0) / 0.12)
    for i in range(1, nb):
        u = a0 + (a1 - a0) * i / nb
        _B(mb, axis, u - 0.007, u + 0.007, c - 0.007, c + 0.007, z0 + 0.11, z0 + h - 0.04, mat)


def tank(mb, cx, cy, z0, r=0.58, h=0.72):
    """1000 l polyethylene water tank (caixa d'agua) on a small concrete base."""
    mb.box(cx - r - 0.05, cy - r - 0.05, z0, cx + r + 0.05, cy + r + 0.05, z0 + 0.15, "Concrete")
    mb.cyl(cx, cy, z0 + 0.15, z0 + 0.15 + h, r * 0.9, "Tank_Blue")
    mb.cyl(cx, cy, z0 + 0.15 + h, z0 + 0.15 + h + 0.08, r, "Tank_Blue")


def rebar(mb, cx, cy, z0, length=0.65):
    """Starter bars (esperas) left on a column top for the next floor."""
    for dx in (-0.055, 0.055):
        for dy in (-0.055, 0.055):
            mb.box(cx + dx - 0.008, cy + dy - 0.008, z0, cx + dx + 0.008, cy + dy + 0.008, z0 + length, "Rebar")


def downpipe(mb, x, y, z0, z1):
    mb.box(x - 0.045, y - 0.045, z0, x + 0.045, y + 0.045, z1, "PVC")


def human(mb, cx, cy):
    """1.75 m reference figure facing -y (street)."""
    mb.box(cx - 0.17, cy - 0.08, 0.0, cx - 0.03, cy + 0.10, 0.84, "Fig_Pants")
    mb.box(cx + 0.03, cy - 0.08, 0.0, cx + 0.17, cy + 0.10, 0.84, "Fig_Pants")
    mb.box(cx - 0.19, cy - 0.11, 0.0, cx + 0.19, cy + 0.12, 0.06, "Fig_Shoes")
    mb.box(cx - 0.20, cy - 0.11, 0.84, cx + 0.20, cy + 0.12, 1.44, "Fig_Shirt")
    mb.box(cx - 0.29, cy - 0.06, 0.80, cx - 0.21, cy + 0.07, 1.42, "Fig_Shirt")
    mb.box(cx + 0.21, cy - 0.06, 0.80, cx + 0.29, cy + 0.07, 1.42, "Fig_Shirt")
    mb.cyl(cx, cy, 1.44, 1.53, 0.055, "Fig_Skin", n=12)
    mb.sphere(cx, cy, 1.64, 0.11, "Fig_Skin")
    mb.box(cx - 0.09, cy - 0.04, 1.70, cx + 0.09, cy + 0.10, 1.75, "Fig_Hair")
