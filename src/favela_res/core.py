"""Shared constants and imports for the favela_res package.

Only these external modules are used:
  residential_kit_v1      geometry kernel (walls with real openings, frames, slabs, railings, tanks, figure) - unchanged
  neighborhood_layout_v3  Stage A v3 street field, terrain height, protected cells, platforms, connections.
                          Its SPECS building list (the old v3 massing) is NEVER used by this package.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import residential_kit_v1 as K  # noqa: E402
from residential_kit_v1 import MB, CLEAR, SLAB, OPEN  # noqa: E402,F401
import neighborhood_layout_v3 as L  # noqa: E402

AUTH_HOME = ROOT / "favela_stage1_v10_home.blend"
AUTH_MD5 = "e4e82b802c729d761a9648562bb64483"
V3_FILE = ROOT / "favela_neighborhood_60x60_stageA_v3.blend"
V3_OBJECTS = ["TERRAIN_District_Zones", "STAIR_District_Platforms", "WALL_District_Retaining_Rails", "BLD_M1_Mercadinho_Shell",
              "SIGN_M1_AguaGelada", "SIGN_M1_Mercadinho", "PROP_Plaza_TreeBench", "UTIL_District_Poles"]
H = CLEAR + SLAB                      # 2.95 m floor to floor
COMP = ("Structure", "Walls", "Openings", "Roof", "Details")

# opening sizes added by the composition tests (same values as build_composition_test_v1/v2)
OPEN["roll"] = dict(w=2.20, sill=0.0, head=2.30, kind="door")     # steel roll-up shutter of a small bar / shop
OPEN["win_xs"] = dict(w=0.60, sill=1.25, head=2.00, kind="win")   # small, later-added openings (mismatched sizes)
OPEN["win_hi"] = dict(w=0.80, sill=1.55, head=2.05, kind="win")   # high kitchen / service window
OPEN["win_sq"] = dict(w=1.00, sill=1.00, head=2.00, kind="win")

_ = (K, L)
