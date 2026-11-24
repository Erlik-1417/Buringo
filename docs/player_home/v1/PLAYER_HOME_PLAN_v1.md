# Player Home (H1) — Floor Plan and Room Allocation (PROPOSAL)

Status: **proposal for approval, 2026-11-16. Plan only: no furniture, no interior geometry, no file changed.**
Drawing: `docs/player_home/player_home_plan.svg` · Data + check report: `docs/player_home/player_home_plan.json` · Source: `src/player_home_plan.py`.
Building: `BLD_Residential_001` (the approved hero house). Coordinates are local block coordinates; world = local + (22, 14, +2.4) in the 60 × 60 layout.

## Household (decided by the user)
Mother, father and three children including the protagonist: 5 people. One sibling dies later in the story; timing, circumstances and identity are **not decided** and nothing in this plan assumes them. The siblings' room is simply a shared room for two.

## The real shell (recorded from `src/build_stage1.py`, not retyped)
| | Value |
|---|---|
| Outer footprint | 6.00 × 6.40 m, walls 0.22 m |
| Inner clear footprint, both floors | **5.56 × 5.96 m = 33.1 m² per floor** |
| Ground floor | floor z 0.00, ceiling 2.90 (clear 2.90 m) |
| First floor | floor z +3.10, ceiling 5.90 (clear 2.80 m), slabs 0.20 m |
| Vertical link | existing **exterior** stair on the east side: 17 risers × 0.182 m, treads 0.28 m, width 0.90 m, landing at z +3.10 in front of the first-floor east door |
| Above | roof slab at z +6.10: west half is an open terrace, east half is the unfinished raw-brick third level (not part of the interior in this plan) |

## Room allocation (5 required spaces + circulation)
| # | Space | Floor | Size (clear) | Area | Existing windows / doors it uses |
|---|---|---|---|---|---|
| 1 | **Sala + cozinha** (living room + kitchen, L-shaped) | ground | front band 3.84 × 2.76 + back band 3.04 × 3.20 | **22.1 m²** | front door, front window 1.00 × 1.10; kitchen zone along the back wall (new window C1) |
| 2 | **Quarto dos pais** (parents' bedroom) | ground | 2.40 × 3.08 | **7.4 m²** | back window 0.60 × 0.70, side window 0.40 × 0.40 |
| 3 | **Banheiro** (shared bathroom) | ground | 1.60 × 1.60 | **2.6 m²** | small high front window 0.40 × 0.35 (already there) |
| 4 | **Quarto dos irmãos** (siblings' shared bedroom) | first | 2.98 × 4.28 | **12.8 m²** | front window 1.00 × 1.00, side window 1.00 × 1.00 |
| 5 | **Quarto do protagonista** | first | 2.46 × 2.96 | **7.3 m²** | east window 1.00 × 1.00, back window 0.60 × 0.70 |
| – | Corredor (landing between stair door and balcony) | first | 2.46 × 2.88 | 7.1 m² | east entrance door, balcony opening |
| – | Quartinho de guardados (storage, reached from the siblings' room) | first | 2.98 × 1.56 | 4.6 m² | none |

Interior partitions 0.12 m; interior doors 0.70–0.80 m clear. Total: 3 bedrooms, 1 living/kitchen, 1 bathroom.

**Why this arrangement is believable:** the parents and the wet rooms (kitchen, bathroom) are on the ground floor where the plumbing meets the street; the children sleep in the upper storey that was added later (the "puxadinho"), reached by the outside stair, which is how many favela houses grow. The protagonist's room is the smallest bedroom but has two windows, one facing the stair and the alley.

## Automatic checks (all passed, 0 errors)
- Every room lies inside the real inner shell; no two rooms overlap.
- **All 11 existing exterior openings of the two floors land in exactly one room** (table in the JSON).
- Every interior door connects the two rooms it claims; every room is reachable from its floor's entrance; every bedroom has a window.

## What does not fit yet (found by the check)
1. **Two first-floor openings are only 1.80 m high**: the east entrance door and the balcony opening (z 3.10–4.90). The player is 1.8 m tall, so both need raising to 2.10 m (changes C2, C3).
2. **The kitchen has no window**: one new opening in the back wall (C1).
3. **The front door is a closed slab** today and must become an openable door (C4).
4. **The roof terrace has no access**: a short stair or ladder from the first floor is needed if the terrace is to be used (position to be chosen in the modelling phase).
These are changes to the approved hero house, to be made later in a new versioned file, with approval.

## Exterior identity (updated per user)
Turquoise may appear on other houses. The player home is recognised by its **combination**: sun-faded turquoise upper storey over exposed brick, plus the personal family details (hand-painted door and number, mosaic step, improvised awning, bench and chairs, plants and vine, visible repairs, swept doorstep). "Nº 47" and the market name remain placeholders.

## Questions that are yours to decide (not decided here)
1. **No indoor stair:** the children reach the bathroom and kitchen by the outside stair. Believable and cheap, but it shapes daily-life scenes. Keep it, or add an internal stair (costs about 3 m² of the living room and a slab opening)?
2. **"Aluga-se quarto" sign:** with five people using every room, should the sign stay (and which space would be for rent), be removed, or be kept as an old leftover?
3. **Storage room (4.6 m²):** keep as storage, merge into the siblings' room, or reserve it for something else?
4. **Unfinished third level:** leave as an unfinished shell (current plan), or should it be reachable?

## Next step after approval
Model the interior shell only (partitions, door openings, the four exterior changes), then walk it in Unity to test camera and clearances before any furnishing.
