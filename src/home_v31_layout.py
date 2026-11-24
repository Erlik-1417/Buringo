"""Player home layout v3.1 (approved footprint 6.80 x 7.00 m): pure data shared by the plan checker and the Blender builder.

Local block coordinates (x east, y north = back of the house). World = local + (22, 14) in the 60 x 60 layout.
Outer 1.20-8.00 x 3.60-10.60, walls 0.22 -> inner 1.42-7.78 x 3.82-10.38. Partitions 0.12 thick, interior doors 0.80 x 2.10 clear.
Furniture is a planning placeholder only (rooms are tested with it; no furniture asset exists).
"""
OUTER = (1.2, 3.6, 8.0, 10.6)
WALL_T = 0.22
PART_T = 0.12
FLOORS = {"G": (0.0, 2.9), "F": (3.1, 5.9)}   # finished floor z, slab underside z
DOOR_H = 2.10
INNER = (1.42, 3.82, 7.78, 10.38)

# --- partitions: floor, axis, centre, u0, u1, door holes [(ua, ub)]  (axis "y": partition on plane y=centre, u runs along x)
PARTITIONS = [
    ("G", "y", 7.32, 1.42, 4.20, [(3.30, 4.10)]),       # sala | quarto dos pais
    ("G", "x", 4.20, 7.26, 10.38, []),                  # quarto dos pais | cozinha
    ("G", "x", 6.12, 3.82, 5.96, []),                   # sala | banheiro
    ("G", "y", 5.96, 6.06, 7.78, [(6.55, 7.35)]),       # alcova | banheiro (door)
    ("G", "x", 6.82, 7.32, 9.48, []),                   # stair enclosure (kitchen side); starts at the kitchen line so the alcove stays open (a 3D test found the old 0.46 m gap)
    ("F", "x", 5.26, 3.82, 7.74, [(4.40, 5.20)]),       # irmaos | hall
    ("F", "y", 7.68, 1.42, 5.70, [(1.95, 2.75)]),       # irmaos | deposito + protagonista
    ("F", "x", 2.97, 7.62, 10.38, []),                  # deposito | protagonista
    ("F", "x", 5.70, 7.62, 10.38, [(8.00, 8.80)]),      # protagonista | corredor (door)
    ("F", "x", 6.82, 6.48, 10.38, []),                  # stairwell wall
]

# closes the space under the stair where its headroom drops below 2 m: floor, axis, centre, u0, u1, top z (just under tread 8's soffit)
NICHE_WALL = ("G", "y", 7.62, 6.88, 7.78, 1.85)

# --- rooms (clear rectangles between faces): floor -> name -> rects
ROOMS = {
    "G": {
        "SALA_JANTAR": [(1.42, 3.82, 6.06, 7.26), (6.06, 6.02, 7.78, 7.26)],
        "COZINHA": [(4.26, 7.32, 6.76, 10.38)],
        "PAIS": [(1.42, 7.38, 4.14, 10.38)],
        "BANHO": [(6.18, 3.82, 7.78, 5.90)],
        "ESCADA": [(6.13, 9.48, 7.78, 10.38), (6.88, 6.48, 7.78, 9.48)],
    },
    "F": {
        "HALL": [(5.32, 3.82, 7.78, 6.48), (5.32, 6.48, 6.76, 7.68), (5.76, 7.68, 6.76, 10.38)],
        "IRMAOS": [(1.42, 3.82, 5.20, 7.62)],
        "DEPOSITO": [(1.42, 7.74, 2.91, 10.38)],
        "JOGADOR": [(3.03, 7.74, 5.64, 10.38)],
        "ESCADA": [(6.88, 6.48, 7.78, 10.38)],
    },
}
# opening rectangles that bridge partitions (for the checker): doors + open boundaries
OPEN_BOUNDARIES = {
    "G": {"abertura cozinha": (4.26, 7.26, 6.76, 7.32)},
    "F": {},
}

# --- every exterior opening: floor, axis, wall plane c, outward sign o, ua, ub, za, zb, kind, status
OPENINGS = [
    ("G", "y", 3.6, -1, 3.0, 3.9, 0.0, 2.25, "door", "existing"),
    ("G", "y", 3.6, -1, 4.5, 5.5, 1.0, 2.1, "win", "existing"),
    ("G", "y", 3.6, -1, 6.6, 7.0, 2.2, 2.55, "win", "existing"),
    ("F", "y", 3.6, -1, 2.5, 3.5, 3.9, 4.9, "win", "existing"),
    ("F", "y", 3.6, -1, 5.4, 6.5, 3.1, 5.2, "door", "existing"),
    ("F", "x", 8.0, +1, 5.1, 5.9, 3.1, 5.2, "door", "existing"),
    ("F", "x", 8.0, +1, 8.4, 9.4, 3.9, 4.9, "win", "existing"),
    ("G", "x", 1.2, -1, 5.0, 6.0, 1.0, 2.1, "win", "new: living west"),
    ("G", "x", 1.2, -1, 8.6, 9.2, 1.2, 1.9, "win", "new: parents west"),
    ("F", "x", 1.2, -1, 4.8, 5.8, 3.9, 4.9, "win", "new: siblings west"),
    ("G", "y", 10.6, +1, 3.0, 3.6, 1.2, 1.9, "win", "moved: parents back"),
    ("G", "y", 10.6, +1, 5.0, 5.8, 1.1, 2.0, "win", "moved: kitchen back"),
    ("F", "y", 10.6, +1, 3.6, 4.2, 4.0, 4.7, "win", "moved: protagonist back"),
    ("F", "y", 10.6, +1, 5.9, 6.6, 4.0, 4.7, "win", "moved: corridor back"),
]

# --- internal L stair (NE corner, 0.90 m wide): 3 treads east along the back wall, landing, 12 treads south along the east wall
RISERS = 17
RISER = 3.1 / RISERS
TREAD = 0.25
STAIR_W = 0.90
LOWER = [((6.13 + TREAD * i, 9.48, 6.13 + TREAD * (i + 1), 10.38), (i + 1) * RISER) for i in range(3)]
LANDING = ((6.88, 9.48, 7.78, 10.38), 4 * RISER)
UPPER = [((6.88, 9.48 - TREAD * k, 7.78, 9.48 - TREAD * (k - 1)), (4 + k) * RISER) for k in range(1, 13)]
STAIR_TOP_Y = 9.48 - TREAD * 12   # 6.48
VOID_F = (6.88, 6.48, 7.78, 10.38)   # opening in the first-floor slab

# --- furniture placeholders: floor -> [(name, (x0, y0, x1, y1))]
FURN = {
    "G": [
        ("TV", (1.50, 3.84, 2.60, 4.24)), ("sofa", (1.50, 6.38, 3.25, 7.24)), ("mesinha", (1.95, 4.95, 2.75, 5.40)),
        ("mesa", (4.75, 4.95, 5.60, 6.35)), ("cad", (4.30, 5.05, 4.73, 5.50)), ("cad", (4.30, 5.80, 4.73, 6.25)),
        ("cad", (5.62, 5.05, 6.04, 5.50)), ("cad", (5.62, 5.80, 6.04, 6.25)), ("cad", (4.95, 4.45, 5.40, 4.90)),
        ("geladeira", (4.26, 7.40, 4.91, 8.05)), ("fogao/pia", (4.26, 8.05, 4.86, 9.78)), ("bancada", (4.26, 9.78, 6.00, 10.38)),
        ("cama casal", (1.42, 8.35, 3.32, 9.75)), ("guarda-roupa", (3.59, 8.25, 4.14, 9.45)),
        ("sob escada (fechado)", (6.88, 7.56, 7.78, 9.48)), ("vaso", (6.20, 3.84, 6.75, 4.45)), ("chuveiro", (6.98, 3.84, 7.78, 4.64)), ("pia", (7.38, 4.85, 7.78, 5.45)),
    ],
    "F": [
        ("cama", (1.42, 3.95, 3.32, 4.85)), ("cama", (1.42, 5.75, 3.32, 6.65)), ("criado", (1.42, 5.15, 1.82, 5.55)),
        ("guarda-roupa", (3.95, 7.07, 5.20, 7.62)), ("bau", (4.50, 3.84, 5.10, 4.24)),
        ("cama", (3.03, 9.30, 4.93, 10.20)), ("guarda-roupa", (5.12, 9.30, 5.64, 10.20)), ("estante", (3.03, 7.80, 3.43, 8.70)),
        ("prateleiras", (1.42, 7.80, 1.82, 10.32)),
    ],
}

# --- preview-only lights and cameras (named FX_* / CAM_Home_*, never exported)
BULBS = [("Living", (3.3, 5.2, 2.6)), ("Kitchen", (5.5, 8.8, 2.6)), ("Parents", (2.8, 8.9, 2.6)), ("Bath", (7.0, 4.8, 2.6)),
         ("Hall", (6.5, 4.9, 5.6)), ("Siblings", (3.3, 5.7, 5.6)), ("Protagonist", (4.3, 9.0, 5.6)), ("Storage", (2.1, 9.0, 5.6)),
         ("Corridor", (6.3, 8.6, 5.6))]
CAMERAS = [  # name, location, target, lens
    ("CAM_Home_Living", (1.7, 4.3, 1.6), (5.2, 7.2, 1.1), 16.0),
    ("CAM_Home_Kitchen", (4.5, 6.4, 1.6), (6.3, 9.7, 1.1), 16.0),
    ("CAM_Home_Hall", (5.6, 4.1, 4.7), (6.8, 8.6, 3.8), 16.0),
    ("CAM_Home_Siblings", (5.0, 4.0, 4.7), (2.2, 6.9, 3.8), 16.0),
]
CUT_CAMERAS = [("CAM_Home_Cut_Ground", 2.70), ("CAM_Home_Cut_First", 5.70)]
CUT_CENTER = (4.6, 7.1)
