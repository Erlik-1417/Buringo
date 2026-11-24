"""Stage A v5 = locked v4 urban layout + targeted massing refinement.
    blender -b favela_stage1_v10_home.blend --python-exit-code 1 --python src/build_neighborhood_stageA_v5.py -- --out favela_neighborhood_60x60_stageA_v5.blend
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import neighborhood_layout_v5  # noqa: E402,F401  (patches neighborhood_layout_v3.SPECS)
import build_neighborhood_stageA_v3 as B3  # noqa: E402

B3.main()
