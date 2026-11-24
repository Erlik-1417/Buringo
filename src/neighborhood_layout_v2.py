"""60 x 60 m neighbourhood layout DATA, Stage A revision v2 ("organic").

Derived from neighborhood_layout.py (v1, kept untouched). Same terrace elevations, stairs, market, home block,
connections and 60 x 60 m boundary; what changes is the PLAN:
  * terrace edges / streets are bent polylines instead of straight lines (zones are polygons, lanes are bands that follow them),
  * buildings are clusters of convex volumes (L-shapes, skewed fronts, stepped facades, cantilevered upper floors,
    partial unfinished upper storeys) instead of single rectangles.
World frame: x east 0..60, y north 0..60, z up, metres (1 unit = 1 m). Imported by build_neighborhood_stageA_v2.py,
render_neighborhood_stageA.py (via --layout v2) and tools/validate_neighborhood_stageA_v2.py.
"""

BLOCK_OFFSET = (22.0, 14.0, 2.4)
X_SLOPE = 0.015
STREET_GRADE = 1.0 / 60
BASE_Z = -2.6


# ----------------------------------------------------------------------------- boundary polylines (west -> east)
def interp(pl, x):
    for (xa, ya), (xb, yb) in zip(pl, pl[1:]):
        if xa <= x <= xb:
            return ya if xb == xa else ya + (yb - ya) * (x - xa) / (xb - xa)
    raise ValueError(f"x={x} outside polyline")


def sub(pl, xa, xb):
    pts = [(xa, interp(pl, xa))] + [p for p in pl if xa < p[0] < xb] + [(xb, interp(pl, xb))]
    return pts


def shift(pl, dy):
    return [(x, round(y + dy, 4)) for x, y in pl]


SS = [(0, 4.5), (11, 4.5), (16, 5.1), (21, 5.1), (24, 4.5), (29, 4.5), (33, 4.9), (40, 4.9), (44, 4.5), (51, 4.5),
      (55, 5.0), (60, 5.0)]                                  # street south edge (drop to the hillside)
SN = [(0, 12.0), (5, 11.6), (11, 11.6), (14, 12.0), (18, 12.0), (22, 12.4), (29, 12.4), (34, 12.0), (39, 12.0),
      (41, 11.6), (55, 11.6), (60, 12.0)]                    # street north edge
NW = [(0, 20.0), (3, 20.0), (5, 20.7), (10, 20.7), (12, 20.0), (14, 20.0)]                 # T1 west south edge
NE = [(37, 20.0), (51.6, 20.0), (53.6, 20.5), (57, 20.5), (58.5, 20.0), (60, 20.0)]      # T1E south edge
B1A = [(0, 31.0), (3, 31.0), (5, 32.3), (10, 32.3), (12, 31.0), (18, 31.0), (22, 32.6), (26, 32.6), (28, 31.0)]
NOTCH = [(28, 33.6), (36, 33.6), (36, 31.0)]
B1B = [(36, 31.0), (47, 31.0), (49, 32.6), (55, 32.6), (57, 31.4), (60, 31.4)]
B2 = [(0, 44.5), (3, 44.5), (6, 43.3), (11, 43.3), (13, 44.5), (18, 44.5), (22, 46.3), (31, 46.3), (34, 44.5), (47, 44.5),
      (50, 43.0), (53, 43.0), (54, 44.5), (56, 44.5), (58, 45.4), (60, 45.4)]                # T2 / T3 edge
B1_FULL = B1A + NOTCH + B1B[1:]


def rev(pl):
    return list(reversed(pl))


def dedupe(pts):
    out = []
    for p in pts:
        if not out or (abs(out[-1][0] - p[0]) > 1e-9 or abs(out[-1][1] - p[1]) > 1e-9):
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-9 and abs(out[0][1] - out[-1][1]) < 1e-9:
        out.pop()
    return out


NE_TAIL = NE[1:]  # (51.6,20) ... (60,20)

_T1 = dedupe(NW + [(14, 15.8), (17, 15.8), (17, 14), (37, 14), (37, 31)] + [(36, 31), (36, 33.6), (28, 33.6)] + rev(B1A))
_T1E = dedupe([(37, 20)] + NE_TAIL + rev(sub(B1B, 37, 60)))
_T2 = dedupe(B1_FULL + [(60, interp(B2, 60))] + rev(B2))
_T3 = dedupe(B2 + [(60, 60), (0, 60)])
_LOTE = dedupe(sub(SN, 39, 60) + rev(NE_TAIL) + [(51.6, 16.6), (49, 16.6), (49, 20), (39, 20)])
_WALK = dedupe(sub(SN, 14, 39) + [(39, 15.2), (37, 15.2), (37, 14), (17, 14), (17, 15.8), (14, 15.8)])
_LOTW = dedupe(sub(SN, 0, 14) + rev(sub(NW, 0, 14)))
_STREET = dedupe(SS + rev(SN))
_S0 = dedupe([(0, 0), (60, 0)] + rev(SS))

# id, polygons, z at x = 30, dz/dx, top material key (zones tile the 60 x 60 m square without overlap)
ZONES = [
    ("T3", [_T3], 7.2, X_SLOPE, "dirt"),
    ("T2", [_T2], 4.8, X_SLOPE, "dirt"),
    ("T1E", [_T1E], 3.6, 0.0, "dirt"),
    ("T1L", [[(49, 16.6), (51.6, 16.6), (51.6, 20), (49, 20)]], 3.6, 0.0, "dirt"),
    ("T1B", [[(37, 15.2), (39, 15.2), (39, 20), (37, 20)]], 2.39, 0.0, "dirt"),
    ("T1", [_T1], 2.39, 0.0, "dirt"),
    ("LOTE", [_LOTE], 0.7, STREET_GRADE, "dirt"),
    ("LOTW", [_LOTW], 0.6, STREET_GRADE, "dirt"),
    ("WALK", [_WALK], 0.65, STREET_GRADE, "concrete"),
    ("STREET", [_STREET], 0.5, STREET_GRADE, "concrete"),
    ("S0", [_S0], -1.8, 0.0, "dirt"),
]


def _pip(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


_BBOX = []
for _zid, _polys, *_ in ZONES:
    for _p in _polys:
        xs = [p[0] for p in _p]
        ys = [p[1] for p in _p]
        _BBOX.append((min(xs), min(ys), max(xs), max(ys), _zid, _p))


def zone_at(x, y):
    for x0, y0, x1, y1, zid, poly in _BBOX:
        if x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9 and _pip(x, y, poly):
            return zid
    return None


_PLANE = {z[0]: (z[2], z[3]) for z in ZONES}


def ground_z(x, y):
    zid = zone_at(x, y)
    if zid is None:
        # points exactly on a shared border: nudge slightly
        for dx, dy in ((1e-4, 0), (-1e-4, 0), (0, 1e-4), (0, -1e-4)):
            zid = zone_at(x + dx, y + dy)
            if zid:
                break
    if zid is None:
        return -1.8
    c0, cx = _PLANE[zid]
    return c0 + cx * (x - 30.0)


# ----------------------------------------------------------------------------- stairs (all climb north)
STAIRS = [
    ("ST01", "Escadaria - lance 1", (14.0, 12.4, 17.0, 15.8)),
    ("ST02", "Escadaria - lance 2", (14.0, 27.0, 17.0, 31.0)),
    ("ST03", "Escadaria - lance 3 (deslocado)", (13.2, 40.2, 16.2, 44.5)),
    ("ST04", "Beco do Mercado - inferior", (37.0, 12.4, 39.0, 15.2)),
    ("ST05", "Beco do Mercado - superior", (37.0, 17.6, 39.0, 20.0)),
    ("ST06", "Escada Leste", (49.6, 12.4, 51.2, 16.6)),
    ("ST07", "Escada do Largo", (30.4, 29.4, 31.9, 33.6)),
    ("ST08", "Beco Estreito - inferior", (44.4, 28.0, 46.2, 31.0)),
    ("ST09", "Beco Estreito - superior", (44.4, 40.2, 46.2, 44.5)),
    ("ST10", "Escada do Alto Leste", (54.0, 40.2, 55.6, 44.5)),
    ("ST11", "Escada sul C3 (morro abaixo)", (25.0, 0.6, 28.0, 4.5)),
    ("ST12", "Escada sul C4 (morro abaixo)", (47.0, 0.2, 50.0, 4.5)),
]


# ----------------------------------------------------------------------------- lanes (paving overlays)
# ("h", id, name, polyline (x, y), a, b, mat): band between y+a and y+b along an east-west polyline
# ("v", id, name, polyline (x, y), half_width, mat): band x +- hw along a north-south polyline
# ("p", id, name, polygon, mat)
def _rc(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


ROAD_C = [(0, 8.2), (3, 8.2), (9, 8.9), (18, 7.6), (27, 8.6), (36, 7.5), (46, 8.8), (53, 9.0), (56.5, 8.2), (60, 8.2)]


def _back(a, b):
    return shift(sub(B2, a, b), -1.15)


LANES = [
    ("h", "L_Road", "Rua Principal (pista curva)", ROAD_C, -2.1, 2.1, "road"),
    ("h", "L_BecoCasaW", "Beco da Casa (oeste)", [(15.0, 16.9), (18.5, 17.1), (22.0, 16.7)], -1.0, 1.0, "path"),
    ("p", "L_BecoCasaE", "Beco da Casa (leste / patamar)", _rc(37, 15.2, 39, 17.6), "path"),
    ("v", "L_Viela", "Viela da Escadaria", [(15.5, 15.8), (15.6, 19.5), (15.9, 23.5), (15.5, 27.0)], 1.3, "path"),
    ("h", "L_BecoMuro", "Beco do Muro (T1 oeste)", shift(NW, 0.95), -0.7, 0.7, "path"),
    ("h", "L_VielaMercado", "Viela do Mercado (T1 leste)", [(37.6, 21.2)] + shift(NE[1:], 1.2), -0.9, 0.9, "path"),
    ("p", "L_LandingL", "Patamar da Escada Leste", _rc(49, 16.6, 51.6, 20), "path"),
    ("v", "L_BecoEstT1E", "Beco Estreito (baixo)", [(45.3, 21.4), (45.0, 24.0), (45.1, 26.5), (45.3, 28.0)], 0.8, "path"),
    ("v", "L_BecoEstT2", "Beco Estreito (meio)", [(45.3, 31.05), (45.0, 34.0), (45.7, 37.0), (45.3, 40.2)], 0.8, "path"),
    ("v", "L_VielaT2", "Viela da Escadaria (T2)", [(15.5, 31.05), (15.3, 35.0), (14.9, 38.0), (14.7, 40.2)], 1.3, "path"),
    ("h", "L_RuaLargoW", "Rua do Largo (oeste)", shift(sub(B1A, 0, 27.7), 1.45), -1.1, 1.1, "path"),
    ("h", "L_RuaLargoE", "Rua do Largo (leste)", shift(sub(B1B, 36.3, 60), 1.45), -1.1, 1.1, "path"),
    ("v", "L_AltoLeste", "Beco do Alto Leste", [(54.8, 33.9), (54.6, 37.5), (54.8, 40.2)], 0.9, "path"),
    ("p", "L_Largo", "Largo (pracinha informal)", [(25.3, 34.3), (29.0, 33.95), (35.8, 33.95), (36.0, 38.5), (34.6, 41.3), (29.0, 41.5), (25.1, 40.2)], "largo"),
    ("h", "L_BackA", "Beco de Tras T2 (1)", _back(0, 12.8), -1.0, 1.0, "path"),
            ("h", "L_BackD", "Beco de Tras T2 (4)", _back(56.0, 60.0), -1.0, 1.0, "path"),
    ("h", "L_RuaCima", "Rua de Cima", shift(B2, 1.575), -1.125, 1.125, "path"),
    ("v", "L_EscadariaN", "Escadaria (continua morro acima)", [(14.7, 44.6), (14.7, 47.0), (15.6, 52.0), (15.5, 60.0)], 1.4, "path"),
    ("v", "L_BecoN", "Beco Estreito (continua morro acima)", [(45.3, 44.6), (45.3, 47.0), (46.0, 52.0), (45.5, 60.0)], 0.9, "path"),
    ("p", "L_LotP3", "Terreno em obra P3", _rc(2, 35.0, 9, 41.0), "sand"),
    ("p", "L_LotE", "Terreno em obra leste", _rc(53.6, 23.2, 60, 30), "sand"),
    ("p", "L_TankPad", "Base da caixa d'agua comunitaria", _rc(9.5, 35.0, 13.5, 38.5), "concrete"),
]

# Retaining walls / rails: id, polyline, side (+1 left of travel = upper terrace), height above upper ground, gap rects
WALLS = [
    ("W_StreetEdge", SS, +1, 1.0, [(24.5, 3.0, 28.5, 6.5), (46.5, 3.0, 50.5, 6.5)]),
    ("W_T1WestEdge", NW, +1, 0.9, []),
    ("W_T2Edge", B1_FULL, +1, 0.9, [(13.8, 30.4, 17.2, 32.2), (30.2, 33.2, 32.1, 34.4), (44.2, 30.4, 46.4, 32.0)]),
    ("W_T3Edge", B2, +1, 0.9, [(13.0, 43.8, 16.4, 45.4), (44.2, 43.8, 46.4, 45.4), (53.8, 43.8, 55.8, 45.4)]),
    ("W_T1EWest", [(37.0, 20.0), (37.0, 31.0)], -1, 0.9, []),
    ("W_T1ESouthE", NE_TAIL, +1, 0.9, []),
]

# ----------------------------------------------------------------------------- buildings
# vols: convex CCW polygons, f0..f1 = floor range (0 = ground floor), roof: flat | mono_N/S/E/W | gable_x | gable_y,
#       kind "frame" = unfinished storey (columns + partial brick infill). Edge i runs poly[i] -> poly[i+1]
#       (rect from SW corner: 0=S, 1=E, 2=N, 3=W).
# door = (vol, edge, frac); shop = (vol, edge); win = [(vol, edge)...]; balcony = [(vol, edge, frac, width)];
# tank / room = vol index (placed on that volume's flat roof); sign = text on the shop edge.
def _top3(x):
    return interp(B2, x) + 2.7          # north edge of Rua de Cima's southern... i.e. its southern limit for T3 houses


def _tops(x):
    return interp(B1A, x) + 2.55 if x <= 28 else interp(B1B, x) + 2.55   # northern limit of Rua do Largo


def sfit(x0, x1, fn, el=0.0, er=0.0):
    """South facade line (x0, yl)-(x1, yr) that follows a bent street yet never touches it (stagger via el / er)."""
    yl, yr = fn(x0) + 0.12 + el, fn(x1) + 0.12 + er
    xs = [x0 + (x1 - x0) * i / 24 for i in range(25)]
    d = max(0.0, max(fn(x) + 0.12 - (yl + (yr - yl) * (x - x0) / (x1 - x0)) for x in xs))
    return round(yl + d, 3), round(yr + d, 3)


_r14 = sfit(17.7, 23.4, _tops, 0.2, 0.0)
_r16 = sfit(46.8, 52.9, _tops, 0.2, 0.2)
_r17a, _r17b = sfit(47.8, 52.6, _top3, 0.2, 0.0), sfit(52.6, 56.0, _top3, 0.7, 0.4)
_r18a, _r18b = sfit(2.0, 7.0, _top3, 0.2, 0.0), sfit(7.0, 12.4, _top3, 0.6, 0.4)
_r19a, _r19b = sfit(19.0, 24.5, _top3, 0.0, 0.3), sfit(24.5, 28.5, _top3, 0.5, 0.2)
_r20a, _r20b, _r20c = sfit(28.5, 33.5, _top3, 0.4, 0.0), sfit(33.5, 38.0, _top3, 0.3, 0.3), sfit(38.0, 43.6, _top3, 0.5, 0.2)

BUILDINGS = [
    dict(id="R04", name="Casa com oficina fechada (3 volumes)", tier="B", col="ochre",
         vols=[dict(poly=[(1.5, 12.2), (8.4, 12.0), (8.4, 19.9), (1.5, 19.9)], f0=0, f1=2, roof="mono_S", col="ochre"),
               dict(poly=[(8.4, 11.9), (13.2, 12.3), (13.2, 19.9), (8.4, 19.9)], f0=0, f1=2, roof="flat", col="blue"),
               dict(poly=[(9.2, 15.2), (12.8, 15.2), (12.8, 19.5), (9.2, 19.5)], f0=2, f1=3, roof="flat", col="turq")],
         door=(0, 0, 0.18), shop=(0, 0), sign="OFICINA", win=[(0, 3), (1, 0), (2, 0), (1, 1), (2, 1)],
         balcony=[(1, 0, 0.5, 2.4)], tank=2, room=None, facing="S"),
    dict(id="R05", name="Residencia 05 (laje inacabada)", tier="C", col="coral",
         vols=[dict(poly=[(1.6, 21.9), (8.0, 22.95), (8.0, 28.2), (1.6, 28.2)], f0=0, f1=2, roof="flat", col="coral"),
               dict(poly=[(1.9, 24.8), (7.7, 24.8), (7.7, 27.9), (1.9, 27.9)], f0=2, f1=3, kind="frame", roof="frame", col="coral")],
         door=(0, 0, 0.35), shop=None, win=[(0, 0), (0, 3)], balcony=[], tank=None, room=None, facing="S"),
    dict(id="R06", name="Residencia 06 (andar em balanco)", tier="B", col="blue",
         vols=[dict(poly=[(8.0, 22.95), (13.6, 22.0), (13.6, 27.2), (8.0, 27.4)], f0=0, f1=1, roof="flat", col="blue"),
               dict(poly=[(8.0, 22.0), (13.7, 21.1), (13.7, 25.0), (8.0, 25.0)], f0=1, f1=2, roof="mono_E", col="blue", over=True)],
         door=(0, 0, 0.55), shop=None, win=[(1, 0), (1, 1)], balcony=[], tank=None, room=None, facing="S"),
    dict(id="R07", name="Residencia 07 (andares recuados)", tier="B", col="sage",
         vols=[dict(poly=[(17.6, 18.3), (22.0, 18.3), (22.0, 24.3), (17.6, 24.3)], f0=0, f1=1, roof="flat", col="sage"),
               dict(poly=[(17.3, 19.0), (22.0, 19.0), (22.0, 23.6), (17.3, 23.6)], f0=1, f1=3, roof="flat", col="sage", over=True)],
         door=(0, 3, 0.5), shop=None, win=[(1, 3), (1, 0), (0, 0)], balcony=[(1, 0, 0.55, 2.2)], tank=1, room=None, facing="W"),
    dict(id="R08", name="Residencia 08 (telhado de duas aguas)", tier="B", col="pink",
         vols=[dict(poly=[(17.6, 24.3), (22.0, 24.3), (22.0, 30.3), (17.6, 30.3)], f0=0, f1=2, roof="gable_x", col="pink")],
         door=(0, 3, 0.72), shop=None, win=[(0, 3), (0, 0)], balcony=[], tank=None, room=None, facing="W"),
    dict(id="R09", name="Residencia 09 (em L)", tier="B", col="mustard",
         vols=[dict(poly=[(39.8, 22.5), (44.1, 22.5), (44.1, 26.0), (39.8, 26.0)], f0=0, f1=3, roof="mono_N", col="mustard"),
               dict(poly=[(39.8, 26.0), (42.6, 26.0), (42.2, 29.8), (39.8, 29.8)], f0=0, f1=2, roof="flat", col="ochre")],
         door=(0, 0, 0.7), shop=None, win=[(0, 0), (0, 3), (1, 3), (0, 1)], balcony=[(0, 1, 0.5, 2.0)], tank=1, room=None, facing="S"),
    dict(id="R10", name="Residencia 10 (com saliencia e anexo)", tier="C", col="white",
         vols=[dict(poly=[(46.5, 22.7), (52.0, 22.9), (52.0, 29.6), (46.8, 29.6)], f0=0, f1=2, roof="flat", col="white"),
               dict(poly=[(45.95, 25.0), (46.5, 25.0), (46.5, 27.2), (45.95, 27.2)], f0=0, f1=1, roof="flat", col="grey"),
               dict(poly=[(52.0, 24.0), (53.0, 24.0), (53.0, 28.0), (52.0, 28.0)], f0=0, f1=1, roof="mono_E", col="grey"),
               dict(poly=[(47.2, 23.7), (51.2, 23.7), (51.2, 27.6), (47.2, 27.6)], f0=2, f1=3, kind="frame", roof="frame", col="white")],
         door=(0, 0, 0.3), shop=None, win=[(0, 0), (0, 3)], balcony=[], tank=None, room=None, facing="S"),
    dict(id="R11", name="Residencia 11 (loja fechada, 2 volumes)", tier="B", col="turq",
         vols=[dict(poly=[(51.8, 12.2), (56.5, 12.0), (56.9, 19.7), (51.8, 19.7)], f0=0, f1=3, roof="flat", col="turq"),
               dict(poly=[(56.526, 12.5), (60.0, 12.7), (60.0, 19.7), (56.9, 19.7)], f0=0, f1=2, roof="flat", col="pink"),
               dict(poly=[(57.3, 15.2), (59.6, 15.2), (59.6, 19.3), (57.3, 19.3)], f0=2, f1=3, kind="frame", roof="frame", col="pink")],
         door=(0, 0, 0.15), shop=(0, 0), win=[(0, 3), (1, 0), (1, 1)], balcony=[(0, 0, 0.62, 2.0)], tank=0, room=None, facing="S"),
    dict(id="R14", name="Residencia 14 (fachada enviesada)", tier="B", col="coral",
         vols=[dict(poly=[(17.7, _r14[0]), (23.4, _r14[1]), (23.4, 43.8), (17.7, 43.4)], f0=0, f1=3, roof="mono_S", col="coral"),
               dict(poly=[(23.4, 37.0), (24.4, 37.0), (24.4, 41.0), (23.4, 41.0)], f0=0, f1=1, roof="flat", col="pink")],
         door=(0, 0, 0.6), shop=None, win=[(0, 0), (0, 1), (0, 3)], balcony=[(0, 0, 0.12, 2.0)], tank=None, room=None, facing="S"),
    dict(id="R15", name="Residencia 15 (escalonada)", tier="B", col="blue",
         vols=[dict(poly=[(38.4, 33.9), (43.9, 33.9), (43.9, 38.0), (38.4, 38.0)], f0=0, f1=2, roof="gable_y", col="blue"),
               dict(poly=[(38.9, 38.0), (43.9, 38.0), (43.9, 43.6), (38.2, 43.4)], f0=0, f1=3, roof="flat", col="sage")],
         door=(0, 3, 0.3), shop=None, win=[(0, 0), (0, 3), (1, 3)], balcony=[(1, 3, 0.5, 2.0)], tank=None, room=1, facing="W"),
    dict(id="R16", name="Residencia 16 (laje inacabada)", tier="C", col="grey",
         vols=[dict(poly=[(46.8, _r16[0]), (52.9, _r16[1]), (52.9, 42.0), (46.8, 42.0)], f0=0, f1=2, roof="flat", col="grey"),
               dict(poly=[(47.4, 38.2), (52.4, 38.2), (52.4, 41.4), (47.4, 41.4)], f0=2, f1=3, kind="frame", roof="frame", col="grey")],
         door=(0, 0, 0.45), shop=None, win=[(0, 0), (0, 3)], balcony=[], tank=None, room=None, facing="S"),
    dict(id="R17", name="Residencia 17 (2 volumes escalonados)", tier="C", col="ochre",
         vols=[dict(poly=[(47.8, _r17a[0]), (52.6, _r17a[1]), (52.6, 57.0), (47.8, 57.0)], f0=0, f1=3, roof="flat", col="ochre"),
               dict(poly=[(52.6, _r17b[0]), (56.0, _r17b[1]), (56.0, 55.0), (52.6, 55.0)], f0=0, f1=2, roof="flat", col="white")],
         door=(0, 0, 0.6), shop=None, win=[(0, 0), (0, 3), (1, 0)], balcony=[], tank=1, room=0, facing="S"),
    dict(id="R18", name="Residencia 18 (laje inacabada)", tier="C", col="white",
         vols=[dict(poly=[(2.0, _r18a[0]), (7.0, _r18a[1]), (7.0, 56.0), (2.0, 56.0)], f0=0, f1=2, roof="flat", col="white"),
               dict(poly=[(2.4, 51.0), (6.6, 51.0), (6.6, 55.6), (2.4, 55.6)], f0=2, f1=3, kind="frame", roof="frame", col="white"),
               dict(poly=[(7.0, _r18b[0]), (12.4, _r18b[1]), (12.4, 55.0), (7.0, 55.0)], f0=0, f1=2, roof="mono_E", col="coral")],
         door=(0, 0, 0.4), shop=None, win=[(0, 0), (2, 0), (2, 1)], balcony=[], tank=None, room=None, facing="S"),
    dict(id="R19", name="Residencia 19 (4 pavimentos)", tier="C", col="mustard",
         vols=[dict(poly=[(19.0, _r19a[0]), (24.5, _r19a[1]), (24.5, 56.8), (19.0, 56.8)], f0=0, f1=3, roof="flat", col="mustard"),
               dict(poly=[(19.4, 52.0), (24.1, 52.0), (24.1, 56.4), (19.4, 56.4)], f0=3, f1=4, kind="frame", roof="frame", col="mustard"),
               dict(poly=[(24.5, _r19b[0]), (28.5, _r19b[1]), (28.5, 55.0), (24.5, 55.0)], f0=0, f1=2, roof="flat", col="sage")],
         door=(0, 0, 0.3), shop=None, win=[(0, 0), (2, 0), (0, 3)], balcony=[(0, 0, 0.72, 2.2)], tank=2, room=None, facing="S"),
    dict(id="R20", name="Residencia 20 (3 volumes)", tier="C", col="pink",
         vols=[dict(poly=[(28.5, _r20a[0]), (33.5, _r20a[1]), (33.5, 56.0), (28.5, 56.0)], f0=0, f1=3, roof="mono_S", col="pink"),
               dict(poly=[(33.5, _r20b[0]), (38.0, _r20b[1]), (38.0, 54.5), (33.5, 54.5)], f0=0, f1=2, roof="flat", col="blue"),
               dict(poly=[(38.0, _r20c[0]), (43.6, _r20c[1]), (43.6, 53.0), (38.0, 53.0)], f0=0, f1=3, roof="mono_N", col="ochre")],
         door=(0, 0, 0.7), shop=None, win=[(0, 0), (1, 0), (1, 1), (2, 0), (2, 1)], balcony=[(2, 0, 0.5, 2.2)], tank=1, room=None, facing="S"),
]

MARKET = dict(id="M1", name="Mercadinho", rect=(39.5, 12.4, 49.0, 20.0), floor_z=0.9, roof_z=3.6, opening_x=(40.3, 45.5))

EXISTING = {
    "H1": dict(name="Casa do Jogador (BLD_Residential_001)", rect=(22.5, 16.69, 31.0, 25.29), door_access=(25.45, 16.6)),
    "H2": dict(name="Armarinho (BLD_Residential_002)", rect=(32.3, 16.73, 36.9, 23.3), door_access=(34.0, 16.2)),
    "H3": dict(name="Casa rosa (BLD_Residential_003)", rect=(23.65, 25.57, 30.35, 29.12), door_access=None),
    "H4": dict(name="Casa azul (BLD_Residential_004)", rect=(31.9, 23.78, 36.9, 28.85), door_access=None),
}
HOME_KEEPOUT = (22.5 - 0.4, 16.69 - 0.4, 31.0 + 0.4, 25.29 + 0.4)

LARGO = dict(rect=(25, 33.85, 36, 41.5), tree=(27.2, 39.3), bench=(31.5, 40.4, 3.0))
POLES = [(4, 11.3), (14.5, 11.3), (30, 11.3), (46, 11.3), (57, 11.3), (10, 45.0), (40, 45.0)]
TANK_PAD = dict(xs=(10.4, 11.5, 12.6), y=36.0)
SITE_LOTS = [(2, 9, 35.0, 41.0), (53.6, 60, 23.2, 30)]

CONNECTIONS = [
    ("C1", (0.0, 8.2), "W", "Rua Principal continua a oeste"),
    ("C2", (60.0, 8.2), "E", "Rua Principal continua a leste"),
    ("C3", (26.5, 0.5), "S", "escada publica morro abaixo (vao no muro da rua)"),
    ("C4", (48.5, 0.5), "S", "segunda escada morro abaixo"),
    ("C5", (0.0, 32.45), "W", "Rua do Largo continua a oeste"),
    ("C6", (60.0, 32.85), "E", "Rua do Largo continua a leste"),
    ("C7", (0.0, 46.075), "W", "Rua de Cima continua a oeste"),
    ("C8", (60.0, 46.975), "E", "Rua de Cima continua a leste"),
    ("C9", (15.5, 59.5), "N", "Escadaria continua morro acima"),
    ("C10", (45.5, 59.5), "N", "Beco Estreito continua ao norte"),
    ("C11", (0.0, 20.95), "W", "Beco do Muro (T1) continua a oeste"),
    ("C12", (0.0, 43.35), "W", "Beco de Tras (T2) continua a oeste"),
    ("C13", (60.0, 44.25), "E", "Beco de Tras (T2) continua a leste"),
]

EVENTS = [
    ("E1", "Soleira da casa", (25.45, 16.7)),
    ("E2", "Balcao do mercadinho", (41.0, 14.2)),
    ("E3", "Largo", (30.5, 37.5)),
    ("E4", "Patamar da escadaria", (15.5, 16.8)),
    ("E5", "Calcada sob o muro", (30.0, 13.2)),
    ("E6", "Laje do Mercadinho", (44.0, 17.0)),
    ("E7", "Beco Estreito", (45.3, 36.0)),
    ("E8", "Mirante da rua", (26.5, 5.2)),
]

ROUTES = [
    ("Rua Principal", [(2, 8.2), (9, 8.9), (18, 7.6), (27, 8.6), (36, 7.5), (46, 8.8), (53, 9.0), (58, 8.2)]),
    ("Escadaria / Viela", [(15.5, 16.5), (15.6, 19.5), (15.9, 23.5), (15.5, 26.5)]),
    ("Beco da Casa", [(18, 16.9), (22.0, 16.7), (31.0, 16.1)]),
    ("Beco da Casa leste", [(37.5, 16.4), (38.6, 16.4)]),
    ("Viela do Mercado", [(40, 21.2)] + shift(sub(NE, 51.6, 57), 1.2)),
    ("Beco Estreito baixo", [(45.3, 22.5), (45.0, 24.0), (45.1, 26.5), (45.3, 27.5)]),
    ("Beco Estreito meio", [(45.3, 31.5), (45.0, 34.0), (45.7, 37.0), (45.3, 39.8)]),
    ("Rua do Largo oeste", shift(sub(B1A, 1, 26), 1.45)),
    ("Rua do Largo leste", shift(sub(B1B, 37.5, 59), 1.45)),
    ("Beco de Tras T2", shift(sub(B2, 1, 12), -1.15)),
    ("Rua de Cima", shift(sub(B2, 1, 59), 1.575)),
    ("Beco do Muro T1", shift(sub(NW, 1, 13), 0.95)),
    ("Viela T2", [(15.5, 31.5), (15.3, 35.0), (14.9, 38.0), (14.7, 39.8)]),
    ("Beco do Alto Leste", [(54.8, 34.2), (54.6, 37.5), (54.8, 39.8)]),
]

CAMERAS = {
    "A1_Aerial": ((-20.0, -26.0, 58.0), (30.0, 26.0, 3.0), 26),
    "A3_StreetLevel": ((4.0, 7.2, 2.0), (30.0, 9.4, 1.9), 24),
    "A6_BecoEstreito": ((45.1, 21.9, 5.3), (45.4, 36.0, 4.9), 20),
    "A4_Market": ((30.0, 6.0, 2.6), (44.0, 15.0, 2.2), 20),
    "A2_FromFrontDoor": ((25.9, 16.15, 4.05), (15.5, 18.0, 3.7), 17),
}
