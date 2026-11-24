"""Player home (H1 = BLD_Residential_001) floor plan: room allocation checked against the REAL shell.

Run inside Blender (the shell is recorded from src/build_stage1.py, the same recorder Pass B uses):
    blender --background --factory-startup --python-exit-code 1 --python src/player_home_plan.py

Writes docs/player_home/player_home_plan.svg + player_home_plan.json and prints a check report.
Coordinates are LOCAL block coordinates (as in build_stage1.py); world = local + (22, 14, +2.4) in the 60x60 layout.
Plan only: no furniture, no geometry is created or changed.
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

# floors: id, finished floor z, ceiling (slab underside) z
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}

# rooms: id, floor, name (pt-BR / English), rect (x0, y0, x1, y1) inside the shell, kind
ROOMS = [
    ("SALA", "G", "Sala + cozinha / living room + kitchen", None, "living"),  # L-shape, defined by RECT_PARTS
    ("PAIS", "G", "Quarto dos pais / parents' bedroom", (2.22, 6.70, 4.62, 9.78), "bedroom"),
    ("BANHO", "G", "Banheiro / shared bathroom", (6.18, 3.82, 7.78, 5.42), "bath"),
    ("HALL", "F", "Corredor + saída da varanda / landing", (5.32, 3.82, 7.78, 6.70), "circulation"),
    ("IRMAOS", "F", "Quarto dos irmãos / siblings' shared bedroom", (2.22, 3.82, 5.20, 8.10), "bedroom"),
    ("JOGADOR", "F", "Quarto do protagonista / protagonist's bedroom", (5.32, 6.82, 7.78, 9.78), "bedroom"),
    ("DEPOSITO", "F", "Quartinho de guardados / storage", (2.22, 8.22, 5.20, 9.78), "storage"),
]
# the living/kitchen is an L made of two rectangles (front band + east band)
RECT_PARTS = {"SALA": [(2.22, 3.82, 6.06, 6.58), (4.74, 6.58, 7.78, 9.78), (6.06, 5.54, 7.78, 6.58)]}
KITCHEN_ZONE = (4.74, 7.60, 7.78, 9.78)  # counter, sink, stove, fridge along the back wall (furniture later)

# interior doors: id, floor, between, wall axis, plane coordinate (partition centre), u0, u1 (clear opening)
INTERIOR_DOORS = [
    ("D1", "G", ("SALA", "PAIS"), "y", 6.64, 3.75, 4.45),
    ("D2", "G", ("SALA", "BANHO"), "x", 6.12, 4.62, 5.32),
    ("D3", "F", ("HALL", "IRMAOS"), "x", 5.26, 5.60, 6.40),
    ("D4", "F", ("HALL", "JOGADOR"), "y", 6.76, 6.50, 7.30),
    ("D5", "F", ("IRMAOS", "DEPOSITO"), "y", 8.16, 3.00, 3.70),
]
# required changes to the existing exterior (all later, with approval; none are made by this script)
CHANGES = [
    ("C1", "G", "new kitchen window in the back wall", ("y", 10.0, 6.3, 7.1, 1.2, 2.0)),
    ("C2", "F", "raise the east entrance door from 1.80 m to 2.10 m clear (z 3.1-5.2)", ("x", 8.0, 5.1, 5.9, 3.1, 5.2)),
    ("C3", "F", "turn the balcony window into a door, 2.10 m clear (z 3.1-5.2), bars become a gate", ("y", 3.6, 5.4, 6.5, 3.1, 5.2)),
    ("C4", "G", "front door becomes an openable hinged door (currently a closed slab)", ("y", 3.6, 3.0, 3.9, 0.0, 2.25)),
]
EXT_STAIR = {"x": (8.1, 9.0), "flight_y": (5.64, 10.4), "landing_y": (5.0, 5.68), "risers": 17, "riser_h": 3.1 / 17, "tread": 0.28}
BALCONY = (5.2, 2.7, 7.6, 3.6)
MIN_DOOR_HEIGHT = 2.10


def rects(room):
    rid, _, _, r, _ = room
    return RECT_PARTS.get(rid, [r])


def area(room):
    return sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects(room))


def inside(r, box, eps=1e-6):
    return r[0] >= box[0] - eps and r[1] >= box[1] - eps and r[2] <= box[2] + eps and r[3] <= box[3] + eps


def overlap(a, b, eps=1e-6):
    return a[0] < b[2] - eps and a[2] > b[0] + eps and a[1] < b[3] - eps and a[3] > b[1] + eps


def room_at_wall(floor, axis, c, o, ua, ub):
    """Which room touches the inner face of this exterior wall over the whole opening span?"""
    inner = c - o * WALL_T
    hits = []
    for room in ROOMS:
        if room[1] != floor:
            continue
        for r in rects(room):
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
    report = {"errors": [], "warnings": [], "rooms": {}, "openings": [], "doors": [], "required_changes": []}
    inner = {}
    for fl, (z0, z1) in FLOORS.items():
        band = [f for f in faces if abs(f["z0"] - z0) < 0.05 or (f["z0"] <= z0 + 0.01 < f["z1"])]
        xs = [v for f in band if f["axis"] == "y" for v in (f["u0"], f["u1"])]
        ys = [v for f in band if f["axis"] == "x" for v in (f["u0"], f["u1"])]
        inner[fl] = (min(xs) + WALL_T, min(ys) + WALL_T, max(xs) - WALL_T, max(ys) - WALL_T)
    report["inner_shell"] = {k: [round(v, 3) for v in b] for k, b in inner.items()}

    for room in ROOMS:
        rid, fl, name, _, kind = room
        for r in rects(room):
            if not inside(r, inner[fl]):
                report["errors"].append(f"{rid} rect {r} outside the {fl} shell {inner[fl]}")
        report["rooms"][rid] = {"floor": fl, "name": name, "kind": kind, "area_m2": round(area(room), 2),
                                "clear_height_m": round(FLOORS[fl][1] - FLOORS[fl][0], 2)}
    same = [(a, b) for i, a in enumerate(ROOMS) for b in ROOMS[i + 1:] if a[1] == b[1]]
    for a, b in same:
        for ra in rects(a):
            for rb in rects(b):
                if overlap(ra, rb):
                    report["errors"].append(f"{a[0]} overlaps {b[0]}")
    parts = RECT_PARTS["SALA"]
    for i, ra in enumerate(parts):
        for rb in parts[i + 1:]:
            if overlap(ra, rb):
                report["errors"].append("SALA parts overlap")

    # every existing exterior opening of floors G and F lands in exactly one room
    for f in faces:
        fl = next((k for k, (z0, z1) in FLOORS.items() if abs(f["z0"] - z0) < 0.05 or abs(f["z0"] - (z0 - 0.0)) < 0.05), None)
        if f["z0"] > 6.0:
            continue  # unfinished top storey: not part of the home interior in this plan
        fl = "G" if f["z0"] < 1.0 else "F"
        for kind, ua, ub, za, zb in f["openings"]:
            hits = room_at_wall(fl, f["axis"], f["c"], f["o"], ua, ub)
            entry = {"floor": fl, "wall": f"{f['axis']}={f['c']}", "kind": kind, "u": [ua, ub], "z": [za, zb],
                     "room": hits[0] if len(hits) == 1 else hits, "height_m": round(zb - za, 2)}
            report["openings"].append(entry)
            if len(hits) != 1:
                report["errors"].append(f"opening {kind} {f['axis']}={f['c']} u {ua}-{ub} lands in {hits}")
            walkable = kind == "door" or (kind == "win" and abs(za - FLOORS[fl][0]) < 0.05)
            if walkable and (zb - za) < MIN_DOOR_HEIGHT - 1e-6:
                report["warnings"].append(f"{fl} {kind} {f['axis']}={f['c']} u {ua}-{ub}: clear height {zb - za:.2f} m "
                                          f"< {MIN_DOOR_HEIGHT} m (player 1.8 m) -> listed as a required change")
    # interior doors connect the two rooms they claim
    for did, fl, (a, b), axis, pc, u0, u1 in INTERIOR_DOORS:
        ok_side = []
        for rid in (a, b):
            room = next(r for r in ROOMS if r[0] == rid)
            ok = False
            for r in rects(room):
                if axis == "y":
                    near = min(abs(r[1] - pc), abs(r[3] - pc)) <= PART_T / 2 + 0.07
                    span = r[0] <= u0 + 1e-6 and r[2] >= u1 - 1e-6
                else:
                    near = min(abs(r[0] - pc), abs(r[2] - pc)) <= PART_T / 2 + 0.07
                    span = r[1] <= u0 + 1e-6 and r[3] >= u1 - 1e-6
                ok = ok or (near and span)
            ok_side.append(ok)
        width = round(u1 - u0, 2)
        report["doors"].append({"id": did, "floor": fl, "between": [a, b], "clear_width_m": width, "valid": all(ok_side)})
        if not all(ok_side):
            report["errors"].append(f"door {did} does not connect {a} and {b}")
        if width < 0.7 - 1e-6:
            report["errors"].append(f"door {did} narrower than 0.70 m")
    # every room reachable: G from the front door, F from the east door
    graph = {r[0]: set() for r in ROOMS}
    for did, fl, (a, b), *_ in INTERIOR_DOORS:
        graph[a].add(b)
        graph[b].add(a)
    for start, fl in (("SALA", "G"), ("HALL", "F")):
        seen, todo = {start}, [start]
        while todo:
            for nxt in graph[todo.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    todo.append(nxt)
        missing = [r[0] for r in ROOMS if r[1] == fl and r[0] not in seen]
        if missing:
            report["errors"].append(f"unreachable on {fl}: {missing}")
    # bedrooms need daylight
    for room in ROOMS:
        if room[4] == "bedroom":
            wins = [o for o in report["openings"] if o["room"] == room[0] and o["kind"] == "win"]
            if not wins:
                report["errors"].append(f"{room[0]} has no window")
    report["required_changes"] = [{"id": c[0], "floor": c[1], "what": c[2], "opening": c[3]} for c in CHANGES]
    return report


# ----------------------------------------------------------------------------- drawing
S = 62.0  # px per metre


def svg(faces, report):
    plan_w, plan_h = 10.8 * S, 8.4 * S
    W, H = 2 * plan_w + 70, plan_h + 410
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
         f'<rect width="{W:.0f}" height="{H:.0f}" fill="#FBF8F2"/>',
         '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#2B2620}</style>']
    fills = {"living": "#F1E3C6", "bedroom": "#DCE8E2", "bath": "#D7E3EE", "circulation": "#EEE9DF", "storage": "#E6DED2"}

    def t(x, y, s, size=11, anchor="middle", weight="normal", fill="#2B2620"):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>'

    for i, fl in enumerate(("G", "F")):
        ox, oy = 30 + i * (plan_w + 10), 70

        def X(x):
            return ox + (x - 1.4) * S

        def Y(y):
            return oy + (10.6 - y) * S

        def R(r, **kw):
            a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
            return f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2] - r[0]) * S:.1f}" height="{(r[3] - r[1]) * S:.1f}" {a}/>'

        title = {"G": "TÉRREO / ground floor  ·  piso z 0.00  ·  pé-direito 2.90 m",
                 "F": "1º ANDAR / first floor  ·  piso z +3.10  ·  pé-direito 2.80 m"}[fl]
        o.append(t(ox, oy - 34, title, 13, "start", "bold"))
        # outer walls
        o.append(R((2.0, 3.6, 8.0, 10.0), fill="#7A6A58"))
        for room in ROOMS:
            if room[1] != fl:
                continue
            for r in rects(room):
                o.append(R(r, fill=fills[room[4]]))
        if fl == "G":
            o.append(R(KITCHEN_ZONE, fill="#E9D3A8", stroke="#B08C52", stroke_dasharray="4 3"))
            o.append(t(X((KITCHEN_ZONE[0] + KITCHEN_ZONE[2]) / 2), Y(KITCHEN_ZONE[3]) + 16, "zona da cozinha", 9, fill="#8A6A3A"))
        # interior partitions (fill the gaps between rooms)
        for room in ROOMS:
            pass
        # exterior openings
        for f in faces:
            if f["z0"] > 6.0 or (fl == "G") != (f["z0"] < 1.0):
                continue
            for kind, ua, ub, za, zb in f["openings"]:
                if f["axis"] == "y":
                    r = (ua, f["c"] - WALL_T if f["o"] > 0 else f["c"], ub, f["c"] if f["o"] > 0 else f["c"] + WALL_T)
                else:
                    r = (f["c"] - WALL_T if f["o"] > 0 else f["c"], ua, f["c"] if f["o"] > 0 else f["c"] + WALL_T, ub)
                col = "#C0392B" if kind == "door" or abs(za - FLOORS[fl][0]) < 0.05 else "#5B8FB0"
                o.append(R(r, fill="#FFFFFF", stroke=col, stroke_width="2"))
                cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
                lab = f"{'porta' if kind == 'door' else 'janela'} {zb - za:.2f}h"
                if kind == "win" and abs(za - FLOORS[fl][0]) < 0.05:
                    lab = f"porta-janela {zb - za:.2f}h"
                off = {"y": (0, -14 if f["o"] < 0 else 14), "x": (-34 if f["o"] < 0 else 34, 0)}[f["axis"]]
                if f["axis"] == "y":
                    o.append(t(X(cx), Y(cy) + (18 if f["o"] < 0 else -10), lab, 8.5, fill=col))
                else:
                    o.append(t(X(cx) + (-6 if f["o"] < 0 else 6), Y(cy) + 3, lab, 8.5, "end" if f["o"] < 0 else "start", fill=col))
        # interior doors
        for did, dfl, (a, b), axis, pc, u0, u1 in INTERIOR_DOORS:
            if dfl != fl:
                continue
            r = (u0, pc - PART_T / 2 - 0.01, u1, pc + PART_T / 2 + 0.01) if axis == "y" else (pc - PART_T / 2 - 0.01, u0, pc + PART_T / 2 + 0.01, u1)
            o.append(R(r, fill="#FFFFFF", stroke="#2B2620", stroke_width="1"))
            o.append(t(X((r[0] + r[2]) / 2), Y((r[1] + r[3]) / 2) + 4, f"{u1 - u0:.2f}", 8))
        # rooms labels
        for room in ROOMS:
            if room[1] != fl:
                continue
            r = rects(room)[0] if room[0] != "SALA" else (2.22, 3.82, 6.06, 6.58)
            cx, cy = X((r[0] + r[2]) / 2), Y((r[1] + r[3]) / 2)
            if room[0] == "SALA":
                cy -= 4
            short = room[2].split(" / ")[0]
            o.append(t(cx, cy - 4, short, 11.5 if room[4] != "storage" else 10, weight="bold"))
            o.append(t(cx, cy + 12, f"{area(room):.1f} m²", 10.5))
        # exterior stair / landing (ground) and balcony (first)
        if fl == "G":
            x0, x1 = EXT_STAIR["x"]
            o.append(R((x0, EXT_STAIR["landing_y"][0], x1, EXT_STAIR["flight_y"][1]), fill="url(#h)" if False else "#D9D2C6", stroke="#6B5B40"))
            for k in range(17):
                yy = 10.4 - 0.28 * (k + 1)
                o.append(f'<line x1="{X(x0):.1f}" y1="{Y(yy):.1f}" x2="{X(x1):.1f}" y2="{Y(yy):.1f}" stroke="#8C7B60" stroke-width="0.8"/>')
            o.append(t(X(9.35), Y(8.0), "escada externa ↑ (17 × 0.182)", 9, "start"))
            o.append(t(X(9.35), Y(7.6), "chega ao patamar z +3.10", 9, "start"))
            o.append(t(X(5.0), Y(3.0), "BECO DA CASA (rua, frente)", 10, weight="bold", fill="#6B5B40"))
            o.append(t(X(3.45), Y(3.2) + 2, "↑ entrada", 10, weight="bold", fill="#C0392B"))
        else:
            o.append(R(BALCONY, fill="#E3DCCB", stroke="#6B5B40", stroke_dasharray="4 3"))
            o.append(t(X(6.4), Y(3.15) + 4, "varanda (z +3.10)", 9))
            x0, x1 = EXT_STAIR["x"]
            o.append(R((x0, EXT_STAIR["landing_y"][0], x1, 5.92), fill="#D9D2C6", stroke="#6B5B40"))
            o.append(t(X(9.15), Y(5.45) + 3, "patamar da escada externa", 9, "start"))
            o.append(t(X(5.0), Y(10.25), "telhado do térreo abaixo / laje +6.10 acima", 9, fill="#8A7E70"))
        # required changes markers
        for cid, cfl, what, (axis, c, ua, ub, za, zb) in CHANGES:
            if cfl != fl:
                continue
            if axis == "y":
                px, py = X((ua + ub) / 2), Y(c) + (12 if c < 5 else -30)
            else:
                px, py = X(c) + 22, Y((ua + ub) / 2) - 16
            o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#C47A1E"/>')
            o.append(t(px, py + 4, cid, 9, weight="bold", fill="#FFFFFF"))
        # north arrow
        o.append(t(X(1.7), Y(10.3), "N ↑", 11, weight="bold"))

    # section strip (front wall seen from the alley, levels)
    sy0 = 70 + plan_h + 30
    o.append(t(30, sy0, "CORTE / níveis (vista da frente, medidas em m)", 13, "start", "bold"))
    base_y = sy0 + 230

    def ZX(x):
        return 60 + (x - 1.5) * 52

    def ZY(z):
        return base_y - z * 22

    levels = [(0.0, 2.9, "#C7B9A6", "térreo, pé-direito 2.90"), (2.9, 3.1, "#8C857A", "laje 0.20"),
              (3.1, 5.9, "#A9CFC6", "1º andar, pé-direito 2.80"), (5.9, 6.1, "#8C857A", "laje 0.20")]
    for z0, z1, col, lab in levels:
        o.append(f'<rect x="{ZX(2.0):.1f}" y="{ZY(z1):.1f}" width="{6.0 * 52:.1f}" height="{(z1 - z0) * 22:.1f}" fill="{col}" stroke="#5A5048" stroke-width="0.6"/>')
        o.append(t(ZX(8.2), ZY((z0 + z1) / 2) + 4, f"z {z0:.2f} – {z1:.2f}  {lab}", 10, "start"))
    o.append(f'<rect x="{ZX(5.0):.1f}" y="{ZY(8.6):.1f}" width="{3.0 * 52:.1f}" height="{2.5 * 22:.1f}" fill="#C98A6A" stroke="#5A5048" stroke-width="0.6"/>')
    o.append(t(ZX(8.2), ZY(7.35) + 4, "z 6.10 – 8.60  3º nível inacabado (fora do interior)", 10, "start"))
    o.append(t(ZX(3.5), ZY(6.6), "terraço / laje z 6.10", 10))
    for x0, x1, z0, z1, col, lab in ((3.0, 3.9, 0.0, 2.25, "#FFFFFF", "porta 2.25"),
                                     (5.4, 6.5, 3.1, 4.9, "#FCE3D8", "varanda 1.80 → 2.10 (C3)")):
        o.append(f'<rect x="{ZX(x0):.1f}" y="{ZY(z1):.1f}" width="{(x1 - x0) * 52:.1f}" height="{(z1 - z0) * 22:.1f}" fill="{col}" stroke="#C0392B" stroke-width="1.4"/>')
        o.append(t(ZX((x0 + x1) / 2), ZY(z1) - 4, lab, 9, fill="#C0392B"))
    o.append(f'<line x1="{ZX(1.5)}" y1="{ZY(0)}" x2="{ZX(10.5)}" y2="{ZY(0)}" stroke="#2B2620" stroke-width="2"/>')
    o.append(t(ZX(1.6), ZY(0) + 16, "Beco da Casa z 0.00 (local) = +2.40 no mapa 60×60", 10, "start"))
    o.append(f'<line x1="{ZX(2.4)}" y1="{ZY(1.8)}" x2="{ZX(2.4)}" y2="{ZY(0)}" stroke="#C0392B" stroke-width="3"/>')
    o.append(t(ZX(2.4), ZY(1.8) - 4, "1.80 m", 9, fill="#C0392B"))

    # legend / changes
    lx, ly = 30 + plan_w + 10 + 350, sy0
    o.append(t(lx, ly, "Mudanças necessárias no exterior (depois, com aprovação)", 11, "start", "bold"))
    for k, (cid, fl, what, _) in enumerate(CHANGES):
        o.append(f'<circle cx="{lx + 8}" cy="{ly + 20 + k * 30 - 4}" r="8" fill="#C47A1E"/>')
        o.append(t(lx + 8, ly + 20 + k * 30, cid, 9, weight="bold", fill="#FFFFFF"))
        words, line, lines = what.split(), "", []
        for w_ in words:
            if len(line) + len(w_) > 46:
                lines.append(line)
                line = ""
            line += w_ + " "
        lines.append(line)
        for j, ln in enumerate(lines[:2]):
            o.append(t(lx + 22, ly + 20 + k * 30 + j * 12, ln.strip(), 9.5, "start"))
    o.append(t(30, H - 14, "Plano — sem mobiliário. Coordenadas locais do bloco 15×15 (build_stage1.py). Verde = quartos, bege = sala/cozinha, azul = banheiro.", 10, "start", fill="#6B5B40"))
    o.append("</svg>")
    return "\n".join(o)


def main():
    faces = lb.record_faces()[HERO]
    report = check(faces)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "player_home_plan.svg").write_text(svg(faces, report), encoding="utf-8")
    data = {"building": HERO, "frame": "local block coordinates; world = local + (22, 14, 2.4)",
            "floors": FLOORS, "rooms": [{"id": r[0], "floor": r[1], "name": r[2], "rects": rects(r), "kind": r[4]} for r in ROOMS],
            "kitchen_zone": KITCHEN_ZONE, "interior_doors": INTERIOR_DOORS, "exterior_stair": EXT_STAIR,
            "balcony": BALCONY, "check": report}
    (OUT / "player_home_plan.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("PLAN_ROOMS", json.dumps({k: (v["floor"], v["area_m2"]) for k, v in report["rooms"].items()}, ensure_ascii=False))
    print("PLAN_SHELL", report["inner_shell"])
    for o in report["openings"]:
        print("PLAN_OPENING", o["floor"], o["wall"], o["kind"], o["u"], o["z"], "->", o["room"])
    print("PLAN_WARNINGS", json.dumps(report["warnings"], ensure_ascii=False))
    print("PLAN_ERRORS", json.dumps(report["errors"], ensure_ascii=False))
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
