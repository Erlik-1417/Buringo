"""3D validation of the v10 player home (measures the ACTUAL mesh with ray casts, not the plan data).

    blender --background favela_stage1_v10_home.blend --python-exit-code 1 --python tools/validate_home_v10.py -- --out previews/home_v10/validation_v10.json

Checks: room clear dimensions, interior door width/height, internal stair (riser, tread, width, headroom, top/bottom floors),
neighbour clearance and intersections. Exit code 1 if any check fails.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))
import home_v10_layout as L  # noqa: E402

HERO = "BLD_Residential_001_"
SOLID = ["Concrete_Gray", "Brick_Red", "Paint_Turquoise", "Plaster_Old_White", "Int_Walls", "Int_Floor", "Int_Stair"]
checks = []


def check(name, ok, detail):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + " :: " + detail)


def tree(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    verts = [obj.matrix_world @ v.co for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    t = BVHTree.FromPolygons(verts, polys)
    ev.to_mesh_clear()
    return t


TREES = {k: tree(bpy.data.objects[HERO + k]) for k in SOLID}


def cast(origin, direction, names=None, far=20.0):
    best = None
    d = Vector(direction).normalized()
    for k, t in TREES.items():
        if names and k not in names:
            continue
        hit = t.ray_cast(Vector(origin), d, far)
        if hit[0] is not None and (best is None or hit[3] < best):
            best = hit[3]
    return best


def span(p, axis, z):
    """Clear distance across the room along `axis` ('x' or 'y') through point p at height z (both directions)."""
    o = (p[0], p[1], z)
    dirs = ((1, 0, 0), (-1, 0, 0)) if axis == "x" else ((0, 1, 0), (0, -1, 0))
    a, b = cast(o, dirs[0]), cast(o, dirs[1])
    return None if a is None or b is None else a + b


def area(rects):
    return sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects)


def in_rects(x, y, rects, m=0.0):
    return any(r[0] + m <= x <= r[2] - m and r[1] + m <= y <= r[3] - m for r in rects)


def box_tree(x0, y0, z0, x1, y1, z1):
    v = [Vector(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    return BVHTree.FromPolygons(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def extra_checks():
    """v9-specific acceptance checks on the real mesh: open entrance, room areas, independent access, furniture fit."""
    # ---- 1. open living room: line of sight from the front door to every point of the main open rectangle (no partition in between)
    main = L.ROOMS["G"]["SALA_JANTAR_COZINHA"][0]
    open_rects = [L.ROOMS["G"]["SALA_JANTAR_COZINHA"][i] for i in L.OPEN_SPACE]
    eye = Vector((3.45, 3.90, 1.20))
    blocked, n = [], 0
    for i in range(1, 18):
        for j in range(1, 10):
            x = L.INNER[0] + (L.INNER[2] - L.INNER[0]) * i / 18
            y = main[1] + (main[3] - main[1]) * j / 10
            if not in_rects(x, y, open_rects) or in_rects(x, y, L.ROOMS["G"]["ESCADA"]):
                continue
            tgt = Vector((x, y, 1.20))
            d = cast(eye, tgt - eye, names=("Int_Walls", "Int_Stair"), far=(tgt - eye).length)
            n += 1
            if d is not None:
                blocked.append((round(x, 2), round(y, 2)))
    check("entrance_open_living_room", not blocked, f"front door -> {n} points of the {main[2] - main[0]:.2f} x {main[3] - main[1]:.2f} m open room: {len(blocked)} blocked by partitions {blocked[:6]}")
    # no partition island stands inside the open main rectangle
    walls = bpy.data.objects[HERO + "Int_Walls"]
    inside = []
    for poly in walls.data.polygons:
        c = walls.matrix_world @ poly.center
        if main[0] + 0.05 < c.x < main[2] - 0.05 and main[1] + 0.05 < c.y < main[3] - 0.15 and c.z < 2.4:   # above 2.4 m = ring beam along the walls
            inside.append((round(c.x, 2), round(c.y, 2)))
    check("no_partition_inside_open_room", not inside, f"partition faces inside the open room rectangle: {len(inside)} {inside[:4]}")

    # ---- 2. functional room areas (plan rectangles, each matched to the mesh by the room_* span checks above)
    a_open = area(open_rects)
    check("area_G_open_living_dining_kitchen", a_open >= 30.0, f"{a_open:.2f} m2 continuous living + dining + kitchen (v9 35.99, v7 27.8); other open strips {area(L.ROOMS['G']['SALA_JANTAR_COZINHA']) - a_open:.2f} m2")
    targets = {"G": {"BANHO": 2.5}, "F": {"IRMAOS": 11.0, "JOGADOR": 8.0, "MULTIUSO": 7.8}}
    ba = area(L.ROOMS["G"]["BANHO"])
    check("bathroom_modest", ba <= 4.0, f"bathroom {ba:.2f} m2 (small but real)")
    for fl, t in targets.items():
        for name, need in t.items():
            a = area(L.ROOMS[fl][name])
            old = L.OLD["v9"].get(name)
            check(f"area_{fl}_{name}", a >= need, f"{a:.2f} m2 (target >= {need}; v9 {old} m2)")
    circ = area(L.ROOMS["F"]["HALL"]) + area(L.ROOMS["F"]["CORREDOR"])
    cw = span((3.6, 6.8), "y", L.FLOORS["F"][0] + 1.0)
    check("corridor_width", cw is not None and cw >= 1.10, f"upstairs corridor clear width {cw and round(cw, 3)} m (v8 0.84, v9 1.20 m)")
    check("first_floor_circulation", circ <= 0.30 * area([L.INNER]), f"hall + corridor {circ:.2f} m2 ({100 * circ / area([L.INNER]):.0f} % of the floor; one straight corridor + east hall, no alcoves)")

    # ---- 3. reachability on a 0.10 m grid (rays between neighbouring cells at knee and chest height); a bedroom must be reachable
    #         from the entrance / stair top without stepping through any other bedroom
    def grid(fl, start, forbidden):
        z0 = L.FLOORS[fl][0]
        rooms = L.ROOMS[fl]
        allowed = [r for k, rs in rooms.items() if k not in forbidden and k != "ESCADA" for r in rs]
        x0, y0, x1, y1 = L.INNER
        step = 0.10
        nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
        ok_cell = lambda i, j: in_rects(x0 + (i + 0.5) * step, y0 + (j + 0.5) * step, allowed) or not any(  # noqa: E731
            in_rects(x0 + (i + 0.5) * step, y0 + (j + 0.5) * step, rs) for k, rs in rooms.items())
        seen = {start}
        todo = [start]
        while todo:
            i, j = todo.pop()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = i + di, j + dj
                if not (0 <= a < nx and 0 <= b < ny) or (a, b) in seen or not ok_cell(a, b):
                    continue
                pa = Vector((x0 + (i + 0.5) * step, y0 + (j + 0.5) * step, 0))
                pb = Vector((x0 + (a + 0.5) * step, y0 + (b + 0.5) * step, 0))
                hit = False
                for zz in (0.45, 1.30):
                    o = pa + Vector((0, 0, z0 + zz))
                    if cast(o, pb - pa, names=("Int_Walls", "Int_Stair", "Brick_Red", "Concrete_Gray", "Plaster_Old_White", "Paint_Turquoise"), far=step) is not None:
                        hit = True
                        break
                if not hit:
                    seen.add((a, b))
                    todo.append((a, b))
        return {(x0 + (i + 0.5) * step, y0 + (j + 0.5) * step) for i, j in seen}

    def cell(fl, x, y):
        return (int((x - L.INNER[0]) / 0.10), int((y - L.INNER[1]) / 0.10))

    bedrooms = {"G": ["BANHO", "DESPENSA"], "F": ["IRMAOS", "MULTIUSO", "JOGADOR"]}   # ground: bathroom and pantry each reached from the living room, not through each other
    starts = {"G": (3.45, 3.95), "F": (7.33, L.STAIR_TOP_Y - 0.25)}   # inside the front door / at the stair top
    for fl in ("G", "F"):
        for room in list(bedrooms[fl]):
            others = [b for b in bedrooms[fl] if b != room]
            reach = grid(fl, cell(fl, *starts[fl]), others)
            pts = [p for p in reach if in_rects(p[0], p[1], L.ROOMS[fl][room], 0.15)]
            total = int(area([(r[0] + 0.15, r[1] + 0.15, r[2] - 0.15, r[3] - 0.15) for r in L.ROOMS[fl][room]]) / 0.01)
            need = 0.35 if room == "DESPENSA" else 0.9   # the pantry ceiling drops under the stair: only its standing part is walkable at chest height
            check(f"reach_{fl}_{room}", len(pts) >= need * total, f"reached {len(pts)} of ~{total} grid cells of {room} from {'the front door' if fl == 'G' else 'the stair top'} without entering {others}")
    reach_all = grid("G", cell("G", *starts["G"]), [])
    foot = (5.95, L.Y_LAND0 + 0.45)
    check("reach_G_stair_foot", any(abs(p[0] - foot[0]) < 0.11 and abs(p[1] - foot[1]) < 0.11 for p in reach_all), f"stair foot {foot} reachable from the front door")
    d = cast((7.33, L.STAIR_TOP_Y + 0.10, 0.45), (0, 1, 0), names=("Int_Walls", "Int_Stair"), far=4.0)
    check("pantry_open_inside", d is not None and abs((L.STAIR_TOP_Y + 0.10 + d) - L.Y_LAND0) < 0.08, f"inside the pantry at knee height the first obstacle north is y {d and round(L.STAIR_TOP_Y + 0.10 + d, 2)} (the landing, design {L.Y_LAND0:.2f})")
    pa = area(L.ROOMS["G"]["DESPENSA"])
    check("pantry_size_modest", 1.0 <= pa <= 4.0, f"under-stair pantry floor {pa:.2f} m2 (1.26 m wide, same width as the bathroom, between the bathroom and the landing)")
    # pantry = exactly the volume under the upper flight; headroom measured from the real stair soffit
    px0, py0_, px1, py1_ = L.ROOMS["G"]["DESPENSA"][0]
    inside = px0 <= L.UPPER[0][0][0] + 1e-6 and px1 >= L.UPPER[0][0][2] - 1e-6 and abs(py0_ - L.STAIR_TOP_Y) < 1e-6 and py1_ <= L.Y_LAND0 + 1e-6   # the whole upper-flight underside is pantry
    heads = []
    for y in [py0_ + 0.15 + 0.25 * i for i in range(12) if py0_ + 0.15 + 0.25 * i < py1_]:
        up = cast((7.33, y, 0.05), (0, 0, 1), names=("Int_Stair",), far=3.5)
        heads.append((round(y, 2), None if up is None else round(up + 0.05, 2)))
    stand = [y for y, h in heads if h is not None and h >= 1.80]
    check("pantry_under_stair", inside and all(h is not None for _, h in heads), f"pantry covers the whole underside of the upper flight; soffit above every point: {heads}")
    check("pantry_usable_volume", len(stand) >= 3, f"standing headroom >= 1.80 m for {len(stand)} probes ({stand[:1]}..{stand[-1:]}), storage under the lower part")
    # bathroom: no stair above it, full ceiling height
    bx0, by0, bx1, by1 = L.ROOMS["G"]["BANHO"][0]
    over = []
    for x in (bx0 + 0.2, 0.5 * (bx0 + bx1), bx1 - 0.2):
        for y in (by0 + 0.2, 0.5 * (by0 + by1), by1 - 0.05):
            up = cast((x, y, 0.05), (0, 0, 1), names=("Int_Stair", "Concrete_Gray", "Int_Walls"), far=4.0)
            if up is None or up + 0.05 < 2.60:
                over.append((round(x, 2), round(y, 2), None if up is None else round(up + 0.05, 2)))
    stair_over = any(L.UPPER[k][0][1] < by1 for k in range(len(L.UPPER))) or L.STAIR_TOP_Y < by1 - 1e-6
    check("bathroom_not_under_stair", not stair_over and not over, f"bathroom y {by0:.2f}..{by1:.2f}, stair starts at y {L.STAIR_TOP_Y:.2f}; ceiling >= 2.60 m (beam) everywhere: {over}")
    # stair direction unchanged from v9 (first step at the west end of the back flight, lower flight +x, upper flight -y)
    tops = sorted(((h, 0.5 * (r[0] + r[2]), 0.5 * (r[1] + r[3])) for r, h in L.LOWER + [L.LANDING] + L.UPPER))
    ok = (tops[0][1] < tops[1][1] < tops[2][1] and abs(tops[0][2] - tops[2][2]) < 1e-6 and tops[4][2] > tops[5][2] > tops[-1][2]
          and abs(tops[0][1] - 6.255) < 0.01 and tops[-1][2] < tops[3][2])
    check("stair_direction_as_v9", ok, f"first tread x {tops[0][1]:.2f} (v9 6.26), lower flight +x, landing ({tops[3][1]:.2f}, {tops[3][2]:.2f}), upper flight -y to y {tops[-1][2]:.2f} (right/east side)")
    # no opening between upstairs rooms: from inside the siblings' room, without hall/corridor, no other room is reachable (and vice versa)
    for room in ("IRMAOS", "MULTIUSO", "JOGADOR"):
        r0 = L.ROOMS["F"][room][0]
        reach = grid("F", cell("F", 0.5 * (r0[0] + r0[2]), 0.5 * (r0[1] + r0[3])), ["HALL", "CORREDOR"])
        leaks = [o for o in ("IRMAOS", "MULTIUSO", "JOGADOR") if o != room and any(in_rects(p[0], p[1], L.ROOMS["F"][o], 0.15) for p in reach)]
        check(f"no_door_between_rooms_F_{room}", not leaks, f"rooms reachable from {room} without using the hall/corridor: {leaks}")
    reach_f = grid("F", cell("F", *starts["F"]), [])
    for name, pt in (("balcony_door", (5.95, 3.95)), ("east_door", (7.70, 5.50))):
        check(f"reach_F_{name}", any(abs(p[0] - pt[0]) < 0.11 and abs(p[1] - pt[1]) < 0.11 for p in reach_f), f"{name} inner side {pt} reachable from the stair top")

    # ---- 4b. service wall: bathroom and pantry fronts on one straight line seen from the living room (v10.1)
    faces = []
    for y in (4.2, 5.0, 6.4, 6.9, 7.8, 8.6, 9.4, 9.7):
        d = cast((5.5, y, 1.0 if not (5.2 <= y <= 6.0 or 6.98 <= y <= 7.62) else 2.5), (1, 0, 0), names=("Int_Walls",), far=2.0)
        faces.append(None if d is None else round(5.5 + d, 3))
    check("service_wall_flush", all(f is not None and abs(f - 6.40) < 0.005 for f in faces), f"living-room face of the bathroom + pantry wall at y 4.2..9.7: x {faces} (one line at 6.40, no recess)")

    # ---- 5. every exterior opening is a real hole through the wall (v8 had a liner hole over a solid wall = turquoise patch)
    bad = []
    for fl, axis, c, o, ua, ub, za, zb, kind, status in L.OPENINGS:
        uc, zc = 0.5 * (ua + ub), 0.5 * (za + zb)
        inner_c = c - o * (L.WALL_T + 0.05)
        p = (uc, inner_c, zc) if axis == "y" else (inner_c, uc, zc)
        d = (0, o, 0) if axis == "y" else (o, 0, 0)
        if cast(p, d, names=("Brick_Red", "Concrete_Gray", "Paint_Turquoise", "Plaster_Old_White"), far=L.WALL_T + 0.3) is not None:
            bad.append(status)
    check("openings_are_real_holes", not bad, f"{len(L.OPENINGS)} exterior openings; blocked by wall geometry: {bad}")
    # ---- 6. wall/ceiling junction closed: a ray going up just inside every inner wall face, under the slab, hits concrete/beam
    #         within 0.15 m (no slot), and a horizontal ray just under the ceiling hits a wall within 0.40 m
    gaps = []
    x0, y0, x1, y1 = L.INNER
    for fl, (fz0, fz1) in L.FLOORS.items():
        for axis, c, u0, u1, inward in (("y", y0, x0, x1, +1), ("y", y1, x0, x1, -1), ("x", x0, y0, y1, +1), ("x", x1, y0, y1, -1)):
            u = u0 + 0.15
            while u < u1 - 0.1:
                q = (u, c + inward * 0.03) if axis == "y" else (c + inward * 0.03, u)
                in_void = fl == "G" and L.VOID_F[0] - 0.05 <= q[0] <= L.VOID_F[2] + 0.05 and L.VOID_F[1] - 0.05 <= q[1] <= L.VOID_F[3] + 0.05
                behind_stair = fl == "G" and q[1] > L.Y_LAND0 - 0.05 and q[0] > L.LOWER[0][0][0] - 0.05
                if not (in_void or behind_stair):
                    up = cast((q[0], q[1], fz1 - 0.45), (0, 0, 1), names=("Concrete_Gray", "Int_Walls"), far=0.6)
                    if up is None or up > 0.45 - L.BEAM[0] + 0.02:
                        gaps.append((fl, round(q[0], 2), round(q[1], 2)))
                u += 0.25
    check("wall_ceiling_junction_closed", not gaps, f"ring beam / slab directly above every inner wall face of both storeys: {len(gaps)} open spots {gaps[:6]}")
    over = []
    for fl, axis, c, u0, u1, holes in L.PARTITIONS:
        z1 = L.FLOORS[fl][1]
        uc = 0.5 * (u0 + u1)
        p = (uc, c, z1 - 0.05) if axis == "y" else (c, uc, z1 - 0.05)
        top = cast(p, (0, 0, -1), names=("Int_Walls",), far=0.2)
        inside = cast((p[0], p[1], z1 + 0.2), (0, 0, -1), names=("Int_Walls",), far=0.5)
        if inside is None or (z1 + 0.2 - inside) < z1 + L.SLAB_OVERLAP - 0.02:
            over.append(f"{fl} {axis}{c}")
    check("partitions_run_into_slab", not over, f"every partition top reaches {L.SLAB_OVERLAP:.2f} m into the slab above; short: {over}")

    # ---- 4. furniture fit (placeholder footprints, not built): inside its room, no overlap with walls/stair or with each other
    for fl, items in L.FURN.items():
        z0 = L.FLOORS[fl][0]
        bad = []
        for k, (room, label, r) in enumerate(items):
            if not (in_rects(r[0], r[1], L.ROOMS[fl][room]) and in_rects(r[2], r[3], L.ROOMS[fl][room])):
                bad.append(f"{label}: outside {room}")
            t = box_tree(r[0] + 0.005, r[1] + 0.005, z0 + 0.05, r[2] - 0.005, r[3] - 0.005, z0 + 0.8)
            for key in ("Int_Walls", "Int_Stair", "Brick_Red", "Concrete_Gray", "Plaster_Old_White", "Paint_Turquoise"):
                if TREES[key].overlap(t):
                    bad.append(f"{label}: hits {key}")
            for room2, label2, q in items[k + 1:]:
                if r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and q[1] < r[3]:
                    bad.append(f"{label} overlaps {label2}")
        check(f"furniture_fit_{fl}", not bad, f"{len(items)} placeholder footprints (beds, wardrobes, desks, table, kitchen run): {bad}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else None

    # ---- room dimensions: every plan rectangle must be matched by a measured wall-to-wall span somewhere inside it (probes avoid door lines)
    def probes(r):
        xs = [r[0] + (r[2] - r[0]) * f for f in (0.06, 0.2, 0.35, 0.5, 0.65, 0.8, 0.94)]
        ys = [r[1] + (r[3] - r[1]) * f for f in (0.06, 0.2, 0.35, 0.5, 0.65, 0.8, 0.94)]
        return [(x, y) for x in xs for y in ys]
    for fl, rooms in L.ROOMS.items():
        z = L.FLOORS[fl][0] + 0.5   # below every window sill, so the probes hit walls
        for name, rects in rooms.items():
            if name == "ESCADA":
                continue
            r = max(rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
            ex, ey = r[2] - r[0], r[3] - r[1]
            okx = oky = False
            best = []
            for p in probes(r):
                dx, dy = span(p, "x", z), span(p, "y", z)
                okx |= dx is not None and abs(dx - ex) < 0.03
                oky |= dy is not None and abs(dy - ey) < 0.03
                best.append((dx, dy))
            need_x, need_y = {"HALL": (True, False), "CORREDOR": (False, True), "HALL_ESCADA": (True, False)}.get(name, (True, True))   # SERVICO is open to the stair lobby on its west side   # hall/corridor are open at one end: only the enclosed axis is checked
            check(f"room_{fl}_{name}", (okx or not need_x) and (oky or not need_y), f"main rectangle {ex:.2f} x {ey:.2f} m: x span matched={okx} (required {need_x}), y span matched={oky} (required {need_y})")

    # ---- interior doors: clear width and height from the mesh
    for fl, axis, c, u0, u1, holes in L.PARTITIONS:
        z0 = L.FLOORS[fl][0]
        for ua, ub in holes:
            uc = 0.5 * (ua + ub)
            p = (uc, c) if axis == "y" else (c, uc)
            along = "x" if axis == "y" else "y"
            width = span(p, along, z0 + 1.0)
            o = Vector((p[0], p[1], z0 + 0.05))
            h = cast(o, (0, 0, 1), names=("Int_Walls", "Concrete_Gray"))
            height = None if h is None else h + 0.05
            ok = width is not None and abs(width - (ub - ua)) < 0.02 and height is not None and abs(height - L.DOOR_H) < 0.02
            check(f"door_{fl}_{axis}{c}_{round(uc, 2)}", ok, f"clear width {width and round(width, 3)} m (design {ub - ua:.2f}), height {height and round(height, 3)} m (design {L.DOOR_H})")

    # ---- internal stair
    treads = [(r, h) for r, h in L.LOWER] + [L.LANDING] + [(r, h) for r, h in L.UPPER]
    tops, headroom = [], []
    for (x0, y0, x1, y1), h in treads:
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        d = cast((cx, cy, 5.0), (0, 0, -1), names=("Int_Stair",))
        z = None if d is None else 5.0 - d
        tops.append(z)
        up = cast((cx, cy, (z or h) + 0.02), (0, 0, 1), names=("Concrete_Gray", "Int_Walls", "Int_Stair"))
        headroom.append(None if up is None else up + 0.02)
    ok_heights = all(z is not None and abs(z - h) < 0.01 for z, (_, h) in zip(tops, treads))
    check("stair_tread_heights", ok_heights, f"{len(treads)} treads match their design heights (max error {max(abs(z - h) for z, (_, h) in zip(tops, treads)):.4f} m)")
    rises = [b - a for a, b in zip(tops[:-1], tops[1:])] + [L.FLOORS["F"][0] - tops[-1]]
    rises = [tops[0]] + rises
    check("stair_risers", max(rises) <= 0.19 and min(rises) >= 0.17, f"{len(rises)} risers, min {min(rises):.3f} max {max(rises):.3f} m (landing is two risers high steps incl.)")
    check("stair_tread_depth", abs(L.TREAD - 0.25) < 1e-9 and 2 * max(rises) + L.TREAD < 0.64 and 2 * min(rises) + L.TREAD > 0.60, f"2R+T = {2 * max(rises) + L.TREAD:.3f}..{2 * min(rises) + L.TREAD:.3f} (comfort 0.60-0.64)")
    flo = cast((7.33, L.STAIR_TOP_Y - 0.5, 5.0), (0, 0, -1), names=("Concrete_Gray",))
    check("stair_arrives_on_first_floor", flo is not None and abs((5.0 - flo) - L.FLOORS["F"][0]) < 0.01, f"first-floor slab top z {None if flo is None else round(5.0 - flo, 3)}")
    hm = min(x for x in headroom if x is not None)
    check("stair_headroom", hm >= 2.0, f"minimum headroom {hm:.3f} m over {len(headroom)} treads (>= 2.00 required)")
    wup = span((7.33, L.UPPER[6][0][1] + 0.12), "x", L.UPPER[6][1] + 0.9)
    check("stair_clear_width_upper", wup is not None and abs(wup - L.STAIR_W) < 0.03, f"upper flight clear width {wup and round(wup, 3)} m (design {L.STAIR_W})")
    wb = cast((6.30, L.Y_LAND0, 1.5), (0, 1, 0))   # over the first tread (x 6.13-6.38); v10.1 wall end sits at x 6.40-6.52
    check("stair_lower_flight_depth", wb is not None and abs(wb - 0.90) < 0.03, f"lower flight: back wall {wb and round(wb, 3)} m from the first-riser line (design 0.90)")

    # ---- ground floor / slab thickness / floor-to-floor
    g = cast((3.0, 5.0, 1.0), (0, 0, 1), names=("Concrete_Gray",))
    check("ground_ceiling", g is not None and abs(1.0 + g - 2.9) < 0.01, f"ground-floor clear height {g and round(1.0 + g, 3)} m")
    f = cast((3.0, 5.0, 3.5), (0, 0, 1), names=("Concrete_Gray",))
    check("first_ceiling", f is not None and abs(3.5 + f - 5.9) < 0.01, f"first-floor clear height {f and round(3.5 + f - 3.1, 3)} m")

    # ---- footprint and neighbours
    hero_bbox = {}  # (diagnostic only)
    for k in ("Concrete_Gray", "Brick_Red", "Plaster_Old_White", "Paint_Turquoise"):
        o = bpy.data.objects[HERO + k]
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        hero_bbox[k] = [[min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]]
    ext = {"x": (min(b[0][0] for b in hero_bbox.values()), max(b[1][0] for b in hero_bbox.values())),
           "y": (min(b[0][1] for b in hero_bbox.values()), max(b[1][1] for b in hero_bbox.values()))}
    wx = cast((-0.5, 7.0, 0.5), (1, 0, 0))
    by = cast((4.5, 13.0, 0.5), (0, -1, 0))
    check("footprint_west_back", wx is not None and abs(-0.5 + wx - L.OUTER[0]) < 0.015 and by is not None and abs(13.0 - by - L.OUTER[3]) < 0.015, f"outer west face x {wx and round(-0.5 + wx, 3)} (design {L.OUTER[0]:.2f}), outer back face y {by and round(13.0 - by, 3)} (design {L.OUTER[3]:.2f})")

    # back passage to house 3 (BLD_Residential_003 wall at y = 11.6) at several x and heights
    h3_objs = [o for o in bpy.data.objects if o.name.startswith("BLD_Residential_003_") and o.type == "MESH"]
    h3_trees = [tree(o) for o in h3_objs]
    gaps = []
    for x in (0.6, 1.5, 2.2, 3.5, 5.0, 6.5, 7.8):
        for z in (0.5, 1.0, 2.0):
            best = None
            for t in h3_trees:
                hit = t.ray_cast(Vector((x, L.OUTER[3], z)), Vector((0, 1, 0)), 5.0)
                if hit[0] is not None and (best is None or hit[3] < best):
                    best = hit[3]
            gaps.append(best)
    gmin = min(g for g in gaps if g is not None)
    check("back_passage_to_house3", gmin >= 0.9, f"clear gap hero back wall -> house 3 (x 2.2..7.8, z 0.5..2.0): min {gmin:.3f} m (plan 1.0 m)")
    # eaves / roof sheet of house 3 at head height
    eave = []
    for x in (0.6, 2.2, 4.0, 6.0, 7.8):
        best = None
        for t in h3_trees:
            hit = t.ray_cast(Vector((x, L.OUTER[3], 2.6)), Vector((0, 1, 0)), 5.0)
            if hit[0] is not None and (best is None or hit[3] < best):
                best = hit[3]
        eave.append(best)
    check("eaves_of_house3_clear_of_hero", all(e is None or e > 0.3 for e in eave), f"eave distance at z 2.6: {[None if e is None else round(e, 2) for e in eave]}")
    # west side: nothing of the stage-1 block stands in the west extension (x 0.4 .. 2.0) near the house
    west = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith(("BLD_Residential_001_", "TERRAIN_", "FX_", "ALLEY_", "PROP_Street", "PROP_Electrical")):
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(p[0] for p in pts) < 2.0 and max(p[0] for p in pts) > L.OUTER[0] - 0.02 and min(p[1] for p in pts) < L.OUTER[3] - 0.02 and max(p[1] for p in pts) > 3.5:
            west.append(o.name)
    check("west_extension_free", not west, f"other objects overlapping the new west bay region: {west}")
    # geometry intersections with other objects (props, cables, neighbours) -- coarse bbox test against the new volumes
    new_vol = [(L.OUTER[0] + 0.02, 3.62, 0.0, 1.98, L.OUTER[3] - 0.02, 6.2), (L.OUTER[0] + 0.02, 10.0, 0.0, 7.98, L.OUTER[3] - 0.02, 8.9)]
    lp = L.SLAB_LIP
    new_vol += [(L.OUTER[0] + 0.02, L.OUTER[3] + 0.02, 2.92, 8.0 + lp - 0.01, L.OUTER[3] + lp - 0.01, 3.08), (L.OUTER[0] + 0.02, L.OUTER[3] + 0.02, 5.92, 8.0 + lp - 0.01, L.OUTER[3] + lp - 0.01, 6.08),
                (8.02, 3.62, 5.92, 8.0 + lp - 0.01, L.OUTER[3] - 0.02, 6.08)]   # v9 slab lips  # shrunk 2 cm so surfaces that merely touch the outer faces do not count
    hits = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith(("BLD_Residential_001_", "TERRAIN_", "FX_")):
            continue
        t = tree(o)
        for (ax0, ay0, az0, ax1, ay1, az1) in new_vol:
            box = BVHTree.FromPolygons([Vector(v) for v in [(ax0, ay0, az0), (ax1, ay0, az0), (ax1, ay1, az0), (ax0, ay1, az0), (ax0, ay0, az1), (ax1, ay0, az1), (ax1, ay1, az1), (ax0, ay1, az1)]],
                                       [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            if t.overlap(box):
                hits.append(o.name)
                break
    check("no_intersection_with_other_objects", not hits, f"objects whose surface crosses the new west/back volumes: {hits}")

    extra_checks()

    report = {"file": bpy.data.filepath, "passed": all(c["pass"] for c in checks), "checks": checks}
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("HOME_V10_VALIDATION", "passed" if report["passed"] else "FAILED", f"{sum(c['pass'] for c in checks)}/{len(checks)}")
    if not report["passed"]:
        sys.exit(1)


main()
