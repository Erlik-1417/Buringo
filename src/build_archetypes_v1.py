"""Favela residential archetypes v1: four independent, human-scale house prototypes (Stage A redesign, prototype gate).

    blender -b --factory-startup --python-exit-code 1 --python src/build_archetypes_v1.py -- \
        --out favela_residential_archetypes_v1.blend --render previews/archetypes_v1

Independent of the Stage A v3-v6 neighbourhood generator chain; uses only src/residential_kit_v1.py.
Deterministic: no random numbers. Every archetype is its own collection with an empty root (ARCH_*_Root) and
separate Structure / Walls / Openings / Roof / Details objects, so each can be moved or edited on its own.
Refuses to overwrite an existing --out file unless --overwrite is given (only for scratch iterations).

A  Casa terrea           single-storey detached family home, ceramic-tile gable roof, small front yard
B  Sobrado geminado      two-storey house attached on both sides, front balcony, roof terrace with laundry shelter
C  Casa ampliada         original single storey (phase 1, plastered) + later brick/concrete-frame upper floor
                         (phase 2) with front terrace and external stair; starter bars for a future phase 3
D  Conjunto geminado     three attached homes behind one street front: 2 storeys / 1 storey + terrace / 2 storeys
                         with cantilevered brick upper floor and fibre-cement roof
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import residential_kit_v1 as K  # noqa: E402
from residential_kit_v1 import MB, CLEAR, SLAB, WALL_T, OPEN  # noqa: E402

MATS = {  # base colour (linear-ish sRGB values), roughness, metallic
    "Plaster_Ochre": ((0.80, 0.64, 0.38), 0.85, 0), "Plaster_Coral": ((0.76, 0.50, 0.42), 0.85, 0),
    "Plaster_Turquoise": ((0.47, 0.66, 0.64), 0.85, 0), "Plaster_OffWhite": ((0.84, 0.82, 0.76), 0.85, 0),
    "Plaster_Sage": ((0.60, 0.66, 0.52), 0.85, 0), "Plaster_Rose": ((0.74, 0.60, 0.60), 0.85, 0),
    "Brick": ((0.50, 0.22, 0.12), 0.9, 0), "Context_Ghost": ((0.42, 0.43, 0.45), 0.95, 0), "Concrete": ((0.56, 0.56, 0.54), 0.9, 0),
    "Concrete_Old": ((0.46, 0.46, 0.44), 0.95, 0), "Concrete_Sill": ((0.66, 0.66, 0.63), 0.9, 0),
    "Plinth": ((0.30, 0.30, 0.30), 0.95, 0), "Paving": ((0.52, 0.51, 0.48), 0.95, 0),
    "Glass": ((0.07, 0.09, 0.11), 0.12, 0), "Frame_White": ((0.86, 0.86, 0.84), 0.5, 0),
    "Frame_Alu": ((0.70, 0.71, 0.72), 0.35, 0.8), "Frame_Wood": ((0.36, 0.22, 0.13), 0.7, 0),
    "Door_Wood": ((0.40, 0.24, 0.13), 0.7, 0), "Door_Metal_Green": ((0.22, 0.38, 0.30), 0.5, 0.3),
    "Door_Metal_Grey": ((0.45, 0.46, 0.47), 0.5, 0.4), "Door_Metal_Maroon": ((0.42, 0.16, 0.14), 0.5, 0.3),
    "Grille": ((0.08, 0.08, 0.08), 0.6, 0.5), "Metal_Dark": ((0.12, 0.12, 0.12), 0.6, 0.5),
    "Metal_Green": ((0.20, 0.34, 0.27), 0.55, 0.4), "Rebar": ((0.30, 0.15, 0.08), 0.8, 0.6),
    "Roof_Tile": ((0.62, 0.30, 0.19), 0.8, 0), "Roof_Tile_Dark": ((0.50, 0.23, 0.14), 0.8, 0),
    "Fibrocement": ((0.68, 0.68, 0.65), 0.85, 0), "Wood": ((0.38, 0.25, 0.15), 0.8, 0),
    "Tank_Blue": ((0.12, 0.30, 0.58), 0.4, 0), "PVC": ((0.80, 0.80, 0.78), 0.5, 0),
    "Meter": ((0.62, 0.63, 0.62), 0.5, 0.3), "Asphalt": ((0.16, 0.16, 0.17), 0.95, 0),
    "Sidewalk": ((0.58, 0.57, 0.54), 0.95, 0), "Lot_Ground": ((0.44, 0.38, 0.31), 1.0, 0),
    "Fig_Skin": ((0.55, 0.36, 0.25), 0.6, 0), "Fig_Shirt": ((0.80, 0.25, 0.12), 0.7, 0),
    "Fig_Pants": ((0.13, 0.17, 0.28), 0.8, 0), "Fig_Shoes": ((0.05, 0.05, 0.05), 0.8, 0),
    "Fig_Hair": ((0.04, 0.03, 0.03), 0.8, 0), "Label_White": ((0.92, 0.92, 0.90), 0.6, 0),
    "Scale_Black": ((0.03, 0.03, 0.03), 0.7, 0), "Scale_White": ((0.92, 0.92, 0.92), 0.7, 0),
}
COMP = ("Structure", "Walls", "Openings", "Roof", "Details")


def comps():
    return {c: MB() for c in COMP}


def panel(mw, mo, axis, a0, a1, c0, c1, out, zf, ztop, mat, ops, st):
    """Infill wall panel between two frame columns, openings as (u_abs, key)."""
    holes = []
    for u, key in ops:
        o = OPEN[key]
        holes.append((u, u + o["w"], zf + o["sill"], zf + o["head"]))
        K.fill(mo, axis, u, u + o["w"], c0, c1, out, zf + o["sill"], zf + o["head"], o["kind"], st)
    K.wall(mw, axis, a0, a1, c0, c1, zf, ztop, mat, holes)
    return [dict(side=f"{axis}-panel", key=k, w=OPEN[k]["w"], h=round(OPEN[k]["head"] - OPEN[k]["sill"], 2), sill=OPEN[k]["sill"], floor_z=zf) for _, k in ops]


# ===================================================================================== A
def arch_A():
    c = comps()
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    W, D, Y0, F = 6.20, 8.00, 1.60, 0.30
    y0, y1 = Y0, Y0 + D
    zt = F + CLEAR + 0.12                      # wall plate incl. 12 cm ceiling slab (laje de forro) = 3.22
    pitch = math.radians(18)
    k = math.tan(pitch)
    ym = (y0 + y1) / 2
    ridge = zt + (D / 2) * k
    S.box(-0.03, y0 - 0.03, 0, W + 0.03, y1 + 0.03, F, "Plinth")
    mats = {s: "Plaster_Ochre" for s in ("front", "back", "left", "right")}
    ops = {"front": [(0.70, "door"), (2.30, "win_l"), (4.50, "win_s")],
           "right": [(1.20, "win_s"), (4.00, "bath"), (5.60, "win_s")],
           "back": [(0.80, "door80"), (2.20, "win"), (4.60, "win_s")]}
    rec = K.storey_walls(Wm, O, 0, y0, W, y1, F, zt, mats, ops, F, dict(frame="Frame_White", door="Door_Wood", grille=True))
    S.box(WALL_T, y0 + WALL_T, F + CLEAR, W - WALL_T, y1 - WALL_T, zt, "Concrete")
    for xa, xb in ((0, WALL_T), (W - WALL_T, W)):           # gable walls
        Wm.prism_x(xa, xb, [(y0, zt), (y1, zt), (ym, ridge)], "Plaster_Ochre")
    e, g, th = 0.50, 0.30, 0.10                              # eave / verge overhang, roof build-up
    ze = zt - e * k
    R.slope(-g, W + g, y0 - e, ze + th, ym, ridge + th, th, "Roof_Tile")
    R.slope(-g, W + g, ym, ridge + th, y1 + e, ze + th, th, "Roof_Tile")
    s = 0.35                                                 # tile courses, every 0.35 m along the slope
    while s < D / 2 + e - 0.1:
        for sign in (-1, 1):
            ya = ym + sign * (D / 2 + e - s)
            yb = ya - sign * 0.05
            R.slope(-g, W + g, ya, ze + th + s * k + 0.03, yb, ze + th + (s + 0.05) * k + 0.03, 0.04, "Roof_Tile_Dark")
        s += 0.35
    R.box(-g, ym - 0.13, ridge + 0.07, W + g, ym + 0.13, ridge + 0.20, "Roof_Tile_Dark")
    for ye, sg in ((y0 - e, -1), (y1 + e, 1)):               # fascia boards
        R.box(-g, ye - sg * 0.0, ze - 0.10, W + g, ye + sg * 0.03, ze + th + 0.02, "Wood")
    for xa, xb in ((-g - 0.03, -g), (W + g, W + g + 0.03)):  # barge boards
        R.prism_x(xa, xb, [(y0 - e, ze - 0.08), (y0 - e, ze + th + 0.04), (ym, ridge + th + 0.04), (ym, ridge - 0.08)], "Wood")
        R.prism_x(xa, xb, [(ym, ridge - 0.08), (ym, ridge + th + 0.04), (y1 + e, ze + th + 0.04), (y1 + e, ze - 0.08)], "Wood")
    # porch, step, canopy
    S.box(0.40, y0 - 1.20, 0, 2.00, y0, 0.15, "Concrete")
    S.box(0.55, y0 - 0.35, 0.15, 1.85, y0, F, "Concrete")
    Dt.box(0.45, y0 - 1.10, F + 2.35, 1.85, y0, F + 2.45, "Concrete")
    # front yard: paving, 1.10 m wall with steel gate, meter box
    S.box(0, 0, 0, W, y0 - 1.2, 0.02, "Paving")
    for xa, xb in ((0, 0.55), (1.75, W)):
        K.wall(Dt, "x", xa, xb, 0, 0.15, 0, 1.10, "Plaster_Ochre")
        Dt.box(xa, -0.02, 1.10, xb, 0.17, 1.15, "Concrete")
    K.wall(Dt, "y", 0.15, y0, 0, 0.15, 0, 1.10, "Plaster_Ochre")
    Dt.box(-0.02, 0.15, 1.10, 0.17, y0, 1.15, "Concrete")
    for xa in (0.40, 1.75):
        Dt.box(xa, -0.03, 0, xa + 0.20, 0.18, 1.30, "Plaster_Ochre")
    K.railing(Dt, "x", 0.60, 1.75, 0.075, 0.02, h=1.05, mat="Metal_Green", post=0.6)
    Dt.box(2.10, -0.10, 0.55, 2.50, 0.0, 1.05, "Meter")
    meta = dict(code="A", name="Casa terrea (single-storey family home)", floors=1, width_m=W, depth_m=D,
                ground_floor_gross_m2=round(W * D, 1), gross_floor_area_m2=round(W * D, 1),
                ffl_m=F, clear_height_m=CLEAR, eave_plate_m=round(zt, 2), ridge_m=round(ridge + 0.20, 2),
                roof="ceramic tile gable, 18 deg, 0.50 m eaves / 0.30 m verges, over a 12 cm concrete ceiling slab",
                lot_m=[W, round(Y0 + D, 1)], setback_m=Y0)
    return c, rec, meta, dict(W=W, D=Y0 + D, fig=(W + 0.8, -0.7))


# ===================================================================================== B
def arch_B():
    c = comps()
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    W, D, F = 5.60, 9.00, 0.20
    z1 = F + CLEAR; f1 = z1 + SLAB; z2 = f1 + CLEAR; rf = z2 + SLAB      # 3.00 3.15 5.95 6.10
    t = WALL_T
    mats = {"front": "Plaster_Coral", "back": "Plaster_Coral", "left": "Brick", "right": "Brick"}
    st = dict(frame="Frame_Alu", door="Door_Metal_Green", grille=True)
    S.box(-0.02, -0.02, 0, W + 0.02, D + 0.02, F, "Plinth")
    rec = K.storey_walls(Wm, O, 0, 0, W, D, F, f1, mats, {"front": [(0.45, "door"), (2.00, "win_l")],
                                                          "back": [(0.60, "win"), (3.90, "door80")]}, F, st)
    rec += K.storey_walls(Wm, O, 0, 0, W, D, f1, rf, mats, {"front": [(0.80, "door80"), (3.20, "win")],
                                                           "back": [(0.60, "win_s"), (2.40, "bath"), (3.90, "win_s")]}, f1, st)
    S.box(t, t, z1, W - t, D - t, f1, "Concrete")
    hy0, hx1 = 5.90, 1.15                                     # stair opening to the roof terrace
    S.box(t, t, z2, W - t, hy0, rf, "Concrete")
    S.box(hx1, hy0, z2, W - t, D - t, rf, "Concrete")
    K.parapet(R, 0, 0, W, D, rf, 1.10, mats)
    # front balcony (1.0 m), shelters the entrance
    S.box(0.40, -1.00, z1, 2.60, 0, f1, "Concrete")
    K.railing(Dt, "x", 0.40, 2.60, -0.975, f1, 1.0)
    for x in (0.425, 2.575):
        K.railing(Dt, "y", -1.0, -0.02, x, f1, 1.0)
    S.box(0.35, -0.32, 0, 1.45, 0, F, "Concrete")
    Dt.box(3.80, -0.10, 0.90, 4.20, 0, 1.40, "Meter")
    K.downpipe(Dt, W - 0.30, -0.05, 0.0, rf + 0.3)
    # roof terrace: railing at the stair opening, open laundry shelter, water tank, clothes lines
    K.railing(Dt, "y", 6.50, D - t, hx1 + 0.02, rf, 1.0)
    for x, y, h in ((0.25, 5.65, 2.40), (3.10, 5.65, 2.40), (0.25, D - 0.25, 2.20), (3.10, D - 0.25, 2.20)):
        Dt.box(x - 0.05, y - 0.05, rf, x + 0.05, y + 0.05, rf + h, "Metal_Dark")
    R.slope(0.10, 3.30, 5.45, rf + 2.45, D + 0.15, rf + 2.23, 0.03, "Fibrocement")
    x = 0.10
    while x < 3.25:
        R.slope(x, x + 0.06, 5.45, rf + 2.47, D + 0.15, rf + 2.25, 0.03, "Fibrocement")
        x += 0.18
    for x in (1.6, 2.0, 2.4):
        Dt.box(x - 0.004, 5.65, rf + 1.85, x + 0.004, D - 0.25, rf + 1.858, "Metal_Dark")
    K.tank(Dt, 4.40, 7.70, rf)
    meta = dict(code="B", name="Sobrado geminado (two-storey attached family house)", floors=2, width_m=W, depth_m=D,
                ground_floor_gross_m2=round(W * D, 1), gross_floor_area_m2=round(2 * W * D, 1),
                ffl_m=F, clear_height_m=CLEAR, roof_slab_m=rf, parapet_top_m=round(rf + 1.14, 2),
                laundry_shelter_top_m=round(rf + 2.5, 2),
                roof="flat concrete laje used as roof terrace: 1.10 m parapet, open fibre-cement laundry shelter over the stair opening, 1000 l tank",
                upper_floor="identical 5.60 x 9.00 m footprint, walls continuous with the ground floor; 1.0 m balcony",
                party_walls="left and right (raw brick, ready for neighbours)")
    return c, rec, meta, dict(W=W, D=D, fig=(W + 0.8, -0.7))


# ===================================================================================== C
def arch_C():
    c = comps()
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    W, D, F = 6.60, 8.40, 0.25
    z1 = F + CLEAR; f1 = z1 + SLAB                                       # 3.05 3.20
    mats = {s: "Plaster_Turquoise" for s in ("front", "back", "left", "right")}
    S.box(-0.02, -0.02, 0, W + 0.02, D + 0.02, F, "Plinth")
    rec = K.storey_walls(Wm, O, 0, 0, W, D, F, z1, mats, {"front": [(0.80, "door"), (2.50, "win"), (4.80, "win_s")],
                                                          "right": [(1.80, "win_s"), (5.20, "bath")],
                                                          "back": [(1.50, "win_s"), (4.20, "win_s")]}, F,
                         dict(frame="Frame_Wood", door="Door_Wood", grille=True))
    S.box(-0.04, -0.04, z1, W + 0.04, D + 0.04, f1, "Concrete_Old")    # phase-1 roof slab, now the terrace floor
    S.box(0.70, -0.30, 0, 1.80, 0, F, "Concrete")
    # ---- phase 2: concrete frame + brick infill over the rear 5.2 m, aligned with the side and back walls
    Ys, zb, ztop = 3.20, f1 + 2.60, f1 + 2.90                            # beam bottom 5.80, slab bottom 6.10
    rs = ztop + 0.12
    cols = [(x, y) for x in (0.0, 3.2, 6.4) for y in (Ys, 8.2)] + [(0.0, 5.7), (6.4, 5.7)]
    for x, y in cols:
        S.box(x, y, f1, x + 0.2, y + 0.2, zb, "Concrete")
    S.box(0, Ys, zb, W, Ys + 0.2, ztop, "Concrete"); S.box(0, 8.2, zb, W, D, ztop, "Concrete")
    S.box(0, Ys + 0.2, zb, 0.2, 8.2, ztop, "Concrete"); S.box(6.4, Ys + 0.2, zb, W, 8.2, ztop, "Concrete")
    S.box(-0.03, Ys - 0.03, ztop, W + 0.03, D + 0.03, rs, "Concrete")
    st = dict(frame="Frame_Alu", door="Door_Metal_Grey", lintel=True)
    for a0, a1, ops in ((0.2, 3.2, [(0.90, "door80")]), (3.4, 6.4, [(4.30, "win")])):
        rec += panel(Wm, O, "x", a0, a1, Ys + 0.03, Ys + 0.17, -1, f1, zb, "Brick", ops, st)
    for a0, a1, ops in ((0.2, 3.2, [(1.20, "win_s")]), (3.4, 6.4, [(4.60, "bath")])):
        rec += panel(Wm, O, "x", a0, a1, 8.23, 8.37, +1, f1, zb, "Brick", ops, st)
    for a0, a1, ops in ((Ys + 0.2, 5.7, [(4.10, "win_s")]), (5.9, 8.2, [(6.60, "win_s")])):
        rec += panel(Wm, O, "y", a0, a1, 6.43, 6.57, +1, f1, zb, "Brick", ops, st)
    for a0, a1 in ((Ys + 0.2, 5.7), (5.9, 8.2)):
        panel(Wm, O, "y", a0, a1, 0.03, 0.17, -1, f1, zb, "Brick", [], st)
    for x, y in cols:
        K.rebar(Dt, x + 0.1, y + 0.1, rs)
    K.tank(Dt, 4.90, 7.10, rs)
    # front terrace on the old slab: unfinished brick parapet (no cap yet)
    K.wall(R, "x", 0, W, 0, 0.12, f1, f1 + 0.90, "Brick")
    K.wall(R, "y", 0.12, Ys, 0, 0.12, f1, f1 + 0.90, "Brick")
    K.wall(R, "y", 0.12, 1.40, W - 0.12, W, f1, f1 + 0.90, "Brick")
    # external concrete stair in the side passage: landing at terrace level, 18 risers, 0.27 m treads
    xs0, xs1 = 6.65, 7.55
    S.box(6.62, 1.40, f1 - 0.15, xs1, 3.00, f1, "Concrete")
    for y in (1.40, 2.80):
        S.box(xs1 - 0.20, y, 0, xs1, y + 0.20, f1 - 0.15, "Concrete")
    n = 18
    r = f1 / n
    for i in range(1, n):
        zt_ = f1 - i * r
        ya = 3.00 + (i - 1) * 0.27
        Dt.box(xs0, ya, max(0.0, zt_ - r - 0.14), xs1, ya + 0.27, zt_, "Concrete")
    yb = 3.00 + (n - 1) * 0.27
    Dt.slope(xs1 - 0.05, xs1, 3.00, f1 + 0.95, yb, r + 0.95, 0.04, "Metal_Dark")
    Dt.slope(xs1 - 0.045, xs1 - 0.005, 3.00, f1 + 0.50, yb, r + 0.50, 0.025, "Metal_Dark")
    for i in (1, 5, 9, 13, 17):
        y = 3.00 + (i - 0.5) * 0.27
        Dt.box(xs1 - 0.05, y - 0.02, f1 - i * r, xs1, y + 0.02, f1 - i * r + 0.95, "Metal_Dark")
    K.railing(Dt, "y", 1.40, 3.00, xs1 - 0.025, f1, 0.95)
    K.railing(Dt, "x", xs0, xs1, 1.425, f1, 0.95)
    S.box(W, 0, 0, W + 1.0, D, 0.02, "Paving")
    Dt.slope(0.60, 2.00, -0.70, F + 2.40, 0.0, F + 2.52, 0.03, "Fibrocement")   # small awning over the old door
    meta = dict(code="C", name="Casa ampliada (incrementally expanded self-built house)", floors=2, width_m=W, depth_m=D,
                ground_floor_gross_m2=round(W * D, 1), upper_floor_gross_m2=round(W * (D - Ys), 1),
                gross_floor_area_m2=round(W * D + W * (D - Ys), 1), ffl_m=F, clear_height_m=CLEAR,
                upper_clear_height_m=round(ztop - f1, 2), terrace_m=[W, Ys], roof_slab_m=round(rs, 2),
                stair="external concrete, 18 risers x %.3f m, 0.27 m treads, 0.90 m wide, landing at terrace level" % r,
                phases="1: plastered turquoise single storey with laje; 2: concrete frame + raw brick rear upper floor (6.60 x 5.20 m), front 3.2 m of the old laje kept as terrace; 3 (future): starter bars on every column",
                upper_floor_alignment="shares the left, right and back wall lines with phase 1 (no inward setback except the functional front terrace)")
    return c, rec, meta, dict(W=W + 1.0, D=D, fig=(W + 1.0 + 0.7, -0.7))


# ===================================================================================== D
def arch_D():
    c = comps()
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    F = 0.20
    z1 = F + CLEAR; f1 = z1 + SLAB; z2 = f1 + CLEAR; rf = z2 + SLAB
    t = WALL_T
    rec = []
    # ---- unit 1: 5.0 x 8.5, two storeys, flat roof with parapet (left end wall raw brick)
    W1, D1 = 5.0, 8.5
    m1 = {"front": "Plaster_OffWhite", "back": "Plaster_OffWhite", "left": "Brick", "right": "Brick"}
    st1 = dict(frame="Frame_White", door="Door_Metal_Grey", grille=False)
    S.box(-0.02, -0.02, 0, W1, D1 + 0.02, F, "Plinth")
    rec += K.storey_walls(Wm, O, 0, 0, W1, D1, F, f1, m1, {"front": [(0.50, "door"), (2.20, "win")],
                                                         "back": [(1.00, "win_s"), (3.20, "door80")]}, F, st1)
    rec += K.storey_walls(Wm, O, 0, 0, W1, D1, f1, rf, m1, {"front": [(0.60, "win_s"), (2.80, "win")],
                                                          "back": [(1.00, "win_s"), (3.00, "bath")]}, f1, st1)
    S.box(t, t, z1, W1 - t, D1 - t, f1, "Concrete"); S.box(t, t, z2, W1 - t, D1 - t, rf, "Concrete")
    K.parapet(R, 0, 0, W1, D1, rf, 0.90, m1)
    K.tank(Dt, 3.70, 6.90, rf)
    Dt.box(0.30, -0.70, F + 2.30, 1.60, 0, F + 2.40, "Concrete")
    S.box(0.35, -0.30, 0, 1.55, 0, F, "Concrete")
    K.downpipe(Dt, 4.70, -0.05, 0, rf + 0.3)
    # ---- unit 2: 5.8 x 8.0 single storey between the two, recessed 0.8 m porch, laje roof terrace
    x0, x1, D2, fy = W1, W1 + 5.8, 8.0, 0.80
    m2 = {"front": "Plaster_Sage", "back": "Plaster_Sage"}
    S.box(x0, fy, 0, x1, D2 + 0.02, F, "Plinth")
    S.box(x0, 0, 0, x1, fy, F, "Concrete")
    rec += K.storey_walls(Wm, O, x0, fy, x1, D2, F, z1, m2, {"front": [(0.70, "door"), (2.00, "win_l"), (4.30, "win_s")],
                                                            "back": [(1.00, "win_s"), (3.50, "win_s")]}, F,
                          dict(frame="Frame_Alu", door="Door_Wood", grille=True), sides=("front", "back"))
    S.box(x0, 0, z1, x1, D2, f1, "Concrete")                 # roof slab, cantilevers over the porch
    K.railing(Dt, "x", x0, x1, 0.05, f1, 1.0)
    K.railing(Dt, "x", x0, x1, D2 - 0.05, f1, 1.0)
    K.tank(Dt, x1 - 1.1, 6.60, f1)
    for x in (x0 + 0.9, x1 - 2.4):
        Dt.box(x - 0.03, 2.0, f1, x + 0.03, 2.06, f1 + 1.9, "Metal_Dark")
    Dt.box(x0 + 0.9, 2.02, f1 + 1.80, x1 - 2.4, 2.026, f1 + 1.806, "Metal_Dark")
    # ---- unit 3: 5.2 x 9.0, plastered ground floor + later raw-brick upper floor cantilevered 0.6 m, fibre-cement roof
    x0, x1, D3, cy = W1 + 5.8, W1 + 5.8 + 5.2, 9.0, -0.60
    m3 = {"front": "Plaster_Rose", "back": "Plaster_Rose", "left": "Brick", "right": "Brick"}
    S.box(x0, -0.02, 0, x1 + 0.02, D3 + 0.02, F, "Plinth")
    rec += K.storey_walls(Wm, O, x0, 0, x1, D3, F, z1, m3, {"front": [(0.50, "door"), (2.10, "win"), (3.70, "win_s")],
                                                           "back": [(1.50, "win_s")]}, F,
                          dict(frame="Frame_Wood", door="Door_Metal_Maroon", grille=True))
    S.box(x0, cy, z1, x1, D3, f1, "Concrete")
    mb = {s: "Brick" for s in ("front", "back", "left", "right")}
    rec += K.storey_walls(Wm, O, x0, cy, x1, D3, f1, z2, mb, {"front": [(0.60, "win_l"), (3.40, "bath")],
                                                             "back": [(1.00, "win_s"), (3.20, "win_s")]}, f1,
                          dict(frame="Frame_Alu", lintel=True))
    zf = 6.65                                                   # high front wall, roof falls 7 % to the back
    Wm.box(x0, cy, z2, x1, cy + t, zf, "Brick")
    for xa, xb in ((x0, x0 + t), (x1 - t, x1)):
        Wm.prism_x(xa, xb, [(cy + t, z2), (D3, z2), (cy + t, zf - t * (zf - z2) / (D3 - cy))], "Brick")
    for x, y in ((x0, cy), (x1 - 0.2, cy), (x0, D3 - 0.2), (x1 - 0.2, D3 - 0.2)):
        S.box(x - 0.01, y - 0.01, f1, x + 0.21, y + 0.21, z2, "Concrete")
    kk = (zf - z2) / (D3 - cy)
    zr = lambda y: zf - (y - cy) * kk + 0.06  # noqa: E731
    R.slope(x0 - 0.10, x1 + 0.10, cy - 0.35, zr(cy - 0.35), D3 + 0.35, zr(D3 + 0.35), 0.035, "Fibrocement")
    x = x0 - 0.10
    while x < x1 + 0.05:
        R.slope(x, x + 0.06, cy - 0.35, zr(cy - 0.35) + 0.025, D3 + 0.35, zr(D3 + 0.35) + 0.025, 0.03, "Fibrocement")
        x += 0.18
    S.box(x0 + 0.40, -0.30, 0, x0 + 1.50, 0, F, "Concrete")
    Dt.box(x1 - 0.70, -0.10, 0.90, x1 - 0.30, 0, 1.40, "Meter")
    W = x1
    meta = dict(code="D", name="Conjunto geminado (compact attached cluster of three homes)", floors="2 / 1 / 2", width_m=W,
                depth_m=D3, units=[
                    dict(unit="D1", width_m=W1, depth_m=D1, floors=2, gross_m2=round(2 * W1 * D1, 1), roof="flat laje, 0.90 m parapet, tank"),
                    dict(unit="D2", width_m=5.8, depth_m=D2, floors=1, gross_m2=round(5.8 * (D2 - fy), 1), roof="laje terrace with railings, tank, clothes line; 0.8 m covered porch"),
                    dict(unit="D3", width_m=5.2, depth_m=D3, floors=2, gross_m2=round(5.2 * D3 + 5.2 * (D3 - cy), 1), roof="fibre-cement mono-pitch (7 %) over a raw-brick upper floor cantilevered 0.60 m over the sidewalk")],
                gross_floor_area_m2=round(2 * W1 * D1 + 5.8 * (D2 - fy) + 5.2 * D3 + 5.2 * (D3 - cy), 1),
                ffl_m=F, clear_height_m=CLEAR, shared_walls="D1|D2 and D2|D3 (single 15 cm party walls owned by the taller unit)")
    return c, rec, meta, dict(W=W, D=D3, fig=(W + 0.8, -0.7))


# ===================================================================================== scene
def brick_nodes(m, col, bsdf):
    """Blockout-only fair-faced ceramic block pattern (29 x 19 cm, world-space, picks the wall plane from the normal).
    Evaluation aid in Blender; not a Unity texture."""
    N, L = m.node_tree.nodes, m.node_tree.links
    geo = N.new("ShaderNodeNewGeometry")
    sp, sn = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sp.inputs[0])
    L.new(geo.outputs["Normal"], sn.inputs[0])
    outs = []
    for a in ("X", "Y"):
        cb = N.new("ShaderNodeCombineXYZ")
        L.new(sp.outputs[a], cb.inputs["X"])
        L.new(sp.outputs["Z"], cb.inputs["Y"])
        b = N.new("ShaderNodeTexBrick")
        L.new(cb.outputs[0], b.inputs["Vector"])
        b.inputs["Scale"].default_value = 1.0
        b.inputs["Mortar Size"].default_value = 0.011
        b.inputs["Brick Width"].default_value = 0.29
        b.inputs["Row Height"].default_value = 0.19
        b.inputs["Color1"].default_value = (*col, 1)
        b.inputs["Color2"].default_value = (col[0] * 0.82, col[1] * 0.80, col[2] * 0.80, 1)
        b.inputs["Mortar"].default_value = (0.60, 0.55, 0.48, 1)
        b.offset = 0.5
        outs.append(b)
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    L.new(sn.outputs["X"], ab.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    L.new(ab.outputs[0], gt.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(gt.outputs[0], mix.inputs[0])
    L.new(outs[0].outputs["Color"], mix.inputs[6])     # faces along x (normal +-y): (x, z)
    L.new(outs[1].outputs["Color"], mix.inputs[7])     # faces along y (normal +-x): (y, z)
    L.new(mix.outputs[2], bsdf.inputs["Base Color"])


def build(args):
    import bpy
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    matlib = {}
    for name, (col, rough, metal) in MATS.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*col, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        m.diffuse_color = (*col, 1)
        if name == "Brick":
            brick_nodes(m, col, bsdf)
        matlib[name] = m

    def coll(name, parent=None):
        cc = bpy.data.collections.new(name)
        (parent or sc.collection).children.link(cc)
        return cc

    report = dict(version="archetypes_v1", archetypes={}, checks=[])
    gap = 4.0
    x = 0.0
    placed = []
    builders = (("A", "ARCH_A_Casa_Terrea", arch_A), ("B", "ARCH_B_Sobrado_Geminado", arch_B),
                ("C", "ARCH_C_Casa_Ampliada", arch_C), ("D", "ARCH_D_Conjunto_Geminado", arch_D))
    ref = coll("REF_Human_Scale")
    for code, cname, fn in builders:
        c, rec, meta, lay = fn()
        cc = coll(cname)
        root = bpy.data.objects.new(f"ARCH_{code}_Root", None)
        root.empty_display_type = "ARROWS"
        root.location = (x, 0, 0)
        cc.objects.link(root)
        for comp in COMP:
            c[comp].to_object(f"ARCH_{code}_{comp}", cc, matlib, origin=(x, 0, 0), parent=root)
        fig = MB()
        K.human(fig, 0, 0)
        fo = fig.to_object(f"REF_Human_175_{code}", ref, matlib, origin=(x + lay["fig"][0], lay["fig"][1], 0))
        placed.append((code, cname, x, lay))
        meta["openings"] = rec
        meta["origin_x_m"] = x
        report["archetypes"][code] = meta
        x += lay["W"] + gap
    total_x = x - gap
    # context ground (street, sidewalk, lots), labels, scale pole
    ctx = coll("CONTEXT_Ground")
    g = MB()
    g.box(-8, -7.5, -0.30, total_x + 8, -1.4, -0.15, "Asphalt")
    g.box(-8, -1.4, -0.30, total_x + 8, 0.0, 0.0, "Sidewalk")
    g.box(-8, 0.0, -0.30, total_x + 8, 14.0, -0.002, "Lot_Ground")
    for i in range(6):                                          # 3 m scale pole, 0.5 m bands
        g.box(-2.6, -1.0, i * 0.5, -2.5, -0.9, (i + 1) * 0.5, "Scale_Black" if i % 2 == 0 else "Scale_White")
    g.to_object("CONTEXT_Street_Lots", ctx, matlib)
    # neutral grey neighbour stubs beside B only, to show it as an attached house (context, not a design proposal)
    xb = [p for p in placed if p[0] == "B"][0]
    gh = MB()
    gh.box(xb[2] - 2.6, 0.0, 0, xb[2], 8.6, 3.35, "Context_Ghost")
    gh.box(xb[2] + xb[3]["W"], 0.3, 0, xb[2] + xb[3]["W"] + 2.6, 9.2, 6.25, "Context_Ghost")
    gh.to_object("CONTEXT_B_Neighbour_Stubs", ctx, matlib)
    for code, cname, x0, lay in placed:
        cu = bpy.data.curves.new(f"LBL_{code}", "FONT")
        cu.body = code
        cu.size = 1.4
        cu.align_x = "CENTER"
        ob = bpy.data.objects.new(f"LABEL_{code}", cu)
        ob.location = (x0 + lay["W"] / 2, -4.6, -0.145)
        ob.data.materials.append(matlib["Label_White"])
        ctx.objects.link(ob)
    # ---------------------------------------------------------------- measurement + checks (actual mesh data)
    from mathutils import Vector
    bpy.context.view_layer.update()
    boxes = {}
    for code, cname, x0, lay in placed:
        pts = []
        for ob in bpy.data.collections[cname].objects:
            if ob.type == "MESH":
                pts += [ob.matrix_world @ Vector(cn) for cn in ob.bound_box]
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        boxes[code] = (mn, mx)
        report["archetypes"][code]["measured_bbox_m"] = dict(x=round(mx[0] - mn[0], 2), y=round(mx[1] - mn[1], 2), z=round(mx[2] - mn[2], 2))
    for ob in ref.objects:
        h = max((ob.matrix_world @ Vector(cn)).z for cn in ob.bound_box) - min((ob.matrix_world @ Vector(cn)).z for cn in ob.bound_box)
        report["checks"].append(dict(name=f"{ob.name} height", ok=abs(h - 1.75) < 0.005, value=round(h, 3)))
    codes = list(boxes)
    for i in range(len(codes) - 1):
        a, b = boxes[codes[i]], boxes[codes[i + 1]]
        report["checks"].append(dict(name=f"{codes[i]}/{codes[i+1]} no overlap", ok=a[1][0] < b[0][0], value=round(b[0][0] - a[1][0], 2)))
    for code, m in report["archetypes"].items():
        doors = [o for o in m["openings"] if o["sill"] == 0]
        report["checks"].append(dict(name=f"{code} doors >= 0.80 x 2.10", ok=all(o["w"] >= 0.8 and o["h"] >= 2.10 for o in doors), value=len(doors)))
        report["checks"].append(dict(name=f"{code} clear storey height >= 2.70", ok=m["clear_height_m"] >= 2.70, value=m["clear_height_m"]))
    report["passed"] = all(ch["ok"] for ch in report["checks"])
    return report, placed, total_x


def setup_render(placed, total_x, outdir):
    import bpy
    from mathutils import Vector
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.eevee.taa_render_samples = 48
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.render.image_settings.file_format = "PNG"
    w = bpy.data.worlds.new("WORLD_Daylight_Neutral")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.70, 0.82, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sc.world = w
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    cl = bpy.data.collections.new("CAMERAS_LIGHTS")
    sc.collection.children.link(cl)
    sd = bpy.data.lights.new("SUN_Afternoon", "SUN")
    sd.energy = 4.2
    sd.color = (1.0, 0.93, 0.84)
    sd.angle = math.radians(1.5)
    so = bpy.data.objects.new("SUN_Afternoon", sd)
    so.rotation_euler = (math.radians(52), 0, math.radians(-38))
    cl.objects.link(so)

    def cam(name, loc, tgt, lens=24, ortho=None):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 300
        if ortho:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        d = Vector(tgt) - Vector(loc)
        co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cl.objects.link(co)
        return co

    shots = []
    shots.append((cam("CAM_00_Overview", (-11, -22, 14), (total_x * 0.44, 4.5, 2.5), lens=24), "arch_v1_00_overview_all.png", (1600, 900)))
    for code, cname, x0, lay in placed:
        W, D = lay["W"], lay["D"]
        h = {"A": 2.4, "B": 3.6, "C": 3.4, "D": 3.4}[code]
        if code == "C":
            loc, tgt = (x0 + W + 4.2, -6.3, 1.65), (x0 + W * 0.45, 2.5, h)
        elif code == "D":
            loc, tgt = (x0 - 6.5, -7.0, 1.65), (x0 + W * 0.50, 2.5, h)
        else:
            loc, tgt = (x0 - 4.3, -6.3, 1.65), (x0 + W * 0.55, 2.0, h)
        shots.append((cam(f"CAM_{code}_Street", loc, tgt, lens=18), f"arch_v1_{code}_street_3q.png", (1600, 900)))
        far = 1.35 if code == "D" else 1.0
        shots.append((cam(f"CAM_{code}_Aerial", (x0 + W / 2 + 9 * far, -10 * far, 15 * far), (x0 + W / 2, D / 2, 3.0), lens=32),
                      f"arch_v1_{code}_aerial_roof.png", (1600, 900)))
    span = total_x + 5
    shots.append((cam("CAM_Elevation_Ortho", (total_x / 2 - 1.0, -40, 4.2), (total_x / 2 - 1.0, 0, 4.2), ortho=span), "arch_v1_10_front_elevation_scale.png", (2400, 640)))
    return shots


def main():
    import bpy
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default
    out = Path(arg("--out", str(ROOT / "favela_residential_archetypes_v1.blend"))).resolve()
    if out.exists() and "--overwrite" not in argv:
        raise SystemExit(f"refusing to overwrite existing {out}")
    report, placed, total_x = build(argv)
    rdir = arg("--render")
    shots = setup_render(placed, total_x, rdir)
    report["cameras"] = [s[0].name for s in shots]
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    rep = out.with_suffix(".report.json")
    rep.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("SAVED", out, "passed", report["passed"])
    if rdir:
        rd = Path(rdir).resolve()
        rd.mkdir(parents=True, exist_ok=True)
        sc = bpy.context.scene
        only = arg("--only")
        for co, fname, (rx, ry) in shots:
            if only and only not in fname:
                continue
            sc.camera = co
            sc.render.resolution_x, sc.render.resolution_y = rx, ry
            sc.render.filepath = str(rd / fname)
            bpy.ops.render.render(write_still=True)
            print("RENDER", fname)
    if not report["passed"]:
        raise SystemExit("checks failed: " + str([c for c in report["checks"] if not c["ok"]]))


if __name__ == "__main__":
    main()
