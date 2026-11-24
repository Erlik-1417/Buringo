"""Plan checker + drawing for player-home layout v7 (pure Python + numpy, no Blender).

    python src/player_home_plan_v7.py     -> docs/player_home/v7/player_home_plan_v7.{svg,json}
Checks room areas, furniture-aware circulation (capsule radius = half the clear width; main routes must keep >= 0.75 m) and camera room.
"""
import json
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import home_v7_layout as L  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "docs" / "player_home" / "v7"
RES = 0.025
X0, X1, Y0, Y1 = 0.8, 8.4, 3.2, 11.0


def door_rects(floor):
    out = {}
    for fl, axis, c, u0, u1, holes in L.PARTITIONS:
        if fl != floor:
            continue
        for ua, ub in holes:
            h = L.PART_T / 2
            out[f"door {axis}{c}_{ua}"] = (ua, c - h, ub, c + h) if axis == "y" else (c - h, ua, c + h, ub)
    out.update(L.OPEN_BOUNDARIES[floor])
    return out


def area(rects):
    return sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects)


def raster(floor, furn=True):
    nx, ny = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
    g = np.zeros((ny, nx), bool)

    def fill(r, v):
        g[int(round((r[1] - Y0) / RES)):int(round((r[3] - Y0) / RES)), int(round((r[0] - X0) / RES)):int(round((r[2] - X0) / RES))] = v
    for rs in L.ROOMS[floor].values():
        for r in rs:
            fill(r, True)
    for r in door_rects(floor).values():
        fill(r, True)
    if furn:
        for _, r in L.FURN[floor]:
            fill(r, False)
    return g


def erode(g, radius):
    ny, nx = g.shape
    k = int(math.ceil(radius / RES))
    wall = ~g
    nb = np.zeros_like(g)
    nb[1:-1, 1:-1] = g[:-2, 1:-1] | g[2:, 1:-1] | g[1:-1, :-2] | g[1:-1, 2:]
    ys, xs = np.nonzero(wall & nb)
    near = np.zeros_like(g)
    jj, ii = np.mgrid[-k:k + 1, -k:k + 1]
    disc = (jj ** 2 + ii ** 2) * RES * RES <= radius * radius
    for y, x in zip(ys, xs):
        j0, j1, i0, i1 = max(0, y - k), min(ny, y + k + 1), max(0, x - k), min(nx, x + k + 1)
        near[j0:j1, i0:i1] |= disc[j0 - y + k:j1 - y + k, i0 - x + k:i1 - x + k]
    return g & ~near


def label(g):
    lab = np.zeros(g.shape, int)
    n = 0
    for j, i in zip(*np.nonzero(g)):
        if lab[j, i]:
            continue
        n += 1
        q = deque([(j, i)])
        lab[j, i] = n
        while q:
            a, b = q.popleft()
            for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= c < g.shape[0] and 0 <= d < g.shape[1] and g[c, d] and not lab[c, d]:
                    lab[c, d] = n
                    q.append((c, d))
    return lab


def cell(x, y):
    return int(round((y - Y0) / RES)), int(round((x - X0) / RES))


def reach(floor, a, b, radius):
    g = erode(raster(floor), radius)
    lab = label(g)
    ja, ia = cell(*a)
    jb, ib = cell(*b)
    return bool(g[ja, ia] and g[jb, ib] and lab[ja, ia] == lab[jb, ib])


ROUTES = {  # main gameplay routes (capsule r = half the clear width; door-limited routes read 0.75-0.80 on the 2.5 cm grid)
    "G": {"entrada -> sofa": ((3.45, 4.3), (2.4, 5.85)), "entrada -> mesa (norte)": ((3.45, 4.3), (5.2, 6.9)), "entrada -> cozinha": ((3.45, 4.3), (6.6, 5.0)),
          "entrada -> porta dos pais": ((3.45, 4.3), (4.3, 7.9)), "porta dos pais -> pais (dentro)": ((4.3, 7.9), (3.0, 8.0)),
          "entrada -> porta do banheiro": ((3.45, 4.3), (4.3, 7.85)), "banheiro (dentro)": ((4.3, 7.85), (4.3, 9.0)),
          "entrada -> pe da escada": ((3.45, 4.3), (5.7, 9.9)), "entrada -> nicho da despensa": ((3.45, 4.3), (7.3, 7.1)),
          "cozinha -> pe da escada": ((6.6, 5.0), (5.7, 9.9))},
    "F": {"patamar -> irmaos": ((6.9, 5.3), (4.0, 5.1)), "patamar -> corredor": ((6.9, 5.3), (3.0, 7.1)), "corredor -> multiuso": ((3.0, 7.1), (3.0, 9.3)),
          "corredor -> jogador": ((3.0, 7.1), (5.4, 8.8)), "patamar -> multiuso": ((6.9, 5.3), (3.0, 9.3)), "patamar -> jogador": ((6.9, 5.3), (5.4, 8.8)),
          "patamar -> balcao": ((6.9, 5.3), (6.0, 4.5))},
}


def clear_width(floor, a, b):
    for r in (0.50, 0.45, 0.425, 0.40, 0.39, 0.375, 0.35, 0.325, 0.30):
        if reach(floor, a, b, r):
            return round(2 * r, 3)
    return 0.0


def camera_free(floor, dist, walk_r=0.30, cam_r=0.2):
    solid = raster(floor)
    walk = erode(solid, walk_r)
    walls = erode(raster(floor, furn=False), cam_r)
    ny, nx = walk.shape
    ys, xs = np.nonzero(walk)
    tot = ok = 0.0
    for y, x in list(zip(ys, xs))[::37]:
        good = 0
        for k in range(16):
            a = k * math.pi / 8
            fine = True
            for t in np.arange(0.2, dist + 1e-6, 0.1):
                j, i = int(round(y - math.sin(a) * t / RES)), int(round(x - math.cos(a) * t / RES))
                if not (0 <= j < ny and 0 <= i < nx and walls[j, i]):
                    fine = False
                    break
            good += fine
        tot += 1
        ok += good / 16
    return round(ok / max(tot, 1), 3)


COL = {"SALA_JANTAR_COZINHA": "#EBD9B0", "CORREDOR": "#F0E7D0", "MULTIUSO": "#E4D4F0", "PAIS": "#C9D9E8", "BANHO": "#BFE0DC", "ESCADA": "#D9C7E4", "HALL": "#F0E7D0",
       "IRMAOS": "#D6E4C6", "JOGADOR": "#F2D4D4", "DEPOSITO": "#D9D9D9"}
LAB = {"SALA_JANTAR_COZINHA": "SALA + JANTAR + COZINHA", "CORREDOR": "CORREDOR", "MULTIUSO": "MULTIUSO", "PAIS": "PAIS", "BANHO": "BANHO", "ESCADA": "escada", "HALL": "HALL / CORREDOR",
       "IRMAOS": "IRMÃOS", "JOGADOR": "PROTAGONISTA", "DEPOSITO": "DEPÓSITO"}


def svg(path):
    S = 78.0
    pw = (X1 - X0) * S
    ph = (Y1 - Y0) * S
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{2 * pw + 60:.0f}" height="{ph + 90:.0f}" font-family="Arial" font-size="11"><rect width="100%" height="100%" fill="#fff"/>',
         '<text x="10" y="18" font-size="14" font-weight="bold">Casa do jogador v7 — 6,80 × 7,00 m. Térreo (esq.) e 1º andar (dir.). Mobiliário = só planejamento. Frente (sul) embaixo.</text>']
    for k, fl in enumerate(("G", "F")):
        ox, oy = 10 + k * (pw + 30), 40

        def X(x):
            return ox + (x - X0) * S

        def Y(y):
            return oy + (Y1 - y) * S
        b = L.OUTER
        o.append(f'<rect x="{X(b[0]):.1f}" y="{Y(b[3]):.1f}" width="{(b[2]-b[0])*S:.1f}" height="{(b[3]-b[1])*S:.1f}" fill="#9a9a9a" stroke="#333"/>')
        for name, rs in L.ROOMS[fl].items():
            for r in rs:
                o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" height="{(r[3]-r[1])*S:.1f}" fill="{COL[name]}"/>')
        for name, r in door_rects(fl).items():
            op = name.startswith("abertura")
            o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" height="{(r[3]-r[1])*S:.1f}" fill="#f4ead0" stroke="{"none" if op else "#c33"}" stroke-width="1.5"/>')
        for nm, r in L.FURN[fl]:
            o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" height="{(r[3]-r[1])*S:.1f}" fill="#fff" fill-opacity="0.7" stroke="#555" stroke-dasharray="3 2"/>')
            if (r[2] - r[0]) * (r[3] - r[1]) > 0.35:
                o.append(f'<text x="{X((r[0]+r[2])/2):.1f}" y="{Y((r[1]+r[3])/2)+3:.1f}" text-anchor="middle" font-size="9" fill="#333">{nm}</text>')
        for name, rs in L.ROOMS[fl].items():
            if name == "ESCADA":
                continue
            r = max(rs, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
            o.append(f'<text x="{X((r[0]+r[2])/2):.1f}" y="{Y((r[1]+r[3])/2)-12:.1f}" text-anchor="middle" font-weight="bold" font-size="10">{LAB[name]}</text>')
            o.append(f'<text x="{X((r[0]+r[2])/2):.1f}" y="{Y((r[1]+r[3])/2)-1:.1f}" text-anchor="middle" font-size="9" fill="#444">{area(rs):.1f} m²</text>')
        o.append(f'<text x="{X(b[0]):.1f}" y="{Y(b[1])+16:.1f}" font-size="10">{"Térreo" if fl == "G" else "1º andar"} — externo {b[2]-b[0]:.2f} × {b[3]-b[1]:.2f} m</text>')
    o.append("</svg>")
    path.write_text("\n".join(o), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rep = {"areas": {fl: {k: round(area(v), 2) for k, v in rooms.items()} for fl, rooms in L.ROOMS.items()}}
    rep["routes_clear_width_m"] = {fl: {n: clear_width(fl, a, b) for n, (a, b) in rs.items()} for fl, rs in ROUTES.items()}
    rep["routes_all_ge_0_75"] = all(w >= 0.75 for d in rep["routes_clear_width_m"].values() for w in d.values())
    rep["camera_free_fraction"] = {f"{fl}_{d}m": camera_free(fl, d) for fl in "GF" for d in (1.3, 2.0)}
    prob = []
    for fl in "GF":
        rects = [r for rs in L.ROOMS[fl].values() for r in rs]
        fs = L.FURN[fl]
        for nm, f in fs:
            if not any(r[0] - 1e-6 <= f[0] and f[2] <= r[2] + 1e-6 and r[1] - 1e-6 <= f[1] and f[3] <= r[3] + 1e-6 for r in rects):
                prob.append(f"{fl}:{nm} {f} outside every room rectangle")
        for i in range(len(fs)):
            for j in range(i + 1, len(fs)):
                a, b = fs[i][1], fs[j][1]
                if a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6:
                    prob.append(f"{fl}:{fs[i][0]} overlaps {fs[j][0]}")
    rep["furniture_problems"] = prob
    (OUT / "player_home_plan_v31.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    svg(OUT / "player_home_plan_v31.svg")
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
