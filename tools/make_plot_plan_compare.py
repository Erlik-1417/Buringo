"""R1 vs R2 residential plot plan comparison (same top-down view, same scale).

    python tools/make_plot_plan_compare.py
Reads previews/plot_plan_r1/plot_plan_r1_overview.png, previews/plot_plan_r2/plot_plan_r2_overview.png and both JSON
plans; writes previews/plot_plan_r2/plot_plan_r1_vs_r2.png. Images only - no plan data is changed.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MAP = 2400                                   # both overviews draw the 60 m map at 40 px/m in their left 2400 px


def stats(path):
    """Same rule for both plans: a cluster = buildings sharing a wall (< 0.08 m, incl. annexes and V2 party walls)."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from favela_res.core import L
    d = json.load(open(path, encoding="utf-8"))
    pl = d["plots"]
    par = {p["id"]: p["id"] for p in pl}

    def find(a):
        while par[a] != a:
            a = par[a]
        return a
    for i, a in enumerate(pl):
        for b in pl[i + 1:]:
            pa = [a["bld"]] + [x["poly"] for x in a.get("annexes", [])]
            pb = [b["bld"]] + [x["poly"] for x in b.get("annexes", [])]
            if any(L.poly_dist(x, y) < 0.08 for x in pa for y in pb):
                par[find(a["id"])] = find(b["id"])
    g = {}
    for p in pl:
        g.setdefault(find(p["id"]), []).append(p)
    hom = lambda m: sum(1 for p in m if p["use"] == "home")  # noqa: E731
    att = [m for m in g.values() if hom(m) and (len(m) > 1 or any(p.get("attached_v2") for p in m))]
    iso = [m for m in g.values() if hom(m) and len(m) == 1 and not any(p.get("attached_v2") for p in m)]
    homes = [p for p in pl if p["use"] == "home"]
    built = sum(p["bld_W"] * p["bld_D"] for p in pl) + sum(a["m2"] for p in pl for a in p.get("annexes", []))
    return dict(homes=len(homes), units=sum(p["units"] for p in pl), shops=sum(1 for p in pl if p["use"] == "shop"), attached=len(att),
                in_attached=sum(hom(m) for m in att), isolated=len(iso), built=round(built),
                cov=d.get("coverage", {}).get("ground_coverage_total_incl_existing"), three=sum(1 for p in homes if p["storeys"] >= 3))


def main():
    r1 = Image.open(ROOT / "previews/plot_plan_r1/plot_plan_r1_overview.png").crop((0, 0, MAP, MAP)).resize((1400, 1400))
    r2 = Image.open(ROOT / "previews/plot_plan_r2/plot_plan_r2_overview.png").crop((0, 0, MAP, MAP)).resize((1400, 1400))
    s1 = stats(ROOT / "plans/stageA_plot_plan_r1.json")
    s2 = stats(ROOT / "plans/stageA_plot_plan_r2.json")
    H = 300
    im = Image.new("RGB", (2860, 1400 + H), (250, 248, 243))
    im.paste(r1, (20, H))
    im.paste(r2, (1440, H))
    d = ImageDraw.Draw(im)
    try:
        fb = ImageFont.truetype("arialbd.ttf", 40)
        fm = ImageFont.truetype("arial.ttf", 25)
    except OSError:
        fb = fm = ImageFont.load_default()
    for x, title, s in ((20, "R1 (not approved)", s1), (1440, "R2 (for review)", s2)):
        d.text((x, 20), title, fill=(0, 0, 0), font=fb)
        lines = [f"new homes {s['homes']}   units {s['units']}   shops/kiosks {s['shops']}   homes with 3 storeys {s['three']}",
                 f"attached clusters {s['attached']} (holding {s['in_attached']} homes)   isolated houses {s['isolated']}",
                 f"new building footprint {s['built']} m2 (incl. annexes)" + (f"   ground coverage incl. existing {s['cov']:.0%}" if s["cov"] else "")]
        for i, t in enumerate(lines):
            d.text((x, 85 + 36 * i), t, fill=(30, 30, 30), font=fm)
    d.text((20, 215), "Same top-down view and scale (60 x 60 m). Both plans counted with one rule: cluster = buildings sharing a wall "
                      "(incl. annexes, shops and V2 party walls); isolated = a house touching no other building.", fill=(90, 90, 90), font=fm)
    out = ROOT / "previews/plot_plan_r2/plot_plan_r1_vs_r2.png"
    im.save(out)
    print("WROTE", out, s1, s2)


if __name__ == "__main__":
    main()
