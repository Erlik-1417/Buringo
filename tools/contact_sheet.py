"""Build a side-by-side comparison sheet from preview renders (run inside Blender for PNG loading).

blender --background --factory-startup --python-exit-code 1 --python tools/contact_sheet.py -- \
    --out previews/passA/passA_comparison_sheet.png --cell 800x450 \
    --row "label|before.png|warm.png|neutral.png" [--row ...]
Missing files become grey cells (and are reported) instead of failing silently.
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gen_textures_passA import write_png  # noqa: E402


def load_rgb(path, w, h):
    img = bpy.data.images.load(str(path))
    iw, ih = img.size
    px = np.empty(iw * ih * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    arr = px.reshape(ih, iw, 4)[:, :, :3]  # bottom-up rows, as write_png expects
    ys = (np.arange(h) * ih / h).astype(int)
    xs = (np.arange(w) * iw / w).astype(int)
    bpy.data.images.remove(img)
    return arr[ys][:, xs]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[argv.index("--out") + 1])
    cw, ch = (int(v) for v in argv[argv.index("--cell") + 1].split("x"))
    rows = [argv[i + 1].split("|") for i, a in enumerate(argv) if a == "--row"]
    ncol = max(len(r) - 1 for r in rows)
    gap = 6
    sheet = np.full((len(rows) * (ch + gap), ncol * (cw + gap), 3), 0.12, dtype=np.float32)
    for r, row in enumerate(rows):
        y0 = (len(rows) - 1 - r) * (ch + gap)  # first row at top
        for c, f in enumerate(row[1:]):
            x0 = c * (cw + gap)
            p = Path(f)
            if p.is_file():
                sheet[y0:y0 + ch, x0:x0 + cw] = load_rgb(p.resolve(), cw, ch)
            else:
                print(f"MISSING {p}")
                sheet[y0:y0 + ch, x0:x0 + cw] = 0.35
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, sheet)
    print(f"SHEET {out} rows={len(rows)} cols={ncol}")


if __name__ == "__main__":
    main()
