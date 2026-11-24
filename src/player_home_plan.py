"""Player home (H1 = BLD_Residential_001) floor plan v2: internal stair, checked against the REAL shell.

Run inside Blender (the shell is recorded from src/build_stage1.py, the same recorder Pass B uses):
    blender --background --factory-startup --python-exit-code 1 --python src/player_home_plan.py

Writes docs/player_home/player_home_plan.svg + player_home_plan.json and prints a check report.
Coordinates are LOCAL block coordinates (as in build_stage1.py); world = local + (22, 14, +2.4) in the 60x60 layout.
Plan only: no furniture; no geometry is created or changed.
"""
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
import lookdev_pass_b as lb  # noqa: E402  (records faces from build_stage1 without building anything)

OUT = SRC.parent / "docs" / "player_home"
HERO = "BLD_Residential_001"
WALL_T = 0.22
PART_T = 0.12  # interior partition: 9 cm ceramic block + plaster both sides
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}  # finished floor z, slab underside z
MIN_DOOR_H, MIN_HEADROOM = 2.10, 2.00

# ----------------------------------------------------------------------------- internal stair (L-shaped, NE corner)
RISERS = 17
RISER = 3.1 / RISERS          # 0.1824 m
TREAD = 0.25
STAIR_W = 0.85
LOWER = [((6.18 + TREAD * i, 8.93, 6.18 + TREAD * (i + 1), 9.78), (i + 1) * RISER) for i in range(3)]  # heading east
LANDING = ((6.93, 8.93, 7.78, 9.78), 4 * RISER)                                                    # quarter landing
UPPER = [((6.93, 8.93 - TREAD * k, 7.78, 8.93 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]  # heading south
STAIR_TOP_Y = 8.93 - TREAD * 12   # 5.93: last riser, arrives on the first floor
VOID_F = (6.93, 5.93, 7.78, 9.78)  # opening in the first-floor slab (upper flight + double height over the landing)

# ----------------------------------------------------------------------------- rooms: id, floor, name, rects, kind, label xy
ROOMS = [
    ("SALA", "G", "Sala + cozinha / living room + kitchen",
     [(2.22, 3.82, 6.06, 6.58), (6.06, 5.93, 6.81, 6.58), (4.74, 6.58, 6.81, 8.93), (4.74, 8.93, 6.18, 9.78)], "living", (4.1, 5.2)),
    ("PAIS", "G", "Quarto dos pais / parents' bedroom", [(2.22, 6.70, 4.62, 9.78)], "bedroom", (3.42, 8.3)),
    ("BANHO", "G", "Banheiro / shared bathroom", [(6.18, 3.82, 7.78, 5.81)], "bath", (6.98, 4.85)),
    ("ESCADA", "G", "Escada interna / internal stair",
     [(6.18, 8.93, 6.93, 9.78), (6.93, 8.93, 7.78, 9.78), (6.93, 5.93, 7.78, 8.93)], "stair", None),
    ("HALL", "F", "Hall (escada, varanda, porta leste) / landing", [(5.32, 3.82, 7.78, 5.93), (5.32, 5.93, 6.81, 6.86)], "circulation", (6.55, 4.9)),
    ("IRMAOS", "F", "Quarto dos irmãos / siblings' shared bedroom", [(2.22, 3.82, 5.20, 6.86), (2.22, 6.86, 4.60, 8.10)], "bedroom", (3.7, 5.4)),
    ("JOGADOR", "F", "Quarto do protagonista / protagonist's bedroom", [(4.72, 6.98, 6.81, 9.78)], "bedroom", (5.77, 8.4)),
    ("DEPOSITO", "F", "Quartinho de guardados / storage", [(2.22, 8.22, 4.60, 9.78)], "storage", (3.41, 9.0)),
    ("VAO", "F", "Vão da escada / stair opening", [VOID_F], "stair", None),
]
KITCHEN_ZONE = [(4.74, 6.58, 6.81, 8.93), (4.74, 8.93, 6.18, 9.78)]
UNDER_STAIR = (6.93, 5.93, 7.78, 8.93)  # closet under the upper flight, reached from the kitchen side

# interior doors: id, floor, between, wall axis, partition centre, u0, u1 (clear opening)
INTERIOR_DOORS = [
    ("D1", "G", ("SALA", "PAIS"), "y", 6.64, 3.75, 4.45),
    ("D2", "G", ("SALA", "BANHO"), "x", 6.12, 4.62, 5.32),
    ("D3", "F", ("HALL", "IRMAOS"), "x", 5.26, 4.40, 5.20),
    ("D4", "F", ("HALL", "JOGADOR"), "y", 6.92, 5.60, 6.40),
    ("D5", "F", ("IRMAOS", "DEPOSITO"), "y", 8.16, 3.00, 3.70),
]
OPEN_LINKS = [("SALA", "ESCADA"), ("HALL", "VAO")]  # open connections (no door)

# planned changes to the existing house (later, with approval; nothing is changed by this script)
# id, floor, text, marker (x, y), opening edit: ("replace"|"add", axis, c, (old kind, ua, ub), new (kind, ua, ub, za, zb)) or None
CHANGES = [
    ("C1", "G", "new kitchen window in the back wall, 0.80 × 0.90 m, sill 1.10 m", (5.4, 10.35),
     ("add", "y", 10.0, None, ("win", 5.0, 5.8, 1.1, 2.0))),
    ("C2", "F", "east door (from the outside stair): clear height 1.80 → 2.10 m", (8.45, 5.5),
     ("replace", "x", 8.0, ("door", 5.1, 5.9), ("door", 5.1, 5.9, 3.1, 5.2))),
    ("C3", "F", "balcony opening becomes a door: clear height 1.80 → 2.10 m, bars become a gate", (5.95, 3.25),
     ("replace", "y", 3.6, ("win", 5.4, 6.5), ("door", 5.4, 6.5, 3.1, 5.2))),
    ("C4", "G", "front door becomes a working hinged door, 0.90 × 2.25 m, opening inwards", (3.45, 3.25), None),
    ("C5", "F", "slab opening for the stair, 0.85 × 3.85 m along the east wall (needs edge beams)", (7.35, 7.4), None),
    ("C6", "F", "remove the 'Aluga-se quarto' sign board and lettering from the facade", (3.0, 3.25), None),
]
EXT_STAIR = {"x": (8.1, 9.0), "flight_y": (5.64, 10.4), "landing_y": (5.0, 5.68)}
BALCONY = (5.2, 2.7, 7.6, 3.6)


def area(room):
    return sum((r[2] - r[0]) * (r[3] - r[1]) for r in room[3])


def inside(r, box, eps=1e-6):
    return r[0] >= box[0] - eps and r[1] >= box[1] - eps and r[2] <= box[2] + eps and r[3] <= box[3] + eps


def overlap(a, b, eps=1e-6):
    return a[0] < b[2] - eps and a[2] > b[0] + eps and a[1] < b[3] - eps and a[3] > b[1] + eps


def planned_openings(faces):
    """Existing openings of floors G and F with the planned CHANGES applied."""
    out = []
    for f in faces:
        if f["z0"] > 6.0:
            continue  # unfinished third level: stays an inaccessible shell
        fl = "G" if f["z0"] < 1.0 else "F"
        for kind, ua, ub, za, zb in f["openings"]:
            out.append({"floor": fl, "axis": f["axis"], "c": f["c"], "o": f["o"], "kind": kind, "u": (ua, ub), "z": (za, zb), "status": "existing"})
    for cid, fl, text, _, edit in CHANGES:
        if edit is None:
            continue
        mode, axis, c, old, new = edit
        if mode == "replace":
            hit = [o for o in out if o["floor"] == fl and o["axis"] == axis and abs(o["c"] - c) < 1e-6
                   and o["kind"] == old[0] and abs(o["u"][0] - old[1]) < 1e-6 and abs(o["u"][1] - old[2]) < 1e-6]
            assert len(hit) == 1, f"{cid}: existing opening not found"
            hit[0].update(kind=new[0], u=(new[1], new[2]), z=(new[3], new[4]), status=f"changed ({cid})")
        else:
            o_sign = next(f["o"] for f in faces if f["axis"] == axis and abs(f["c"] - c) < 1e-6)
            out.append({"floor": fl, "axis": axis, "c": c, "o": o_sign, "kind": new[0], "u": (new[1], new[2]),
                        "z": (new[3], new[4]), "status": f"new ({cid})"})
    return out


def room_at_wall(floor, axis, c, o, ua, ub):
    inner = c - o * WALL_T
    hits = []
    for room in ROOMS:
        if room[1] != floor:
            continue
        for r in room[3]:
            if axis == "y":
                touches = abs((r[1] if o < 0 else r[3]) - inner) < 1e-3
                covers = r[0] <= ua + 1e-6 and r[2] >= ub - 1e-6
            else:
                touches = abs((r[0] if o < 0 else r[2]) - inner) < 1e-3
                covers = r[1] <= ua + 1e-6 and r[3] >= ub - 1e-6
            if touches and covers:
                hits.append(room[0])
    return hits


def check(faces):
    rep = {"errors": [], "warnings": [], "rooms": {}, "openings": [], "doors": [], "stair": {}}
    inner = {}
    for fl, (z0, _) in FLOORS.items():
        band = [f for f in faces if f["z0"] <= z0 + 0.01 < f["z1"]]
        xs = [v for f in band if f["axis"] == "y" for v in (f["u0"], f["u1"])]
        ys = [v for f in band if f["axis"] == "x" for v in (f["u0"], f["u1"])]
        inner[fl] = (min(xs) + WALL_T, min(ys) + WALL_T, max(xs) - WALL_T, max(ys) - WALL_T)
    rep["inner_shell"] = {k: [round(v, 3) for v in b] for k, b in inner.items()}

    # rooms inside the shell, no overlaps (also within a room's own parts)
    for room in ROOMS:
        for r in room[3]:
            if not inside(r, inner[room[1]]):
                rep["errors"].append(f"{room[0]} rect {r} outside the shell")
        rep["rooms"][room[0]] = {"floor": room[1], "name": room[2], "kind": room[4], "area_m2": round(area(room), 2)}
    flat = [(room[0], room[1], r) for room in ROOMS for r in room[3]]
    for i, (a, fa, ra) in enumerate(flat):
        for b, fb, rb in flat[i + 1:]:
            if fa == fb and overlap(ra, rb):
                rep["errors"].append(f"{a} overlaps {b}: {ra} / {rb}")
    used = {fl: sum(area(r) for r in ROOMS if r[1] == fl) for fl in FLOORS}
    rep["floor_area_m2"] = {fl: {"inner": round((inner[fl][2] - inner[fl][0]) * (inner[fl][3] - inner[fl][1]), 2),
                                 "allocated": round(used[fl], 2)} for fl in FLOORS}

    # stair geometry
    steps = LOWER + [LANDING] + UPPER
    st = {"risers": RISERS, "riser_m": round(RISER, 4), "tread_m": TREAD, "width_m": STAIR_W,
          "comfort_2R_plus_T": round(2 * RISER + TREAD, 3), "pitch_deg": round(__import__("math").degrees(__import__("math").atan(RISER / TREAD)), 1),
          "landing_m": [round(LANDING[0][2] - LANDING[0][0], 2), round(LANDING[0][3] - LANDING[0][1], 2)],
          "footprint_ground_m2": round(sum((r[2] - r[0]) * (r[3] - r[1]) for r, _ in steps), 2),
          "slab_opening_m2": round((VOID_F[2] - VOID_F[0]) * (VOID_F[3] - VOID_F[1]), 2)}
    if abs(steps[-1][1] + RISER - 3.1) > 1e-6:
        rep["errors"].append("stair does not reach the first floor level")
    if not 0.60 <= 2 * RISER + TREAD <= 0.64:
        rep["errors"].append("stair comfort rule 2R+T outside 0.60-0.64")
    if RISER > 0.19:
        rep["errors"].append("riser higher than 0.19 m")
    min_head = 9.9
    for r, h in steps:
        if not any(inside(r, g) for g in next(x for x in ROOMS if x[0] == "ESCADA")[3]):
            rep["errors"].append(f"step {r} outside the ground stair footprint")
        if any(abs((r[2] - r[0]) - STAIR_W) > 1e-6 and abs((r[3] - r[1]) - STAIR_W) > 1e-6 for _ in (0,)):
            rep["errors"].append(f"step {r} is not {STAIR_W} m wide")
        clear = (FLOORS["F"][1] - h) if inside(r, VOID_F) else (FLOORS["G"][1] - h)
        min_head = min(min_head, clear)
        if clear < MIN_HEADROOM - 1e-6:
            rep["errors"].append(f"headroom {clear:.2f} m over step at height {h:.2f}")
    st["min_headroom_m"] = round(min_head, 2)
    hall = next(x for x in ROOMS if x[0] == "HALL")[3][0]
    st["arrival"] = {"top_riser_y": round(STAIR_TOP_Y, 2), "hall_depth_in_front_m": round(STAIR_TOP_Y - hall[1], 2)}
    if abs(hall[3] - STAIR_TOP_Y) > 1e-6 or STAIR_TOP_Y - hall[1] < STAIR_W:
        rep["errors"].append("stair top does not arrive on a hall landing at least one stair width deep")
    approach = (LOWER[0][0][0] - STAIR_W, 8.93, LOWER[0][0][0], 9.78)
    if not any(inside(approach, r) for r in next(x for x in ROOMS if x[0] == "SALA")[3]):
        rep["errors"].append("no clear approach of one stair width in front of the first riser")
    rep["stair"] = st

    # exterior openings (planned state): each lands in exactly one room; walk-through openings >= 2.10 m
    for o in planned_openings(faces):
        hits = room_at_wall(o["floor"], o["axis"], o["c"], o["o"], *o["u"])
        h = round(o["z"][1] - o["z"][0], 2)
        rep["openings"].append({"floor": o["floor"], "wall": f"{o['axis']}={o['c']}", "kind": o["kind"], "u": list(o["u"]),
                                "z": list(o["z"]), "height_m": h, "room": hits[0] if len(hits) == 1 else hits, "status": o["status"]})
        if len(hits) != 1:
            rep["errors"].append(f"opening {o['kind']} {o['axis']}={o['c']} u {o['u']} lands in {hits}")
        if o["kind"] == "door":
            if h < MIN_DOOR_H - 1e-6:
                rep["errors"].append(f"door {o['axis']}={o['c']} u {o['u']} only {h} m high")
            if o["z"][1] > FLOORS[o["floor"]][1] - 0.4:
                rep["errors"].append(f"door {o['axis']}={o['c']}: less than 0.40 m of wall left for a lintel under the slab")
            if hits == ["VAO"]:
                rep["errors"].append("an exterior door opens straight into the stair opening")
    # interior doors
    for did, fl, (a, b), axis, pc, u0, u1 in INTERIOR_DOORS:
        ok = []
        for rid in (a, b):
            room = next(r for r in ROOMS if r[0] == rid)
            good = False
            for r in room[3]:
                lo, hi, s0, s1 = (r[1], r[3], r[0], r[2]) if axis == "y" else (r[0], r[2], r[1], r[3])
                good = good or (min(abs(lo - pc), abs(hi - pc)) <= PART_T / 2 + 0.01 and s0 <= u0 + 1e-6 and s1 >= u1 - 1e-6)
            ok.append(good)
        rep["doors"].append({"id": did, "floor": fl, "between": [a, b], "clear_width_m": round(u1 - u0, 2), "valid": all(ok)})
        if not all(ok):
            rep["errors"].append(f"door {did} does not connect {a} and {b}")
        if u1 - u0 < 0.70 - 1e-6:
            rep["errors"].append(f"door {did} narrower than 0.70 m")
    # reachability: the whole house from the front door, through the internal stair
    graph = {r[0]: set() for r in ROOMS}
    for a, b in [d[2] for d in INTERIOR_DOORS] + OPEN_LINKS + [("ESCADA", "VAO")]:
        graph[a].add(b)
        graph[b].add(a)
    seen, todo = {"SALA"}, ["SALA"]
    while todo:
        for nxt in graph[todo.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    missing = [r[0] for r in ROOMS if r[0] not in seen]
    if missing:
        rep["errors"].append(f"not reachable from the front door: {missing}")
    for room in ROOMS:
        if room[4] == "bedroom" and not [o for o in rep["openings"] if o["room"] == room[0] and o["kind"] == "win"]:
            rep["errors"].append(f"{room[0]} has no window")
    rep["planned_changes"] = [{"id": c[0], "floor": c[1], "what": c[2]} for c in CHANGES]
    return rep


# ----------------------------------------------------------------------------- drawing
S = 62.0
FILL = {"living": "#F1E3C6", "bedroom": "#DCE8E2", "bath": "#D7E3EE", "circulation": "#EEE9DF", "storage": "#E6DED2", "stair": "#D9D2C6"}


def svg(faces, rep):
    plan_w, plan_h = 10.8 * S, 8.4 * S
    W, H = 2 * plan_w + 70, plan_h + 480
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
         f'<rect width="{W:.0f}" height="{H:.0f}" fill="#FBF8F2"/>',
         '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#2B2620}</style>']

    def t(x, y, s, size=11, anchor="middle", weight="normal", fill="#2B2620"):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>'

    openings = planned_openings(faces)
    for i, fl in enumerate(("G", "F")):
        ox, oy = 30 + i * (plan_w + 10), 70

        def X(x):
            return ox + (x - 1.4) * S

        def Y(y):
            return oy + (10.6 - y) * S

        def R(r, **kw):
            a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
            return f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2] - r[0]) * S:.1f}" height="{(r[3] - r[1]) * S:.1f}" {a}/>'

        o.append(t(ox, oy - 34, {"G": "TÉRREO / ground floor  ·  piso z 0.00  ·  pé-direito 2.90 m",
                                 "F": "1º ANDAR / first floor  ·  piso z +3.10  ·  pé-direito 2.80 m"}[fl], 13, "start", "bold"))
        o.append(R((2.0, 3.6, 8.0, 10.0), fill="#7A6A58"))
        for room in ROOMS:
            if room[1] == fl:
                for r in room[3]:
                    o.append(R(r, fill=FILL[room[4]] if room[0] != "VAO" else "#FFFFFF"))
        if fl == "G":
            for r in KITCHEN_ZONE:
                o.append(R(r, fill="#E9D3A8"))
            o.append(t(X(5.6), Y(7.6), "zona da cozinha", 9.5, fill="#8A6A3A"))
            for (r, h) in LOWER + UPPER:
                o.append(R(r, fill="#D9D2C6", stroke="#8C7B60", stroke_width="0.8"))
            o.append(R(LANDING[0], fill="#CFC6B6", stroke="#8C7B60", stroke_width="0.8"))
            o.append(t(X(7.355), Y(9.3), "patamar", 8))
            o.append(t(X(7.355), Y(9.3) + 11, "+0.73", 8))
            o.append(t(X(6.55), Y(9.3), "sobe →", 8.5, weight="bold"))
            o.append(t(X(7.355), Y(7.5), "sobe", 8.5, weight="bold"))
            o.append(t(X(7.355), Y(7.5) + 11, "↓", 11, weight="bold"))
            o.append(t(X(7.355), Y(6.25), "armário", 7.5, fill="#6B5B40"))
            o.append(t(X(7.355), Y(6.25) + 9, "embaixo", 7.5, fill="#6B5B40"))
        else:
            for (r, h) in UPPER:
                o.append(R(r, fill="#F4F1EA", stroke="#B9AD98", stroke_width="0.7"))
            o.append(R(VOID_F, fill="none", stroke="#C0392B", stroke_width="1.4", stroke_dasharray="5 3"))
            o.append(t(X(7.355), Y(9.3), "vazio", 8, fill="#C0392B"))
            o.append(t(X(7.355), Y(7.6), "desce", 8.5, weight="bold"))
            o.append(t(X(7.355), Y(7.6) + 11, "↑", 11, weight="bold"))
            o.append(t(X(7.355), Y(6.15) + 14, "chegada", 7.5))
        for op in openings:
            if op["floor"] != fl:
                continue
            axis, c, sgn, (ua, ub), (za, zb) = op["axis"], op["c"], op["o"], op["u"], op["z"]
            if axis == "y":
                r = (ua, c - WALL_T if sgn > 0 else c, ub, c if sgn > 0 else c + WALL_T)
            else:
                r = (c - WALL_T if sgn > 0 else c, ua, c if sgn > 0 else c + WALL_T, ub)
            col = "#C0392B" if op["kind"] == "door" else "#5B8FB0"
            new = op["status"] != "existing"
            o.append(R(r, fill="#FFF3C4" if new else "#FFFFFF", stroke=col, stroke_width="2"))
            lab = f"{'porta' if op['kind'] == 'door' else 'janela'} {zb - za:.2f}h"
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            if axis == "y":
                o.append(t(X(cx), Y(cy) + (19 if sgn < 0 else -11), lab, 8.5, fill=col))
            else:
                o.append(t(X(cx) + (-7 if sgn < 0 else 7), Y(cy) + 3, lab, 8.5, "end" if sgn < 0 else "start", fill=col))
        for did, dfl, (a, b), axis, pc, u0, u1 in INTERIOR_DOORS:
            if dfl != fl:
                continue
            r = (u0, pc - 0.07, u1, pc + 0.07) if axis == "y" else (pc - 0.07, u0, pc + 0.07, u1)
            o.append(R(r, fill="#FFFFFF", stroke="#2B2620", stroke_width="1"))
            o.append(t(X((r[0] + r[2]) / 2), Y((r[1] + r[3]) / 2) + 4, f"{u1 - u0:.2f}", 8))
        for room in ROOMS:
            if room[1] != fl or room[5] is None:
                continue
            cx, cy = X(room[5][0]), Y(room[5][1])
            o.append(t(cx, cy - 4, room[2].split(" / ")[0].split(" (")[0], 11 if room[4] != "storage" else 10, weight="bold"))
            o.append(t(cx, cy + 12, f"{area(room):.1f} m²", 10.5))
        x0, x1 = EXT_STAIR["x"]
        if fl == "G":
            o.append(R((x0, EXT_STAIR["landing_y"][0], x1, EXT_STAIR["flight_y"][1]), fill="#E9E4DA", stroke="#9A8F7C"))
            for k in range(17):
                yy = 10.4 - 0.28 * (k + 1)
                o.append(f'<line x1="{X(x0):.1f}" y1="{Y(yy):.1f}" x2="{X(x1):.1f}" y2="{Y(yy):.1f}" stroke="#B9AD98" stroke-width="0.7"/>')
            o.append(t(X(9.2), Y(8.0), "escada externa existente", 9, "start", fill="#6B5B40"))
            o.append(t(X(9.2), Y(8.0) + 12, "(mantida, entrada secundária)", 9, "start", fill="#6B5B40"))
            o.append(t(X(5.0), Y(3.0) + 6, "BECO DA CASA (frente)", 10, weight="bold", fill="#6B5B40"))
        else:
            o.append(R(BALCONY, fill="#E3DCCB", stroke="#6B5B40", stroke_dasharray="4 3"))
            o.append(t(X(6.9), Y(2.95), "varanda", 9))
            o.append(R((x0, EXT_STAIR["landing_y"][0], x1, 5.92), fill="#E9E4DA", stroke="#9A8F7C"))
            o.append(t(X(9.2), Y(5.45) + 3, "patamar da escada externa", 9, "start", fill="#6B5B40"))
        for cid, cfl, what, (mx, my), _ in CHANGES:
            if cfl == fl:
                o.append(f'<circle cx="{X(mx):.1f}" cy="{Y(my):.1f}" r="9" fill="#C47A1E"/>')
                o.append(t(X(mx), Y(my) + 3.5, cid, 8.5, weight="bold", fill="#FFFFFF"))
        o.append(t(X(1.7), Y(10.3), "N ↑", 11, weight="bold"))

    # stair section (developed along the walking line) with the slab and headroom
    sy0 = 70 + plan_h + 34
    o.append(t(30, sy0, "ESCADA INTERNA — corte desenvolvido (m)", 13, "start", "bold"))
    bx, by, sc = 50, sy0 + 250, 62.0

    def PX(d):
        return bx + d * sc

    def PZ(z):
        return by - z * sc

    d, pts = 0.85, [(0.0, 0.0), (0.85, 0.0)]
    for i in range(3):
        pts += [(d, (i + 1) * RISER), (d + TREAD, (i + 1) * RISER)]
        d += TREAD
    pts += [(d, 4 * RISER), (d + 0.85, 4 * RISER)]
    land0, d = d, d + 0.85
    for k in range(1, 13):
        pts += [(d, (4 + k) * RISER), (d + TREAD, (4 + k) * RISER)]
        d += TREAD
    pts += [(d, 3.1), (d + 1.2, 3.1)]
    o.append(f'<polyline points="{" ".join(f"{PX(a):.1f},{PZ(b):.1f}" for a, b in pts)}" fill="none" stroke="#2B2620" stroke-width="2"/>')
    o.append(f'<rect x="{PX(0):.1f}" y="{PZ(3.1):.1f}" width="{land0 * sc:.1f}" height="{0.2 * sc:.1f}" fill="#8C857A"/>')
    o.append(f'<rect x="{PX(d):.1f}" y="{PZ(3.1):.1f}" width="{1.2 * sc:.1f}" height="{0.2 * sc:.1f}" fill="#8C857A"/>')
    o.append(t(PX(land0 / 2), PZ(3.0) + 4, "laje (térreo coberto)", 9, fill="#FFFFFF"))
    o.append(t(PX(land0) + 6, PZ(3.1) - 8, "abertura na laje 0.85 × 3.85 (patamar + lance superior)", 9.5, "start", fill="#C0392B"))
    o.append(f'<line x1="{PX(1.475):.1f}" y1="{PZ(3 * RISER):.1f}" x2="{PX(1.475):.1f}" y2="{PZ(2.9):.1f}" stroke="#C0392B" stroke-dasharray="3 3"/>')
    o.append(t(PX(1.475) + 5, PZ(1.8), f"{2.9 - 3 * RISER:.2f} livre", 9, "start", fill="#C0392B"))
    o.append(t(PX(0.42), PZ(0) + 15, "chegada 0.85", 9))
    o.append(t(PX(1.22), PZ(0) + 15, "3 pisos", 9))
    o.append(t(PX(land0 + 0.42), PZ(4 * RISER) + 15, "patamar 0.85 (+0.73)", 9))
    o.append(t(PX(land0 + 0.85 + 1.5), PZ(1.6) + 30, "12 pisos × 0.25 = 3.00", 9))
    o.append(t(PX(d + 0.6), PZ(3.1) - 6, "hall +3.10", 9.5, weight="bold"))
    st = rep["stair"]
    info = [f"{st['risers']} espelhos × {st['riser_m']:.3f} m  ·  piso {st['tread_m']:.2f} m  ·  largura {st['width_m']:.2f} m",
            f"2R+T = {st['comfort_2R_plus_T']:.3f} (regra 0.60–0.64)  ·  inclinação {st['pitch_deg']}°",
            f"altura livre mínima {st['min_headroom_m']:.2f} m  ·  área no térreo {st['footprint_ground_m2']:.1f} m²  ·  abertura na laje {st['slab_opening_m2']:.1f} m²"]
    for k, line in enumerate(info):
        o.append(t(50, by + 44 + k * 15, line, 10.5, "start"))

    lx, ly = 30 + plan_w + 10 + 120, sy0
    o.append(t(lx, ly, "Mudanças planejadas na casa (depois, com aprovação)", 12, "start", "bold"))
    for k, (cid, fl, what, _, _) in enumerate(CHANGES):
        yy = ly + 24 + k * 24
        o.append(f'<circle cx="{lx + 9}" cy="{yy - 4}" r="9" fill="#C47A1E"/>')
        o.append(t(lx + 9, yy, cid, 8.5, weight="bold", fill="#FFFFFF"))
        o.append(t(lx + 26, yy, what, 10, "start"))
    yy = ly + 24 + len(CHANGES) * 24 + 16
    o.append(t(lx, yy, "Áreas (m²)", 12, "start", "bold"))
    for k, room in enumerate(r for r in ROOMS if r[4] != "stair"):
        o.append(t(lx, yy + 18 + k * 15, f"{room[2].split(' / ')[0]}: {area(room):.1f}", 10, "start"))
    o.append(t(30, H - 12, "Plano v2 — sem mobiliário. Amarelo = abertura nova ou alterada. Terceiro nível inacabado: inacessível. Coordenadas locais do bloco 15×15.",
               10, "start", fill="#6B5B40"))
    o.append("</svg>")
    return "\n".join(o)


def main():
    faces = lb.record_faces()[HERO]
    rep = check(faces)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "player_home_plan.svg").write_text(svg(faces, rep), encoding="utf-8")
    data = {"version": 2, "building": HERO, "frame": "local block coordinates; world = local + (22, 14, 2.4)", "floors": FLOORS,
            "rooms": [{"id": r[0], "floor": r[1], "name": r[2], "rects": r[3], "kind": r[4]} for r in ROOMS],
            "stair": {"lower_flight": LOWER, "landing": LANDING, "upper_flight": UPPER, "slab_opening": VOID_F, "under_stair_closet": UNDER_STAIR},
            "kitchen_zone": KITCHEN_ZONE, "interior_doors": INTERIOR_DOORS, "check": rep}
    (OUT / "player_home_plan.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("PLAN_ROOMS", json.dumps({k: (v["floor"], v["area_m2"]) for k, v in rep["rooms"].items()}, ensure_ascii=False))
    print("PLAN_AREA", rep["floor_area_m2"])
    print("PLAN_STAIR", json.dumps(rep["stair"]))
    for op in rep["openings"]:
        print("PLAN_OPENING", op["floor"], op["wall"], op["kind"], op["u"], f"h={op['height_m']}", "->", op["room"], "|", op["status"])
    print("PLAN_DOORS", json.dumps(rep["doors"]))
    print("PLAN_ERRORS", json.dumps(rep["errors"], ensure_ascii=False))
    if rep["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
