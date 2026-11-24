# Player Home (H1) — Floor Plan v2 with Internal Stair (PROPOSAL)

Status: **v2 APPROVED by the user on 2026-11-16. Plan only: no furniture, no interior geometry, no Blender or Unity file changed.**
Drawing: `docs/player_home/player_home_plan.svg` · Data + check report: `docs/player_home/player_home_plan.json` · Source: `src/player_home_plan.py` · Previous version: `docs/player_home/v1/`.
Building: `BLD_Residential_001` (the approved hero house). Local block coordinates; world = local + (22, 14, +2.4) in the 60 × 60 layout.

## Household (decided by the user)
Mother, father and three children including the protagonist: 5 people. One sibling dies later in the story; timing, circumstances and identity are not decided and nothing here assumes them.

## User revisions applied in v2
| # | Request | Result |
|---|---|---|
| 1 | Internal staircase, realistically dimensioned | L-shaped stair in the north-east corner; fits (details below). Real cost ≈ **7.2 m²**, not 3 m² |
| 2 | Remove the "Aluga-se quarto" sign | Planned change C6 (sign board + lettering removed from the facade) |
| 3 | Keep the small storage room | Kept, 3.7 m², entered from the siblings' room |
| 4 | Third floor stays inaccessible | No stair or door leads to it or to the roof; it remains an unfinished shell |
| 5 | 1.80 m openings → about 2.10 m | Both raised to 2.10 m (C2, C3); 0.70 m of wall remains under the slab for a lintel |
| 6 | Kitchen window | New window in the back (north) wall, 0.80 × 0.90 m (C1) |
| 7 | Functional front door | Existing 0.90 × 2.25 m opening becomes a hinged door opening inwards (C4) |
| 8 | Three bedrooms | Parents, protagonist, shared siblings' room |
| 9 | Protagonist's room modest and compact | 5.9 m² (2.09 × 2.80 m), the smallest bedroom, one small window |

## The real shell (recorded from `src/build_stage1.py`)
Outer 6.00 × 6.40 m, walls 0.22 m; **inner clear 5.56 × 5.96 m = 33.1 m² per floor**. Ground floor z 0.00–2.90, slab 0.20, first floor z 3.10–5.90. Floor-to-floor **3.10 m**.

## Internal stair
| | |
|---|---|
| Shape | L: 3 treads heading east along the back wall → 0.85 × 0.85 m corner landing (+0.73 m) → 12 treads heading south along the east wall → arrives in the first-floor hall |
| Risers / treads | 17 × 0.182 m / 0.25 m (2R + T = 0.615, inside the 0.60–0.64 comfort rule); pitch 36° |
| Clear width | 0.85 m |
| Headroom | minimum 2.35 m (under the slab at the third tread); the upper flight and landing are under the slab opening |
| Ground footprint | 3.9 m² (the space under the upper flight becomes a closet reached from the kitchen side) |
| Slab opening | 0.85 × 3.85 m = 3.3 m² along the east wall; needs edge beams (C5) |
| Approach / arrival | 0.85 m clear in front of the first riser (kitchen aisle); top step arrives on a hall 2.11 m deep |
| Daylight | the existing east window (first floor) sits in the stair opening and lights the stair |

The existing **exterior stair is kept** as a secondary entrance to the first floor; it needs no change.

## Room allocation
| Space | Floor | Clear size | Area | v1 → v2 |
|---|---|---|---|---|
| **Sala + cozinha** (living + kitchen) | ground | living 3.84 × 2.76 m + kitchen 2.07 × 3.20 m | **17.2 m²** | 22.1 → 17.2 |
| **Quarto dos pais** | ground | 2.40 × 3.08 m | **7.4 m²** | unchanged |
| **Banheiro** (shared) | ground | 1.60 × 1.99 m | **3.2 m²** | 2.6 → 3.2 |
| Internal stair + under-stair closet | ground | – | 3.9 m² | new |
| **Quarto dos irmãos** (shared, 2 beds) | first | 2.98 × 3.04 m + 2.38 × 1.24 m | **12.0 m²** | 12.8 → 12.0 |
| **Quarto do protagonista** | first | 2.09 × 2.80 m | **5.9 m²** | 7.3 → 5.9 |
| Hall (stair top, balcony door, east door) | first | 2.46 × 2.11 m + 1.49 × 0.93 m | 6.6 m² | 7.1 → 6.6 |
| Quartinho de guardados (storage) | first | 2.38 × 1.56 m | 3.7 m² | 4.6 → 3.7 |
| Stair opening | first | 0.85 × 3.85 m | 3.3 m² | new |

Interior partitions 0.12 m; interior doors 0.70–0.80 m. Daily life now happens indoors: bedrooms upstairs, kitchen, bathroom and parents downstairs, joined by the internal stair that starts in the kitchen.

## Trade-offs of adding the stair
- **Living room + kitchen lose 4.9 m²** (22.1 → 17.2). The living part is 3.84 × 2.76 m; the kitchen is a 2.07 m wide zone whose aisle is also the way to the stair. Tight for five people, but believable for a 33 m² favela floor.
- The protagonist's room shrinks to 5.9 m² and keeps only the small back window (0.60 × 0.70 m), which also matches the "modest" brief.
- The first-floor slab needs a 3.3 m² opening with edge beams.
- Rooms are small for a third-person camera (the stair is 0.85 m wide, the storage door 0.70 m): this must be walk-tested in Unity before furnishing.

## Alternatives considered (not chosen)
| Option | Why not |
|---|---|
| Straight flight along the east wall | Needs 4.0 m of run plus landings: it arrives in the far north-east corner, so the first floor needs an extra corridor back to the balcony and east door (about 12 m² of circulation upstairs) |
| Straight flight in the middle of the house | Circulation upstairs is small, but it cuts the ground floor into narrow strips: the living room becomes a 1.1–2.0 m deep band |
| U-shaped (dog-leg) stair | About 4.9 m² on each floor (9.7 m² total), the most expensive |
| Winder steps instead of the corner landing | Saves about 0.5 m, but is unsafe and awkward for a game character |

## Automatic checks (all passed, 0 errors)
- Every room and stair part lies inside the real inner shell; nothing overlaps (allocated 31.7 / 31.4 m² of 33.1 m² per floor; the rest is partitions).
- Stair: reaches +3.10 m exactly, riser ≤ 0.19 m, comfort rule met, headroom ≥ 2.00 m on every step, landing and approach at least one stair width, arrival on a hall landing.
- **All 12 exterior openings (11 existing + the new kitchen window) land in exactly one room**; both raised doors are 2.10 m with lintel space; no exterior door opens into the stair opening.
- Every interior door connects the rooms it claims; **the whole house is reachable from the front door through the internal stair**; every bedroom has a window.

## Planned changes to the approved house (later, each with approval, in a new versioned file)
C1 new kitchen window (back wall) · C2 east door 1.80 → 2.10 m · C3 balcony opening becomes a 2.10 m door (bars become a gate) · C4 working front door · C5 slab opening for the stair · C6 remove the "Aluga-se quarto" sign.

## Exterior identity (unchanged from the last decision)
Turquoise may appear on other houses; the home is recognised by the combination of sun-faded turquoise over exposed brick and its personal family details. "Nº 47" and the market name remain placeholders. With the sign removed, the facade no longer carries a "room for rent" story.

## Not verified yet
Camera behaviour, door swings and stair feel in 3D; structural detailing of the slab opening. Next step after approval: model the interior shell only (partitions, stair, door openings, the six changes), then walk it in Unity before any furnishing.
