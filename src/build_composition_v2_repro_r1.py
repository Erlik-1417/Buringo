"""Milestone 1 proof: rebuild the approved Composition V2 through the reusable favela_res package.

    blender -b --factory-startup --python-exit-code 1 --python src/build_composition_v2_repro_r1.py -- \
        --out favela_neighborhood_composition_v2_repro_r1.blend --render previews/composition_v2_repro_r1

The result must match favela_neighborhood_composition_test_v2.blend (compare with tools/compare_blend_signatures.py).
The approved V2 file and src/build_composition_test_v2.py are only read, never modified.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from favela_res import compose  # noqa: E402
from favela_res.data import composition_v2  # noqa: E402


def main():
    import bpy
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default
    compose.build(bpy, composition_v2, arg("--out", str(ROOT / "favela_neighborhood_composition_v2_repro_r1.blend")),
                  render_dir=arg("--render"), only=arg("--only"), overwrite="--overwrite" in argv,
                  version="composition_v2_repro_r1 (favela_res 1.0.0)")


if __name__ == "__main__":
    main()
