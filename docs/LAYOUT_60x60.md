# 60 × 60 m Playable Neighbourhood — Layout Plan v2 (PROPOSAL)

Status: **proposal v2 for approval, 2026-11-16. No geometry has been generated.** Existing Blender and Unity files are unchanged by this plan.
Drawing: `docs/layout60/layout_60x60.svg` · Data (hand-off to the later blockout generator): `docs/layout60/layout_60x60.json` · Source: `src/layout60_plan.py`.
Previous version (kept for reference): `docs/layout60/v1/`.
Art direction unchanged: stylized realism (`docs/ART_DIRECTION.md`), M_* material library, Pass A/B window, decal and lighting standards.

## What changed from v1 (user clarification, 2026-11-16)
- Football court, tall landmark building, school, church and other **major community locations are reserved for the future 150 × 150 m map** and are not part of this phase.
- Only **two enterable buildings**: the **player home** (full interior) and a **small market**. The repair workshop becomes an exterior-only house with a closed ground-floor shop; the kiosk is removed.
- Residential buildings reduced from 24 to **19** (4 existing + 15 new), mostly exterior-only. The south side of the street no longer has building shells: it becomes the **downhill edge** of the area, with the future expansion below it.
- The plaza became a small **Largo** (a widening with one tree and a bench), not a community facility; one plot became a **vacant lot under construction**.
- **Ten connection points** (C1–C10) were added at the map edges for the future 150 × 150 m map.

## 1. Summary
| Item | Plan |
|---|---|
| Area | 60 × 60 m, x east, y north; ground rises south → north in terraces |
| Residential buildings | **19** = 4 reused from the approved block + 15 new · tier A 1 (player home), B 11, C 7 |
| Enterable | **Player home** (2 floors; roof and third level not accessible) and **Mercadinho** (small shop floor). Everything else exterior-only |
| Main street | Rua Principal, east–west, 7.5 m incl. sidewalks, z 0.0 → +1.0, low wall + railing on its downhill (south) side |
| Narrow streets / shortcuts | Beco da Casa, Viela da Escadaria, Beco do Mercado, Escada Leste, Beco Estreito, the block's passages, Rua do Largo, Rua de Cima |
| Small open spaces | Largo (~11 × 7.5 m) on Terrace 2, Laje do Mercado (market roof walkway), Mirante (street railing viewpoint) |
| Elevation | street 0 → Terrace 1 +2.4 → Terrace 1 East +3.6 → Terrace 2 +4.8 → Terrace 3 +7.2 |
| Stairs | 9 flights; risers ≤ 0.18 m, treads 0.28 m, ≤ 16 risers per flight, widths 1.4–3.0 m |
| NPC / event spaces | 8 (E1–E8) |
| Existing 15 × 15 block | placed unchanged at world offset **(22, 14, +2.4)**; its hero house becomes the player home |
| Future connections | 10 edge connections (streets, stairs, alleys) to the 150 × 150 m map |

## 2. Terrain and elevation
| Zone | z (m) | Contents |
|---|---|---|
| Downhill edge (y 0–4.5) | −2 … −4 | slope below the street wall; reserved for the 150 × 150 expansion (two stair gaps C3, C4) |
| Rua Principal (y 4.5–12) | 0.0 → +1.0 | 2 % grade west → east; sidewalk widens to 2.8 m under the block wall |
| Street-level lots | +0.1 / +0.9 | R04 (house with closed workshop), Mercadinho, R11 — built into the slope |
| Terrace 1 (west + centre) | +2.4 | the existing block, R05–R08, Viela da Escadaria |
| Terrace 1 East | +3.6 | R09, R10, R12 and the market roof |
| Terrace 2 | +4.8 | Rua do Largo, Largo, vacant lot, R14–R16 |
| Terrace 3 | +7.2 | Rua de Cima and skyline shells R18–R20 |

Every height change on a walking route has a stair; the only ramped surface is the street's 2 % grade.

## 3. Organic streets, alleys, shortcuts and stairs
| Route | Width | Connects | Role |
|---|---|---|---|
| Rua Principal | 5.1 m road + sidewalks | west ↔ east edge | arrival, the only street with vehicles later |
| Escadaria (3 flights, x 14–17) | 3.0 m | street → T1 → T2 → T3 → north edge | spine of the area; landing E4 overlooks the street and the home |
| Beco da Casa (existing alley, extended west) | 2.0 m | Escadaria ↔ home ↔ Beco do Mercado | **the player's own street** |
| Beco do Mercado (2 flights) | 2.0 m | street → Beco da Casa → T1 East / market roof | the second way home |
| Escada Leste | 1.6 m | street → T1 East | shortcut closing the market loop |
| Side passage → gap between houses 3/4 → Escada do Largo | 1.4–2.0 m | home → Largo | private shortcut from the home |
| Rua do Largo | 2.0 m | west ↔ east edge on T2 | cross route |
| Beco Estreito | 1.2–1.8 m | T1 East → T2 → T3 → north edge | tight shortcut, chase or hiding beat |
| Rua de Cima | 2.5 m | west ↔ east edge on T3 | upper loop, skyline views |

**Organic character:** lanes change width (3.0 → 2.0 → 1.2 m), bend around plots, step up and down between terraces, and pass under balconies and cables. No two routes are parallel for long.
**Loops:** (1) street → Escadaria → Beco da Casa → Beco do Mercado → street; (2) street → Beco do Mercado → market roof → Escada Leste → street; (3) home → side passage → Largo → Escadaria → Beco da Casa → home. Home is always reachable two ways.
**Clearances:** main routes ≥ 2.0 m; shortcuts ≥ 1.2 m (close camera mode there); headroom ≥ 2.2 m under awnings, balconies and cables; props stay against walls (validated earlier with the Unity capsule sweep).

## 4. Enterable buildings (only two)
| ID | Building | Size (outer) | Entry | Interior (plan level) |
|---|---|---|---|---|
| **H1** | **Casa do Jogador** (existing hero house) | 6.0 × 6.4 m, 2 floors (third level unfinished, inaccessible) | front door from Beco da Casa; internal L-shaped stair; the exterior stair stays as a secondary entrance | Family of 5. **Ground:** living room + kitchen 17.2 m², parents' bedroom 7.4 m², shared bathroom 3.2 m², internal stair. **First floor:** siblings' shared bedroom 12.0 m², protagonist's bedroom 5.9 m², hall, storage 3.7 m². Checked against the real shell: `docs/PLAYER_HOME_PLAN.md` (v2). |
| **M1** | **Mercadinho** | 9.5 × 7.6 m, 1 floor | roll-up shutters to the street | shop floor ~8 × 5 m, aisles 1.3–1.5 m, counter with owner NPC, fridge, shelves; stockroom door locked; roof = public walkway (Laje do Mercado) |

Third-person note: real favela rooms are small. The home keeps ≥ 0.9 m doorways and ≥ 2.7 m clear room width where possible; interiors will need a tighter camera setup (tested in the blockout phase).

## 5. The player home (H1) — why it stands out and still belongs
**Intent:** *a poor family's home, limited in money but rich in care, effort and lived-in identity.* Same brick, plaster, concrete, bars and corrugated metal as its neighbours. What sets it apart is **care, composition and personal traces**, never wealth.

**Why the existing hero house:** it is the approved quality benchmark and already has the right favela grammar (raw-brick ground floor, painted first floor, balcony, exterior stair to a separate upper door, unfinished top storey, rooftop tank). Its place on the Terrace 1 edge makes it visible from the street, the Mirante at the street railing (E8), the Escadaria landing (E4) and the market roof (E6) — the dashed red sightlines in the drawing.

**Landmark rules**
1. **A recognisable combination, not an exclusive colour:** turquoise may appear on other houses; the home is identified by sun-faded turquoise over exposed brick together with its personal family details. The street-facing wall was repainted by hand, one coat; the roller edge shows where the paint ran out on the side wall, which stays older and more faded.
2. **A view opening:** one lowered section of the parapet in front of the home with a simple hand-painted iron railing, so the doorstep is seen from the street below (the only planned change to the existing block wall, done later with approval).
3. **A recognisable silhouette:** rooftop water tank, laundry line on the roof terrace, a climbing vine and the small door awning — an outline no other house has.

**Exterior design elements** (cheap, reused or hand-made)
- **Memorable front entrance:** door repainted muted coral with a hand-painted "Nº 47" and a small flower motif; an improvised awning of translucent corrugated sheet on bent rebar brackets with a wire-tied wooden prop; the step clad in **"caquinhos"** (broken red/yellow/black tile mosaic, a classic low-cost Brazilian finish); doormat; a wall lamp with its cable neatly clipped; a doorbell with a hand-written label.
- **Sitting area (E1):** a plank bench on concrete blocks and two mismatched plastic chairs under the awning, facing the view over the parapet — the place for family scenes.
- **Plants:** espada-de-são-jorge in old paint cans beside the door (a common protective tradition), herbs in cut PET bottles on the sill, pots on the balcony, a chuchu/passion-fruit vine on a wire trellis from the door to the balcony.
- **Deliberate composition:** aligned windows, an off-white hand-rendered surround around the door on the raw-brick ground floor, bars painted off-white (neighbours' bars are rusty), curtains in every window (coral stripes, lace café curtain).
- **Maintenance, not money:** cracks filled with cement and painted a slightly different turquoise, a new PVC gutter piece joined to the old galvanized pipe, a taped window pane, a patched roof sheet; the alley in front is swept while neighbours' fronts have clutter.
- **Story traces:** faded festa junina flags on the roof terrace, a kite caught on the nearby cable, chalk height marks on the inner door jamb, warm light behind the curtains at dusk.
- **Unfinished on purpose:** raw-brick top storey with starter bars (the family is still building), single-coat paint, visible repairs. No facade tiles, no new windows, no glass balustrades, no polished surfaces, no designer symmetry.

**Detail budget:** A-tier, about 1.5× the dressing of a B-tier neighbour, built from the same modular kit plus a small set of new reusable props (paint-can and PET planters, vine cards, awning module, mosaic step decal, hand-painted decals in the decal atlas). Neighbours carry neglect markers (rust streaks, peeling, clutter); the home carries care markers.

## 6. Buildings by zone (19 residential + market)
| Zone | Buildings | Tier |
|---|---|---|
| Existing block (T1) | H1 player home, H2 Armarinho, H3 pink house, H4 blue house | A, B, B, B |
| Street level | R04 house with closed workshop, M1 Mercadinho, R11 | B, A (market), B |
| T1 west | R05, R06, R07, R08 | C, B, B, B |
| T1 east | R09 (overlooks the market roof), R10, R12 | B, C, C |
| T2 | R14 and R15 frame the Largo, R16; vacant lot P3 | B, B, C |
| T3 skyline | R18, R19, R20 façade shells | C |
Tier B = full exterior on route-facing sides (Pass A/B standard, exterior only); tier C = cheap façade shells and back faces.

## 7. NPC interaction and scripted-event spaces
| ID | Place | Use |
|---|---|---|
| E1 | Doorstep of the home | family conversations; start / end of the day |
| E2 | Market counter | shop owner: buying, gossip, errands |
| E3 | Largo | small gatherings, neighbours talking, short scripted moments |
| E4 | Escadaria landing (T1) | chance encounters; first view of the home |
| E5 | Sidewalk under the home's wall | street vendor, waiting spot |
| E6 | Laje do Mercado | rooftop talk at sunset facing the home |
| E7 | Beco Estreito | shortcut, hiding or chase beat |
| E8 | Mirante at the street railing | view back up to the home; edge of the future map |

## 8. How the existing 15 × 15 m block fits
- Placed **unchanged** at offset (22, 14, +2.4): its alley becomes **Beco da Casa** on the Terrace 1 edge; its retaining wall becomes the terrace edge above the widened sidewalk.
- Keeps all four houses, materials, decals, windows, passages and poles; validated assets (M_* materials, window module, decal rules, Pass B face-recorder pipeline, Unity import pipeline) are reused for the new houses.
- Later geometry changes (each with approval, in a new versioned file — `favela_stage1_v4_passB.blend` is never edited):
  1. extend the retaining wall 2.4 m down to the street;
  2. lowered parapet + railing in front of the home;
  3. extend Beco da Casa west to the Escadaria and connect its east end to the Beco do Mercado;
  4. replace the block's flat ground with Terrace 1 terrain; reconnect cables to the wider pole network;
  5. player-home interior, short roof stair and exterior identity props;
  6. open the gap between houses 3 and 4 into the Escada do Largo.

## 9. Connection to the future 150 × 150 m map
| ID | Edge | z | What continues |
|---|---|---|---|
| C1 / C2 | west / east | 0.0 / +1.0 | Rua Principal |
| C3 / C4 | south | −2.0 | public stairs down the hill through gaps in the street wall (x 25–28, x 47–50) |
| C5 / C6 | west / east | +4.8 | Rua do Largo |
| C7 / C8 | west / east | +7.2 | Rua de Cima |
| C9 | north | +7.2 | Escadaria continues up the hill |
| C10 | north | +7.2 | Beco Estreito continues |
Rules: every connection is an existing route at the map edge with its terrace height fixed, so the bigger map can be built around the 60 × 60 area without moving it. The large community places (court, landmark tower, school, church) will be placed outside this area later; nothing in this phase depends on their position.

## 10. Production phases (each ends at an approval gate)
1. **L1 Blockout + walk test:** terraces, street, all stairs and paths, grey building volumes and colliders generated from `layout_60x60.json`; Unity walk test with a built-in CharacterController (no extra packages): route continuity, stair feel, alley camera, sightlines to the home.
2. **L2 Player home:** interior rooms, exterior identity pass, Blender renders + Unity check.
3. **L3 Market** interior and the Largo.
4. **L4 Neighbours:** B-tier houses through the Pass B pipeline (exterior only), C-tier shells.
5. **L5 Dressing and events:** cable network, props, NPC/event markers, lighting; first Unity performance baseline.

## 11. Open questions for the user
1. Player-home questions (resolved in floor plan v2: internal stair, sign removed, storage kept, third level inaccessible): see `docs/PLAYER_HOME_PLAN.md`.
2. House number "47" and the market name are placeholders (user: keep as placeholders; do not finalise story-significant names).
3. Decided by the user: family of 5 (parents + 3 children); turquoise is not exclusive to the home.

## 12. Checks done on this plan
- `python src/layout60_plan.py`: 19 residential buildings (A 1, B 11, C 7) + market; enterable: H1, M1 only.
- Automatic overlap test: no building, stair, path or open space intersects another (only the intended path junctions A3/A4 and A6/A7 touch).
- Stair geometry: 2.4 m rise = 13–14 risers of 0.17–0.18 m over ~3.6 m run; 1.2 m rise = 7 risers.
- Not verified yet: walkability, camera behaviour and sightlines in 3D — the purpose of phase L1.
