"""Audit of residential massing (pure python): python tools/audit_buildings.py [v5|v6]"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
variant = sys.argv[1] if len(sys.argv) > 1 else "v5"
import importlib
importlib.import_module("neighborhood_layout_" + variant)
import neighborhood_layout_v3 as L

def dims(poly):
    if len(poly) != 4:
        a = L.area(poly); return math.sqrt(a), math.sqrt(a)
    e = [math.hypot(poly[(i+1)%4][0]-poly[i][0], poly[(i+1)%4][1]-poly[i][1]) for i in range(4)]
    return (e[0]+e[2])/2, (e[1]+e[3])/2

def shared_edges(child, parent, tol=0.45):
    """number of child edges lying (within tol) on a parent edge line segment."""
    n = 0
    for i in range(len(child)):
        a, b = child[i], child[(i+1) % len(child)]
        for j in range(len(parent)):
            c, d = parent[j], parent[(j+1) % len(parent)]
            if L.seg_dist_pt(a[0], a[1], *c, *d) < tol and L.seg_dist_pt(b[0], b[1], *c, *d) < tol:
                n += 1; break
    return n

def audit(s):
    g = [v for v in s["vols"] if v["f0"] == 0]
    up = [v for v in s["vols"] if v["f0"] > 0]
    area = sum(L.area(v["poly"]) for v in g)
    w, d = dims(g[0]["poly"])
    n = max(v["f1"] for v in s["vols"] if v.get("kind") != "frame")
    nested = 0
    for v in up:
        if v.get("kind") == "frame": continue
        nested += 1
    cake = False
    chain = len([v for v in up if v["f0"] >= 1])
    for v in up:
        parent = [u for u in s["vols"] if u["f1"] == v["f0"] and u is not v]
        if parent and shared_edges(v["poly"], parent[0]["poly"]) < 2 and v.get("kind") != "frame":
            cake = True
    if chain >= 2: cake = True
    h = sum(s.get("hts", [3.0]*6)[:n])
    return dict(id=s["id"], kind=s["kind"], area=round(area, 1), w=round(w, 1), d=round(d, 1), n=n, up=len(up), cake=cake, chain=chain,
                slender=round(h / max(min(w, d), 0.1), 2), tiny=(area < 14 or min(w, d) < 3.2))
if __name__ == "__main__":
    rows = [audit(s) for s in L.SPECS]
    print("total", len(rows))
    print("tiny", [(r["id"], r["area"], r["w"], r["d"]) for r in rows if r["tiny"]])
    print("cake", [(r["id"], r["n"], r["up"]) for r in rows if r["cake"]])
    print("slender>1.6", [(r["id"], r["slender"], r["n"], r["w"], r["d"]) for r in rows if r["slender"] > 1.6])
    import statistics
    print("area median", statistics.median(r["area"] for r in rows), "min", min(r["area"] for r in rows))
