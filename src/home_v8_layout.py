"""Player home layout v8 (8.00 x 8.00 m): pure data shared by src/build_home_v8.py and tools/validate_home_v8.py.

User brief 2026-11-18 (second v8 brief, the 7.60 x 7.00 draft is in backups/v8_draft_7.6x7.0_20261118/):
  * footprint ~8 x 8 m: west wall x 1.20 (v7) -> 0.00 (block edge), back wall y 10.60 -> 11.60. Front facade, front door, balcony,
    east door and exterior stair keep their positions. House 3 (behind) is compressed in depth so the back passage stays ~0.9 m.
  * ground floor: ONE open living + dining + American kitchen space (no partition between entrance, living, dining, kitchen);
    enclosed only: parents' room, bathroom, under-stair pantry; plus a small service nook (laundry) behind the stair.
  * first floor: siblings, multiuse, protagonist - each with its own door on the hall / corridor; no door between rooms.
Local block coordinates (x east, y north = back). World = local + (22, 14). Walls 0.22, partitions 0.12, interior doors 0.80 x 2.10.
"""
OUTER = (0.0, 3.6, 8.0, 11.6)
WALL_T = 0.22
PART_T = 0.12
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}
DOOR_H = 2.10
INNER = (0.22, 3.82, 7.78, 11.38)

# house 3 depth compression: y' = H3_Y0N + (y - H3_Y0) * H3_K for y >= H3_Y0 (its back edge 15.12 stays put)
H3_Y0, H3_Y0N, H3_YBACK = 11.0, 12.16, 15.12
H3_K = (H3_YBACK - H3_Y0N) / (H3_YBACK - H3_Y0)


def h3_map(y):
    return H3_Y0N + (y - H3_Y0) * H3_K if y >= H3_Y0 else y


# floor, axis, centre, u0, u1, door holes [(ua, ub)]   (axis "y": partition on the plane y = centre, u along x)
PARTITIONS = [
    ("G", "y", 8.64, 0.22, 3.52, [(2.45, 3.25)]),      # living | parents (door straight from the living room)
    ("G", "x", 3.46, 8.70, 11.38, []),                  # parents | bathroom
    ("G", "y", 9.24, 3.52, 5.22, [(3.75, 4.55)]),       # bathroom south wall + door
    ("G", "x", 5.16, 9.30, 11.38, []),                  # bathroom | stair lobby
    ("G", "x", 6.82, 7.62, 9.48, []),                   # under-stair pantry enclosure
    ("G", "y", 10.44, 6.13, 7.78, []),                  # wall behind the lower flight / landing (service nook behind it)
    ("F", "x", 5.24, 3.82, 6.60, [(4.50, 5.30)]),       # siblings | hall
    ("F", "y", 6.54, 2.34, 5.18, []),                   # siblings | corridor
    ("F", "x", 2.40, 6.60, 7.44, []),                   # siblings' wardrobe alcove | corridor west end
    ("F", "y", 7.50, 0.22, 6.82, [(2.60, 3.40), (4.80, 5.60)]),   # corridor | multiuse and protagonist (independent doors)
    ("F", "x", 3.46, 7.56, 11.38, []),                  # multiuse | protagonist
    ("F", "x", 6.82, 6.48, 10.50, []),                  # stairwell wall
    ("F", "y", 10.44, 6.82, 7.78, []),                  # stairwell north wall (protagonist's nook behind it)
]
PANTRY_WALL = ("G", "y", 7.62, 6.88, 7.78, 1.85, [(6.98, 7.68)], 1.70)

ROOMS = {
    "G": {
        # [0] + [1] = the full-height open living / dining / kitchen space; [2..] = nook in front of the bathroom and the stair lobby
        "SALA_JANTAR_COZINHA": [(0.22, 3.82, 6.76, 8.58), (6.76, 3.82, 7.78, 6.48),
                                (3.52, 8.58, 6.76, 9.18), (5.22, 9.18, 6.76, 9.48), (5.22, 9.48, 6.13, 11.38)],
        "PAIS": [(0.22, 8.70, 3.40, 11.38)],
        "BANHO": [(3.52, 9.30, 5.10, 11.38)],
        "SERVICO": [(6.13, 10.50, 7.78, 11.38)],
        "ESCADA": [(6.13, 9.48, 7.78, 10.38), (6.88, 6.48, 7.78, 9.48)],
    },
    "F": {
        "HALL": [(5.30, 3.82, 7.78, 6.48)],
        "CORREDOR": [(2.46, 6.60, 6.76, 7.44)],
        "IRMAOS": [(0.22, 3.82, 5.18, 6.48), (0.22, 6.48, 2.34, 7.44)],
        "MULTIUSO": [(0.22, 7.56, 3.40, 11.38)],
        "JOGADOR": [(3.52, 7.56, 6.76, 11.38), (6.76, 10.50, 7.78, 11.38)],
        "ESCADA": [(6.88, 6.48, 7.78, 10.38)],
    },
}
OPEN_SPACE = [0, 1]   # indices of the full-height living/dining/kitchen rectangles in ROOMS["G"]["SALA_JANTAR_COZINHA"]
OLD_V7 = {"outer": (1.2, 3.6, 8.0, 10.6), "PAIS": 6.6, "IRMAOS": 10.3, "MULTIUSO": 6.75, "JOGADOR": 7.3, "SALA_JANTAR_COZINHA": 27.8, "BANHO": 2.8}

# every exterior opening: floor, axis, wall plane c, outward sign o, ua, ub, za, zb, kind, status
OPENINGS = [
    ("G", "y", 3.6, -1, 3.0, 3.9, 0.0, 2.25, "door", "existing front door"),
    ("G", "y", 3.6, -1, 4.5, 5.5, 1.0, 2.1, "win", "existing (dining)"),
    ("G", "y", 3.6, -1, 6.6, 7.0, 2.2, 2.55, "win", "existing (kitchen)"),
    ("G", "y", 3.6, -1, 0.6, 1.8, 1.0, 2.1, "win", "new: living room front"),
    ("F", "y", 3.6, -1, 2.5, 3.5, 3.9, 4.9, "win", "existing (siblings)"),
    ("F", "y", 3.6, -1, 5.4, 6.5, 3.1, 5.2, "door", "existing balcony door (hall)"),
    ("F", "y", 3.6, -1, 0.7, 1.6, 3.9, 4.9, "win", "new: siblings front"),
    ("F", "x", 8.0, +1, 5.1, 5.9, 3.1, 5.2, "door", "existing east door (hall)"),
    ("F", "x", 8.0, +1, 8.4, 9.4, 3.9, 4.9, "win", "existing (stairwell)"),
    ("F", "x", 8.0, +1, 10.7, 11.2, 4.0, 4.7, "win", "new: protagonist nook east"),
    ("G", "x", 8.0, +1, 4.1, 4.9, 1.1, 2.0, "win", "kitchen east"),
    ("G", "x", 0.0, -1, 5.0, 6.2, 1.0, 2.1, "win", "living west"),
    ("G", "x", 0.0, -1, 9.6, 10.4, 1.2, 1.9, "win", "parents west"),
    ("F", "x", 0.0, -1, 4.6, 5.6, 3.9, 4.9, "win", "siblings west"),
    ("F", "x", 0.0, -1, 9.0, 10.0, 3.9, 4.9, "win", "multiuse west"),
    ("G", "y", 11.6, +1, 1.4, 2.2, 1.2, 1.9, "win", "parents back"),
    ("G", "y", 11.6, +1, 4.0, 4.6, 1.5, 2.1, "win", "bathroom back (high)"),
    ("G", "y", 11.6, +1, 6.6, 7.2, 1.5, 2.1, "win", "service nook back (high)"),
    ("F", "y", 11.6, +1, 1.4, 2.2, 4.0, 4.7, "win", "multiuse back"),
    ("F", "y", 11.6, +1, 4.7, 5.6, 3.9, 4.9, "win", "protagonist back"),
]

# internal L stair (unchanged since v6, same absolute position)
RISERS = 17
RISER = 3.1 / RISERS
TREAD = 0.25
STAIR_W = 0.90
LOWER = [((6.13 + TREAD * i, 9.48, 6.13 + TREAD * (i + 1), 10.38), (i + 1) * RISER) for i in range(3)]
LANDING = ((6.88, 9.48, 7.78, 10.38), 4 * RISER)
UPPER = [((6.88, 9.48 - TREAD * k, 7.78, 9.48 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]
STAIR_TOP_Y = 9.48 - TREAD * 12
VOID_F = (6.88, 6.48, 7.78, 10.38)

# functional fit test (placeholder footprints, NOT built): inside its room, clear of walls/stair, no overlaps
FURN = {
    "G": [
        ("SALA_JANTAR_COZINHA", "sofa 3 lugares", (0.26, 7.62, 2.46, 8.52)), ("SALA_JANTAR_COZINHA", "poltrona", (2.60, 6.60, 3.30, 7.30)),
        ("SALA_JANTAR_COZINHA", "rack TV", (0.26, 4.60, 0.71, 6.40)),
        ("SALA_JANTAR_COZINHA", "mesa 5 lugares 1.60x0.90", (3.90, 6.60, 5.50, 7.50)),
        ("SALA_JANTAR_COZINHA", "cadeira", (4.10, 6.05, 4.55, 6.50)), ("SALA_JANTAR_COZINHA", "cadeira", (4.85, 6.05, 5.30, 6.50)),
        ("SALA_JANTAR_COZINHA", "cadeira", (4.10, 7.60, 4.55, 8.05)), ("SALA_JANTAR_COZINHA", "cadeira", (4.85, 7.60, 5.30, 8.05)),
        ("SALA_JANTAR_COZINHA", "cadeira", (5.60, 6.82, 6.05, 7.27)),
        ("SALA_JANTAR_COZINHA", "bancada fogao+pia", (7.18, 3.86, 7.74, 6.40)), ("SALA_JANTAR_COZINHA", "geladeira", (6.20, 3.86, 6.84, 4.50)),
        ("SALA_JANTAR_COZINHA", "balcao americano", (5.70, 4.90, 6.25, 6.20)),
        ("PAIS", "cama casal 1.40x1.90", (0.26, 9.40, 1.66, 11.34)), ("PAIS", "guarda-roupa", (2.70, 9.80, 3.36, 11.34)),
        ("PAIS", "criado-mudo", (1.70, 10.90, 2.10, 11.34)),
        ("BANHO", "vaso", (3.56, 10.76, 4.10, 11.34)), ("BANHO", "chuveiro", (4.25, 10.40, 5.06, 11.34)), ("BANHO", "pia", (4.66, 9.34, 5.06, 9.80)),
        ("SERVICO", "tanque", (6.20, 10.80, 6.80, 11.34)), ("SERVICO", "maquina de lavar", (6.90, 10.76, 7.50, 11.34)),
    ],
    "F": [
        ("IRMAOS", "cama 0.90x1.90", (0.26, 3.86, 2.16, 4.76)), ("IRMAOS", "cama 0.90x1.90", (0.26, 5.54, 2.16, 6.44)),
        ("IRMAOS", "guarda-roupa (alcova)", (0.26, 6.84, 2.30, 7.40)), ("IRMAOS", "escrivaninha", (4.10, 3.86, 5.14, 4.46)),
        ("MULTIUSO", "mesa", (0.26, 9.00, 0.86, 10.20)), ("MULTIUSO", "cadeira", (0.90, 9.35, 1.40, 9.85)),
        ("MULTIUSO", "armario", (2.70, 10.70, 3.36, 11.34)), ("MULTIUSO", "sofa-cama", (0.26, 10.70, 2.26, 11.34)),
        ("JOGADOR", "cama 0.90x1.90", (4.30, 10.44, 6.20, 11.34)), ("JOGADOR", "guarda-roupa", (3.56, 10.60, 4.20, 11.34)),
        ("JOGADOR", "escrivaninha", (6.10, 7.62, 6.70, 8.82)), ("JOGADOR", "estante", (3.56, 7.62, 3.96, 8.52)),
    ],
}

BULBS = [("Living", (1.8, 6.0, 2.6)), ("Dining", (4.7, 7.0, 2.6)), ("Kitchen", (6.9, 5.2, 2.6)), ("Parents", (1.8, 10.0, 2.6)),
         ("Bath", (4.3, 10.3, 2.6)), ("Lobby", (5.7, 10.0, 2.6)), ("Service", (6.9, 10.9, 2.6)), ("Hall", (6.5, 5.1, 5.6)),
         ("Siblings", (2.6, 5.1, 5.6)), ("Multiuse", (1.8, 9.5, 5.6)), ("Protagonist", (5.1, 9.5, 5.6)), ("Corridor", (4.0, 7.0, 5.6))]
CAMERAS = [
    ("CAM_Home_Entrance", (3.45, 3.88, 1.62), (3.6, 8.2, 1.20), 11.0),   # standing in the front door, looking into the open room
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]
CUT_CENTER = (4.0, 7.6)
CUT_SCALE = 8.8
