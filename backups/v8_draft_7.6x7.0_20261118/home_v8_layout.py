"""Player home layout v8: pure data shared by the Blender builder (src/build_home_v8.py) and the 3D validator (tools/validate_home_v8.py).

User rejection of v7 (2026-11-18): rooms too small, ground floor must read as ONE large living room, upstairs storage removed.
v8 = v7 shell enlarged 0.80 m to the WEST (outer 6.80 x 7.00 -> 7.60 x 7.00 m). North (0.9 m back passage to house 3), east (exterior
stair + house 2) and south (street) are blocked; the stage-1 block has a 1.2 m strip west of v7, now 0.4 m.
  ground floor - front door opens straight into one open living + dining + kitchen room spanning the full 7.16 m interior width;
                 parents' room 8.2 m2 (back-west), bathroom 2.8 m2, stair lobby, pantry under the stair. No partition in front of the entrance.
  first floor  - siblings 12.1 m2 (+1.7 m2 wardrobe alcove), multiuse 8.3 m2, protagonist 8.7 m2, each with its own door on the hall/corridor.
Local block coordinates (x east, y north = back). Walls 0.22, partitions 0.12, interior doors 0.80 x 2.10.
"""
OUTER = (0.4, 3.6, 8.0, 10.6)
WALL_T = 0.22
PART_T = 0.12
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}
DOOR_H = 2.10
INNER = (0.62, 3.82, 7.78, 10.38)

# floor, axis, centre, u0, u1, door holes [(ua, ub)]   (axis "y": partition on the plane y = centre, u along x)
PARTITIONS = [
    ("G", "y", 7.56, 0.62, 3.70, [(2.60, 3.40)]),      # living | parents (door straight from the living room)
    ("G", "x", 3.64, 7.62, 10.38, []),                  # parents | bathroom
    ("G", "y", 8.32, 3.70, 5.22, [(3.86, 4.66)]),       # bathroom south wall + door from the dining nook
    ("G", "x", 5.16, 8.38, 10.38, []),                  # bathroom | stair lobby
    ("G", "x", 6.82, 7.62, 9.48, []),                   # stair enclosure (pantry side)
    ("F", "x", 5.24, 3.82, 6.60, [(4.50, 5.30)]),       # siblings | hall
    ("F", "y", 6.54, 2.34, 5.18, []),                   # siblings | corridor
    ("F", "x", 2.40, 6.60, 7.44, []),                   # siblings' wardrobe alcove | corridor west end
    ("F", "y", 7.50, 0.62, 6.82, [(2.60, 3.40), (4.70, 5.50)]),   # corridor | multiuse and protagonist (two independent doors)
    ("F", "x", 3.62, 7.56, 10.38, []),                  # multiuse | protagonist
    ("F", "x", 6.82, 6.48, 10.38, []),                  # stairwell wall
]
# pantry under the stair (unchanged from v7): low wall with a 0.70 x 1.70 m opening
PANTRY_WALL = ("G", "y", 7.62, 6.88, 7.78, 1.85, [(6.98, 7.68)], 1.70)

ROOMS = {
    "G": {
        "SALA_JANTAR_COZINHA": [(0.62, 3.82, 7.78, 7.50), (3.70, 7.50, 6.76, 8.26), (5.22, 8.26, 6.76, 9.48), (5.22, 9.48, 6.13, 10.38)],
        "PAIS": [(0.62, 7.62, 3.58, 10.38)],
        "BANHO": [(3.70, 8.38, 5.10, 10.38)],
        "ESCADA": [(6.13, 9.48, 7.78, 10.38), (6.88, 6.48, 7.78, 9.48)],
    },
    "F": {
        "HALL": [(5.30, 3.82, 7.78, 6.48)],
        "CORREDOR": [(2.46, 6.60, 6.76, 7.44)],
        "IRMAOS": [(0.62, 3.82, 5.18, 6.48), (0.62, 6.48, 2.34, 7.44)],
        "MULTIUSO": [(0.62, 7.56, 3.56, 10.38)],
        "JOGADOR": [(3.68, 7.56, 6.76, 10.38)],
        "ESCADA": [(6.88, 6.48, 7.78, 10.38)],
    },
}
# rooms that must NOT be reachable only through another room: each lists the circulation space its door opens onto
ACCESS = {"PAIS": "SALA_JANTAR_COZINHA", "BANHO": "SALA_JANTAR_COZINHA", "IRMAOS": "HALL", "MULTIUSO": "CORREDOR", "JOGADOR": "CORREDOR"}
OLD_V7 = {"outer": (1.2, 3.6, 8.0, 10.6), "PAIS": 6.6, "IRMAOS": 10.3, "MULTIUSO": 6.75, "JOGADOR": 7.3, "SALA_JANTAR_COZINHA": 27.8}

# every exterior opening: floor, axis, wall plane c, outward sign o, ua, ub, za, zb, kind, status
OPENINGS = [
    ("G", "y", 3.6, -1, 3.0, 3.9, 0.0, 2.25, "door", "existing front door"),
    ("G", "y", 3.6, -1, 4.5, 5.5, 1.0, 2.1, "win", "existing (dining)"),
    ("G", "y", 3.6, -1, 6.6, 7.0, 2.2, 2.55, "win", "existing (over the kitchen run)"),
    ("G", "y", 3.6, -1, 1.0, 2.0, 1.0, 2.1, "win", "new v8: living room front (extension strip)"),
    ("F", "y", 3.6, -1, 2.5, 3.5, 3.9, 4.9, "win", "existing (siblings)"),
    ("F", "y", 3.6, -1, 5.4, 6.5, 3.1, 5.2, "door", "existing balcony door (hall)"),
    ("F", "y", 3.6, -1, 0.9, 1.7, 3.9, 4.9, "win", "new v8: siblings front (extension strip)"),
    ("F", "x", 8.0, +1, 5.1, 5.9, 3.1, 5.2, "door", "existing east door (hall)"),
    ("F", "x", 8.0, +1, 8.4, 9.4, 3.9, 4.9, "win", "existing (stairwell)"),
    ("G", "x", 8.0, +1, 4.1, 4.9, 1.1, 2.0, "win", "kitchen, east wall (v7)"),
    ("G", "x", 0.4, -1, 4.7, 5.9, 1.0, 2.1, "win", "living west"),
    ("G", "x", 0.4, -1, 8.6, 9.4, 1.2, 1.9, "win", "parents west"),
    ("F", "x", 0.4, -1, 4.6, 5.6, 3.9, 4.9, "win", "siblings west"),
    ("F", "x", 0.4, -1, 8.4, 9.4, 3.9, 4.9, "win", "multiuse west"),
    ("G", "y", 10.6, +1, 1.7, 2.3, 1.2, 1.9, "win", "parents back"),
    ("G", "y", 10.6, +1, 4.1, 4.7, 1.5, 2.1, "win", "bathroom back (high)"),
    ("F", "y", 10.6, +1, 1.6, 2.4, 4.0, 4.7, "win", "multiuse back"),
    ("F", "y", 10.6, +1, 4.8, 5.6, 4.0, 4.7, "win", "protagonist back"),
]

# internal L stair (unchanged since v6)
RISERS = 17
RISER = 3.1 / RISERS
TREAD = 0.25
STAIR_W = 0.90
LOWER = [((6.13 + TREAD * i, 9.48, 6.13 + TREAD * (i + 1), 10.38), (i + 1) * RISER) for i in range(3)]
LANDING = ((6.88, 9.48, 7.78, 10.38), 4 * RISER)
UPPER = [((6.88, 9.48 - TREAD * k, 7.78, 9.48 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]
STAIR_TOP_Y = 9.48 - TREAD * 12
VOID_F = (6.88, 6.48, 7.78, 10.38)

# functional fit test (placeholder footprints only, not built): every item must lie inside its room, items must not overlap
FURN = {
    "G": [
        ("PAIS", "cama casal 1.40x1.90", (0.66, 8.44, 2.06, 10.34)), ("PAIS", "guarda-roupa", (2.90, 8.40, 3.54, 10.00)),
        ("SALA_JANTAR_COZINHA", "sofa", (0.70, 6.50, 2.60, 7.40)), ("SALA_JANTAR_COZINHA", "TV", (0.70, 3.90, 1.90, 4.30)),
        ("SALA_JANTAR_COZINHA", "mesa 4 lugares", (4.40, 5.10, 5.60, 6.30)),
        ("SALA_JANTAR_COZINHA", "geladeira", (7.12, 5.90, 7.74, 6.45)), ("SALA_JANTAR_COZINHA", "fogao+pia", (7.18, 3.86, 7.74, 5.80)),
        ("BANHO", "vaso", (3.74, 9.76, 4.30, 10.34)), ("BANHO", "chuveiro", (4.30, 9.50, 5.06, 10.34)),
    ],
    "F": [
        ("IRMAOS", "cama 0.90x1.90", (0.66, 3.86, 2.56, 4.76)), ("IRMAOS", "cama 0.90x1.90", (0.66, 5.54, 2.56, 6.44)),
        ("IRMAOS", "guarda-roupa (alcova)", (0.66, 6.84, 2.30, 7.40)), ("IRMAOS", "escrivaninha", (4.10, 3.86, 5.14, 4.46)),
        ("MULTIUSO", "mesa", (0.66, 8.30, 1.26, 9.50)), ("MULTIUSO", "cadeira", (1.30, 8.65, 1.80, 9.15)),
        ("MULTIUSO", "armario", (2.90, 9.60, 3.52, 10.34)), ("MULTIUSO", "sofa-cama", (0.66, 9.80, 2.46, 10.34)),
        ("JOGADOR", "cama 0.90x1.90", (4.80, 9.44, 6.70, 10.34)), ("JOGADOR", "guarda-roupa", (3.72, 9.70, 4.62, 10.34)),
        ("JOGADOR", "escrivaninha", (6.12, 7.62, 6.72, 8.82)),
    ],
}

BULBS = [("Living", (2.0, 5.6, 2.6)), ("Dining", (4.9, 5.8, 2.6)), ("Kitchen", (6.9, 5.0, 2.6)), ("Parents", (2.1, 9.0, 2.6)),
         ("Bath", (4.4, 9.4, 2.6)), ("Lobby", (5.7, 9.0, 2.6)), ("Hall", (6.5, 5.1, 5.6)), ("Siblings", (2.9, 5.1, 5.6)),
         ("Multiuse", (2.1, 9.0, 5.6)), ("Protagonist", (5.2, 9.0, 5.6)), ("Corridor", (4.0, 7.0, 5.6))]
CAMERAS = [
    ("CAM_Home_Entrance", (3.45, 3.88, 1.62), (3.9, 7.4, 1.20), 11.0),   # standing in the front door, looking into the room (full width visible)
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]
CUT_CENTER = (4.2, 7.1)
CUT_SCALE = 8.4
