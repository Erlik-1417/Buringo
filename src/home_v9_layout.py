"""Player home layout v9 (8.00 x 8.00 m, same shell as v8): pure data for src/build_home_v9.py and tools/validate_home_v9.py.

User review of v8 (2026-11-18) -> v9 changes:
  * internal L stair moved 1.00 m north (lower flight against the back wall): the dead strip behind the stair is gone.
  * ground floor: everything south of y 8.58 is ONE open living / dining / kitchen room (no partition, no enclosure, no
    under-stair box in the room). One straight back line (y 8.64) holds: parents' room | bathroom | stair lobby | pantry.
    Bathroom = enclosed room with its own 0.80 m door in the back line (seen from the entrance); pantry = enclosed space under the upper flight
    with a 0.70 x 1.70 m doorway facing the kitchen.
  * first floor: one straight 1.20 m corridor (wall to wall, window at the west end) joins the stair top and the east hall
    (balcony + east door); protagonist (front-west), multiuse (back-west) and siblings (back-east) each open onto it.
  * defects fixed: liner hole without a real window (first-floor east extension) and the light leak at the wall/ceiling
    junctions (partitions now run into the slabs; concrete ring beam along the ceiling edge of every storey).
Local block coordinates (x east, y north = back). World = local + (22, 14). Walls 0.22, partitions 0.12, doors 0.80 x 2.10.
"""
OUTER = (0.0, 3.6, 8.0, 11.6)
WALL_T = 0.22
PART_T = 0.12
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}
SLAB_OVERLAP = 0.10          # partitions continue this far into the slab above (no coplanar wall-top / slab-bottom seam)
BEAM = (0.26, 0.10)          # ring beam under each slab along the inner wall faces: height, depth
SLAB_LIP = 0.15              # slab edge projects beyond the north (and roof east) wall faces: no light leak at the inner wall top
DOOR_H = 2.10
INNER = (0.22, 3.82, 7.78, 11.38)

# house 3 depth compression (unchanged from v8)
H3_Y0, H3_Y0N, H3_YBACK = 11.0, 12.16, 15.12
H3_K = (H3_YBACK - H3_Y0N) / (H3_YBACK - H3_Y0)


def h3_map(y):
    return H3_Y0N + (y - H3_Y0) * H3_K if y >= H3_Y0 else y


# floor, axis, centre, u0, u1, door holes [(ua, ub)]
PARTITIONS = [
    ("G", "y", 8.64, 0.22, 5.22, [(2.60, 3.40), (4.05, 4.85)]),   # back line: living | parents (door) and bathroom (door)
    ("G", "x", 3.76, 8.70, 11.38, []),                  # parents | bathroom
    ("G", "x", 5.16, 8.70, 11.38, []),                  # bathroom | stair lobby
    ("G", "x", 6.82, 8.58, 10.48, []),                  # pantry | stair lobby (side of the upper flight)
    ("F", "x", 5.30, 3.82, 6.42, []),                   # protagonist | east hall
    ("F", "y", 6.36, 0.22, 5.36, [(4.30, 5.10)]),       # protagonist | corridor (door)
    ("F", "y", 7.68, 0.22, 6.82, [(1.80, 2.60), (4.60, 5.40)]),   # corridor (1.20 m) | multiuse and siblings (doors)
    ("F", "x", 3.10, 7.74, 11.38, []),                  # multiuse | siblings
    ("F", "x", 6.82, 7.48, 11.38, []),                  # stairwell wall
]
# pantry front under the upper flight: wall up to the stair soffit with a 0.70 x 1.70 m doorway toward the kitchen
PANTRY_WALL = ("G", "y", 8.64, 6.88, 7.78, 1.85, [(6.98, 7.68)], 1.70)

ROOMS = {
    "G": {
        "SALA_JANTAR_COZINHA": [(0.22, 3.82, 7.78, 8.58)],   # one rectangle wall to wall; the top of the stair passes over its NE corner
        "HALL_ESCADA": [(5.22, 8.70, 6.76, 10.48), (5.22, 10.48, 6.13, 11.38)],
        "PAIS": [(0.22, 8.70, 3.70, 11.38)],
        "BANHO": [(3.82, 8.70, 5.10, 11.38)],
        "DESPENSA": [(6.88, 8.70, 7.78, 10.48)],
        "ESCADA": [(6.13, 10.48, 7.78, 11.38), (6.88, 7.48, 7.78, 10.48)],
    },
    "F": {
        "HALL": [(5.36, 3.82, 7.78, 6.42)],
        "CORREDOR": [(0.22, 6.42, 6.82, 7.62), (6.82, 6.42, 7.78, 7.48)],
        "JOGADOR": [(0.22, 3.82, 5.24, 6.30)],
        "MULTIUSO": [(0.22, 7.74, 3.04, 11.38)],
        "IRMAOS": [(3.16, 7.74, 6.76, 11.38)],
        "ESCADA": [(6.88, 7.48, 7.78, 11.38)],
    },
}
OPEN_SPACE = [0]
OLD = {"v7": {"PAIS": 6.6, "IRMAOS": 10.3, "MULTIUSO": 6.75, "JOGADOR": 7.3, "BANHO": 2.8, "SALA": 27.8, "CORREDOR_W": 0.90},
       "v8": {"PAIS": 8.52, "IRMAOS": 15.23, "MULTIUSO": 12.15, "JOGADOR": 13.27, "BANHO": 3.29, "SALA": 33.84, "CORREDOR_W": 0.84}}

# every exterior opening: floor, axis, wall plane c, outward sign o, ua, ub, za, zb, kind, status
OPENINGS = [
    ("G", "y", 3.6, -1, 3.0, 3.9, 0.0, 2.25, "door", "existing front door"),
    ("G", "y", 3.6, -1, 4.5, 5.5, 1.0, 2.1, "win", "existing (dining)"),
    ("G", "y", 3.6, -1, 6.6, 7.0, 2.2, 2.55, "win", "existing (kitchen)"),
    ("G", "y", 3.6, -1, 0.6, 1.8, 1.0, 2.1, "win", "living room front"),
    ("F", "y", 3.6, -1, 2.5, 3.5, 3.9, 4.9, "win", "existing (protagonist)"),
    ("F", "y", 3.6, -1, 5.4, 6.5, 3.1, 5.2, "door", "existing balcony door (hall)"),
    ("F", "y", 3.6, -1, 0.7, 1.6, 3.9, 4.9, "win", "protagonist front"),
    ("F", "x", 8.0, +1, 5.1, 5.9, 3.1, 5.2, "door", "existing east door (hall)"),
    ("F", "x", 8.0, +1, 8.4, 9.4, 3.9, 4.9, "win", "existing (stairwell)"),
    ("G", "x", 8.0, +1, 4.1, 4.9, 1.1, 2.0, "win", "kitchen east"),
    ("G", "x", 0.0, -1, 5.0, 6.2, 1.0, 2.1, "win", "living west"),
    ("G", "x", 0.0, -1, 9.6, 10.4, 1.2, 1.9, "win", "parents west"),
    ("F", "x", 0.0, -1, 4.6, 5.6, 3.9, 4.9, "win", "protagonist west"),
    ("F", "x", 0.0, -1, 6.6, 7.3, 4.0, 4.7, "win", "corridor west end"),
    ("F", "x", 0.0, -1, 9.0, 10.0, 3.9, 4.9, "win", "multiuse west"),
    ("G", "y", 11.6, +1, 1.4, 2.2, 1.2, 1.9, "win", "parents back"),
    ("G", "y", 11.6, +1, 4.15, 4.75, 1.5, 2.1, "win", "bathroom back (high)"),
    ("G", "y", 11.6, +1, 5.40, 5.95, 1.5, 2.1, "win", "stair lobby back (high)"),
    ("F", "y", 11.6, +1, 1.4, 2.2, 4.0, 4.7, "win", "multiuse back"),
    ("F", "y", 11.6, +1, 4.4, 5.4, 3.9, 4.9, "win", "siblings back"),
]

# internal L stair: same as v6-v8, moved 1.00 m north (lower flight against the back wall)
STAIR_DY = 1.00
RISERS = 17
RISER = 3.1 / RISERS
TREAD = 0.25
STAIR_W = 0.90
Y_LAND0 = 9.48 + STAIR_DY        # 10.48: landing / lower flight south edge
LOWER = [((6.13 + TREAD * i, Y_LAND0, 6.13 + TREAD * (i + 1), Y_LAND0 + 0.90), (i + 1) * RISER) for i in range(3)]
LANDING = ((6.88, Y_LAND0, 7.78, Y_LAND0 + 0.90), 4 * RISER)
UPPER = [((6.88, Y_LAND0 - TREAD * k, 7.78, Y_LAND0 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]
STAIR_TOP_Y = Y_LAND0 - TREAD * 12   # 7.48
VOID_F = (6.88, STAIR_TOP_Y, 7.78, INNER[3])

# functional fit test (placeholder footprints, NOT built)
FURN = {
    "G": [
        ("SALA_JANTAR_COZINHA", "sofa 3 lugares", (0.26, 7.62, 2.46, 8.52)), ("SALA_JANTAR_COZINHA", "poltrona", (2.60, 6.60, 3.30, 7.30)),
        ("SALA_JANTAR_COZINHA", "rack TV", (0.26, 4.60, 0.71, 6.40)),
        ("SALA_JANTAR_COZINHA", "mesa 5 lugares 1.60x0.90", (3.90, 6.40, 5.50, 7.30)),
        ("SALA_JANTAR_COZINHA", "cadeira", (4.10, 5.85, 4.55, 6.30)), ("SALA_JANTAR_COZINHA", "cadeira", (4.85, 5.85, 5.30, 6.30)),
        ("SALA_JANTAR_COZINHA", "cadeira", (4.10, 7.40, 4.55, 7.85)), ("SALA_JANTAR_COZINHA", "cadeira", (4.85, 7.40, 5.30, 7.85)),
        ("SALA_JANTAR_COZINHA", "cadeira", (5.60, 6.62, 6.05, 7.07)),
        ("SALA_JANTAR_COZINHA", "bancada fogao+pia", (7.18, 3.86, 7.74, 6.40)), ("SALA_JANTAR_COZINHA", "geladeira", (7.12, 7.52, 7.74, 8.10)),
        ("SALA_JANTAR_COZINHA", "balcao americano", (5.70, 4.90, 6.25, 6.20)),
        ("PAIS", "cama casal 1.40x1.90", (0.26, 9.40, 1.66, 11.34)), ("PAIS", "guarda-roupa", (2.96, 9.70, 3.66, 11.34)),
        ("PAIS", "criado-mudo", (1.70, 10.90, 2.10, 11.34)),
        ("BANHO", "pia", (3.86, 9.60, 4.30, 10.06)), ("BANHO", "vaso", (4.52, 9.70, 5.06, 10.30)), ("BANHO", "chuveiro", (3.86, 10.50, 5.06, 11.34)),
        ("DESPENSA", "prateleiras", (7.30, 8.76, 7.74, 9.70)),
    ],
    "F": [
        ("JOGADOR", "cama 0.90x1.90", (0.26, 3.86, 2.16, 4.76)), ("JOGADOR", "guarda-roupa", (0.26, 5.66, 1.40, 6.26)),
        ("JOGADOR", "escrivaninha", (4.10, 3.86, 5.20, 4.46)),
        ("MULTIUSO", "mesa", (0.26, 9.00, 0.86, 10.20)), ("MULTIUSO", "cadeira", (0.90, 9.35, 1.40, 9.85)),
        ("MULTIUSO", "armario", (2.38, 10.70, 3.00, 11.34)), ("MULTIUSO", "sofa-cama", (0.26, 10.70, 2.26, 11.34)),
        ("IRMAOS", "cama 0.90x1.90", (3.20, 9.44, 4.10, 11.34)), ("IRMAOS", "cama 0.90x1.90", (5.80, 9.44, 6.70, 11.34)),
        ("IRMAOS", "guarda-roupa", (3.20, 7.80, 4.30, 8.40)), ("IRMAOS", "escrivaninha", (6.10, 7.80, 6.70, 9.00)),
    ],
}

BULBS = [("Living", (1.8, 6.0, 2.55)), ("Dining", (4.7, 7.0, 2.55)), ("Kitchen", (6.9, 5.2, 2.55)), ("Parents", (1.8, 10.0, 2.55)),
         ("Bath", (4.45, 10.0, 2.55)), ("Lobby", (5.9, 9.6, 2.55)), ("Hall", (6.5, 5.1, 5.55)), ("Corridor", (3.5, 6.95, 5.55)),
         ("Protagonist", (2.6, 5.1, 5.55)), ("Multiuse", (1.6, 9.5, 5.55)), ("Siblings", (4.9, 9.5, 5.55))]
CAMERAS = [
    ("CAM_Home_Entrance", (3.45, 3.88, 1.62), (3.6, 8.2, 1.20), 11.0),          # in the front door, looking into the living room
    ("CAM_Home_BathPantry", (4.4, 6.2, 1.55), (5.8, 9.4, 1.05), 12.0),         # living room -> back line: bathroom door, stair lobby, pantry door
    ("CAM_Home_Corridor", (7.2, 7.0, 4.65), (0.6, 6.95, 4.10), 14.0),          # stair top looking down the upstairs corridor
    ("CAM_Home_UpperRoom", (5.6, 7.90, 4.70), (3.4, 11.2, 5.60), 13.0),        # siblings' room: wall / ceiling junctions
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]
CUT_CENTER = (4.0, 7.6)
CUT_SCALE = 8.8
