"""Smooth street-edge terrain surface (Stage A milestone 2 prototype).

Problem: the v3 terrain (build_neighborhood_stageA_v3.build_terrain) is a 0.15 m heightfield whose faces take the
road / sidewalk / path / dirt material from the sign of the street distance at each FACE CENTRE, so every material
boundary follows the grid in 0.15 m stair-steps. Heights are smooth; only the boundaries are jagged.

Method (same street definitions, same heights):
  1. street_field(x, y) evaluates the EXACT v3 street distance continuously: min over every street segment of
     (distance to the catmull segment - st.hw(st.cum[k])), i.e. the formula of fine_street_field without the grid.
  2. The field is sampled at 0.05 m and its zero line (and the road/sidewalk line -0.55 m for primary roads) is
     extracted with marching squares (sub-cell linear interpolation) -> smooth polylines, simplified to <= 8 mm.
  3. A constrained Delaunay triangulation (mathutils.geometry.delaunay_2d_cdt). Every v3 grid cell that no boundary
     line touches is reproduced EXACTLY (its 4 edges and the same diagonal Blender uses for the v3 quad are
     constrained), so away from the street edges the surface is identical to v3. Only the cells crossed by a boundary
     line (or with a corner within 4 cm of one) are re-triangulated around the boundary polylines (constrained edges).
     With KEEP_ALL_GRID (default) the v3 cell edges and diagonals stay constrained there too, so every v3 facet is only
     SPLIT by the boundary lines and the surface keeps the exact v3 heights.
     Road and terrain faces therefore SHARE their boundary vertices: no cracks, no overlaps.
  4. v3 grid vertices keep their v3 height (= neighborhood_layout_v3.ground_z). Every NEW vertex on a boundary line is
     placed on the ORIGINAL v3 surface (ray-cast), so elevations follow the approved v3 terrain; vertices on the section
     border lie on the v3 grid edge, so the patch meets the untouched v3 terrain exactly.
  5. Each triangle takes its material from the exact field at its centroid (same categories and thresholds as v3).
"""
import math

from .core import L

GF = 0.15                     # v3 terrain grid (build_neighborhood_stageA_v3.GF)
SAMPLE = 0.05                 # marching-squares sampling
SIMPLIFY_TOL = 0.008          # Douglas-Peucker tolerance (m)
GRID_CLEAR = 0.04             # drop v3 grid vertices closer than this to a boundary line
ROAD_SIDEWALK = -0.55         # v3: primary road (kind 1) is "road" below -0.55, "sidewalk" between -0.55 and 0
KEEP_ALL_GRID = True          # True: v3 facets kept everywhere and split by the boundary lines (heights exactly v3)


class StreetField:
    def __init__(self):
        self.segs = []
        for st in L.STREETS:
            for k in range(len(st.pts) - 1):
                (ax, ay), (bx, by) = st.pts[k], st.pts[k + 1]
                h = st.hw(st.cum[k])
                self.segs.append((ax, ay, bx, by, h, st.kind, st.id, min(ax, bx) - h - 3, max(ax, bx) + h + 3, min(ay, by) - h - 3, max(ay, by) + h + 3))

    def restrict(self, rect, margin=4.0):
        x0, y0, x1, y1 = rect
        self.segs = [s for s in self.segs if s[8] > x0 - margin and s[7] < x1 + margin and s[10] > y0 - margin and s[9] < y1 + margin]
        return self

    def __call__(self, x, y):
        best, kind, sid = 99.0, 0, None
        for ax, ay, bx, by, h, kd, si, bx0, bx1, by0, by1 in self.segs:
            if x < bx0 or x > bx1 or y < by0 or y > by1:
                continue
            d = L.seg_dist_pt(x, y, ax, ay, bx, by) - h
            if d < best:
                best, kind, sid = d, kd, si
        return best, kind, sid


def material_at(field, x, y):
    """Same categories / thresholds as build_terrain (v3), evaluated exactly at (x, y)."""
    px0, py0, px1, py1 = L.bbox(L.PLAZA)
    v, kd, _ = field(x, y)
    if px0 <= x <= px1 and py0 <= y <= py1 and L.pip(x, y, L.PLAZA):
        return "BO_Lane_largo"
    if v < 0:
        return ("BO_Lane_road" if v < ROAD_SIDEWALK else "BO_Lane_sidewalk") if kd == 1 else "BO_Lane_path"
    return "BO_Ground_dirt"


def v3_material_at(sv_grid, sk_grid, x, y):
    """Material of the v3 terrain FACE that contains (x, y) (face centre rule, fine 0.15 m grid)."""
    i, j = int(x / GF), int(y / GF)
    cx, cy = (i + 0.5) * GF, (j + 0.5) * GF
    px0, py0, px1, py1 = L.bbox(L.PLAZA)
    if px0 <= cx <= px1 and py0 <= cy <= py1 and L.pip(cx, cy, L.PLAZA):
        return "BO_Lane_largo"
    v, kd = sv_grid[(i, j)], sk_grid[(i, j)]
    if v < 0:
        return ("BO_Lane_road" if v < -0.55 else "BO_Lane_sidewalk") if kd == 1 else "BO_Lane_path"
    return "BO_Ground_dirt"


def v3_cell_field(rect, field):
    """Re-create the v3 fine street field for the cells of `rect` (identical formula: value at the cell centre)."""
    x0, y0, x1, y1 = rect
    sv, sk = {}, {}
    for i in range(int(round(x0 / GF)) - 10, int(round(x1 / GF)) + 10):
        for j in range(int(round(y0 / GF)) - 10, int(round(y1 / GF)) + 10):
            v, kd, _ = field((i + 0.5) * GF, (j + 0.5) * GF)
            sv[(i, j)], sk[(i, j)] = v, kd
    return sv, sk


# ------------------------------------------------------------------------------------------- contours
def marching_squares(vals, nx, ny, x0, y0, s):
    """vals[i][j] at (x0 + i*s, y0 + j*s). Returns polylines (lists of (x, y)) of the zero level."""
    def ip(i0, j0, i1, j1):
        a, b = vals[i0][j0], vals[i1][j1]
        t = a / (a - b) if a != b else 0.5
        return (x0 + (i0 + (i1 - i0) * t) * s, y0 + (j0 + (j1 - j0) * t) * s)
    segs = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            a, b, c, d = vals[i][j], vals[i + 1][j], vals[i + 1][j + 1], vals[i][j + 1]
            code = (a < 0) | ((b < 0) << 1) | ((c < 0) << 2) | ((d < 0) << 3)
            if code in (0, 15):
                continue
            e = {"B": (("h", i, j), lambda: ip(i, j, i + 1, j)), "R": (("v", i + 1, j), lambda: ip(i + 1, j, i + 1, j + 1)),
                 "T": (("h", i, j + 1), lambda: ip(i, j + 1, i + 1, j + 1)), "L": (("v", i, j), lambda: ip(i, j, i, j + 1))}
            table = {1: [("L", "B")], 2: [("B", "R")], 3: [("L", "R")], 4: [("R", "T")], 6: [("B", "T")], 7: [("L", "T")],
                     8: [("T", "L")], 9: [("T", "B")], 11: [("T", "R")], 12: [("R", "L")], 13: [("R", "B")], 14: [("B", "L")]}
            if code in (5, 10):
                centre = (a + b + c + d) / 4
                if code == 5:
                    pairs = [("L", "T"), ("R", "B")] if centre < 0 else [("L", "B"), ("R", "T")]
                else:
                    pairs = [("B", "L"), ("T", "R")] if centre < 0 else [("B", "R"), ("T", "L")]
            else:
                pairs = table[code]
            for p, q in pairs:
                segs.append((e[p][0], e[q][0], e[p][1](), e[q][1]()))
    # link segments into polylines through shared edge keys
    adj, pos = {}, {}
    for ka, kb, pa, pb in segs:
        adj.setdefault(ka, []).append(kb)
        adj.setdefault(kb, []).append(ka)
        pos[ka], pos[kb] = pa, pb
    seen, lines = set(), []
    starts = [k for k, v in adj.items() if len(v) == 1] + [k for k, v in adj.items() if len(v) != 1]
    for s0 in starts:
        if s0 in seen:
            continue
        line, cur, prev = [s0], s0, None
        seen.add(s0)
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt:
                if len(adj[cur]) == 2 and line[0] in adj[cur] and len(line) > 2:
                    line.append(line[0])          # closed loop
                break
            prev, cur = cur, nxt[0]
            seen.add(cur)
            line.append(cur)
        lines.append([pos[k] for k in line])
    return lines


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    ax, ay = pts[0]
    bx, by = pts[-1]
    dmax, idx = -1.0, 0
    for k in range(1, len(pts) - 1):
        d = L.seg_dist_pt(pts[k][0], pts[k][1], ax, ay, bx, by)
        if d > dmax:
            dmax, idx = d, k
    if dmax <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:idx + 1], tol)[:-1] + simplify(pts[idx:], tol)


def densify(pts, step=0.30):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    return out


def boundary_lines(field, rect):
    """Street / terrain (level 0) and primary road / sidewalk (level -0.55, kind 1 only) boundary polylines."""
    x0, y0, x1, y1 = rect
    nx, ny = int(round((x1 - x0) / SAMPLE)) + 1, int(round((y1 - y0) / SAMPLE)) + 1
    raw = [[field(x0 + i * SAMPLE, y0 + j * SAMPLE) for j in range(ny)] for i in range(nx)]
    lines = []
    lv0 = [[v[0] if abs(v[0]) > 1e-9 else 1e-9 for v in col] for col in raw]
    lines += [("street", l) for l in marching_squares(lv0, nx, ny, x0, y0, SAMPLE)]
    if any(v[1] == 1 and v[0] < 0 for col in raw for v in col):
        lv1 = [[(v[0] - ROAD_SIDEWALK if v[1] == 1 else 5.0) or 1e-9 for v in col] for col in raw]
        lines += [("road", l) for l in marching_squares(lv1, nx, ny, x0, y0, SAMPLE)]
    out = []
    for kind, l in lines:
        s = densify(simplify(l, SIMPLIFY_TOL), 0.30)
        if len(s) >= 2:
            out.append((kind, s))
    return out


# ------------------------------------------------------------------------------------------- surface
def _seg_hits_box(a, b, bx0, by0, bx1, by1):
    """Liang-Barsky: does segment a-b touch the box?"""
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - bx0), (dx, bx1 - a[0]), (-dy, a[1] - by0), (dy, by1 - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def build_section(rect, diag=None, surface_z=None):
    """Returns dict(verts=[(x, y, z)], faces=[(a, b, c)], mats=[name], lines=[(kind, pts)], field=StreetField).
    diag[(i, j)] = 0 if Blender splits v3 cell (i, j) along (i, j)-(i+1, j+1), 1 for the other diagonal.
    surface_z(x, y): height of the ORIGINAL v3 terrain surface; when given, every new (non-grid) vertex is placed on it,
    so the patch follows the approved v3 facets instead of the analytic ground_z (elevations preserved)."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    x0, y0, x1, y1 = rect
    for v in rect:
        assert abs(v / GF - round(v / GF)) < 1e-6, "section rectangle must lie on the v3 0.15 m grid"
    field = StreetField().restrict(rect)
    lines = boundary_lines(field, rect)
    eps = 1e-6

    def on_border(p):
        return abs(p[0] - x0) < eps or abs(p[0] - x1) < eps or abs(p[1] - y0) < eps or abs(p[1] - y1) < eps

    # border vertices: v3 grid nodes + contour end points lying on the border
    border = []
    i0, i1, j0, j1 = int(round(x0 / GF)), int(round(x1 / GF)), int(round(y0 / GF)), int(round(y1 / GF))
    for i in range(i0, i1 + 1):
        border += [(i * GF, y0), (i * GF, y1)]
    for j in range(j0 + 1, j1):
        border += [(x0, j * GF), (x1, j * GF)]
    for _, l in lines:
        for p in (l[0], l[-1]):
            if on_border(p):
                border.append(p)

    def perim(p):
        x, y = p
        if abs(y - y0) < eps:
            return x - x0
        if abs(x - x1) < eps:
            return (x1 - x0) + (y - y0)
        if abs(y - y1) < eps:
            return (x1 - x0) + (y1 - y0) + (x1 - x)
        return 2 * (x1 - x0) + (y1 - y0) + (y1 - y)
    border = sorted(set((round(p[0], 6), round(p[1], 6)) for p in border), key=perim)
    verts = list(border)
    edges = [(k, (k + 1) % len(border)) for k in range(len(border))]
    idx_of = {p: k for k, p in enumerate(verts)}
    for _, l in lines:
        prev = None
        for p in l:
            q = (round(p[0], 6), round(p[1], 6))
            if q not in idx_of:
                idx_of[q] = len(verts)
                verts.append(q)
            if prev is not None and prev != idx_of[q]:
                edges.append((prev, idx_of[q]))
            prev = idx_of[q]
    segs = [(a, b) for _, l in lines for a, b in zip(l, l[1:])]
    seg_bins = {}
    for a, b in segs:
        for gx in range(int(min(a[0], b[0]) / 0.5) - 1, int(max(a[0], b[0]) / 0.5) + 2):
            for gy in range(int(min(a[1], b[1]) / 0.5) - 1, int(max(a[1], b[1]) / 0.5) + 2):
                seg_bins.setdefault((gx, gy), []).append((a, b))
    def near(x, y):
        return any(L.seg_dist_pt(x, y, a[0], a[1], b[0], b[1]) < GRID_CLEAR for a, b in seg_bins.get((int(x / 0.5), int(y / 0.5)), ()))
    near_node = {(i, j): near(i * GF, j * GF) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)}
    bcell = set()
    for i in range(i0, i1):
        for j in range(j0, j1):
            if near_node[(i, j)] or near_node[(i + 1, j)] or near_node[(i + 1, j + 1)] or near_node[(i, j + 1)]:
                bcell.add((i, j))
                continue
            bx0, by0, bx1, by1 = i * GF, j * GF, (i + 1) * GF, (j + 1) * GF
            if any(_seg_hits_box(a, b, bx0, by0, bx1, by1) for a, b in seg_bins.get((int((bx0 + GF / 2) / 0.5), int((by0 + GF / 2) / 0.5)), ())):
                bcell.add((i, j))
    dropped = 0
    node_idx = {}
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            q = (round(i * GF, 6), round(j * GF, 6))
            if q in idx_of:
                node_idx[(i, j)] = idx_of[q]
                continue
            if near_node[(i, j)] and not KEEP_ALL_GRID:
                dropped += 1
                continue
            idx_of[q] = node_idx[(i, j)] = len(verts)
            verts.append(q)
    eset = set((min(a, b), max(a, b)) for a, b in edges)
    for i in range(i0, i1):
        for j in range(j0, j1):
            if (i, j) in bcell and not KEEP_ALL_GRID:
                continue
            c = [node_idx[(i, j)], node_idx[(i + 1, j)], node_idx[(i + 1, j + 1)], node_idx[(i, j + 1)]]
            d = (c[0], c[2]) if (diag or {}).get((i, j), 0) == 0 else (c[1], c[3])
            for a, b in ((c[0], c[1]), (c[1], c[2]), (c[2], c[3]), (c[3], c[0]), d):
                eset.add((min(a, b), max(a, b)))
    edges = sorted(eset)
    out = delaunay_2d_cdt([Vector(v) for v in verts], edges, [], 0, 1e-7)
    ov, oe, of = out[0], out[1], out[2]

    def z_at(p):
        x, y = p
        if abs(y - y0) < eps or abs(y - y1) < eps:       # along a horizontal v3 grid edge: linear between grid nodes
            i = min(int((x + 1e-9) / GF), i1 - 1)
            t = (x - i * GF) / GF
            return L.ground_z(i * GF, y) * (1 - t) + L.ground_z((i + 1) * GF, y) * t
        if abs(x - x0) < eps or abs(x - x1) < eps:
            j = min(int((y + 1e-9) / GF), j1 - 1)
            t = (y - j * GF) / GF
            return L.ground_z(x, j * GF) * (1 - t) + L.ground_z(x, (j + 1) * GF) * t
        on_grid = abs(x / GF - round(x / GF)) < 1e-4 and abs(y / GF - round(y / GF)) < 1e-4
        if surface_z is not None and not on_grid:
            z = surface_z(x, y)
            if z is not None:
                return z
        return L.ground_z(x, y)
    V = [(v.x, v.y, z_at((v.x, v.y))) for v in ov]
    F, MT = [], []
    for f in of:
        if len(f) < 3:
            continue
        cx = sum(V[k][0] for k in f) / len(f)
        cy = sum(V[k][1] for k in f) / len(f)
        F.append(tuple(f))
        MT.append(material_at(field, cx, cy))
    return dict(verts=V, faces=F, mats=MT, lines=lines, field=field, dropped_grid=dropped, n_input=len(verts), boundary_cells=len(bcell),
                total_cells=(i1 - i0) * (j1 - j0))


# =========================================================================================== v2 (milestone 2 extension)
# Additions only; build_section (r1) above is unchanged so favela_street_edge_prototype_r1 stays reproducible.
#  * junction-aware boundary lines: street edge (sv = 0), primary road / sidewalk (sv1 = -0.55 where the primary road
#    is the nearest street) and the street-TYPE switch line (sv1 = svo inside the street) - v3 assigns materials by
#    the kind of the nearest street, so where Rua Principal meets a path the switch line is also a material boundary;
#  * materials: faces whose centroid is >= 2 cm from every material level are classified exactly; slivers closer to a
#    line inherit the material of an anchored neighbour on the same side (never across a boundary line). Lines
#    overshoot the street edge by 2 cm so every region is closed;
#  * safe sliver cleanup: a non-grid vertex is welded into a neighbour only (a) along the same boundary line
#    (contour point -> crossing point within 2 cm) or (b) into a v3 grid node within 1 cm; v3 grid nodes never move,
#    border vertices only slide along their own border line, and a weld is refused if any face would flip or vanish
#    to (near) zero area. All vertices stay on the original v3 surface;
#  * edge flips: an edge that lies inside ONE v3 facet (not on a v3 grid line / diagonal, not a material boundary) may be
#    flipped when that raises the smaller of the two triangle angles - both triangles stay in the same plane, so no height
#    changes;
#  * terrain_normal(): shading normal from the analytic ground_z gradient (heights untouched; used as custom normals).
WELD_ALONG_LINE = 0.02
WELD_TO_GRID = 0.01


def field_split(field, x, y):
    """(sv_primary, sv_other): nearest-street distances for kind-1 (Rua Principal) and for all other streets."""
    b1 = bo = 99.0
    for ax, ay, bx, by, h, kd, si, bx0, bx1, by0, by1 in field.segs:
        if x < bx0 or x > bx1 or y < by0 or y > by1:
            continue
        d = L.seg_dist_pt(x, y, ax, ay, bx, by) - h
        if kd == 1:
            b1 = min(b1, d)
        else:
            bo = min(bo, d)
    return b1, bo


def material_at_v2(field, x, y):
    px0, py0, px1, py1 = L.bbox(L.PLAZA)
    if px0 <= x <= px1 and py0 <= y <= py1 and L.pip(x, y, L.PLAZA):
        return "BO_Lane_largo"
    s1, so = field_split(field, x, y)
    if min(s1, so) >= 0:
        return "BO_Ground_dirt"
    if s1 < so:
        return "BO_Lane_road" if s1 < ROAD_SIDEWALK else "BO_Lane_sidewalk"
    return "BO_Lane_path"


def _runs(poly, keep):
    """Split a polyline into runs of consecutive segments whose midpoint passes keep(x, y)."""
    runs, cur = [], []
    for a, b in zip(poly, poly[1:]):
        if keep((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
            if not cur:
                cur = [a]
            cur.append(b)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def boundary_lines_v2(field, rect):
    x0, y0, x1, y1 = rect
    nx, ny = int(round((x1 - x0) / SAMPLE)) + 1, int(round((y1 - y0) / SAMPLE)) + 1
    sp = [[field_split(field, x0 + i * SAMPLE, y0 + j * SAMPLE) for j in range(ny)] for i in range(nx)]
    nz = lambda v: v if abs(v) > 1e-9 else 1e-9  # noqa: E731
    lines = [("street", l) for l in marching_squares([[nz(min(a, b)) for a, b in col] for col in sp], nx, ny, x0, y0, SAMPLE)]
    if any(a < 0 for col in sp for a, b in col):
        road = marching_squares([[nz(a - ROAD_SIDEWALK) for a, b in col] for col in sp], nx, ny, x0, y0, SAMPLE)
        for l in road:
            lines += [("road", r) for r in _runs(l, lambda x, y: (lambda s: s[0] < s[1] + 0.02)(field_split(field, x, y)))]
        sw = marching_squares([[nz(a - b) for a, b in col] for col in sp], nx, ny, x0, y0, SAMPLE)
        for l in sw:
            lines += [("switch", r) for r in _runs(l, lambda x, y: min(field_split(field, x, y)) < 0.02)]
    out = []
    for kind, l in lines:
        s = densify(simplify(l, SIMPLIFY_TOL), 0.30)
        if len(s) >= 2:
            out.append((kind, s))
    return out


def _area2(p, a, b, c):
    return (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0])


def _min_angle(P, f):
    a = []
    for q in range(3):
        u = (P[f[(q + 1) % 3]][0] - P[f[q]][0], P[f[(q + 1) % 3]][1] - P[f[q]][1])
        w = (P[f[(q + 2) % 3]][0] - P[f[q]][0], P[f[(q + 2) % 3]][1] - P[f[q]][1])
        lu, lw = math.hypot(*u), math.hypot(*w)
        if lu == 0 or lw == 0:
            return 0.0
        a.append(math.degrees(math.acos(max(-1, min(1, (u[0] * w[0] + u[1] * w[1]) / (lu * lw))))))
    return min(a)


MIN_WELD_ANGLE = 1.0          # a weld may not create a triangle sharper than this (degrees)


def thin_stats(P, F, deg=5.0):
    n, mins = 0, 180.0
    for f in F:
        a = []
        for q in range(3):
            u = (P[f[(q + 1) % 3]][0] - P[f[q]][0], P[f[(q + 1) % 3]][1] - P[f[q]][1])
            w = (P[f[(q + 2) % 3]][0] - P[f[q]][0], P[f[(q + 2) % 3]][1] - P[f[q]][1])
            lu, lw = math.hypot(*u), math.hypot(*w)
            a.append(math.degrees(math.acos(max(-1, min(1, (u[0] * w[0] + u[1] * w[1]) / (lu * lw))))) if lu > 0 and lw > 0 else 0.0)
        mins = min(mins, min(a))
        n += min(a) < deg
    return dict(below_5deg=n, min_angle_deg=round(mins, 3), triangles=len(F))


def build_section_v2(rect, diag, surface_z, weld=True):
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    x0, y0, x1, y1 = rect
    for v in rect:
        assert abs(v / GF - round(v / GF)) < 1e-6, "section rectangle must lie on the v3 0.15 m grid"
    field = StreetField().restrict(rect)
    lines = boundary_lines_v2(field, rect)
    eps = 1e-6
    i0, i1, j0, j1 = int(round(x0 / GF)), int(round(x1 / GF)), int(round(y0 / GF)), int(round(y1 / GF))

    def on_border(p):
        return abs(p[0] - x0) < eps or abs(p[0] - x1) < eps or abs(p[1] - y0) < eps or abs(p[1] - y1) < eps

    def perim(p):
        x, y = p
        if abs(y - y0) < eps:
            return x - x0
        if abs(x - x1) < eps:
            return (x1 - x0) + (y - y0)
        if abs(y - y1) < eps:
            return (x1 - x0) + (y1 - y0) + (x1 - x)
        return 2 * (x1 - x0) + (y1 - y0) + (y1 - y)
    border = [(i * GF, y0) for i in range(i0, i1 + 1)] + [(i * GF, y1) for i in range(i0, i1 + 1)]
    border += [(x0, j * GF) for j in range(j0 + 1, j1)] + [(x1, j * GF) for j in range(j0 + 1, j1)]
    border += [p for _, l in lines for p in (l[0], l[-1]) if on_border(p)]
    border = sorted(set((round(p[0], 6), round(p[1], 6)) for p in border), key=perim)
    verts = list(border)
    idx_of = {p: k for k, p in enumerate(verts)}
    BE = [(k, (k + 1) % len(border)) for k in range(len(border))]
    CE = []
    for _, l in lines:
        prev = None
        for p in l:
            q = (round(p[0], 6), round(p[1], 6))
            if q not in idx_of:
                idx_of[q] = len(verts)
                verts.append(q)
            if prev is not None and prev != idx_of[q]:
                CE.append((prev, idx_of[q]))
            prev = idx_of[q]
    node = {}
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            q = (round(i * GF, 6), round(j * GF, 6))
            if q not in idx_of:
                idx_of[q] = len(verts)
                verts.append(q)
            node[(i, j)] = idx_of[q]
    GE = set()
    for i in range(i0, i1):
        for j in range(j0, j1):
            c = [node[(i, j)], node[(i + 1, j)], node[(i + 1, j + 1)], node[(i, j + 1)]]
            d = (c[0], c[2]) if diag.get((i, j), 0) == 0 else (c[1], c[3])
            for a, b in ((c[0], c[1]), (c[1], c[2]), (c[2], c[3]), (c[3], c[0]), d):
                GE.add((min(a, b), max(a, b)))
    edges = BE + CE + sorted(GE)
    ce0, ce1 = len(BE), len(BE) + len(CE)
    ov, oe, of, _ovo, oeo, _ofo = delaunay_2d_cdt([Vector(v) for v in verts], edges, [], 0, 1e-7)
    P = [(v.x, v.y) for v in ov]
    F = [tuple(f) for f in of if len(f) == 3]
    bnd = set()
    for e, origs in zip(oe, oeo):
        if any(ce0 <= o < ce1 for o in origs):
            bnd.add((min(e[0], e[1]), max(e[0], e[1])))

    def is_grid(k):
        x, y = P[k]
        return abs(x / GF - round(x / GF)) < 1e-4 and abs(y / GF - round(y / GF)) < 1e-4

    def on_v3_edge(k):
        x, y = P[k]
        if is_grid(k) or abs(x / GF - round(x / GF)) < 1e-4 or abs(y / GF - round(y / GF)) < 1e-4:
            return True
        i, j = int(x / GF), int(y / GF)
        u, v = x - i * GF, y - j * GF
        return abs(u - v) < 2e-5 if diag.get((i, j), 0) == 0 else abs(u + v - GF) < 2e-5
    prio = [2 if is_grid(k) else (1 if on_v3_edge(k) else 0) for k in range(len(P))]
    on_line = set(v for e in bnd for v in e)
    stats_before = thin_stats(P, F)
    welds = dict(along_line=0, to_grid=0, refused=0)
    if weld:
        inc = {}
        for fi, f in enumerate(F):
            for v in f:
                inc.setdefault(v, set()).add(fi)
        alias = list(range(len(P)))

        def find(v):
            while alias[v] != v:
                v = alias[v]
            return v
        bins = {}
        for k, (x, y) in enumerate(P):
            bins.setdefault((int(x / 0.05), int(y / 0.05)), []).append(k)

        def border_line(k):
            x, y = P[k]
            return (abs(x - x0) < eps, abs(x - x1) < eps, abs(y - y0) < eps, abs(y - y1) < eps)
        for v in sorted(range(len(P)), key=lambda k: prio[k]):
            if prio[v] == 2 or find(v) != v or v not in inc:
                continue
            x, y = P[v]
            cands = []
            for gx in (int(x / 0.05) - 1, int(x / 0.05), int(x / 0.05) + 1):
                for gy in (int(y / 0.05) - 1, int(y / 0.05), int(y / 0.05) + 1):
                    for u in bins.get((gx, gy), ()):
                        if u == v or find(u) != u or prio[u] < prio[v] or (prio[u] == prio[v] and prio[u] < 1):
                            continue
                        d = math.dist(P[u], P[v])
                        if prio[u] == 2 and d <= WELD_TO_GRID:
                            cands.append((0, d, u))
                        elif prio[u] < 2 and d <= WELD_ALONG_LINE and v in on_line and u in on_line:
                            cands.append((1, d, u))
            for kind, d, u in sorted(cands):
                bv = border_line(v)
                if any(bv) and not any(a and b for a, b in zip(bv, border_line(u))):
                    continue
                ok, new = True, {}
                for fi in inc[v]:
                    f = F[fi]
                    if f is None:
                        continue
                    g = tuple(u if q == v else q for q in f)
                    if len(set(g)) < 3:
                        new[fi] = None
                        continue
                    a0, a1 = _area2(P, *f), _area2(P, *g)
                    if a0 * a1 <= 0 or abs(a1) < 1e-8 or _min_angle(P, g) < min(MIN_WELD_ANGLE, _min_angle(P, f)):
                        ok = False
                        break
                    new[fi] = g
                if not ok:
                    welds["refused"] += 1
                    continue
                for fi, g in new.items():
                    F[fi] = g
                    if g is not None:
                        inc.setdefault(u, set()).add(fi)
                alias[v] = u
                welds["to_grid" if kind == 0 else "along_line"] += 1
                break
        F = [f for f in F if f is not None]
        bnd = set((min(find(a), find(b)), max(find(a), find(b))) for a, b in bnd if find(a) != find(b))
    flips = 0
    if weld:
        def on_v3_line(a, b):
            (ax, ay), (bx, by) = P[a], P[b]
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if abs(mx / GF - round(mx / GF)) < 1e-4 and abs(ax - bx) < 1e-5 or abs(my / GF - round(my / GF)) < 1e-4 and abs(ay - by) < 1e-5:
                return True
            i, j = int(mx / GF), int(my / GF)
            u, v = mx - i * GF, my - j * GF
            return abs(u - v) < 2e-5 if diag.get((i, j), 0) == 0 else abs(u + v - GF) < 2e-5
        for _ in range(4):
            changed = 0
            ef = {}
            for fi, f in enumerate(F):
                for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                    ef.setdefault((min(a, b), max(a, b)), []).append(fi)
            done = set()
            for e, fs in ef.items():
                if len(fs) != 2 or e in bnd or fs[0] in done or fs[1] in done or on_v3_line(*e):
                    continue
                f1, f2 = F[fs[0]], F[fs[1]]
                c = [v for v in f1 if v not in e][0]
                d = [v for v in f2 if v not in e][0]
                a, b = e
                g1, g2 = (c, d, a), (d, c, b)
                if _area2(P, *g1) * _area2(P, *f1) <= 0:
                    g1 = (d, c, a)
                if _area2(P, *g2) * _area2(P, *f2) <= 0:
                    g2 = (c, d, b)
                ar = [_area2(P, *g) for g in (g1, g2)]
                if ar[0] * _area2(P, *f1) <= 0 or ar[1] * _area2(P, *f2) <= 0 or min(abs(x) for x in ar) < 1e-9:
                    continue                                   # non-convex quad: no flip
                if min(_min_angle(P, g1), _min_angle(P, g2)) > min(_min_angle(P, f1), _min_angle(P, f2)) + 0.5:
                    F[fs[0]], F[fs[1]] = g1, g2
                    done.update(fs)
                    changed += 1
            flips += changed
            if not changed:
                break
    used = sorted(set(v for f in F for v in f))
    remap = {v: k for k, v in enumerate(used)}
    P = [P[v] for v in used]
    F = [tuple(remap[v] for v in f) for f in F]
    bnd = set((remap[a], remap[b]) if remap[a] < remap[b] else (remap[b], remap[a]) for a, b in bnd if a in remap and b in remap)
    stats_after = thin_stats(P, F)
    # materials:
    # (1) faces whose centroid is >= 2 cm from every material level are classified exactly (anchors);
    # (2) ambiguous faces (thin slivers hugging a line) take the material of an anchored neighbour reached across a
    #     NON-boundary edge (same side of the line), spreading outward from anchors only - a gap in a line cannot
    #     spread a material because anchors exist on both sides.
    AMBIG = 0.02

    def ambiguous(x, y):
        s1, so = field_split(field, x, y)
        if abs(min(s1, so)) < AMBIG:
            return True
        if min(s1, so) < 0 and (abs(s1 - ROAD_SIDEWALK) < AMBIG or abs(s1 - so) / 2 < AMBIG):
            return True
        return False
    MT = [None] * len(F)
    for fi, f in enumerate(F):
        cx, cy = sum(P[k][0] for k in f) / 3, sum(P[k][1] for k in f) / 3
        if not ambiguous(cx, cy):
            MT[fi] = material_at_v2(field, cx, cy)
    efaces = {}
    for fi, f in enumerate(F):
        for a_, b_ in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            efaces.setdefault((min(a_, b_), max(a_, b_)), []).append(fi)
    frontier = [fi for fi in range(len(F)) if MT[fi] is not None]
    relabel = sum(1 for m in MT if m is None)
    while frontier:
        nxt = []
        for fi in frontier:
            f = F[fi]
            for a_, b_ in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                e = (min(a_, b_), max(a_, b_))
                if e in bnd:
                    continue
                for g in efaces[e]:
                    if MT[g] is None:
                        MT[g] = MT[fi]
                        nxt.append(g)
        frontier = nxt
    for fi, f in enumerate(F):                 # anything unreachable (should not happen): exact centroid
        if MT[fi] is None:
            cx, cy = sum(P[k][0] for k in f) / 3, sum(P[k][1] for k in f) / 3
            MT[fi] = material_at_v2(field, cx, cy)
    regs = []

    def z_at(k):
        x, y = P[k]
        if abs(y - y0) < eps or abs(y - y1) < eps:
            i = min(int((x + 1e-9) / GF), i1 - 1)
            t = (x - i * GF) / GF
            return L.ground_z(i * GF, y) * (1 - t) + L.ground_z((i + 1) * GF, y) * t
        if abs(x - x0) < eps or abs(x - x1) < eps:
            j = min(int((y + 1e-9) / GF), j1 - 1)
            t = (y - j * GF) / GF
            return L.ground_z(x, j * GF) * (1 - t) + L.ground_z(x, (j + 1) * GF) * t
        if abs(x / GF - round(x / GF)) < 1e-4 and abs(y / GF - round(y / GF)) < 1e-4:
            return L.ground_z(x, y)
        z = surface_z(x, y)
        return z if z is not None else L.ground_z(x, y)
    V = [(P[k][0], P[k][1], z_at(k)) for k in range(len(P))]
    return dict(verts=V, faces=F, mats=MT, lines=lines, field=field, boundary_edges=sorted(bnd), regions=len(regs), relabelled_isolated_faces=relabel,
                thin_before=stats_before, thin_after=stats_after, welds=dict(welds, facet_flips=flips))


def terrain_normal(x, y, h=0.03):
    """Unit normal of the analytic v3 terrain function ground_z (central differences)."""
    dzdx = (L.ground_z(x + h, y) - L.ground_z(x - h, y)) / (2 * h)
    dzdy = (L.ground_z(x, y + h) - L.ground_z(x, y - h)) / (2 * h)
    n = (-dzdx, -dzdy, 1.0)
    ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + 1.0)
    return (n[0] / ln, n[1] / ln, n[2] / ln)
