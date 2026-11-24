"""Player home layout study v3 (PROPOSAL, plan only): compares the approved v2/v5 plan with a modest enlargement.

    python src/player_home_plan_v3.py            # plain Python, no Blender, no Unity, writes docs only

Writes docs/player_home/v3/player_home_plan_v3.{svg,json}. No Blender or Unity file is read or changed.
Local block coordinates (x east, y north = back of the house). World = local + (22, 14).
Furniture is a planning placeholder only (not an asset). Walls 0.22 m, partitions 0.12 m.
"""
import json
import math
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "docs" / "player_home" / "v3"
RES = 0.05  # grid cell, m
X0, X1, Y0, Y1 = 0.8, 8.4, 3.2, 11.0

# ------------------------------------------------------------------------------------------------ OLD (v2, as built in v5)
OLD = {
    "outer": (2.0, 3.6, 8.0, 10.0),
    "G": {"rooms": {"SALA": [(2.22, 3.82, 6.06, 6.58), (6.06, 5.93, 6.81, 6.58), (4.74, 6.58, 6.81, 8.93), (4.74, 8.93, 6.18, 9.78)],
                    "PAIS": [(2.22, 6.70, 4.62, 9.78)], "BANHO": [(6.18, 3.82, 7.78, 5.81)],
                    "ESCADA": [(6.18, 8.93, 7.78, 9.78), (6.93, 5.93, 7.78, 8.93)]},
          "doors": {"D1": (3.75, 6.58, 4.45, 6.70), "D2": (6.06, 4.62, 6.18, 5.32)},
          "furn": []},
    "F": {"rooms": {"HALL": [(5.32, 3.82, 7.78, 5.93), (5.32, 5.93, 6.81, 6.86)],
                    "IRMAOS": [(2.22, 3.82, 5.20, 6.86), (2.22, 6.86, 4.60, 8.10)], "JOGADOR": [(4.72, 6.98, 6.81, 9.78)],
                    "DEPOSITO": [(2.22, 8.22, 4.60, 9.78)], "ESCADA": [(6.93, 5.93, 7.78, 9.78)]},
          "doors": {"D3": (5.20, 4.40, 5.32, 5.20), "D4": (5.60, 6.86, 6.40, 6.98), "D5": (3.00, 8.10, 3.70, 8.22)},
          "furn": []},
}
OLD_NOTE = "v5 as built: doors 0.70-0.80 m, no furniture simulated (optimistic)"

# ------------------------------------------------------------------------------------------------ NEW (v3 proposal)
IX0, IX1, IY0, IY1 = 1.42, 7.78, 3.82, 10.38           # inner clear shell (outer 1.20-8.00 x 3.60-10.60)
NEW = {
    "outer": (1.2, 3.6, 8.0, 10.6),
    "G": {
        "rooms": {
            # main room = living (west) + dining (centre) + alcove (east, above the bathroom); kitchen is open to it on its north side
            "SALA_JANTAR": [(1.42, 3.82, 6.12, 7.26), (6.18, 5.96, 7.78, 7.26)],
            "COZINHA": [(4.26, 7.32, 6.82, 10.38)],
            "PAIS": [(1.42, 7.38, 4.14, 10.38)],
            "BANHO": [(6.18, 3.82, 7.78, 5.90)],
            "ESCADA": [(6.13, 9.48, 7.78, 10.38), (6.88, 6.48, 7.78, 9.48)],
        },
        # opening rectangles bridging partitions (clear width 0.80)
        "doors": {"abertura cozinha": (4.26, 7.26, 6.82, 7.32), "abertura alcova": (6.12, 5.96, 6.18, 7.26), "D1 pais": (3.30, 7.26, 4.10, 7.38), "D2 banho": (6.12, 4.55, 6.18, 5.35), "D6 armario": (6.82, 7.50, 6.88, 8.30)},
        "furn": [  # name, (x0, y0, x1, y1)
            ("TV", (1.50, 3.84, 2.60, 4.24)), ("sofa", (1.50, 6.38, 3.25, 7.24)), ("mesinha", (1.95, 5.20, 2.75, 5.65)),
            ("mesa", (4.82, 5.05, 5.67, 6.45)), ("cad", (4.37, 5.20, 4.80, 5.65)), ("cad", (4.37, 5.85, 4.80, 6.30)),
            ("cad", (5.69, 5.20, 6.10, 5.65)), ("cad", (5.69, 5.85, 6.10, 6.30)), ("cad", (5.00, 4.55, 5.50, 5.00)),
            ("geladeira", (4.26, 7.40, 4.91, 8.05)), ("fogao/pia", (4.26, 8.05, 4.86, 9.78)), ("bancada", (4.26, 9.78, 6.00, 10.38)),
            ("cama casal", (1.42, 8.35, 3.32, 9.75)), ("guarda-roupa", (3.59, 8.25, 4.14, 9.45)),
            ("pia", (6.20, 5.10, 6.80, 5.60)), ("vaso", (6.30, 3.84, 6.85, 4.30)), ("chuveiro", (6.98, 5.10, 7.78, 5.90)),
        ],
    },
    "F": {
        "rooms": {
            "HALL": [(5.32, 3.82, 7.78, 6.48), (5.32, 6.48, 6.82, 10.38)],
            "IRMAOS": [(1.42, 3.82, 5.20, 7.26)],
            "DEPOSITO": [(1.42, 7.38, 2.86, 10.38)],
            "JOGADOR": [(2.92, 7.38, 5.20, 10.38)],
            "ESCADA": [(6.88, 6.48, 7.78, 10.38)],
        },
        "doors": {"D3 irmaos": (5.20, 4.40, 5.32, 5.20), "D4 jogador": (5.20, 7.60, 5.32, 8.40), "D5 deposito": (1.95, 7.26, 2.75, 7.38)},
        "furn": [
            ("cama", (1.42, 3.95, 3.32, 4.85)), ("cama", (1.42, 5.50, 3.32, 6.40)), ("comoda", (1.42, 4.95, 1.82, 5.40)),
            ("guarda-roupa", (4.05, 6.70, 5.20, 7.26)), ("ba", (4.60, 3.84, 5.20, 4.30)),
            ("cama", (2.92, 8.30, 4.82, 9.20)), ("guarda-roupa", (4.65, 9.50, 5.20, 10.38)), ("prateleiras", (1.42, 7.40, 1.82, 10.38)),
        ],
    },
}

PARTS = {  # new partitions: floor, axis, centre, u0, u1  (for drawing; 0.12 m thick)
    "G": [("y", 7.32, 1.42, 4.20), ("x", 4.20, 7.32, 10.38), ("x", 6.12, 3.82, 5.96), ("y", 5.96, 6.12, 7.78), ("x", 6.82, 6.48, 9.48)],
    "F": [("x", 5.26, 3.82, 10.38), ("y", 7.32, 1.42, 5.26), ("x", 2.89, 7.32, 10.38), ("x", 6.82, 6.48, 10.38)],
}


def rect_area(r): return (r[2] - r[0]) * (r[3] - r[1])
def area(rects): return sum(rect_area(r) for r in rects)


def raster(rooms, doors, furn, extra_block=()):
    nx, ny = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
    g = np.zeros((ny, nx), bool)
    def fill(r, v):
        i0, i1 = int(round((r[0] - X0) / RES)), int(round((r[2] - X0) / RES))
        j0, j1 = int(round((r[1] - Y0) / RES)), int(round((r[3] - Y0) / RES))
        g[j0:j1, i0:i1] = v
    for rs in rooms.values():
        for r in rs: fill(r, True)
    for r in doors.values(): fill(r, True)
    for _, r in furn: fill(r, False)
    for r in extra_block: fill(r, False)
    return g


def erode(g, radius):
    k = int(math.ceil(radius / RES))
    out = g.copy()
    ys, xs = np.nonzero(~g)
    # distance transform (small grid: brute force with numpy)
    ny, nx = g.shape
    jj, ii = np.mgrid[0:ny, 0:nx]
    wall = ~g
    near = np.zeros_like(g)
    for y, x in zip(ys, xs):
        if y < 0: continue
        j0, j1, i0, i1 = max(0, y - k), min(ny, y + k + 1), max(0, x - k), min(nx, x + k + 1)
        sub_j, sub_i = jj[j0:j1, i0:i1], ii[j0:j1, i0:i1]
        near[j0:j1, i0:i1] |= ((sub_j - y) ** 2 + (sub_i - x) ** 2) * RES * RES <= radius * radius
    return g & ~near


def label_components(g):
    ny, nx = g.shape
    lab = np.zeros(g.shape, int); n = 0
    for j in range(ny):
        for i in range(nx):
            if g[j, i] and not lab[j, i]:
                n += 1; stack = [(j, i)]; lab[j, i] = n
                while stack:
                    a, b = stack.pop()
                    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        c, d = a + da, b + db
                        if 0 <= c < ny and 0 <= d < nx and g[c, d] and not lab[c, d]:
                            lab[c, d] = n; stack.append((c, d))
    return lab, n


def cell(x, y): return int(round((y - Y0) / RES)), int(round((x - X0) / RES))


def connected(floor, key_points, radius):
    g = erode(raster(floor["rooms"], floor["doors"], floor["furn"]), radius)
    lab, n = label_components(g)
    ids = []
    for name, (x, y) in key_points.items():
        j, i = cell(x, y)
        ids.append((name, int(lab[j, i]) if g[j, i] else 0))
    return ids


def camera_score(floor, dist, radius_cam=0.2, walk_r=0.30):
    """Share of standing positions (capsule-clear) from which a camera `dist` m behind the player is free, averaged over 16 headings."""
    solid = raster(floor["rooms"], floor["doors"], floor["furn"])
    walk = erode(solid, walk_r)
    cam_ok = erode(solid, radius_cam)   # camera sphere must not touch walls; furniture is ignored by the real camera (non-static props) -> use walls only
    walls_only = erode(raster(floor["rooms"], floor["doors"], []), radius_cam)
    ny, nx = walk.shape
    ys, xs = np.nonzero(walk)
    tot = ok = 0
    full = 0
    for y, x in zip(ys[::3], xs[::3]):
        good = 0
        for k in range(16):
            a = k * math.pi / 8
            fine = True
            for t in np.arange(0.2, dist + 1e-6, 0.1):
                j, i = int(round(y - math.sin(a) * t / RES)), int(round(x - math.cos(a) * t / RES))
                if not (0 <= j < ny and 0 <= i < nx and walls_only[j, i]): fine = False; break
            good += fine
        tot += 1; ok += good / 16; full += good == 16
    return ok / max(tot, 1)


def stats(plan):
    r = {}
    for f in ("G", "F"):
        r[f] = {k: round(area(v), 2) for k, v in plan[f]["rooms"].items()}
    return r


def min_clear_width(floor, a, b, radius_list=(0.45, 0.40, 0.35, 0.30)):
    """Largest capsule radius for which point a still reaches point b (clear passage width = 2 r)."""
    for r in radius_list:
        ids = connected(floor, {"a": a, "b": b}, r)
        if ids[0][1] and ids[0][1] == ids[1][1]: return round(2 * r, 2)
    return 0.0


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rep = {"old": stats(OLD), "new": stats(NEW)}
    # key points (local m): front door, bath door, parents' door, kitchen aisle, stair foot, closet door / upper: hall, siblings, protag, storage
    kp_new_G = {"entrada": (3.45, 4.1), "sofa": (2.4, 6.0), "mesa": (3.6, 5.6), "banho": (6.95, 4.6), "pais": (3.7, 7.0),
                "pais_dentro": (2.8, 7.9), "cozinha": (5.5, 8.4), "pe_escada": (6.4, 9.9), "alcova": (7.2, 6.8)}
    kp_new_F = {"patamar": (6.9, 5.0), "irmaos": (3.2, 5.2), "storage": (2.2, 8.8), "jogador": (3.9, 7.8), "corredor": (6.1, 9.5), "balcao": (6.0, 4.1)}
    kp_old_G = {"entrada": (3.45, 4.1), "banho": (7.0, 4.6), "pais": (3.7, 7.0), "cozinha": (5.5, 8.0), "pe_escada": (6.4, 9.3)}
    kp_old_F = {"patamar": (6.9, 4.7), "irmaos": (3.2, 5.2), "storage": (3.4, 9.0), "jogador": (5.7, 8.4)}
    chk = {}
    for tag, plan, kg, kf in (("old", OLD, kp_old_G, kp_old_F), ("new", NEW, kp_new_G, kp_new_F)):
        for f, kp in (("G", kg), ("F", kf)):
            for rad in (0.30, 0.40):
                ids = connected(plan[f], kp, rad)
                chk[f"{tag}_{f}_r{rad}"] = {"all_connected": len({i for _, i in ids}) == 1 and ids[0][1] != 0, "components": ids}
    # specific passage widths in the new plan
    pw = {
        "porta_entrada -> mesa": min_clear_width(NEW["G"], (3.45, 4.1), (3.6, 5.6)),
        "porta_entrada -> porta_pais": min_clear_width(NEW["G"], (3.45, 4.1), (3.7, 7.5)),
        "sala -> cozinha": min_clear_width(NEW["G"], (3.45, 4.1), (5.5, 8.4)),
        "cozinha -> pe da escada": min_clear_width(NEW["G"], (5.5, 8.4), (6.4, 9.9)),
        "sala -> banho": min_clear_width(NEW["G"], (3.45, 4.1), (6.95, 4.6)),
        "patamar -> quarto irmaos": min_clear_width(NEW["F"], (6.9, 5.0), (3.2, 5.2)),
        "patamar -> deposito": min_clear_width(NEW["F"], (6.9, 5.0), (2.2, 8.8)),
        "patamar -> jogador": min_clear_width(NEW["F"], (6.9, 5.0), (3.9, 7.8)),
    }
    pw_old_nofurn = {
        "porta_entrada -> porta_pais": min_clear_width(OLD["G"], (3.45, 4.1), (3.7, 6.9)),
        "sala -> cozinha": min_clear_width(OLD["G"], (3.45, 4.1), (5.5, 8.0)),
        "cozinha -> pe da escada": min_clear_width(OLD["G"], (5.5, 8.0), (6.4, 9.3)),
    }
    cam = {}
    for tag, plan in (("old", OLD), ("new", NEW)):
        for f in ("G", "F"):
            for d in (1.3, 2.0):
                cam[f"{tag}_{f}_{d}m"] = round(camera_score(plan[f], d), 3)
    # largest free circle per room (rooms without furniture) to compare room "openness"
    def inscribed(plan, f):
        out = {}
        walls_only = raster(plan[f]["rooms"], plan[f]["doors"], [])
        for name, rs in plan[f]["rooms"].items():
            m = np.zeros_like(walls_only)
            for r in rs:
                i0, i1 = int(round((r[0] - X0) / RES)), int(round((r[2] - X0) / RES)); j0, j1 = int(round((r[1] - Y0) / RES)), int(round((r[3] - Y0) / RES))
                m[j0:j1, i0:i1] = True
            best = 0.0
            for rad in np.arange(0.2, 2.0, 0.05):
                if (erode(m, rad) & m).any(): best = rad
                else: break
            out[name] = round(best * 2, 2)
        return out
    rep["inscribed_diameter_m"] = {"old": {f: inscribed(OLD, f) for f in "GF"}, "new": {f: inscribed(NEW, f) for f in "GF"}}
    rep["connectivity"] = chk
    rep["passage_clear_width_new_with_furniture_m"] = pw
    rep["passage_clear_width_old_no_furniture_m"] = pw_old_nofurn
    rep["camera_free_fraction"] = cam
    # footprint
    o, n = OLD["outer"], NEW["outer"]
    rep["footprint"] = {"old_outer": [o[2] - o[0], o[3] - o[1]], "new_outer": [round(n[2] - n[0], 2), round(n[3] - n[1], 2)],
                        "old_inner_m2": round((o[2] - o[0] - .44) * (o[3] - o[1] - .44), 1), "new_inner_m2": round((n[2] - n[0] - .44) * (n[3] - n[1] - .44), 1)}
    # neighbour clearances (world = local + (22, 14))
    rep["neighbours_world"] = {"house_old": [24.0, 17.6, 30.0, 24.0], "house_new": [23.2, 17.6, 30.0, 24.6],
                               "west R07 east wall x=22.0": {"gap_old": 2.0, "gap_new": 1.2}, "north H3 south wall y=25.6": {"gap_old": 1.6, "gap_new": 1.0},
                               "south alley A1 (y 15.6-17.6)": "unchanged", "east passage A3 / exterior stair": "unchanged"}
    (OUT / "player_home_plan_v3.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    svg(OUT / "player_home_plan_v3.svg")
    print(json.dumps({k: rep[k] for k in ("old", "new", "footprint", "passage_clear_width_new_with_furniture_m", "passage_clear_width_old_no_furniture_m", "camera_free_fraction", "inscribed_diameter_m")}, indent=1, ensure_ascii=False))
    print({k: v["all_connected"] for k, v in chk.items()})


# ------------------------------------------------------------------------------------------------ drawing
S = 62.0
COL = {"SALA": "#E8D9B8", "SALA_JANTAR": "#E8D9B8", "COZINHA": "#EBC9A0", "PAIS": "#C9D9E8", "BANHO": "#BFE0DC", "ESCADA": "#D9C7E4", "HALL": "#F0E7D0",
       "IRMAOS": "#D6E4C6", "JOGADOR": "#F2D4D4", "DEPOSITO": "#D9D9D9"}
LAB = {"SALA": "sala+cozinha", "SALA_JANTAR": "SALA + JANTAR", "COZINHA": "COZINHA", "PAIS": "PAIS", "BANHO": "BANHO", "ESCADA": "escada", "HALL": "HALL / CORREDOR",
       "IRMAOS": "IRMÃOS", "JOGADOR": "PROTAGONISTA", "DEPOSITO": "DEPÓSITO"}


def svg(path):
    W = 4 * 0 + 2 * ((X1 - X0) * S + 40) + 20
    H = 2 * ((Y1 - Y0) * S + 70) + 70
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" font-family="Arial" font-size="11"><rect width="100%" height="100%" fill="#fff"/>']
    o.append('<text x="10" y="20" font-size="15" font-weight="bold">Casa do jogador — estudo v3 (PROPOSTA): atual (esq.) × proposta (dir.). Térreo em cima, 1º andar embaixo. Mobiliário = só planejamento.</text>')
    def panel(plan, f, ox, oy, title):
        def X(x): return ox + (x - X0) * S
        def Y(y): return oy + (Y1 - y) * S
        o.append(f'<text x="{ox}" y="{oy - 8}" font-size="13" font-weight="bold">{title}</text>')
        b = plan["outer"]
        o.append(f'<rect x="{X(b[0]):.1f}" y="{Y(b[3]):.1f}" width="{(b[2]-b[0])*S:.1f}" height="{(b[3]-b[1])*S:.1f}" fill="#9a9a9a" stroke="#333"/>')
        for name, rs in plan[f]["rooms"].items():
            for r in rs:
                o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" height="{(r[3]-r[1])*S:.1f}" fill="{COL.get(name, "#eee")}" stroke="none"/>')
        for name, r in plan[f]["doors"].items():
            o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" height="{(r[3]-r[1])*S:.1f}" fill="{"#f4ead0" if name.startswith("abertura") else "#fff"}" stroke="{"none" if name.startswith("abertura") else "#c33"}" stroke-width="1.5"/>')
        for nm, r in plan[f]["furn"]:
            o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" height="{(r[3]-r[1])*S:.1f}" fill="#fff" fill-opacity="0.7" stroke="#555" stroke-dasharray="3 2"/>')
            if (r[2] - r[0]) * (r[3] - r[1]) > 0.35:
                o.append(f'<text x="{X((r[0]+r[2])/2):.1f}" y="{Y((r[1]+r[3])/2)+3:.1f}" text-anchor="middle" font-size="9" fill="#333">{nm}</text>')
        seen = set()
        for name, rs in plan[f]["rooms"].items():
            r = max(rs, key=rect_area)
            if name in seen or name == "ESCADA": continue
            seen.add(name)
            o.append(f'<text x="{X((r[0]+r[2])/2):.1f}" y="{Y((r[1]+r[3])/2)-10:.1f}" text-anchor="middle" font-weight="bold" font-size="10">{LAB.get(name, name)}</text>')
            o.append(f'<text x="{X((r[0]+r[2])/2):.1f}" y="{Y((r[1]+r[3])/2)+2:.1f}" text-anchor="middle" font-size="9" fill="#444">{area(rs):.1f} m²</text>')
        # dimension note
        o.append(f'<text x="{X(b[0]):.1f}" y="{Y(b[1])+16:.1f}" font-size="10" fill="#333">fachada sul (entrada) ↓   externo {b[2]-b[0]:.2f} × {b[3]-b[1]:.2f} m</text>')
    panel(OLD, "G", 10, 55, "ATUAL — térreo (v5)")
    panel(NEW, "G", 40 + (X1 - X0) * S, 55, "PROPOSTA — térreo")
    panel(OLD, "F", 10, 55 + (Y1 - Y0) * S + 70, "ATUAL — 1º andar (v5)")
    panel(NEW, "F", 40 + (X1 - X0) * S, 55 + (Y1 - Y0) * S + 70, "PROPOSTA — 1º andar")
    o.append("</svg>")
    path.write_text("\n".join(o), encoding="utf-8")


if __name__ == "__main__":
    main()
