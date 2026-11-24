"""60 x 60 m neighbourhood layout DATA for the Stage A blockout (layout v3, derived from docs/LAYOUT_60x60.md v2).

Pure data + ground function; imported by build_neighborhood_stageA.py, render_neighborhood_stageA.py and
tools/validate_neighborhood_stageA.py. World frame: x east 0..60, y north 0..60, z up, metres (1 unit = 1 m).
The approved 15 x 15 m block (player home v10 + houses 2-4) is placed UNCHANGED at BLOCK_OFFSET.

v3 changes against v2: home footprint is the approved v10 7.40 x 7.40 m; terraces T1 / T1E stay flat (the block
is flat) but T2 / T3 and the main street have a gentle gradient; T2/T3 pushed together (denser); extra lanes;
Largo connects to the east lane; stairs are computed from real ground heights.
"""

BLOCK_OFFSET = (22.0, 14.0, 2.4)
X_SLOPE = 0.015          # gentle east-west grade on terraces T2 / T3 (1.5 %)
STREET_GRADE = 1.0 / 60  # Rua Principal rises 1.0 m over 60 m (1.7 %)
BASE_Z = -2.6            # bottom of all terrain prisms

# id, rects (x0, y0, x1, y1), z at x = 30, dz/dx, top material key.  First match wins in ground_z().
ZONES = [
    ("T3", [(0, 44.5, 60, 60)], 7.2, X_SLOPE, "dirt"),
    ("T2", [(0, 31, 28, 44.5), (28, 33.6, 36, 44.5), (36, 31, 60, 44.5)], 4.8, X_SLOPE, "dirt"),
    ("T1E", [(37, 20, 60, 31)], 3.6, 0.0, "dirt"),
    ("T1L", [(49, 16.6, 51.6, 20)], 3.6, 0.0, "dirt"),
    ("T1B", [(37, 15.2, 39, 20)], 2.39, 0.0, "dirt"),
    ("T1", [(0, 20, 14, 31), (14, 15.8, 17, 31), (17, 14, 37, 31), (28, 31, 36, 33.6)], 2.39, 0.0, "dirt"),
    ("LOTE", [(39, 12, 60, 20)], 0.7, STREET_GRADE, "dirt"),
    ("LOTW", [(0, 12, 14, 20)], 0.6, STREET_GRADE, "dirt"),
    ("WALK", [(14, 12, 39, 14), (14, 14, 17, 15.8), (37, 14, 39, 15.2)], 0.65, STREET_GRADE, "concrete"),
    ("STREET", [(0, 4.5, 60, 12)], 0.5, STREET_GRADE, "asphalt"),
    ("S0", [(0, 0, 60, 4.5)], -1.8, 0.0, "dirt"),
]


def ground_z(x, y):
    for _, rects, c0, cx, _m in ZONES:
        for (x0, y0, x1, y1) in rects:
            if x0 <= x < x1 and y0 <= y < y1:
                return c0 + cx * (x - 30.0)
    return -1.8


def zone_at(x, y):
    for zid, rects, *_ in ZONES:
        for (x0, y0, x1, y1) in rects:
            if x0 <= x < x1 and y0 <= y < y1:
                return zid
    return None


# Exterior stairs, all climbing north. id, name, rect, riser-count override (None = automatic)
STAIRS = [
    ("ST01", "Escadaria - lance 1", (14.0, 12.4, 17.0, 15.8)),
    ("ST02", "Escadaria - lance 2", (14.0, 27.0, 17.0, 31.0)),
    ("ST03", "Escadaria - lance 3", (14.0, 40.2, 17.0, 44.5)),
    ("ST04", "Beco do Mercado - inferior", (37.0, 12.4, 39.0, 15.2)),
    ("ST05", "Beco do Mercado - superior", (37.0, 17.6, 39.0, 20.0)),
    ("ST06", "Escada Leste", (49.6, 12.4, 51.2, 16.6)),
    ("ST07", "Escada do Largo", (30.4, 29.4, 31.9, 33.6)),
    ("ST08", "Beco Estreito - inferior", (44.4, 28.0, 46.2, 31.0)),
    ("ST09", "Beco Estreito - superior", (44.4, 40.2, 46.2, 44.5)),
    ("ST10", "Escada do Alto Leste", (54.0, 40.2, 55.6, 44.5)),
    ("ST11", "Escada sul C3 (morro abaixo)", (25.0, 0.6, 28.0, 4.5)),
    ("ST12", "Escada sul C4 (morro abaixo)", (47.0, 0.2, 50.0, 4.5)),
]

# Paving overlays (walkable lanes / plots), laid 3 cm above the terrain top. id, name, rect, material key
LANES = [
    ("L_RoadSidewalkS", "Calcada sul da Rua Principal", (0, 4.75, 60, 5.6), "sidewalk"),
    ("L_Road", "Rua Principal (pista)", (0, 5.6, 60, 10.8), "road"),
    ("L_RoadSidewalkN", "Calcada norte da Rua Principal", (0, 10.8, 60, 12.0), "sidewalk"),
    ("L_WalkUnderWall", "Calcada sob o muro", (14, 12.0, 39, 14.0), "sidewalk"),
    ("L_BecoCasaW", "Beco da Casa (oeste)", (17, 15.6, 22, 17.6), "path"),
    ("L_BecoCasaE", "Beco da Casa (leste / patamar)", (37, 15.2, 39, 17.6), "path"),
    ("L_Viela", "Viela da Escadaria", (14, 15.8, 17, 27.0), "path"),
    ("L_LaneWestT1", "Beco do Muro (T1 oeste)", (0, 20.25, 14, 21.5), "path"),
    ("L_LaneT1E", "Viela do Mercado (T1 leste)", (39, 20, 60, 22), "path"),
    ("L_LandingL", "Patamar da Escada Leste", (49, 16.6, 51.6, 20), "path"),
    ("L_BecoEstT1E", "Beco Estreito (baixo)", (44.4, 22, 46.2, 28.0), "path"),
    ("L_BecoEstT2", "Beco Estreito (meio)", (44.4, 31, 46.2, 40.2), "path"),
    ("L_RuaLargoW", "Rua do Largo (oeste)", (0, 31.25, 27.75, 33.6), "path"),
    ("L_RuaLargoE", "Rua do Largo (leste)", (36.25, 31.25, 60, 33.6), "path"),
    ("L_VielaLargo", "Viela do Largo", (14, 31.25, 17, 40.2), "path"),
    ("L_Largo", "Largo (pracinha informal)", (25, 33.85, 36, 41.5), "largo"),
    ("L_Back1", "Beco de Tras T2 (1)", (0, 42.5, 14, 44.5), "path"),
    ("L_Back2", "Beco de Tras T2 (2)", (17, 42.5, 44.4, 44.5), "path"),
    ("L_Back3", "Beco de Tras T2 (3)", (46.2, 42.5, 54, 44.5), "path"),
    ("L_Back4", "Beco de Tras T2 (4)", (55.6, 42.5, 60, 44.5), "path"),
    ("L_RuaCima", "Rua de Cima", (0, 44.75, 60, 47.0), "path"),
    ("L_EscadariaN", "Escadaria (continua morro acima)", (14, 47, 17, 60), "path"),
    ("L_BecoN", "Beco Estreito (continua morro acima)", (44.4, 47, 46.2, 60), "path"),
    ("L_LotP3", "Terreno em obra P3", (2, 33.85, 9, 41.5), "sand"),
    ("L_LotE", "Terreno em obra leste", (53, 22, 60, 30), "sand"),
    ("L_TankPad", "Base da caixa d'agua comunitaria", (9.5, 34, 13.5, 38.5), "concrete"),
]

# Low retaining walls / street railings: id, strip rect, axis along the wall, height above local ground, gaps along axis
WALLS = [
    ("W_StreetEdge", (0, 4.5, 60, 4.75), "x", 1.0, [(25, 28), (47, 50)]),
    ("W_T1WestEdge", (0, 20.0, 14, 20.25), "x", 0.9, []),
    ("W_T2Edge", (0, 31.0, 60, 31.25), "x", 0.9, [(14, 17), (28, 36)]),
    ("W_NotchW", (27.75, 31.0, 28.0, 33.6), "y", 0.9, []),
    ("W_NotchE", (36.0, 31.0, 36.25, 33.6), "y", 0.9, []),
    ("W_NotchN", (28.0, 33.6, 36.0, 33.85), "x", 0.9, [(30.4, 31.9)]),
    ("W_T3Edge", (0, 44.5, 60, 44.75), "x", 0.9, [(14, 17), (44.4, 46.2), (54, 55.6)]),
    ("W_T1EWest", (37.0, 20.0, 37.25, 31.0), "y", 0.9, []),
    ("W_T1ESouthE", (51.6, 20.0, 60, 20.25), "x", 0.9, []),
]

# Buildings (new). Each: id, name, rect, storeys, wall colour key, roof, facing, door fraction along facade,
# window faces, features. Existing block houses are NOT listed here (see EXISTING).
# roof: flat | mono_N/S/E/W (rises towards that side) | gable_x | gable_y
# features: balcony, tank, room (rooftop room), setback (unfinished set-back top storey), annex_E/W/N,
#           shop (closed ground-floor shop with shutter), wfaces handled separately
BUILDINGS = [
    dict(id="R04", name="Casa com oficina fechada", rect=(1.5, 12.4, 13.2, 20.0), n=2, col="ochre", roof="mono_S",
         facing="S", door=0.18, wfaces="S", feat=["shop", "balcony", "tank"], sign="OFICINA", tier="B"),
    dict(id="R05", name="Residencia 05", rect=(2.0, 21.5, 8.2, 28.5), n=3, col="coral", roof="flat",
         facing="S", door=0.35, wfaces="S", feat=["setback", "room"], tier="C"),
    dict(id="R06", name="Residencia 06", rect=(8.2, 21.5, 13.6, 27.0), n=2, col="blue", roof="mono_E",
         facing="E", door=0.55, wfaces="ES", feat=["balcony"], tier="B"),
    dict(id="R07", name="Residencia 07", rect=(17.4, 18.2, 22.0, 24.3), n=3, col="sage", roof="flat",
         facing="W", door=0.5, wfaces="W", feat=["balcony", "tank"], tier="B"),
    dict(id="R08", name="Residencia 08", rect=(17.4, 24.3, 22.0, 30.6), n=2, col="pink", roof="gable_x",
         facing="W", door=0.25, wfaces="W", feat=["setback"], tier="B"),
    dict(id="R09", name="Residencia 09", rect=(39.6, 22.0, 44.4, 29.5), n=3, col="mustard", roof="mono_N",
         facing="S", door=0.7, wfaces="SW", feat=["balcony", "tank"], tier="B"),
    dict(id="R10", name="Residencia 10", rect=(46.2, 22.0, 52.0, 30.0), n=2, col="white", roof="flat",
         facing="S", door=0.3, wfaces="S", feat=["annex_E"], tier="C"),
    dict(id="R11", name="Residencia 11", rect=(51.6, 12.4, 60.0, 19.6), n=3, col="turq", roof="flat",
         facing="S", door=0.15, wfaces="S", feat=["shop", "balcony", "tank", "room"], tier="B"),
    dict(id="R14", name="Residencia 14", rect=(17.6, 34.0, 23.4, 42.5), rot=4.0, n=3, col="coral", roof="mono_S",
         facing="S", door=0.6, wfaces="SE", feat=["balcony"], tier="B"),
    dict(id="R15", name="Residencia 15", rect=(38.2, 33.8, 44.0, 42.2), rot=-3.0, n=2, col="blue", roof="gable_y",
         facing="W", door=0.3, wfaces="WS", feat=["balcony"], tier="B"),
    dict(id="R16", name="Residencia 16", rect=(46.4, 34.0, 53.0, 42.2), rot=-5.0, n=3, col="grey", roof="flat",
         facing="S", door=0.45, wfaces="S", feat=["setback", "tank"], tier="C"),
    dict(id="R17", name="Residencia 17", rect=(47.8, 47.9, 56.0, 57.0), rot=4.0, n=3, col="ochre", roof="flat",
         facing="S", door=0.6, wfaces="S", feat=["tank", "room"], tier="C"),
    dict(id="R18", name="Residencia 18", rect=(2.0, 48.0, 11.0, 56.0), rot=-3.0, n=3, col="white", roof="flat",
         facing="S", door=0.4, wfaces="S", feat=["setback"], tier="C"),
    dict(id="R19", name="Residencia 19", rect=(19.0, 47.5, 28.5, 57.0), n=4, col="mustard", roof="flat",
         facing="S", door=0.3, wfaces="S", feat=["setback", "balcony", "tank"], tier="C"),
    dict(id="R20", name="Residencia 20", rect=(28.5, 48.3, 38.0, 56.0), n=3, col="sage", roof="mono_S",
         facing="S", door=0.7, wfaces="S", feat=["balcony"], tier="C"),
]

MARKET = dict(id="M1", name="Mercadinho", rect=(39.5, 12.4, 49.0, 20.0), floor_z=0.9, roof_z=3.6,
              opening_x=(40.3, 45.5))

# Existing approved block (world coordinates, measured from the v10 file). Used for overlap checks only.
EXISTING = {
    "H1": dict(name="Casa do Jogador (BLD_Residential_001)", rect=(22.5, 16.69, 31.0, 25.29),
               door_access=(25.45, 16.6)),
    "H2": dict(name="Armarinho (BLD_Residential_002)", rect=(32.3, 16.73, 36.9, 23.3), door_access=(34.0, 16.2)),
    "H3": dict(name="Casa rosa (BLD_Residential_003)", rect=(23.65, 25.57, 30.35, 29.12), door_access=None),
    "H4": dict(name="Casa azul (BLD_Residential_004)", rect=(31.9, 23.78, 36.9, 28.85), door_access=None),
}
HOME_KEEPOUT = (22.5 - 0.4, 16.69 - 0.4, 31.0 + 0.4, 25.29 + 0.4)  # no new building / wall / prop may enter this box

# Open spaces / props
LARGO = dict(rect=(25, 33.85, 36, 41.5), tree=(27.2, 39.3), bench=(31.5, 40.4, 3.0))
POLES = [(4, 11.6), (14.5, 11.6), (30, 11.6), (46, 11.6), (57, 11.6), (10, 44.95), (40, 44.95)]

# Future-expansion connections: id, (x, y), outgoing direction, what continues
CONNECTIONS = [
    ("C1", (0.0, 8.2), "W", "Rua Principal continua a oeste"),
    ("C2", (60.0, 8.2), "E", "Rua Principal continua a leste"),
    ("C3", (26.5, 0.5), "S", "escada publica morro abaixo (vao no muro da rua)"),
    ("C4", (48.5, 0.5), "S", "segunda escada morro abaixo"),
    ("C5", (0.0, 32.4), "W", "Rua do Largo continua a oeste"),
    ("C6", (60.0, 32.4), "E", "Rua do Largo continua a leste"),
    ("C7", (0.0, 45.9), "W", "Rua de Cima continua a oeste"),
    ("C8", (60.0, 45.9), "E", "Rua de Cima continua a leste"),
    ("C9", (15.5, 59.5), "N", "Escadaria continua morro acima"),
    ("C10", (45.3, 59.5), "N", "Beco Estreito continua ao norte"),
    ("C11", (0.0, 20.9), "W", "Beco do Muro (T1) continua a oeste"),
    ("C12", (0.0, 43.5), "W", "Beco de Tras (T2) continua a oeste"),
    ("C13", (60.0, 43.5), "E", "Beco de Tras (T2) continua a leste"),
]

# NPC / event places: id, label, (x, y)
EVENTS = [
    ("E1", "Soleira da casa", (25.45, 16.7)),
    ("E2", "Balcao do mercadinho", (41.0, 14.2)),
    ("E3", "Largo", (30.5, 37.5)),
    ("E4", "Patamar da escadaria", (15.5, 16.8)),
    ("E5", "Calcada sob o muro", (30.0, 13.0)),
    ("E6", "Laje do Mercadinho", (44.0, 17.0)),
    ("E7", "Beco Estreito", (45.3, 36.0)),
    ("E8", "Mirante da rua", (26.5, 5.2)),
]

# Lane centre-lines used by the validator to measure real clear width: id, points (x, y)
ROUTES = [
    ("Rua Principal", [(2, 8.2), (58, 8.2)]),
    ("Escadaria / Viela", [(15.5, 16.5), (15.5, 26.5)]),
    ("Beco da Casa", [(18, 16.6), (31.0, 16.1)]),
    ("Beco da Casa leste", [(37.5, 16.4), (38.6, 16.4)]),
    ("Viela do Mercado", [(40, 21), (58, 21)]),
    ("Beco Estreito baixo", [(45.3, 22.5), (45.3, 27.5)]),
    ("Beco Estreito meio", [(45.3, 31.5), (45.3, 39.8)]),
    ("Rua do Largo oeste", [(1, 32.4), (26, 32.4)]),
    ("Rua do Largo leste", [(37.5, 32.4), (59, 32.4)]),
    ("Beco de Tras T2", [(1, 43.5), (13, 43.5)]),
    ("Rua de Cima", [(1, 45.9), (59, 45.9)]),
    ("Beco do Muro T1", [(1, 20.9), (13, 20.9)]),
]

# Preview camera definitions (name, location, look-at, lens mm)
CAMERAS = {
    "A1_Aerial": ((-20.0, -26.0, 58.0), (30.0, 26.0, 3.0), 26),
    "A2_FromFrontDoor": ((25.9, 16.15, 4.05), (15.5, 18.0, 3.7), 17),
    "A2b_FromFrontDoorEast": ((25.9, 16.15, 4.05), (38.5, 16.8, 3.4), 17),
    "A3_StreetLevel": ((17.3, 16.7, 4.05), (35.0, 16.6, 3.4), 20),
    "A4_Market": ((30.0, 6.0, 2.6), (44.0, 15.0, 2.2), 20),
    "A5_Escadaria": ((15.5, 17.0, 4.05), (15.5, 32.0, 5.6), 22),
}
