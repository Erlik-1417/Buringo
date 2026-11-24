"""Player home layout v7 (same 6.80 x 7.00 m footprint as v6): pure data shared by the plan checker and the Blender builder.

Targeted correction of v6 (see docs/PLAYER_HOME_PLAN_V7.md):
  ground floor  - the front door opens straight into ONE open room (living + dining + kitchen); the bathroom moved from the front-east
                  corner to the back (next to the parents' room), so the east/front side is free for the kitchen and the dining table;
                  the only interior walls are around the parents' room, the bathroom and the stair; storage = pantry under the stair.
  first floor   - the storage room is replaced by a third usable room (multiuse); all three rooms (siblings, multiuse, protagonist)
                  open onto a hall / 0.90 m corridor; nobody has to walk through another room.
Local block coordinates (x east, y north = back). World = local + (22, 14). Walls 0.22, partitions 0.12, interior doors 0.80 x 2.10.
"""
OUTER = (1.2, 3.6, 8.0, 10.6)
WALL_T = 0.22
PART_T = 0.12
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}
DOOR_H = 2.10
INNER = (1.42, 3.82, 7.78, 10.38)

# floor, axis, centre, u0, u1, door holes [(ua, ub)]   (axis "y": partition on the plane y = centre, u along x)
PARTITIONS = [
    ("G", "y", 7.38, 1.42, 3.80, []),                  # living | parents (no door here: the sofa wall)
    ("G", "x", 3.74, 7.38, 10.38, [(7.50, 8.30)]),      # parents | open room (door on the east side) and bathroom
    ("G", "y", 8.32, 3.80, 5.32, [(3.90, 4.70)]),       # bathroom south wall + door from the open room
    ("G", "x", 5.26, 8.32, 10.38, []),                  # bathroom | stair lobby
    ("G", "x", 6.82, 7.62, 9.48, []),                   # stair enclosure (pantry side)
    ("F", "x", 5.26, 3.82, 6.60, [(4.40, 5.20)]),       # siblings | hall
    ("F", "y", 6.60, 1.42, 5.26, []),                   # siblings | corridor
    ("F", "y", 7.62, 1.42, 6.76, [(2.55, 3.35), (5.20, 6.00)]),   # corridor | multiuse and protagonist (two independent doors)
    ("F", "x", 3.98, 7.62, 10.38, []),                  # multiuse | protagonist
    ("F", "x", 6.82, 6.48, 10.38, []),                  # stairwell wall
]
# pantry under the stair: low wall closing the space where the headroom drops (top just under tread 8's soffit) with a 0.70 x 1.70 m opening
# floor, axis, centre, u0, u1, top z, [(ua, ub)], hole height
PANTRY_WALL = ("G", "y", 7.62, 6.88, 7.78, 1.85, [(6.98, 7.68)], 1.70)

ROOMS = {
    "G": {
        "SALA_JANTAR_COZINHA": [(1.42, 3.82, 7.78, 7.32), (3.80, 7.32, 6.76, 8.32), (5.32, 8.32, 6.76, 9.48), (5.32, 9.48, 6.13, 10.38), (6.88, 7.32, 7.78, 7.56)],
        "PAIS": [(1.42, 7.44, 3.68, 10.38)],
        "BANHO": [(3.80, 8.38, 5.20, 10.38)],
        "ESCADA": [(6.13, 9.48, 7.78, 10.38), (6.88, 6.48, 7.78, 9.48)],
    },
    "F": {
        "HALL": [(5.32, 3.82, 7.78, 6.48), (5.32, 6.48, 6.76, 7.56)],
        "CORREDOR": [(1.42, 6.66, 5.32, 7.56)],
        "IRMAOS": [(1.42, 3.82, 5.20, 6.54)],
        "MULTIUSO": [(1.42, 7.68, 3.92, 10.38)],
        "JOGADOR": [(4.04, 7.68, 6.76, 10.38)],
        "ESCADA": [(6.88, 6.48, 7.78, 10.38)],
    },
}
OPEN_BOUNDARIES = {
    "G": {"abertura jantar/cozinha": (6.76, 7.32, 6.88, 7.62)},
    "F": {},
}

# every exterior opening: floor, axis, wall plane c, outward sign o, ua, ub, za, zb, kind, status
OPENINGS = [
    ("G", "y", 3.6, -1, 3.0, 3.9, 0.0, 2.25, "door", "existing"),
    ("G", "y", 3.6, -1, 4.5, 5.5, 1.0, 2.1, "win", "existing"),
    ("G", "y", 3.6, -1, 6.6, 7.0, 2.2, 2.55, "win", "existing (now over the kitchen run)"),
    ("F", "y", 3.6, -1, 2.5, 3.5, 3.9, 4.9, "win", "existing"),
    ("F", "y", 3.6, -1, 5.4, 6.5, 3.1, 5.2, "door", "existing"),
    ("F", "x", 8.0, +1, 5.1, 5.9, 3.1, 5.2, "door", "existing"),
    ("F", "x", 8.0, +1, 8.4, 9.4, 3.9, 4.9, "win", "existing"),
    ("G", "x", 8.0, +1, 4.1, 4.9, 1.1, 2.0, "win", "new v7: kitchen, east wall"),
    ("G", "x", 1.2, -1, 5.0, 6.0, 1.0, 2.1, "win", "living west"),
    ("G", "x", 1.2, -1, 8.6, 9.2, 1.2, 1.9, "win", "parents west"),
    ("F", "x", 1.2, -1, 4.8, 5.8, 3.9, 4.9, "win", "siblings west"),
    ("F", "x", 1.2, -1, 6.8, 7.4, 4.0, 4.7, "win", "new v7: corridor west end"),
    ("G", "y", 10.6, +1, 2.4, 3.0, 1.2, 1.9, "win", "parents back"),
    ("G", "y", 10.6, +1, 4.2, 4.8, 1.5, 2.1, "win", "new v7: bathroom back (high)"),
    ("F", "y", 10.6, +1, 2.3, 2.9, 4.0, 4.7, "win", "new v7: multiuse back"),
    ("F", "y", 10.6, +1, 5.0, 5.6, 4.0, 4.7, "win", "protagonist back"),
]

# internal L stair (unchanged from v6)
RISERS = 17
RISER = 3.1 / RISERS
TREAD = 0.25
STAIR_W = 0.90
LOWER = [((6.13 + TREAD * i, 9.48, 6.13 + TREAD * (i + 1), 10.38), (i + 1) * RISER) for i in range(3)]
LANDING = ((6.88, 9.48, 7.78, 10.38), 4 * RISER)
UPPER = [((6.88, 9.48 - TREAD * k, 7.78, 9.48 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]
STAIR_TOP_Y = 9.48 - TREAD * 12
VOID_F = (6.88, 6.48, 7.78, 10.38)

FURN = {
    "G": [
        ("TV", (1.50, 3.84, 2.60, 4.24)), ("sofa", (1.50, 6.40, 3.10, 7.26)), ("mesinha", (1.95, 4.95, 2.75, 5.40)),
        ("mesa", (4.80, 5.00, 5.65, 6.40)), ("cad", (4.35, 5.10, 4.78, 5.55)), ("cad", (4.35, 5.85, 4.78, 6.30)),
        ("cad", (5.67, 5.10, 6.10, 5.55)), ("cad", (5.67, 5.85, 6.10, 6.30)), ("cad", (5.00, 4.50, 5.45, 4.95)),
        ("geladeira", (7.18, 3.84, 7.78, 4.50)), ("fogao", (7.18, 4.50, 7.78, 5.10)), ("pia", (7.18, 5.10, 7.78, 6.00)),
        ("bancada", (6.05, 3.84, 7.18, 4.44)),
        ("cama casal", (1.42, 8.45, 2.82, 10.35)), ("guarda-roupa", (1.42, 7.44, 2.62, 7.99)),
        ("vaso", (3.82, 9.78, 4.40, 10.38)), ("chuveiro", (4.40, 9.58, 5.20, 10.38)), ("pia banh", (4.85, 8.44, 5.20, 8.94)),
        ("despensa (fechada)", (6.88, 7.56, 7.78, 9.48)),
    ],
    "F": [
        ("cama", (1.42, 3.95, 3.32, 4.85)), ("cama", (1.42, 5.50, 3.32, 6.40)), ("criado", (1.42, 4.95, 1.82, 5.40)),
        ("guarda-roupa", (4.10, 5.80, 5.20, 6.40)), ("bau", (4.50, 3.84, 5.10, 4.24)),
        ("mesa estudo", (1.42, 8.60, 2.02, 9.80)), ("cadeira", (2.10, 8.90, 2.60, 9.40)), ("armario", (3.40, 7.72, 3.92, 8.62)),
        ("cama", (4.04, 9.30, 5.94, 10.20)), ("guarda-roupa", (6.20, 9.30, 6.76, 10.20)), ("estante", (4.10, 7.74, 4.50, 8.64)),
    ],
}

BULBS = [("Living", (3.0, 5.2, 2.6)), ("Kitchen", (6.6, 5.0, 2.6)), ("Parents", (2.7, 8.9, 2.6)), ("Bath", (4.5, 9.3, 2.6)),
         ("Hall", (6.5, 4.9, 5.6)), ("Siblings", (3.3, 5.0, 5.6)), ("Protagonist", (5.4, 9.0, 5.6)), ("Multiuse", (2.6, 9.0, 5.6)),
         ("Corridor", (3.3, 7.1, 5.6))]
CAMERAS = [
    ("CAM_Home_Living", (1.7, 4.3, 1.6), (5.6, 6.6, 1.1), 16.0),
    ("CAM_Home_Kitchen", (4.2, 4.4, 1.6), (7.4, 6.2, 1.1), 16.0),
    ("CAM_Home_Hall", (5.6, 4.1, 4.7), (3.2, 7.1, 3.8), 16.0),
    ("CAM_Home_Multiuse", (3.6, 7.1, 4.7), (2.2, 9.6, 3.8), 16.0),
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]
CUT_CENTER = (4.6, 7.1)
