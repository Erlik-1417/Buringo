"""Data set: the approved Composition V2 test area (units, reference figures, cameras). Values identical to
build_composition_test_v2.py; family / use labels are metadata only (they do not change any geometry)."""
from .composition_v2_units import UNITS

TEST_AREA = (13.0, 0.0, 53.0, 37.0)
NEW_COLLECTION = "NEW_Residential_Units_v2"
FAMILY_OF = dict(W1="D_row", W2="Old_plastered", S1="D_row", S2="D_low", S3="C_expand", S4="D_sheet", E1="D_row", E2="C_expand")
for _u in UNITS:
    _u["family"] = FAMILY_OF[_u["id"]]
    _u["use"] = "home"

# (name, x, y, z rule, rotation deg)
FIGURES = [
    ("FIG_FrontDoor", 24.3, 17.15, ("abs", 2.43), 180),
    ("FIG_RuaPrincipal", 27.6, 11.6, None, 0),
    ("FIG_S_Cluster", 18.6, 8.3, None, 0),
    ("FIG_West_Strip", 16.2, 21.6, None, 0),
    ("FIG_Beco_Mercado", 39.7, 23.4, None, 0),
    ("FIG_Ring_Road", 51.4, 24.6, None, 0),
    ("FIG_Escada", 26.9, 4.5, None, 0),
    ("FIG_Terrace_S3", 34.0, 6.5, ("unit_level", "S3", 2), 0),
]

# (name, location (z "eye" = ground + 1.65), target, lens, file)
CAMERAS = [
    ("CAM_01_Aerial_Overview", (20.0, -9.0, 27.0), (32.5, 17.0, 1.5), 22, "comp_v2_01_aerial_overview.png"),
    ("CAM_02_Street_Home_And_New", (32.6, 8.7, "eye"), (23.0, 13.0, 3.6), 18, "comp_v2_02_street_home_and_new.png"),
    ("CAM_03_Street_Attached_Clusters", (12.6, 10.2, "eye"), (24.0, 4.0, 3.0), 20, "comp_v2_03_street_attached_S_cluster.png"),
    ("CAM_04_Rooftop_Level", (11.0, 1.5, 10.5), (34.0, 13.0, 3.5), 20, "comp_v2_04_rooftop_density.png"),
    ("CAM_05_From_Player_Front_Door", (25.45, 17.45, 2.43 + 1.65), (24.5, 3.0, 4.4), 20, "comp_v2_05_from_player_front_door.png"),
    ("CAM_07_West_Strip_Rua_da_Volta", (15.4, 16.0, "eye"), (19.5, 27.0, 4.0), 20, "comp_v2_07_street_west_strip.png"),
    ("CAM_08_Beco_do_Mercado", (38.6, 18.6, "eye"), (41.6, 26.8, 3.4), 18, "comp_v2_08_street_beco_do_mercado.png"),
    ("CAM_09_Aerial_East_Pocket", (58.0, 12.0, 20.0), (44.0, 23.0, 2.5), 26, "comp_v2_09_aerial_east_and_market.png"),
]
COMPARE_CAMERA = "CAM_01_Aerial_Overview"
COMPARE_FILE = "comp_v2_06_protected_vs_new.png"
