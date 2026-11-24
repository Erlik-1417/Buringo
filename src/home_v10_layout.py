"""Player home layout v10 (7.40 x 7.40 m; v10.1 2026-11-18: pantry front wall moved flush with the bathroom wall, x 6.46): pure data for src/build_home_v10.py and tools/validate_home_v10.py.

User review of v9 (2026-11-18) -> v10:
  * footprint 8.00 x 8.00 -> 7.40 x 7.40 m: west wall x 0.00 -> 0.60, back wall y 11.60 -> 11.00. Front facade, front door,
    balcony, east wall, east door and exterior stair unchanged. House 3 is compressed less than in v8/v9 (back passage ~0.9 m).
  * stair: SAME configuration and direction as v9 (recorded from the v9 mesh): first step at the west end of the lower flight
    along the back wall, lower flight rising east (3 risers) to the north-east landing, upper flight rising SOUTH along the east
    wall to the first floor. Whole stair moved 0.60 m south with the back wall; the stair window next to the first steps stays.
  * ground floor: NO bedroom. One open living / dining / American kitchen space (kitchen run on the back wall). Right-hand
    (east) service wall from back to front: stair | pantry UNDER the upper flight (own 0.64 m door from the living room) |
    bathroom beyond the pantry toward the front, entirely outside the stair's overhead volume, full ceiling height.
  * first floor: v9 arrangement kept (straight corridor wall to wall, east hall with balcony + east door, protagonist front-west,
    multiuse back-west, siblings back-east), proportions adapted.
Local block coordinates (x east, y north = back). World = local + (22, 14). Walls 0.22, partitions 0.12, doors 0.80 x 2.10.
"""
OUTER = (0.6, 3.6, 8.0, 11.0)
WALL_T = 0.22
PART_T = 0.12
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}
SLAB_OVERLAP = 0.10          # partitions continue this far into the slab above
BEAM = (0.26, 0.10)          # ring beam under each slab along the inner wall faces: height, depth
SLAB_LIP = 0.15              # slab edge projects beyond the north (and roof east) wall faces
DOOR_H = 2.10
INNER = (0.82, 3.82, 7.78, 10.78)

# house 3 depth compression (less than v8/v9: the hero's back wall is 0.6 m further south)
H3_Y0, H3_Y0N, H3_YBACK = 11.0, 11.50, 15.12
H3_K = (H3_YBACK - H3_Y0N) / (H3_YBACK - H3_Y0)


def h3_map(y):
    return H3_Y0N + (y - H3_Y0) * H3_K if y >= H3_Y0 else y


# internal L stair: v9 configuration and direction, moved 0.60 m south (lower flight against the new back wall)
RISERS = 17
RISER = 3.1 / RISERS
TREAD = 0.25
STAIR_W = 0.90
Y_LAND0 = INNER[3] - 0.90        # 9.88: landing / lower flight south edge
LOWER = [((6.13 + TREAD * i, Y_LAND0, 6.13 + TREAD * (i + 1), Y_LAND0 + 0.90), (i + 1) * RISER) for i in range(3)]
LANDING = ((6.88, Y_LAND0, 7.78, Y_LAND0 + 0.90), 4 * RISER)
UPPER = [((6.88, Y_LAND0 - TREAD * k, 7.78, Y_LAND0 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]
STAIR_TOP_Y = Y_LAND0 - TREAD * 12   # 6.88: the upper flight reaches the first floor here (heading south)
VOID_F = (6.88, STAIR_TOP_Y, 7.78, INNER[3])
STAIR_DIRECTION = {"first_step_x": 6.13, "lower_flight": "+x along the back wall", "landing": "north-east corner", "upper_flight": "-y along the east wall"}

# floor, axis, centre, u0, u1, door holes [(ua, ub)]
PARTITIONS = [
    ("G", "x", 6.46, 3.82, 9.88, [(5.20, 6.00), (6.98, 7.62)]),   # one straight service wall: bathroom door + 0.64 m pantry door (v10.1: pantry front flush with the bathroom)
    ("G", "y", 6.82, 6.40, 7.78, []),                  # bathroom | pantry (exactly where the upper flight ends: nothing above the bathroom)
    ("G", "y", 9.82, 6.52, 6.88, []),                  # pantry north end beside the lower flight (v10.1)
    ("F", "x", 5.30, 3.82, 6.24, []),                  # protagonist | east hall
    ("F", "y", 6.18, 0.82, 5.36, [(4.30, 5.10)]),      # protagonist | corridor (door)
    ("F", "y", 7.44, 0.82, 6.82, [(1.80, 2.60), (4.80, 5.60)]),   # corridor (1.14 m) | multiuse and siblings (doors)
    ("F", "x", 3.30, 7.50, 10.78, []),                 # multiuse | siblings
    ("F", "x", 6.82, STAIR_TOP_Y, 10.78, []),          # stairwell wall
]
PANTRY_WALL = None   # v9 low pantry front wall not needed: the pantry is closed by the bathroom wall and opens through its side door

ROOMS = {
    "G": {
        "SALA_JANTAR_COZINHA": [(0.82, 3.82, 6.40, 10.78)],
        "BANHO": [(6.52, 3.82, 7.78, 6.76)],
        "DESPENSA": [(6.52, 6.88, 7.78, 9.76), (6.88, 9.76, 7.78, 9.88)],   # v10.1: under the upper flight + the 0.36 m strip beside it (front flush with the bathroom)
        "ESCADA": [(6.13, 9.88, 7.78, 10.78), (6.88, 6.88, 7.78, 9.88)],
    },
    "F": {
        "HALL": [(5.36, 3.82, 7.78, 6.12)],
        "CORREDOR": [(0.82, 6.24, 6.76, 7.38), (6.76, 6.24, 7.78, 6.88)],
        "JOGADOR": [(0.82, 3.82, 5.24, 6.12)],
        "MULTIUSO": [(0.82, 7.50, 3.24, 10.78)],
        "IRMAOS": [(3.36, 7.50, 6.76, 10.78)],
        "ESCADA": [(6.88, 6.88, 7.78, 10.78)],
    },
}
OPEN_SPACE = [0]
OLD = {"v9": {"outer": (0.0, 3.6, 8.0, 11.6), "SALA": 35.99, "BANHO": 3.43, "DESPENSA": 1.60, "JOGADOR": 12.45, "MULTIUSO": 10.26, "IRMAOS": 13.10, "CORREDOR_W": 1.20}}

# every exterior opening: floor, axis, wall plane c, outward sign o, ua, ub, za, zb, kind, status
OPENINGS = [
    ("G", "y", 3.6, -1, 3.0, 3.9, 0.0, 2.25, "door", "existing front door"),
    ("G", "y", 3.6, -1, 4.5, 5.5, 1.0, 2.1, "win", "existing (living room)"),
    ("G", "y", 3.6, -1, 6.6, 7.0, 2.2, 2.55, "win", "existing high window (now bathroom)"),
    ("G", "y", 3.6, -1, 0.9, 1.9, 1.0, 2.1, "win", "living room front"),
    ("F", "y", 3.6, -1, 2.5, 3.5, 3.9, 4.9, "win", "existing (protagonist)"),
    ("F", "y", 3.6, -1, 5.4, 6.5, 3.1, 5.2, "door", "existing balcony door (hall)"),
    ("F", "y", 3.6, -1, 1.0, 1.8, 3.9, 4.9, "win", "protagonist front"),
    ("F", "x", 8.0, +1, 5.1, 5.9, 3.1, 5.2, "door", "existing east door (hall)"),
    ("F", "x", 8.0, +1, 8.4, 9.4, 3.9, 4.9, "win", "existing (stairwell)"),
    ("G", "x", 8.0, +1, 4.1, 4.9, 1.6, 2.1, "win", "bathroom east (high)"),
    ("G", "x", 0.6, -1, 5.0, 6.2, 1.0, 2.1, "win", "living west"),
    ("G", "x", 0.6, -1, 8.4, 9.4, 1.0, 2.1, "win", "dining west"),
    ("F", "x", 0.6, -1, 4.6, 5.6, 3.9, 4.9, "win", "protagonist west"),
    ("F", "x", 0.6, -1, 6.45, 7.15, 4.0, 4.7, "win", "corridor west end"),
    ("F", "x", 0.6, -1, 8.6, 9.6, 3.9, 4.9, "win", "multiuse west"),
    ("G", "y", 11.0, +1, 1.8, 2.6, 1.2, 2.0, "win", "kitchen back (over the sink)"),
    ("G", "y", 11.0, +1, 3.6, 4.4, 1.2, 2.0, "win", "kitchen back"),
    ("G", "y", 11.0, +1, 5.40, 5.95, 1.5, 2.1, "win", "stair window next to the first steps (as v9)"),
    ("F", "y", 11.0, +1, 1.6, 2.4, 4.0, 4.7, "win", "multiuse back"),
    ("F", "y", 11.0, +1, 4.8, 5.6, 3.9, 4.9, "win", "siblings back"),
]

# functional fit test (placeholder footprints, NOT built)
FURN = {
    "G": [
        ("SALA_JANTAR_COZINHA", "sofa", (0.86, 5.00, 1.76, 7.00)), ("SALA_JANTAR_COZINHA", "mesinha", (2.10, 5.60, 2.70, 6.40)),
        ("SALA_JANTAR_COZINHA", "rack TV", (0.86, 3.86, 2.06, 4.30)),
        ("SALA_JANTAR_COZINHA", "mesa 5 lugares 1.60x0.90", (2.60, 7.60, 4.20, 8.50)),
        ("SALA_JANTAR_COZINHA", "cadeira", (2.80, 7.05, 3.25, 7.50)), ("SALA_JANTAR_COZINHA", "cadeira", (3.55, 7.05, 4.00, 7.50)),
        ("SALA_JANTAR_COZINHA", "cadeira", (2.80, 8.60, 3.25, 9.05)), ("SALA_JANTAR_COZINHA", "cadeira", (3.55, 8.60, 4.00, 9.05)),
        ("SALA_JANTAR_COZINHA", "cadeira", (4.30, 7.82, 4.75, 8.27)),
        ("SALA_JANTAR_COZINHA", "geladeira", (0.86, 10.08, 1.56, 10.74)),
        ("SALA_JANTAR_COZINHA", "bancada pia+fogao", (1.60, 10.18, 4.90, 10.74)),
        ("BANHO", "chuveiro", (6.56, 3.86, 7.74, 4.70)), ("BANHO", "pia", (7.34, 4.78, 7.74, 5.18)), ("BANHO", "vaso", (7.18, 6.12, 7.74, 6.72)),
        ("DESPENSA", "prateleiras", (7.34, 6.92, 7.74, 8.20)),
    ],
    "F": [
        ("JOGADOR", "cama 0.90x1.90", (0.86, 3.86, 2.76, 4.76)), ("JOGADOR", "guarda-roupa", (0.86, 5.46, 2.00, 6.08)),
        ("JOGADOR", "escrivaninha", (4.10, 3.86, 5.20, 4.46)),
        ("MULTIUSO", "mesa", (0.86, 8.60, 1.46, 9.80)), ("MULTIUSO", "cadeira", (1.50, 8.95, 2.00, 9.45)),
        ("MULTIUSO", "armario", (2.58, 10.10, 3.20, 10.74)), ("MULTIUSO", "sofa-cama", (0.86, 10.10, 2.50, 10.74)),
        ("IRMAOS", "cama 0.90x1.90", (3.40, 8.84, 4.30, 10.74)), ("IRMAOS", "cama 0.90x1.90", (5.82, 8.84, 6.72, 10.74)),
        ("IRMAOS", "guarda-roupa", (3.40, 7.56, 4.50, 8.16)), ("IRMAOS", "escrivaninha", (6.12, 7.56, 6.72, 8.56)),
    ],
}

BULBS = [("Living", (2.0, 5.6, 2.55)), ("Dining", (3.4, 8.0, 2.55)), ("Kitchen", (3.2, 10.1, 2.55)), ("Bath", (7.15, 5.3, 2.55)),
         ("Pantry", (7.33, 7.3, 1.9)), ("Stair", (5.9, 9.9, 2.55)), ("Hall", (6.5, 5.0, 5.55)), ("Corridor", (3.5, 6.8, 5.55)),
         ("Protagonist", (2.6, 5.0, 5.55)), ("Multiuse", (2.0, 9.1, 5.55)), ("Siblings", (5.0, 9.1, 5.55))]
CAMERAS = [
    ("CAM_Home_Entrance", (3.45, 3.88, 1.62), (3.4, 8.8, 1.20), 11.0),          # just inside the front door, looking into the living room
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]
CUT_CENTER = (4.3, 7.3)
CUT_SCALE = 8.2
FURN_HEIGHT = {"sofa": 0.80, "mesinha": 0.45, "rack": 0.50, "mesa": 0.75, "cadeira": 0.90, "geladeira": 1.70, "bancada": 0.90,
               "chuveiro": 0.06, "pia": 0.85, "vaso": 0.45, "prateleiras": 1.60, "cama": 0.50, "guarda-roupa": 1.90, "escrivaninha": 0.75,
               "armario": 1.80, "sofa-cama": 0.45}
# vertical section through the stair / pantry / bathroom, cut at x = SECTION_X, seen from the west
SECTION_X = 7.30
LABELS = {
    "CAM_Home_Cut_Ground": [("SALA", (2.0, 5.2)), ("JANTAR", (3.4, 8.05)), ("COZINHA", (3.2, 9.8)), ("ENTRADA", (3.45, 4.15)),
                            ("ESCADA", (6.95, 10.35), 0.17), ("DESPENSA", (7.33, 8.6), 0.15), ("BANHEIRO", (7.15, 5.6), 0.16)],
    "CAM_Home_Cut_First": [("PROTAGONISTA", (2.9, 5.0)), ("CORREDOR", (3.3, 6.81)), ("MULTIUSO", (2.0, 9.3)),
                           ("IRMAOS", (5.0, 9.3)), ("HALL", (6.5, 4.9)), ("ESCADA", (7.33, 8.8), 0.15)],
    "CAM_Home_Section": [("ESCADA (sobe para o sul)", (8.6, 3.6)), ("DESPENSA sob a escada", (8.4, 0.9)), ("BANHEIRO - pe-direito 2.90 m", (5.3, 1.6))],
}
