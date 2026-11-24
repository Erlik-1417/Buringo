"""Quick 2-D plan preview of the generated v3 layout (PIL, no Blender): python tools/preview_layout_v3.py out.png"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import neighborhood_layout_v3 as L  # noqa: E402

S = 14
out = sys.argv[1] if len(sys.argv) > 1 else "layout_v3_plan.png"
img = Image.new("RGB", (int(L.SIZE * S), int(L.SIZE * S)), (150, 128, 100))
d = ImageDraw.Draw(img)


def P(x, y):
    return (x * S, (L.SIZE - y) * S)


for i in range(L.NG):
    for j in range(L.NG):
        v = L.SV[i][j]
        c = None
        if v < 0:
            c = (70, 68, 66) if L.SK[i][j] == 1 else (205, 198, 180)
        elif L.EDGE[i][j]:
            c = (120, 100, 80)
        if c:
            x, y = L._cell(i, j)
            d.rectangle([P(x - L.G / 2, y + L.G / 2), P(x + L.G / 2, y - L.G / 2)], fill=c)
d.polygon([P(*p) for p in L.PLAZA], fill=(170, 185, 140))
for p in L.PLATFORMS:
    d.line([P(*q) for q in p.poly + [p.poly[0]]], fill=(200, 60, 60), width=2)
for hid, h in L.EXISTING.items():
    x0, y0, x1, y1 = h["rect"]
    d.rectangle([P(x0, y1), P(x1, y0)], fill=(90, 120, 170), outline=(0, 0, 0))
cols = {"row": (225, 200, 170), "back": (200, 170, 150), "ext": (170, 190, 170), "market": (230, 170, 60)}
for b in L.GEN.placed:
    d.polygon([P(*q) for q in b["poly"]], fill=cols[b["kind"]], outline=(40, 40, 40))
for s in L.SPECS:
    for v in s["vols"][1:]:
        d.polygon([P(*q) for q in v["poly"]], outline=(200, 0, 0))
    d.ellipse([P(s["access"][0] - 0.3, s["access"][1] + 0.3), P(s["access"][0] + 0.3, s["access"][1] - 0.3)], fill=(0, 120, 0))
img.save(out)
print("saved", out, len(L.SPECS), "buildings")
