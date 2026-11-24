# Player Home (H1) — Interior Space & Gameplay Revision, plan v3 (PROPOSAL, awaiting approval)

Status: **analysis + plan only (2026-11-17). No Blender, Unity, FBX or texture file was touched.**
Drawing: `docs/player_home/v3/player_home_plan_v3.svg` (current vs proposed, both floors, furniture placeholders) · Data/checks: `docs/player_home/v3/player_home_plan_v3.json` · Source: `src/player_home_plan_v3.py` (plain Python; rerun with `python src/player_home_plan_v3.py`).
Coordinates are local block metres (x east, y north = back). World = local + (22, 14). Furniture is a planning placeholder, not an asset.

## 1. Current house and why it feels cramped
Outer 6.00 x 6.40 m (walls 0.22), inner 5.56 x 5.96 = **33.1 m² per floor**, floor-to-floor 3.10 m.

| Space | Now | Problem |
|---|---|---|
| Sala + cozinha (ground) | 17.2 m², L-shaped; living part 3.84 x 2.76 | One L-shaped room holds living, kitchen, dining and the way to the stair. Largest free circle only **2.8 m** across; the kitchen aisle is also the stair approach, so nowhere reads as "the family room". No space for a dining table at all |
| Parents / bath | 7.4 / 3.2 m² | Acceptable |
| Protagonist room | 5.9 m² (2.09 x 2.80) | Smallest room, camera has ~1 m of back-space |
| Siblings 12.0, hall 6.6, storage 3.7 | fine | The first floor wastes 3.3 m² on the void and 6.6 on the hall; the ground floor pays for it |
| Interior doors | 0.70 m (D1, D2, D4, D5), 0.80 m (some) | A capsule of 0.60 m barely passes; the user also saw them as narrow |

Root causes, in order of weight:
1. **Programme vs. area.** A comfortable ground floor needs about 41 m² (living ~10-11, kitchen ~6-7, dining ~4, parents ~8, bath ~3.2, stair ~4.2, partitions) — the shell gives 33.1. Moving rooms around inside the same shell cannot close an 8 m² gap; we tested the idea: the first floor could give nothing back without breaking the approved rooms (storage, 3 bedrooms, hall, stair void).
2. **The stair costs 7.2 m² and sits in the middle of the circulation** (approved in v2, justified, but it squeezed the living room by 4.9 m²).
3. **Camera.** The Unity indoor camera follows at 1.3 m (minimum 0.30 m). In a room 2.8 m across it constantly meets a wall behind the player. Measured on the old plan (walls only, no furniture): from only **43 %** of standing positions on the ground floor is a camera 1.3 m behind free in an average heading, and **22 %** at 2.0 m. A larger house helps, but the camera must change too (section 6).

Rearranging alone is **not enough**; a modest enlargement is justified.

## 2. Recommended exterior (enlargement)
**Outer 6.80 x 7.00 m (was 6.00 x 6.40): +0.80 m to the west, +0.60 m to the north. Inner 6.36 x 6.56 = 41.7 m² per floor (+8.6 m², +26 %).** Same 2 storeys, same 3.10 m floor-to-floor, same unfinished terrace level.
- East and south facades, front door, balcony, east door, exterior stair and the L stair corner stay where they are (translated 0.60 m north inside the new back wall). The turquoise/brick front, balcony and street identity are unchanged.
- The addition reads as a *puxadinho*: the extra bay on the west/back is built later, with a slightly different plaster tone and a visible construction seam (brick left bare at the corner) — this supports "gradually extended and lovingly maintained", not wealth. Same flat slab roof, same materials, no new storeys, nothing modern.
- West wall (x 1.20) and back wall (y 10.60) are rebuilt; the existing west/back openings are re-placed, none is lost.

## 3. Revised ground-floor plan (clear sizes between partition faces)
| Space | Clear size | Area | Was |
|---|---|---|---|
| **Sala + jantar** (living west, dining centre, alcove east) | 4.70 x 3.44 + alcove 1.60 x 1.30 | **18.2 m²**; living zone ≈ 2.9 x 3.4 | part of 17.2 |
| **Cozinha** (open to the sala on its south side, L counter) | 2.56 x 3.00 | **7.8 m²** (incl. stair foot) | part of 17.2 |
| **Quarto dos pais** | 2.72 x 3.00 | **8.2 m²** | 7.4 |
| **Banheiro** | 1.60 x 2.08 | **3.3 m²** | 3.2 |
| **Escada** (L, NE corner, 0.90 m wide) | 3 treads along the back wall + 0.90 x 0.90 landing + 12 treads south | 4.2 m² (+ closet under the upper flight, door 0.80 from the kitchen) | 3.9 |
Living + dining + kitchen = **26.0 m² vs 17.2 (+51 %)**. The living room is a distinct zone: west part, floor tile/rug change, TV on the front wall, sofa along the parents' wall; the kitchen is separated by the counter run, a floor-material change and a half-height pilaster/peninsula at the mouth (not a wall) so it stays visible.

## 4. Revised first-floor plan
| Space | Clear size | Area | Was |
|---|---|---|---|
| **Quarto dos irmãos** (two beds, wardrobe, chest) | 3.78 x 3.44 | **13.0 m²** | 12.0 |
| **Quarto do protagonista** (bed, small wardrobe; one small back window) | 2.28 x 3.00 | **6.8 m²** (smallest bedroom; parents 8.2) | 5.9 |
| **Depósito** (door from the siblings' room, shelves) | 1.44 x 3.00 | **4.3 m²** | 3.7 |
| **Hall + corredor** (stair top, balcony door, east door, door to the protagonist, window at the corridor end) | hall 2.46 x 2.66 + corridor 1.50 x 3.90 | 12.4 m² | 6.6 |
| Stair void | 0.90 x 3.90 | 3.5 m² | 3.3 |
The 1.50 m corridor runs alongside the stair void (guard rail 1.0 m, rail along x 6.82), reaches the protagonist's door and ends at the existing back window (moved to x 6.0-6.6 on the new back wall). The corridor is deliberately generous: it is the second camera-friendly space and the natural stage for family scenes upstairs.

## 5. Furniture placement (placeholders, see the SVG)
Ground: TV unit 1.10 x 0.40 on the front wall; small sofa 1.75 x 0.86 against the parents' wall (TV-to-sofa 2.1 m); coffee table 0.8 x 0.45; dining table 0.85 x 1.40 with 4 side chairs + 1 end chair; kitchen: fridge 0.65, stove/sink run 0.6 deep along the west wall, 0.6 counter along the back wall; parents: double bed 1.40 x 1.90 + wardrobe 0.55 x 1.2; bath: WC, basin, shower 0.8 x 0.8.
First: siblings: two 0.9 x 1.9 beds with a chest between and a wardrobe; protagonist: single bed 0.9 x 1.9, small wardrobe; storage: shelves.

## 6. Verification (automatic, `player_home_plan_v3.py`; capsule radius = half the clear width)
- Every room fits inside the new inner shell; no two rooms overlap; furniture stays inside its room.
- **Connectivity with furniture and 0.60 m clear capsule: ground floor and first floor are fully connected** (front door → sofa, table, bath, parents, kitchen, stair foot, alcove; hall → siblings, storage, protagonist, corridor, balcony). Measured passage widths (0.1 m steps, furniture as solid): entrance→table 0.7, entrance→parents' door 0.7, sala→kitchen 0.7, kitchen→stair foot 0.8, sala→bath **0.6**, hall→siblings **0.6** (between the two beds), hall→storage 0.7, hall→protagonist 0.7.
  The 0.6 m results are the tight spots: the bath path passes the dining end chair and the siblings' path passes between the beds. Chairs and beds are movable props, so this is a *furniture-density* warning, not a wall problem; fix when furnishing (drop the end chair / bench instead of a chair).
- Old plan, **no furniture**: 0.80 m clear fails (doors 0.70); with furniture the sofa/table do not fit at all.
- Doors: all interior doors become **0.80 m clear x 2.10 m** (frames not modelled in the plan; opening 0.80 between faces). Front 0.90 x 2.25, east and balcony 2.10 high (unchanged from v5).
- **Stair** (L, kept from v2, now 0.90 m wide instead of 0.85): 17 risers 0.182 m, 0.25 m treads (2R+T = 0.615), headroom ≥ 2.35 m, landing 0.90 x 0.90, approach 0.9+ m through the kitchen aisle, arrives on the hall. Slab opening 0.90 x 3.90 m, edge beams as before. Not re-simulated geometrically; same shape and rise, only 0.05 m wider and 0.60 m further north.
- **Camera** (free-camera fraction = share of standing positions where a sphere camera r 0.2 m is free this far behind the player, averaged over 16 headings; walls only):
  | | old | new |
  |---|---|---|
  | ground, 1.3 m | 43 % | 54 % |
  | ground, 2.0 m | 22 % | 38 % |
  | first, 1.3 m | 41 % | 40 % |
  | first, 2.0 m | 21 % | 24 % |
  Largest free circle (no furniture): sala 2.8 → **3.5 m**, parents 2.4 → 2.8, siblings 3.0 → 3.5, protagonist 2.1 → 2.3, kitchen 2.6.
  The first floor barely improves because its extra area went to the corridor and bedrooms stay compact on purpose. **Conclusion:** the enlargement makes the ground floor feel clearly better but does not on its own make a 3 m room fit a 1.3-3.4 m follow camera. A camera change is the cheaper, complementary fix (below).

### Camera options (trade-off)
1. Keep the follow camera but lower indoor distance to ~0.9-1.0 m, raise it to ~1.9 m height with a steeper pitch (more over-the-shoulder, less wall behind), widen FOV 60→68 indoors; hide the body only below 0.5 m.
2. Fixed/"cinematic" framing volumes in the living room and bedrooms for story scenes (conversations, family dinner): the camera is placed in a corner looking across the room; free exploration elsewhere. Cheapest way to make the living room read as the gathering space.
3. Enlarging the house alone to satisfy the follow camera would need ~4 m rooms (a 9 x 9 m footprint): rejected, it would stop being a modest favela house.
Recommended: **footprint v3 + options 1 and 2**. None changes this plan.

## 7. Compatibility with the 60 x 60 neighbourhood (`docs/layout60/layout_60x60.json`)
Old world footprint [24.0, 17.6, 30.0, 24.0] → new **[23.2, 17.6, 30.0, 24.6]**.
| Neighbour | Gap now | Gap after |
|---|---|---|
| West: R07 east wall x = 22.0 (y 18.2-24) | 2.0 m | **1.2 m** (a narrow side gap; R07 faces the beco/escadaria, nothing routes through it) |
| North: H3 south wall y = 25.6 | 1.6 m | **1.0 m** (back passage A4; the planned atalho uses A3 at x 31-32 and is unaffected) |
| South: Beco da Casa A1 (y 15.6-17.6), front door and balcony | – | unchanged (front facade does not move) |
| East: A3 passage x 31-32.4, east door landing and exterior stair | – | unchanged |
Existing streets, alleys, main route and H2/H4 are not blocked. A 1.0 m back gap is still passable but tight for a wide character; if the layout later needs A4 at 1.6 m, reduce the north extension to +0.4 m (inner depth 6.36 m) and drop the storage depth.
Needs the 60 x 60 layout v2 approval to be final; the layout JSON must be updated for H1 when v3 is approved.

## 8. Old vs new
| | Old v5 | New v3 |
|---|---|---|
| Outer | 6.00 x 6.40 | 6.80 x 7.00 |
| Inner per floor | 33.1 m² | 41.7 m² |
| Living + dining + kitchen | 17.2 m² | 26.0 m² |
| Parents / bath | 7.4 / 3.2 | 8.2 / 3.3 |
| Siblings / protagonist / storage | 12.0 / 5.9 / 3.7 | 13.0 / 6.8 / 4.3 |
| Hall + corridor | 6.6 m² | 12.4 m² |
| Interior doors | 0.70-0.80 | 0.80 |
| Dining table for five | impossible | yes |
Advantages: real living/dining/kitchen zoning, furniture fits with 0.6-0.8 m passages, wider stair and doors, richer first-floor circulation, a story-appropriate extension seam.
Disadvantages: +26 % shell area, a rebuilt west/back wall and roof, relocation of 5 openings, tighter west/north neighbour gaps, new slab/roof spans (add one column/beam line at the old west wall position), some work to regenerate the interior shell (v6).

## 9. Implementation plan (after approval only)
Blender (new versioned file `favela_stage1_v6_home.blend`, v5 kept):
1. Copy v5; extend the shell (west +0.80, north +0.60): floor slabs, roof/terrace slab, walls with a seam and a different plaster tone; relocate/add openings: living west window (y 5.0-6.0), parents' window, kitchen window (back wall, x 4.9-5.7), protagonist's small back window, corridor end window, siblings' west window.
2. Rebuild partitions from `player_home_plan_v3.json` (0.12 m, 0.80 m doors), shift and widen the stair to 0.90 m, new slab opening, closet door.
3. Update `src/build_home_interior.py` (data-driven partitions, bulbs, cameras) and `player_home_plan.py` checks; `tools/validate_blend.py --stage stage1`; one ground and one first-floor cut render.
Unity: re-export with `export_unity_test.py --scope home`, rebuild `FavelaHomeWalkTest` (automated route needs new waypoints) and `FavelaHomePlayable` (door positions/labels); test: all doors, stair, camera averages. Camera changes (distance 1.0, FOV, framing volumes) in `HybridCamera`/a small volume component, as a separate step after the layout.
No furniture assets until the shell is approved in play.

## Not verified
Everything here is 2D planning. 3D feel, camera comfort, structural detailing of the extension and the slab opening are untested. Door swing arcs vs furniture are only approximated in the drawing.
