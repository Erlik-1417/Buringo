"""Parametric unit families derived from the approved Composition V2 houses, plus the unit rule checker.

Every generator returns a unit spec in exactly the format consumed by unit.build_unit (local frame: x along the
street front 0..W, y away from the street 0..D, z = 0 at the ground floor level). Specs are plain data, so a single
plot can be edited by hand later without regenerating its neighbours. All choices are deterministic (k = variant).

Families (approved V2 reference in brackets)
  C_expand       built in phases: frame + brick rear upper floor, front terrace, optional external stair   (S3, E2)
  D_row          attached row house, raw brick upper floor, roof hatch, laundry, tank stand                (W1, S1, E1)
  D_low          one storey with shop/bar front, waiting laje with starter columns                        (S2)
  D_sheet        newest upper room under corrugated sheet, tank on a steel tower                          (S4)
  Old_plastered  older, more finished house: plastered, capped parapet, small corner stair room           (W2)
No family produces pitched roofs, shrinking stacks or rooftop boxes without a function.

Rules (check_unit) - user refinement R1 (2026-11-19): the 4.3 m / 24 m2 minimums are guidelines for INDEPENDENT
FAMILY HOMES (error); shops, utility structures and extensions attached to a larger home may be smaller (warning).
"""
from .core import OPEN, H
from .unit import fl, M

FAMILIES = ("C_expand", "D_row", "D_low", "D_sheet", "Old_plastered")
USES = ("home", "shop", "utility", "extension")
ROOF_KEYS = {"parapet", "rough", "hatch", "tank_stand", "laundry", "laundry_level", "stairhouse", "tank", "lean_to", "rebar", "rebar_cols"}
T = 0.15
INC = ["Sage", "Ochre", "Coral", "Blue", "Turq", "Pink", "Grey"]          # PlasterInc_* colours
OLD = {"Ochre": "Ochre", "Coral": "Coral", "Blue": "Blue", "Turq": "Turq", "Sage": "White", "Pink": "Coral", "Grey": "White"}
FRAMES = ["Frame_Alu", "Frame_White", "Frame_Wood"]
DOORS = ["Door_Metal_Green", "Door_Metal_Blue", "Door_Wood", "Door_Metal_Maroon", "Door_Metal_Grey"]


# --------------------------------------------------------------------------------------------- helpers
def _row(length, keys, start=0.4, gap=0.45, end=0.35):
    """Place opening keys left to right along a wall of `length`; keys that do not fit are dropped."""
    out, u = [], start
    for k in keys:
        w = OPEN[k]["w"]
        if u + w > length - end:
            continue
        out.append((round(u, 2), k))
        u += w + gap
    return out


def _free_spot(length, ops, width=0.38, z_conflict=True):
    """First x where a 0.38 m meter box fits between front openings (meter sits at 1.10-1.60 m)."""
    occ = sorted((u, u + OPEN[k]["w"]) for u, k in ops)
    x = 0.2
    for a, b in occ:
        if x + width + 0.1 <= a:
            return round(x, 2)
        x = max(x, b + 0.15)
    return round(x, 2) if x + width <= length - 0.2 else None


def _side_ops(side_len, keys):
    return _row(side_len, keys, start=0.9, gap=0.9, end=0.6)


def _colours(k):
    c = INC[k % len(INC)]
    return "PlasterInc_" + c, "PlasterOld_" + OLD[c]


def _sides(party):
    return [s for s in ("left", "right") if s not in party]


def _meta(uid, fam, use, W, D, party, label, logic, origin=(0.0, 0.0), theta=0.0):
    return dict(id=uid, family=fam, use=use, label=label, logic=logic, origin=origin, theta=theta, W=round(W, 2), D=round(D, 2),
                party=tuple(party))


# --------------------------------------------------------------------------------------------- families
def d_row(uid, W, D, storeys=2, party=("left", "right"), k=0, **kw):
    inc, old = _colours(k)
    st0 = dict(frame=FRAMES[k % 3], door=DOORS[k % len(DOORS)], grille=True)
    st1 = dict(frame="Frame_Alu", lintel=True)
    f0 = dict(front=_row(W, ["door", "win" if W >= 5.0 else "win_s", "win_hi"]), back=_row(W, ["bath", "win_hi"], start=1.0))
    f1 = dict(front=_row(W, ["win_sq", "win", "win_xs"], start=0.7), back=_row(W, ["win_s", "bath"], start=1.2))
    for s in _sides(party):
        f0[s] = _side_ops(D - 2 * T, ["win_s", "bath"])
        f1[s] = _side_ops(D - 2 * T, ["win_xs", "win_s"])
    m0 = M(inc, inc if "left" not in party else "Brick", inc if "right" not in party else "Brick", "Brick")
    floors = [fl(m0, f0, style=st0)] + [fl(M("Brick", "Brick", "Brick", "Brick"), f1, style=st1) for _ in range(storeys - 1)]
    roof = dict(parapet=("Brick", 0.95, False), rough=True, hatch=(round(W - 0.9, 2), round(D * 0.45, 2)))
    if W >= 4.8:
        roof["tank_stand"] = (1.0, round(D - 1.2, 2), 1.0)
    if W >= 5.0 and D >= 5.0:
        roof["laundry"] = (1.9, 0.6, round(W - 1.6, 2), round(D - 2.0, 2))
    u = _meta(uid, "D_row", "home", W, D, party, f"{storeys}-storey attached row house", "D-type: plaster on the ground floor only, raw brick above, roof hatch + laundry", **kw)
    u.update(floors=floors, roof=roof, extras=dict(meter=_free_spot(W, f0["front"]), downpipe="right" if "right" not in party else "left", awning=True))
    return u


def c_expand(uid, W, D, storeys=3, party=(), stair_side=None, k=0, **kw):
    inc, old = _colours(k + 2)
    st0 = dict(frame="Frame_Wood", door="Door_Wood", grille=True)
    stf = dict(frame="Frame_Alu", door="Door_Metal_Grey", lintel=True)
    f0 = dict(front=_row(W, ["door", "win", "win_s"]), back=_row(W, ["win_s"], start=W * 0.4))
    for s in _sides(party):
        f0[s] = _side_ops(D - 2 * T, ["win_s", "bath"])
    floors = [fl(M(old, old if "left" not in party else "Brick", old if "right" not in party else "Brick", inc), f0, style=st0)]
    ld = None
    if stair_side:     # 3 storeys: stair to the floor-1 flat (landing at the back when deep enough); 2 storeys: to the front terrace
        ld = (round(D - 1.85, 2), round(D - 0.05, 2), -1) if (storeys >= 3 and D >= 6.3) else (0.25, 1.85, +1)
    if storeys >= 3:
        f1 = dict(front=_row(W, ["win", "win_sq"], start=0.8), back=_row(W, ["win_s", "win_hi"], start=1.0))
        for s in _sides(party):
            f1[s] = _side_ops(D - 2 * T, ["win_s"])
        if stair_side:                                     # second household reached by the external stair (S3 logic)
            f1[stair_side] = [(round(ld[0] + 0.15 - T, 2), "door80")] if ld[2] < 0 else [(0.45, "door80")]
        floors.append(fl(M(inc, "Brick", "Brick", "Brick"), f1, style=dict(frame="Frame_Alu", door="Door_Metal_Maroon", lintel=True)))
    depth_up = min(3.5, round(D * 0.55, 2)) if storeys >= 3 else round(D * 0.6, 2)
    rect = (0.0, round(D - depth_up, 2), W, D)
    ff = dict(front=_row(W, ["door80", "win"], start=0.8), back=_row(W, ["win_s", "win_xs"], start=1.0))
    for s in _sides(party):
        ff[s] = _row(depth_up - 0.4, ["win_s"], start=0.6, end=0.5)
    floors.append(fl(M("Brick", "Brick", "Brick", "Brick"), ff, rect=rect, frame=True, style=stf))
    u = _meta(uid, "C_expand", "home", W, D, party, f"{storeys}-storey expanded house", "Archetype C: phases visible, frame + brick rear upper floor, front terrace", **kw)
    u.update(floors=floors, roof=dict(parapet=None, rebar=True, tank=(round(W * 0.72, 2), round(D - 1.3, 2))),
             terrace=dict(kind="brick" if storeys >= 3 else "rail", h=0.9 if storeys >= 3 else 1.0, rough=storeys >= 3),
             extras=dict(meter=_free_spot(W, f0["front"]), downpipe=None, awning=True))
    if stair_side:
        to = 1
        u["ext_stair"] = dict(side=stair_side, y_land=(ld[0], ld[1]), width=0.9, down_dir=ld[2], to_floor=to)
    return u


def d_low(uid, W, D, party=("left",), shop=True, sign=None, stair_side=None, k=0, **kw):
    inc, old = _colours(k + 4)
    front = _row(W, ["roll", "door"] if (shop and W >= 4.0) else ["door", "win"], start=0.4, gap=0.8)
    f0 = dict(front=front, back=_row(W, ["win_s", "bath"], start=1.0))
    for s in _sides(party):
        f0[s] = _side_ops(D - 2 * T, ["win_s"])
    u = _meta(uid, "D_low", "shop" if shop else "home", W, D, party, "Single-storey " + ("shop/bar + home" if shop else "house"),
              "Low unit that keeps the street front varied; laje waiting for a second floor", **kw)
    u.update(floors=[fl(M("PlasterOld_" + OLD[INC[(k + 4) % 7]], "Brick" if "left" in party else inc, "Brick" if "right" in party else inc, "Brick"),
                        f0, style=dict(frame="Frame_White", door="Door_Wood", grille=True))],
             roof=dict(parapet=("Brick", 0.55, False), rough=True, rebar=True, rebar_cols=True, tank=(round(W * 0.75, 2), round(D - 1.3, 2))),
             extras=dict(meter=_free_spot(W, front), downpipe=None, awning=False))
    if W >= 4.5 and D >= 4.5:
        u["roof"]["laundry"] = (1.0, 1.4, round(W - 2.0, 2), round(D - 2.4, 2))
    if sign:
        u["sign"] = dict(text=sign, x=1.5 if shop else 0.5, z=2.55)
    if stair_side:
        ld = (round(D - 1.6, 2), round(D - 0.15, 2), -1) if D >= 5.8 else (0.25, 1.7, +1)
        u["ext_stair"] = dict(side=stair_side, y_land=(ld[0], ld[1]), width=0.85, down_dir=ld[2], to_floor=1)
    return u


def d_sheet(uid, W, D, party=("right",), tower_side="left", k=0, **kw):
    inc, old = _colours(k + 6)
    f0 = dict(front=_row(W, ["door", "win", "bath"]), back=_row(W, ["win_s"], start=1.6))
    f1 = dict(front=_row(W, ["win", "win_xs"], start=0.7), back=_row(W, ["win_s"], start=1.5))
    for s in _sides(party):
        f0[s] = _side_ops(D - 2 * T, ["win_s", "win_s"])
        f1[s] = _side_ops(D - 2 * T, ["win_s"])
    up = fl(M("Brick", "Brick", "Brick", "Brick"), f1, style=dict(frame="Frame_Alu", lintel=True))
    up["sheet"] = True
    u = _meta(uid, "D_sheet", "home", W, D, party, "Two-storey house, newest room under corrugated sheet",
              "Cheap first stage before a laje; the tank stands on its own steel tower", **kw)
    tx = -0.95 if tower_side == "left" else round(W + 0.95, 2)
    u.update(floors=[fl(M("PlasterOld_White", inc if "left" not in party else "Brick", inc if "right" not in party else "Brick", "Brick"), f0,
                        style=dict(frame="Frame_Wood", door="Door_Metal_Green", grille=True)), up],
             roof=dict(), extras=dict(meter=_free_spot(W, f0["front"]), downpipe=None, awning=True,
                                      tank_tower=(tx, round(D - 1.0, 2), 3.6) if tower_side else None))
    if not tower_side:
        u["extras"].pop("tank_tower")
    return u


def old_plastered(uid, W, D, party=("right",), k=0, **kw):
    inc, old = _colours(k + 1)
    f0 = dict(front=_row(W, ["door", "win", "win_s"]), back=_row(W, ["win_s", "door80"], start=1.2))
    f1 = dict(front=_row(W, ["door80", "win"], start=0.8), back=_row(W, ["win_s", "win_xs"], start=1.2))
    for s in _sides(party):
        f0[s] = _side_ops(D - 2 * T, ["win_s"])
        f1[s] = _side_ops(D - 2 * T, ["win_hi"])
    corner_left = "left" in party or "right" not in party
    sh = (0.0, round(D - 2.7, 2), 1.5, D) if corner_left else (round(W - 1.5, 2), round(D - 2.7, 2), W, D)
    lean = (1.5, round(D - 2.0, 2), min(3.6, round(W - 0.6, 2)), D) if corner_left else (max(0.6, round(W - 3.6, 2)), round(D - 2.0, 2), round(W - 1.5, 2), D)
    u = _meta(uid, "Old_plastered", "home", W, D, party, "Two-storey older plastered house, corner stair room",
              "Calmer, more finished unit between rougher neighbours", **kw)
    u.update(floors=[fl(M(old, old if "left" not in party else "Brick", old if "right" not in party else "Brick", inc), f0,
                        style=dict(frame="Frame_Wood", door="Door_Wood", grille=True)),
                     fl(M(inc, inc if "left" not in party else "Brick", inc if "right" not in party else "Brick", "Brick"), f1,
                        style=dict(frame="Frame_Wood", door="Door_Metal_Grey"))],
             balcony=dict(floor=1, x0=0.45, x1=min(2.35, round(W * 0.45, 2)), depth=0.8) if W >= 5.0 else None,
             roof=dict(parapet=(inc, 1.0, True), stairhouse=dict(rect=sh, door=("right" if corner_left else "left", 0.5), mat=inc),
                       tank=("stairhouse",), lean_to=lean),
             extras=dict(meter=_free_spot(W, f0["front"]), downpipe="left" if "left" not in party else "right", awning=False))
    if not u["balcony"]:
        u.pop("balcony")
    return u


GENERATORS = dict(C_expand=c_expand, D_row=d_row, D_low=d_low, D_sheet=d_sheet, Old_plastered=old_plastered)


# --------------------------------------------------------------------------------------------- rules
def check_unit(u):
    """Rule check for one unit spec -> dict(errors=[...], warnings=[...]). Geometry fit of openings is checked by build_unit."""
    err, warn = [], []
    use = u.get("use", "home")
    W, D = u["W"], u["D"]
    if use not in USES:
        err.append(f"unknown use {use}")
    if min(W, D) < 4.3 or W * D < 24:
        (err if use == "home" else warn).append(f"below family-home guideline (4.3 m / 24 m2): {W} x {D} m, use={use}")
    n = len(u["floors"])
    if n > 4 or n < 1:
        err.append(f"{n} storeys")
    elif n == 4:
        warn.append("4 storeys: allowed only rarely (max one per section, plot >= 6 x 7 m)")
        if W < 6 or D < 7:
            err.append("4 storeys on a plot smaller than 6 x 7 m")
    full = (0.0, 0.0, W, D)
    rects = [f["rect"] or full for f in u["floors"]]
    setbacks = 0
    for i in range(1, n):
        lo, up = rects[i - 1], rects[i]
        if not (lo[0] <= up[0] + 1e-6 and lo[1] <= up[1] + 1e-6 and up[2] <= lo[2] + 1e-6 and up[3] <= lo[3] + 1e-6):
            err.append(f"floor {i} not supported by the floor below")
        keep = sum(abs(a - b) < 1e-6 for a, b in zip(up, rects[0]))
        if keep < 3:
            err.append(f"floor {i} keeps only {keep} ground-floor wall lines (wedding-cake risk)")
        setbacks += up != lo
    if setbacks > 1:
        err.append(f"{setbacks} setbacks (max 1)")
    rf = u.get("roof", {})
    bad = set(rf) - ROOF_KEYS
    if bad:
        err.append(f"roof structures without a defined function: {sorted(bad)}")
    sh = rf.get("stairhouse")
    if sh:
        x0, y0, x1, y1 = sh["rect"]
        rt = rects[-1]
        touch = sum(abs(a - b) < 1e-6 for a, b in zip((x0, y0, x1, y1), rt))
        share = (x1 - x0) * (y1 - y0) / ((rt[2] - rt[0]) * (rt[3] - rt[1]))
        if touch < 2 or share > 0.25 or (x1 - x0) < 1.4:
            err.append(f"stair room must sit on two outer walls, <= 25 % of the roof, >= 1.4 m wide (touch={touch}, share={share:.2f})")
    for f, r in zip(u["floors"], rects):
        on_edge = dict(front=abs(r[1]) < 1e-6, back=abs(r[3] - D) < 1e-6, left=abs(r[0]) < 1e-6, right=abs(r[2] - W) < 1e-6)
        for p in u.get("party", ()):
            if on_edge[p] and f["ops"].get(p):
                warn.append(f"openings on party side {p} are dropped by build_unit")
    es = u.get("ext_stair")
    if es and es["to_floor"] > n:
        err.append("external stair leads above the roof")
    return dict(errors=err, warnings=warn)
