"""60 x 60 m neighbourhood layout PLAN (data only; no geometry).

    python src/layout60_plan.py            -> docs/layout60/layout_60x60.svg + layout_60x60.json

World frame: x east 0..60, y north 0..60, z up (metres). Ground rises from the main street (south) to the
upper lane (north) in terraces. The approved 15 x 15 m block is placed unchanged at offset (22, 14, +2.4).
The JSON is the hand-off to the later Blender blockout generator; the SVG is for review.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "layout60"
BLOCK_OFFSET = (22.0, 14.0, 2.4)  # existing 15x15 block local (0,0,0) -> world

# ----------------------------------------------------------------------------- ground (rects: x0, y0, x1, y1)
ZONES = [
    # id, label, z (m), rects, fill
    ("Z_SOUTH", "Borda sul — morro abaixo (futura expansão 150×150)", "−2.0 … −4.0", [(0, 0, 60, 4.5)], "#EDE8DF"),
    ("Z_STREET", "Rua Principal", "0.0 → +1.0 (oeste → leste)", [(0, 4.5, 60, 12)], "#CFC8BC"),
    ("Z_WALK", "Calçada sob o muro", "+0.2 … +0.7", [(14, 12, 39, 14.8)], "#D9D2C6"),
    ("Z_STREETLOTS", "Lotes no nível da rua", "+0.1 … +0.9", [(0, 12, 14, 20), (39, 12, 60, 21)], "#E2DACB"),
    ("Z_T1", "Terraço 1", "+2.4", [(0, 20, 14, 31), (14, 14.8, 37, 31)], "#E8DFC9"),
    ("Z_T1E", "Terraço 1 Leste", "+3.6", [(37, 21, 60, 31), (37, 18, 39, 21)], "#E4D8BE"),
    ("Z_T2", "Terraço 2", "+4.8", [(0, 31, 60, 48)], "#DCCFB2"),
    ("Z_T3", "Terraço 3 (alto)", "+7.2", [(0, 48, 60, 60)], "#D2C3A3"),
]

# retaining-wall edges (polylines) with drop height
WALLS = [
    ([(0, 4.5), (25, 4.5)], "street edge: low wall + railing over the downhill drop"),
    ([(28, 4.5), (47, 4.5)], "street edge: low wall + railing"),
    ([(50, 4.5), (60, 4.5)], "street edge: low wall + railing"),
    ([(17, 14.8), (37, 14.8)], "existing block wall, +2.4 (parapet 1.5 m)"),
    ([(0, 20), (14, 20)], "+2.4"),
    ([(37, 21), (39, 21)], "+1.2"),
    ([(37, 18), (37, 31)], "+1.2"),
    ([(0, 31), (60, 31)], "+2.4 / +1.2"),
    ([(0, 48), (60, 48)], "+2.4"),
]

# ----------------------------------------------------------------------------- buildings
# id, name, rect (x0,y0,x1,y1), ground z, storeys, tier, kind, enterable, note
BUILDINGS = [
    # existing approved block (houses keep their geometry; offsets applied)
    ("H1", "CASA DO JOGADOR (BLD_Residential_001)", (24.0, 17.6, 30.0, 24.0), 2.4, "2 + terraço", "A", "home", "full",
     "existing hero house promoted to player home; both floors + roof terrace enterable"),
    ("H2", "Armarinho (BLD_Residential_002)", (32.4, 17.6, 36.8, 23.2), 2.4, 2, "B", "res", "no", "existing; closed shop ground floor"),
    ("H3", "Casa rosa (BLD_Residential_003)", (24.0, 25.6, 30.0, 28.8), 2.4, 1, "B", "res", "no", "existing"),
    ("H4", "Casa azul (BLD_Residential_004)", (32.0, 24.6, 36.8, 28.8), 2.4, "2 + obra", "B", "res", "no", "existing"),
    # the only other enterable building
    ("M1", "MERCADINHO (mercado de bairro)", (39.5, 12.4, 49.0, 20.0), 0.7, 1, "A", "market", "full",
     "small shop floor + counter enterable; stockroom door locked; roof slab = Laje do Mercado walkway at +3.6"),
    # street level
    ("R04", "Casa com oficina fechada", (3.0, 12.4, 13.0, 20.0), 0.1, 2, "B", "res", "no",
     "family upstairs, ground-floor repair shop with shutter down (exterior only)"),
    ("R11", "Residência 11", (51.6, 12.4, 60.0, 20.5), 0.9, 3, "B", "res", "no", "street frontage, next to Escada Leste"),
    # terrace 1 west
    ("R05", "Residência 05", (2.0, 21.0, 8.0, 28.0), 2.4, 3, "C", "res", "no", ""),
    ("R06", "Residência 06", (8.5, 21.0, 13.6, 27.0), 2.4, 2, "B", "res", "no", "faces escadaria"),
    ("R07", "Residência 07", (17.4, 18.2, 22.0, 24.0), 2.4, 3, "B", "res", "no", "corner of beco + escadaria"),
    ("R08", "Residência 08", (17.4, 24.6, 22.0, 30.6), 2.4, 2, "B", "res", "no", ""),
    # terrace 1 east
    ("R09", "Residência 09", (39.6, 22.0, 44.4, 29.5), 3.6, 3, "B", "res", "no", "overlooks Laje do Mercado"),
    ("R10", "Residência 10", (46.2, 22.0, 52.0, 30.0), 3.6, 2, "C", "res", "no", ""),
    ("R12", "Residência 12", (53.0, 22.0, 60.0, 30.0), 3.6, 2, "C", "res", "no", ""),
    # terrace 2
    ("R14", "Residência 14", (17.6, 33.5, 23.4, 41.0), 4.8, 3, "B", "res", "no", "west edge of the Largo"),
    ("R15", "Residência 15", (38.0, 33.0, 44.4, 41.0), 4.8, 2, "B", "res", "no", "east edge of the Largo"),
    ("R16", "Residência 16", (46.2, 33.0, 53.0, 42.0), 4.8, 3, "C", "res", "no", ""),
    # terrace 3 skyline (cheap shells)
    ("R18", "Residência 18", (2.0, 50.5, 11.0, 58.0), 7.2, 3, "C", "res", "no", "shell"),
    ("R19", "Residência 19", (19.0, 50.5, 27.0, 58.5), 7.2, 4, "C", "res", "no", "shell"),
    ("R20", "Residência 20", (29.0, 50.5, 38.0, 58.0), 7.2, 3, "C", "res", "no", "shell"),
]

# ----------------------------------------------------------------------------- open spaces, stairs, paths
OPEN_SPACES = [
    ("P1", "LARGO (alargamento com árvore e banco)", (25.0, 33.5, 36.0, 41.0), 4.8,
     "~11 x 7.5 m widening: one almond tree, a concrete bench, open floor for small NPC moments (not a community facility)"),
    ("P2", "Laje do Mercado (terraço sobre o mercado)", (39.5, 12.4, 49.0, 20.0), 3.6, "roof-top walkway, sunset view of the player home"),
    ("P3", "Terreno em obra (lote vago)", (2.0, 33.0, 9.0, 41.0), 4.8, "half-built foundations, sand, bricks: cheap believability, future building plot"),
]
STAIRS = [  # id, name, rect, from z, to z, risers, direction ('N' = climbs northwards)
    ("ST1", "Escadaria — lance 1", (14.0, 12.4, 17.0, 16.2), 0.2, 2.4, 13, "N"),
    ("ST2", "Escadaria — lance 2", (14.0, 27.4, 17.0, 31.0), 2.4, 4.8, 14, "N"),
    ("ST3", "Escadaria — lance 3", (14.0, 44.4, 17.0, 48.0), 4.8, 7.2, 14, "N"),
    ("ST4", "Beco do Mercado — inferior", (37.0, 12.4, 39.0, 16.0), 0.5, 2.4, 13, "N"),
    ("ST5", "Beco do Mercado — superior", (37.0, 17.6, 39.0, 19.6), 2.4, 3.6, 7, "N"),
    ("ST6", "Escada Leste (atalho)", (49.5, 12.4, 51.1, 16.6), 0.9, 3.6, 16, "N"),
    ("ST7", "Escada do Largo", (30.0, 27.4, 32.0, 31.0), 2.4, 4.8, 14, "N"),
    ("ST8", "Beco Estreito — degraus", (44.6, 29.0, 46.0, 31.0), 3.6, 4.8, 7, "N"),
    ("ST9", "Escada do Alto Leste", (52.0, 44.4, 53.4, 48.0), 4.8, 7.2, 14, "N"),
]
PATHS = [  # walkable lanes (not stairs): id, name, rect, z, min width
    ("A1", "Beco da Casa (existing alley, extended west)", (17.0, 15.6, 37.0, 17.6), 2.4, 2.0),
    ("A2", "Viela da Escadaria", (14.0, 16.2, 17.0, 27.4), 2.4, 3.0),
    ("A3", "Passagem lateral (existing)", (31.0, 17.6, 32.4, 24.6), 2.4, 1.4),
    ("A4", "Passagem dos fundos (existing)", (24.0, 24.0, 32.0, 25.6), 2.4, 1.6),
    ("A5", "Vão entre casas 3 e 4", (30.0, 25.6, 32.0, 27.4), 2.4, 2.0),
    ("A6", "Rua do Largo", (0.0, 31.0, 60.0, 33.0), 4.8, 2.0),
    ("A7", "Beco Estreito (atalho)", (44.4, 31.0, 46.2, 44.4), 4.8, 1.2),
    ("A8", "Rua de Cima", (0.0, 48.0, 60.0, 50.5), 7.2, 2.5),
    ("A9", "Passarela norte do mercado", (39.0, 20.0, 51.5, 21.5), 3.6, 1.2),
]

# ----------------------------------------------------------------------------- routes, events, sightlines
ROUTES = [
    ("Rota principal: rua", "#B0533F", [(0, 8.2), (60, 8.2)]),
    ("Escadaria (rua → alto)", "#2F6F8F", [(15.5, 8.2), (15.5, 49.2)]),
    ("Beco da Casa", "#2F6F8F", [(15.5, 16.6), (38, 16.6)]),
    ("Laço do mercado", "#7A5BA6", [(38, 8.2), (38, 20.5), (45, 20.8), (50.3, 20.8), (50.3, 8.2)]),
    ("Atalho → Largo", "#3E8E5A", [(31.7, 16.6), (31.7, 24.8), (31.0, 24.8), (31.0, 32.0), (31.0, 37.0)]),
    ("Rua do Largo", "#2F6F8F", [(0, 32), (60, 32)]),
    ("Beco Estreito", "#3E8E5A", [(45.3, 20.8), (45.3, 44.0), (45.3, 49.2)]),
    ("Rua de Cima", "#2F6F8F", [(0, 49.2), (60, 49.2)]),
]
EVENTS = [  # id, label, (x, y), purpose
    ("E1", "Soleira da casa", (26.6, 17.0), "family conversations on the doorstep bench; start/end of day"),
    ("E2", "Balcão do mercado", (42.0, 14.0), "shop owner NPC: buy, gossip, errand"),
    ("E3", "Largo", (30.6, 37.2), "small gatherings, neighbours talking, short scripted moments"),
    ("E4", "Patamar da escadaria", (15.5, 17.4), "chance encounters; overlook of the street and the home"),
    ("E5", "Calçada sob o muro", (33.0, 13.4), "street vendor / waiting spot under the home's wall"),
    ("E6", "Laje do Mercado", (45.5, 17.6), "rooftop talk at sunset facing the home"),
    ("E7", "Beco Estreito", (45.3, 37.0), "shortcut, hiding / chase beat"),
    ("E8", "Mirante da rua", (26.5, 5.2), "railing over the downhill edge; view back up to the home"),
]
SIGHTLINES = [((15.5, 17.4), (27.0, 20.8)), ((26.5, 5.2), (27.0, 17.6)), ((45.5, 17.6), (30.0, 21.0))]

# ----------------------------------------------------------------------------- connections to the future 150 x 150 m map
# id, (x, y) at the map edge, direction ('W','E','N','S'), z, what continues there
CONNECTIONS = [
    ("C1", (0.0, 8.2), "W", 0.0, "Rua Principal continues west"),
    ("C2", (60.0, 8.2), "E", 1.0, "Rua Principal continues east"),
    ("C3", (26.5, 0.0), "S", -2.0, "public stair down the hill (gap in the street wall x 25-28)"),
    ("C4", (48.5, 0.0), "S", -2.0, "second stair / lane down the hill (gap x 47-50)"),
    ("C5", (0.0, 32.0), "W", 4.8, "Rua do Largo continues west"),
    ("C6", (60.0, 32.0), "E", 4.8, "Rua do Largo continues east"),
    ("C7", (0.0, 49.2), "W", 7.2, "Rua de Cima continues west"),
    ("C8", (60.0, 49.2), "E", 7.2, "Rua de Cima continues east"),
    ("C9", (15.5, 60.0), "N", 7.2, "Escadaria continues up the hill"),
    ("C10", (45.3, 60.0), "N", 7.2, "Beco Estreito continues north"),
]

TIER_FILL = {"A": "#C96A4E", "B": "#9C8F7E", "C": "#C9C0B1"}
KIND_FILL = {"home": "#4E9C93", "market": "#D19A3E", "workshop": "#8C6E9E", "kiosk": "#B5793C"}


# ----------------------------------------------------------------------------- SVG
S, M = 12.0, 40.0  # px per metre, margin
W, H = 60 * S + 2 * M + 360, 60 * S + 2 * M + 40


def X(x):
    return M + x * S


def Y(y):
    return M + (60 - y) * S


def rect(r, **kw):
    x0, y0, x1, y1 = r
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
    return f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1 - x0) * S:.1f}" height="{(y1 - y0) * S:.1f}" {attrs}/>'


def text(x, y, s, size=9, anchor="middle", weight="normal", fill="#2B2620", px=False):
    xx, yy = (x, y) if px else (X(x), Y(y))
    s = s.replace("&", "&amp;")
    return (f'<text x="{xx:.1f}" y="{yy:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
            f'fill="{fill}" font-family="Segoe UI, Arial, sans-serif">{s}</text>')


def poly(pts, **kw):
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
    return f'<polyline points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts)}" fill="none" {attrs}/>'


def svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
         '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<line x1="0" y1="0" x2="0" y2="6" stroke="#8C7B60" stroke-width="1.2"/></pattern>'
         '<marker id="arr" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">'
         '<path d="M0,0 L8,4 L0,8 z" fill="#2B2620"/></marker>'
         '<marker id="arr2" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">'
         '<path d="M0,0 L8,4 L0,8 z" fill="#C47A1E"/></marker></defs>',
         f'<rect x="0" y="0" width="{W:.0f}" height="{H:.0f}" fill="#FBF8F2"/>']
    for _, label, z, rects, fill in ZONES:
        for r in rects:
            o.append(rect(r, fill=fill, stroke="none"))
    for g in range(0, 61, 5):
        o.append(f'<line x1="{X(g)}" y1="{Y(0)}" x2="{X(g)}" y2="{Y(60)}" stroke="#000" stroke-opacity="0.07"/>')
        o.append(f'<line x1="{X(0)}" y1="{Y(g)}" x2="{X(60)}" y2="{Y(g)}" stroke="#000" stroke-opacity="0.07"/>')
        o.append(text(g, -1.6, f"{g}", 8, fill="#7A7060"))
        o.append(text(-1.6, g - 0.3, f"{g}", 8, fill="#7A7060"))
    # zone elevation labels
    for zid, label, z, rects, _ in ZONES:
        x0, y0, x1, y1 = rects[0]
        if zid in ("Z_T1", "Z_T2", "Z_T3", "Z_T1E"):
            o.append(text(x0 + 0.6, y1 - 1.0, f"{label}  z {z}", 9, "start", "bold", "#6B5B40"))
    o.append(text(58.6, 10.6, "Rua Principal  z 0.0 → +1.0", 9, "end", "bold", "#6B5B40"))
    o.append(text(0.6, 1.6, "Borda sul: muro baixo + gradil, morro abaixo → futura expansão 150×150", 9, "start", "bold", "#8A7E70"))
    for r in [p[2] for p in PATHS]:
        o.append(rect(r, fill="#F3EEE4", stroke="#B9AD98", stroke_width="0.8"))
    for _, name, r, z0, z1, n, d in STAIRS:
        o.append(rect(r, fill="url(#hatch)", stroke="#6B5B40", stroke_width="1"))
        x0, y0, x1, y1 = r
        o.append(f'<line x1="{X((x0 + x1) / 2)}" y1="{Y(y0 + 0.2)}" x2="{X((x0 + x1) / 2)}" y2="{Y(y1 - 0.3)}" '
                 f'stroke="#2B2620" stroke-width="1.4" marker-end="url(#arr)"/>')
    open_fill = {"P1": ("#9FC79A", "#3E8E5A"), "P2": ("none", "#3E8E5A"), "P3": ("#D8C7A6", "#8A7E70")}
    for pid, name, r, z, note in OPEN_SPACES:
        fill, stroke = open_fill.get(pid, ("none", "#3E8E5A"))
        o.append(rect(r, fill=fill, fill_opacity="0.6", stroke=stroke, stroke_width="1.6", stroke_dasharray="5 3"))
        x0, y0, x1, y1 = r
        if pid in ("P1", "P3"):
            o.append(text((x0 + x1) / 2, y0 + 0.7, name.split(" (")[0], 8, weight="bold", fill="#3B4A33" if pid == "P1" else "#6B5B40"))
    for bid, name, r, z, st, tier, kind, ent, note in BUILDINGS:
        fill = KIND_FILL.get(kind, TIER_FILL[tier])
        sw = "3" if kind == "home" else "1"
        o.append(rect(r, fill=fill, stroke="#2B2620" if kind != "home" else "#C0392B", stroke_width=sw))
        x0, y0, x1, y1 = r
        lab = bid
        o.append(text((x0 + x1) / 2, (y0 + y1) / 2 - 0.3, lab, 9, weight="bold", fill="#FFFFFF" if kind in KIND_FILL or tier == "A" else "#2B2620"))
        if ent != "no":
            o.append(text((x0 + x1) / 2, (y0 + y1) / 2 - 1.5, {"full": "ENTRA", "partial": "PARCIAL", "counter": "BALCÃO"}[ent],
                          7, weight="bold", fill="#FFFFFF"))
    hx0, hy0, hx1, hy1 = 24.0, 17.6, 30.0, 24.0
    o.append(text((hx0 + hx1) / 2, hy1 + 0.6, "★ CASA DO JOGADOR", 10, weight="bold", fill="#C0392B"))
    bx, by, _ = BLOCK_OFFSET
    o.append(rect((bx, by, bx + 15, by + 15), fill="none", stroke="#C0392B", stroke_width="1.6", stroke_dasharray="8 4"))
    o.append(text(bx + 7.5, by + 15.4, "bloco 15×15 existente (offset 22, 14, +2.4)", 8, fill="#C0392B"))
    for pts, note in WALLS:
        o.append(poly(pts, stroke="#4A3F33", stroke_width="3"))
    for name, col, pts in ROUTES:
        o.append(poly(pts, stroke=col, stroke_width="2.4", stroke_opacity="0.85", stroke_linecap="round"))
    for a, b in SIGHTLINES:
        o.append(poly([a, b], stroke="#C0392B", stroke_width="1.2", stroke_dasharray="2 3"))
    for eid, label, (x, y), _ in EVENTS:
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="8" fill="#FFFFFF" stroke="#2B2620" stroke-width="1.4"/>')
        o.append(text(x, y - 0.3, eid, 8, weight="bold"))
    # connection stubs to the future 150 x 150 m map (arrows pointing out of the 60 x 60 area)
    step = {"W": (-2.6, 0), "E": (2.6, 0), "N": (0, 2.6), "S": (0, -2.6)}
    for cid, (x, y), d, z, note in CONNECTIONS:
        dx, dy = step[d]
        o.append(f'<line x1="{X(x - dx * 0.2)}" y1="{Y(y - dy * 0.2)}" x2="{X(x + dx)}" y2="{Y(y + dy)}" '
                 f'stroke="#C47A1E" stroke-width="3" marker-end="url(#arr2)"/>')
        tx, ty = {"N": (x + 1.6, y + 1.2), "S": (x + 1.6, y - 1.9), "W": (x - 1.3, y + 0.9), "E": (x + 1.3, y + 0.9)}[d]
        o.append(text(tx, ty, cid, 8, weight="bold", fill="#C47A1E"))
    # north arrow + scale bar
    o.append(f'<line x1="{X(57)}" y1="{Y(55)}" x2="{X(57)}" y2="{Y(58.5)}" stroke="#2B2620" stroke-width="2" marker-end="url(#arr)"/>')
    o.append(text(57, 53.6, "N", 11, weight="bold"))
    o.append(f'<line x1="{X(2)}" y1="{Y(-3.0)}" x2="{X(12)}" y2="{Y(-3.0)}" stroke="#2B2620" stroke-width="3"/>')
    o.append(text(7, -4.4, "10 m", 9))
    # legend
    lx, ly = 60 * S + 2 * M + 10, M
    o.append(text(lx, ly, "Layout 60 × 60 m — PROPOSTA v2 (sem geometria)", 13, "start", "bold", px=True))
    rows = [("fill", "#4E9C93", "Casa do jogador (★, A, interior completo)"), ("fill", "#D19A3E", "Mercadinho (A, entrável)"),
            ("fill", "#9C8F7E", "Casa B — exterior em rota jogável"), ("fill", "#C9C0B1", "Casa C — fundo / casca"),
            ("hatch", "", "Escada (seta = sobe)"), ("fill", "#F3EEE4", "Beco / passagem"),
            ("fill", "#9FC79A", "Largo (árvore + banco)"), ("fill", "#D8C7A6", "Terreno em obra (lote vago)"),
            ("line", "#4A3F33", "Muro de arrimo / muro da rua"),
            ("line", "#2F6F8F", "Rota principal"), ("line", "#3E8E5A", "Atalho"), ("line", "#7A5BA6", "Laço do mercado"),
            ("dash", "#C0392B", "Linha de visão para a casa"), ("line", "#C47A1E", "C# = ligação ao mapa 150×150 futuro"),
            ("circle", "", "E# = ponto de NPC / evento")]
    y = ly + 22
    for kind, col, label in rows:
        if kind == "fill":
            o.append(f'<rect x="{lx}" y="{y - 10}" width="18" height="12" fill="{col}" stroke="#2B2620" stroke-width="0.6"/>')
        elif kind == "hatch":
            o.append(f'<rect x="{lx}" y="{y - 10}" width="18" height="12" fill="url(#hatch)" stroke="#6B5B40"/>')
        elif kind in ("line", "dash"):
            dash = ' stroke-dasharray="3 3"' if kind == "dash" else ""
            o.append(f'<line x1="{lx}" y1="{y - 4}" x2="{lx + 18}" y2="{y - 4}" stroke="{col}" stroke-width="3"{dash}/>')
        else:
            o.append(f'<circle cx="{lx + 9}" cy="{y - 4}" r="6" fill="#fff" stroke="#2B2620"/>')
        o.append(text(lx + 26, y, label, 10, "start", px=True))
        y += 18
    y += 10
    o.append(text(lx, y, "Eventos", 11, "start", "bold", px=True))
    for eid, label, _, _ in EVENTS:
        y += 15
        o.append(text(lx, y, f"{eid}  {label}", 9.5, "start", px=True))
    y += 24
    o.append(text(lx, y, "Elevações", 11, "start", "bold", px=True))
    for line in ["Rua 0.0 → +1.0  |  Terraço 1 +2.4", "Terraço 1 Leste +3.6  |  Terraço 2 +4.8",
                 "Terraço 3 +7.2  |  degrau ≤ 0.18 m, piso 0.28 m"]:
        y += 15
        o.append(text(lx, y, line, 9.5, "start", px=True))
    o.append("</svg>")
    return "\n".join(o)


def counts():
    res = [b for b in BUILDINGS if b[6] in ("res", "home")]
    return {"residential_buildings": len(res), "existing_reused": 4,
            "new_residential": len(res) - 4,
            "by_tier": {t: sum(1 for b in BUILDINGS if b[5] == t) for t in "ABC"},
            "enterable": [b[0] for b in BUILDINGS if b[7] != "no"]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "layout_60x60.svg").write_text(svg(), encoding="utf-8")
    data = {"version": 2, "size_m": [60, 60], "block_offset": BLOCK_OFFSET, "zones": ZONES, "walls": WALLS,
            "future_connections": CONNECTIONS,
            "buildings": [dict(zip(["id", "name", "rect", "z", "storeys", "tier", "kind", "enterable", "note"], b)) for b in BUILDINGS],
            "open_spaces": OPEN_SPACES, "stairs": STAIRS, "paths": PATHS, "routes": ROUTES, "events": EVENTS,
            "counts": counts()}
    (OUT / "layout_60x60.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("LAYOUT60", json.dumps(counts(), ensure_ascii=False))
    # sanity: building footprints must not overlap each other, stairs or paths (except market roof laje)
    blockers = ([(b[0], b[2]) for b in BUILDINGS] + [(s[0], s[2]) for s in STAIRS] + [(p[0], p[2]) for p in PATHS]
                + [(o[0], o[2]) for o in OPEN_SPACES if o[0] != "P2"])  # P2 is the market roof itself
    clashes = []
    for i, (a, ra) in enumerate(blockers):
        for b, rb in blockers[i + 1:]:
            if ra[0] < rb[2] - 1e-6 and ra[2] > rb[0] + 1e-6 and ra[1] < rb[3] - 1e-6 and ra[3] > rb[1] + 1e-6:
                clashes.append(f"{a}x{b}")
    print("OVERLAPS", clashes)


if __name__ == "__main__":
    main()
