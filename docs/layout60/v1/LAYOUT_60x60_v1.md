# 60 × 60 m Playable Neighbourhood — Layout Plan (PROPOSAL)

Status: **proposal for approval, 2026-11-16. No geometry has been generated.** Existing Blender and Unity files are unchanged by this plan.
Drawing: `docs/layout60/layout_60x60.svg` · Data (hand-off to the later blockout generator): `docs/layout60/layout_60x60.json` · Source: `src/layout60_plan.py`.
Art direction unchanged: stylized realism (`docs/ART_DIRECTION.md`), M_* material library, Pass A/B window, decal and lighting standards.

## 1. Summary
| Item | Plan |
|---|---|
| Area | 60 × 60 m, x east, y north; ground rises south → north in terraces |
| Residential buildings | **24** (4 reused from the approved block + 20 new): tier A 1, B 10, C 13 |
| Enterable | **Player home** (full: 2 floors + roof terrace), **Mercadinho** (full shop floor), **Oficina** (partial: front work bay), Quiosque (serving counter only) |
| Main street | Rua Principal, east–west, 7.5 m incl. sidewalks, z 0.0 → +1.0 |
| Alleys / shortcuts | Beco da Casa, Viela da Escadaria, Beco do Mercado, Escada Leste, Beco Estreito, block passages, Rua da Pracinha, Rua de Cima |
| Gathering area | **Pracinha** on Terrace 2 (~13 × 9 m) + Laje do Mercado (roof walkway) |
| Elevation | Street 0 → Terrace 1 +2.4 → Terrace 1 East +3.6 → Terrace 2 +4.8 → Terrace 3 +7.2 (modest, 7.2 m total) |
| Stairs | 9 flights; risers ≤ 0.18 m, treads 0.28 m, ≤ 16 risers per flight, widths 1.4–3.0 m |
| NPC / event spaces | 8 (E1–E8) |
| Existing 15 × 15 block | placed unchanged at world offset **(22, 14, +2.4)** on Terrace 1; its hero house becomes the player home |

## 2. Terrain and elevation
| Zone | z (m) | Contents |
|---|---|---|
| Frente Sul (y 0–4.5) | 0.0 | background shells across the street: 3 houses + 3 closed shops (Lanchonete, Salão, Materiais) |
| Rua Principal (y 4.5–12) | 0.0 → +1.0 | 2 % grade west → east; sidewalk widens to 2.8 m under the block wall (y 12–14.8) |
| Street-level lots | +0.1 / +0.9 | Oficina (west), Mercadinho and R11 (east) built into the slope |
| Terrace 1 (west + centre) | +2.4 | the existing block, R05–R08, Viela da Escadaria |
| Terrace 1 East | +3.6 | R09, R10, R12 and the market roof (Laje do Mercado) |
| Terrace 2 | +4.8 | Rua da Pracinha, Pracinha, Quiosque, R13–R17 |
| Terrace 3 | +7.2 | Rua de Cima and the skyline shells R18–R21 |

Retaining walls run along the terrace edges (heavy lines in the drawing). Every height change on a walking route has a stair; there are no slopes steeper than the street's 2 %.

## 3. Playable routes (all continuous, no dead ends on main routes)
| Route | Width | Connects | Role |
|---|---|---|---|
| Rua Principal | 5.1 m road + sidewalks | whole south edge | arrival, vehicles/NPC traffic later, shop fronts |
| Escadaria (3 flights, x 14–17) | 3.0 m | street → T1 → T2 → T3 | spine of the map; landing E5 overlooks the street and the home |
| Beco da Casa (existing alley, extended west) | 2.0 m | Escadaria ↔ home ↔ Beco do Mercado | **the player's home street** |
| Beco do Mercado (2 flights, x 37–39) | 2.0 m | street → Beco da Casa → T1 East / market roof | second way home; loop |
| Escada Leste (x 51.7–53.3) | 1.6 m | street → T1 East | shortcut that closes the market loop |
| Block side passage → gap → Escada da Pracinha | 1.4–2.0 m | home → Pracinha | private shortcut from the home to the gathering area |
| Rua da Pracinha (T2) | 2.0 m | west ↔ east along T2 | cross-route, frames the plaza |
| Beco Estreito (x 44.4–46.2) | 1.2–1.8 m | T1 East → T2 → T3 | tight shortcut / chase beat |
| Rua de Cima (T3) | 2.5 m | top edge | upper loop, skyline views |

**Loops:** (1) street → Escadaria → Beco da Casa → Beco do Mercado → street; (2) street → Beco do Mercado → market roof → Escada Leste → street; (3) home → side passage → Pracinha → Escadaria → Beco da Casa → home. The player can always reach home by two different ways.
**Gameplay clearances:** main routes ≥ 2.0 m wide; shortcuts ≥ 1.2 m (third-person camera needs a close-follow/collision mode there); headroom ≥ 2.2 m under awnings, balconies and cables; props stay against walls, outside the walking line (as validated in the Unity capsule sweep).

## 4. Enterable buildings
| ID | Building | Size (outer) | Entry | Interior (plan level) |
|---|---|---|---|---|
| **H1** | **Casa do Jogador** (existing hero house) | 6.0 × 6.4 m, 2 floors + roof terrace | ground door from Beco da Casa; first floor via the existing exterior stair | Ground: living/kitchen (~5.5 × 3.6 m), parents' room, bathroom. First floor: player's room, the **rented room** (locked — the "Aluga-se quarto" sign becomes story), small bathroom. Roof: laundry terrace + water tank (new short stair from the landing). Clear height 2.7 m. |
| **M1** | **Mercadinho** | 11.5 × 8.6 m, 1 floor | wide roll-up shutters to the street | shop floor ~10 × 6 m, aisles 1.3–1.5 m, counter + owner NPC, fridges, shelves; stockroom door locked; roof = public walkway |
| **W1** | **Oficina** (repairs) | 10 × 7.6 m, 2 floors | half-raised shutter | front work bay ~6 × 5 m enterable (bench, motorbike on stand, parts, radio); rear store and upstairs flat closed |
| K1 | Quiosque / boteco | 4 × 2.4 m | serving hatch | not enterable; interaction at the counter |

Third-person note: real favela rooms are small. Interior walls keep ≥ 0.9 m doorways and, where possible, ≥ 2.7 m clear room width; interiors will need a tighter camera setup in Unity (to be tested in the blockout phase).

## 5. The player home (H1) — exterior identity
**Intent:** *a poor family's home, limited in money but rich in care, effort and lived-in identity.* It belongs to the favela completely: same brick, plaster, concrete, bars and corrugated metal as its neighbours. What sets it apart is **care, composition and personal traces**, never wealth.

**Why the existing hero house:** it is the approved quality benchmark, already has the right grammar (raw-brick ground floor, painted first floor, balcony, exterior stair to a separate upper door, unfinished top storey, rooftop tank), and its position on the Terrace 1 edge makes it visible from the street below, the Escadaria landing and the market roof (dashed sightlines in the drawing).

**Landmark rules**
1. **One colour reserved for home:** sun-faded turquoise is used only on this house in the 60 × 60 area (neighbours use ochre, coral, faded blue, off-white and raw brick). The street-facing wall was repainted by hand, one coat; the roller edge is visible where the paint ran out on the side wall, which stays older and more faded.
2. **A view opening:** the existing 1.5 m parapet in front of the home gets one lowered section with a simple, hand-painted iron railing, so the doorstep and the house are seen from the street (the only planned change to existing block geometry, done in the geometry phase with approval).
3. **A recognisable silhouette:** rooftop water tank, a laundry line on the roof terrace, a climbing vine and the small door awning form an outline nobody else in the area has.

**Exterior design elements** (all cheap, reused or hand-made)
- **Front entrance (memorable):** door repainted in muted coral with a hand-painted house number "Nº 47" and a small flower motif; a small improvised awning of translucent corrugated sheet on bent rebar brackets with a wooden prop tied with wire; the step clad in **"caquinhos"** (broken red/yellow/black tile mosaic, a classic Brazilian low-cost finish); a doormat; a wall lamp with its cable neatly clipped; a doorbell with a hand-written label.
- **Sitting area (E1):** plank bench on concrete blocks and two mismatched plastic chairs under the awning, facing the view over the parapet — the place for family scenes.
- **Plants:** espada-de-são-jorge in old paint cans flanking the door (a common protective tradition), herbs in cut PET bottles on the sill, pots on the balcony, a chuchu/passion-fruit vine climbing a wire trellis from the door to the balcony.
- **Deliberate composition:** windows aligned, an off-white hand-rendered surround around the door on the raw-brick ground floor, bars painted off-white (neighbours' bars are rusty), curtains in every window (coral stripes, lace café curtain).
- **Signs of maintenance, not money:** cracks filled with cement and painted in a slightly different turquoise (visible patchwork), a new PVC gutter piece joined to the old galvanized pipe, a taped window pane, a patched roof sheet; the alley in front of the door is swept, while neighbours' fronts carry clutter.
- **Storytelling traces:** the "Aluga-se quarto" sign (money pressure), a faded string of festa junina flags left on the roof terrace, a kite caught on the nearby cable, chalk height marks on the inner door jamb (visible when the door opens), warm light behind curtains at dusk.
- **Kept unfinished on purpose:** raw-brick top storey with starter bars (the family is still building), single-coat paint, visible repairs. No tiles on the facade, no new windows, no glass, no polished surfaces, no designer symmetry.

**Detail budget:** A-tier — roughly 1.5× the dressing density of a B-tier neighbour, using the same modular kit plus a small set of new reusable props (paint-can planters, PET planters, vine cards, awning module, mosaic step decal, hand-painted decals added to the decal atlas). Neighbours carry more neglect markers (rust streaks, peeling, clutter); the home carries care markers.

## 6. Buildings by zone
| Zone | Buildings | Tier |
|---|---|---|
| Existing block (T1) | H1 player home, H2 Armarinho, H3 pink house, H4 blue house | A, B, B, B |
| Street level | W1 Oficina, M1 Mercadinho, R11 | A, A, B |
| T1 west | R05, R06, R07, R08 (R06–R08 line the Escadaria and Beco) | C, B, B, B |
| T1 east | R09 (overlooks the market roof), R10, R12 | B, C, C |
| T2 | R14 and R15 frame the Pracinha, R13, R16, R17, Quiosque K1 | B, B, C, C, C, B |
| T3 skyline | R18–R21 façade shells | C |
| Frente Sul | R22–R24 shells + 3 closed shops | C |
Tier B = full exterior on route-facing sides (Pass A/B standard); tier C = cheap façade shells and back faces, no interiors.

## 7. NPC interaction and scripted-event spaces
| ID | Place | Use |
|---|---|---|
| E1 | Doorstep of the home | family conversations; start/end of day |
| E2 | Market counter | shop owner: buying, gossip, errands |
| E3 | Workshop bay | mechanic: repair quest |
| E4 | Pracinha | group gatherings, scripted community events (open centre ~8 × 6 m kept free) |
| E5 | Escadaria landing (T1) | chance encounters; first view of the home |
| E6 | Sidewalk under the home's wall | street vendor, waiting spot |
| E7 | Laje do Mercado | rooftop talk at sunset facing the home |
| E8 | Beco Estreito | shortcut, hiding or chase beat |

## 8. How the existing 15 × 15 m block fits
- Placed **unchanged** at offset (22, 14, +2.4): its alley becomes **Beco da Casa** on the Terrace 1 edge; its retaining wall becomes the terrace edge above the widened street sidewalk.
- Keeps: all four houses, materials, decals, windows, passages, poles.
- Later geometry changes (each with approval, in a new versioned file — never editing `favela_stage1_v4_passB.blend`):
  1. extend the retaining wall 2.4 m down to the street on its south side;
  2. lowered parapet + railing section in front of the home (view opening);
  3. extend Beco da Casa 5 m west to the Escadaria and connect its east end to the Beco do Mercado;
  4. replace the block's flat ground slab with Terrace 1 terrain; reconnect the cables to the wider pole network;
  5. add the player-home interior, the short roof stair and the exterior identity props;
  6. open the gap between houses 3 and 4 into the Escada da Pracinha.

## 9. Production phases (each ends at an approval gate)
1. **L1 Blockout + walk test:** terraces, street, all stairs and paths, grey building volumes and colliders generated from `layout_60x60.json`; Unity walk test with a built-in CharacterController (no extra packages): route continuity, stair feel, alley camera, sightlines to the home.
2. **L2 Player home:** interior shell and rooms, exterior identity pass, Blender renders + Unity check.
3. **L3 Market, workshop, Pracinha:** enterable interiors and the gathering area.
4. **L4 Neighbours:** B-tier houses through the Pass B pipeline (recorded faces, window module, rule-based decals), C-tier shells.
5. **L5 Dressing and events:** cable network, props, NPC/event markers, lighting; first Unity performance baseline on this hardware.

## 10. Open questions for the user
1. Family composition (who lives in the home) — decides the room layout.
2. Should the rented room be enterable later (story key) or stay locked?
3. Is reserving turquoise for the home alone acceptable?
4. Workshop type: motorbikes/bicycles or electronics/appliances?
5. Character of the Pracinha events: everyday gathering, festa, small football?
6. House number "47" and the market/workshop names are placeholders — any preferences?

## 11. Checks done on this plan
- `python src/layout60_plan.py`: 24 residential buildings, tiers A 1 / B 10 / C 13 (+ market, workshop, kiosk, shops); automatic overlap test — no building intersects another building, stair or path (only the intended path junctions A3/A4 and A6/A7 touch).
- Stair geometry: 2.4 m rise = 13–14 risers of 0.17–0.18 m over 3.6 m run; 1.2 m rise = 7 risers.
- Not verified yet: walkability, camera behaviour and sightlines in 3D — that is the purpose of phase L1.
