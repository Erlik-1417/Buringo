"""Side-by-side comparison sheets from renders named <shot>_<state>.png (same camera per shot).

    python tools/make_compare_sheets.py RENDER_DIR OUT_DIR before after_r1 after_r2

Writes <shot>_compare.png with one labelled panel per state, in the given order.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LABELS = {"before": "BEFORE - original v3 terrain (unchanged)", "after": "AFTER",
          "after_r1": "AFTER r1 - smooth edges, flat shading, no cleanup", "after_r2": "AFTER r2 - cleanup + junction lines + smooth shading"}


def main():
    src, out, states = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    shots = sorted(set(p.name[: -len(f"_{states[0]}.png")] for p in src.glob(f"*_{states[0]}.png")))
    for shot in shots:
        ims = [Image.open(src / f"{shot}_{s}.png").convert("RGB") for s in states]
        w, h = ims[0].size
        sheet = Image.new("RGB", (len(ims) * w + (len(ims) - 1) * 16, h + 46), (235, 235, 232))
        d = ImageDraw.Draw(sheet)
        for k, (im, s) in enumerate(zip(ims, states)):
            sheet.paste(im, (k * (w + 16), 46))
            d.text((k * (w + 16) + 8, 14), f"{LABELS.get(s, s)}   [{shot}]", fill=(0, 0, 0))
        sheet.save(out / f"{shot}_compare.png")
        print("sheet", shot)


if __name__ == "__main__":
    main()
