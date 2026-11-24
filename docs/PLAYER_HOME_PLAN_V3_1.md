# Player Home (H1) — plan v3.1 (footprint 6.80 x 7.00 m APPROVED; refinements applied and BUILT in `favela_stage1_v6_home.blend`)

Supersedes the room layout in `docs/PLAYER_HOME_PLAN_V3.md` (the approved 6.80 x 7.00 m footprint and the ground-floor concept are unchanged).
Data (single source of truth for plan checker and Blender builder): `src/home_v31_layout.py` · Checker: `src/player_home_plan_v31.py` · Drawing: `docs/player_home/v3_1/player_home_plan_v31.svg` · Numbers: `docs/player_home/v3_1/player_home_plan_v31.json`.

## The two requested refinements
**1. First-floor efficiency.** v3: hall + corridor 12.4 m² next to a 6.8 m² protagonist room. v3.1: **10.97 m²** hall + corridor, of which the hall proper (stair top, balcony door, east door) is 6.5 m², a 1.7 m² pocket and a corridor narrowed from 1.50 to **1.00 m** (protagonist door, corridor-end window, rail-free because the stairwell wall is solid). The freed area went to the rooms behind it:
| First floor | v3 | v3.1 |
|---|---|---|
| Irmãos (two beds) | 13.0 m² | **14.36 m²** (3.78 x 3.80) |
| Protagonista (modest, still the smallest bedroom) | 6.8 | **6.89** (2.61 x 2.64) |
| Depósito (small storage) | 4.3 | **3.93** (1.49 x 2.64) |
| Hall + corridor | 12.4 | **10.97** |
The protagonist's room did **not** grow in practice (parents' room is 8.16 m²); the siblings' room, which has two users, took the extra area.

**2. Circulation >= 0.80 m on the main routes.** Furniture placeholders were re-arranged (coffee table, dining set, bath door moved to the alcove side, end chair moved, beds spaced, wardrobe moved off the bed corner) and measured with a furniture-aware capsule test (`player_home_plan_v31.py`, 2.5 cm grid, doors modelled 0.80 m):
- 11 of 14 routes read **0.85-1.00 m** or better; **0.78 m** are the three routes limited by the 0.80 m doors themselves (entrance->parents inside, entrance->bath, hall->siblings/protagonist) and 0.75 m for hall->storage (door + bed-end corner). Nothing is below 0.75 m any more (v3 had two 0.60 m places).
- Dining end chair and sofa/coffee table positions are the only furniture that were moved; no room grew.
Other ground-floor changes: bath door now opens from the alcove (north wall) instead of the dining area; the "closet" door was dropped because the space under the upper stair flight is open to the alcove at its high (south) end and only has headroom for the first ~1.3 m (it is a storage niche, not a room).

## Final dimensions
Outer **6.80 x 7.00 m** (x 1.20-8.00, y 3.60-10.60 local; +0.80 west, +0.60 north), walls 0.22, partitions 0.12, floor-to-floor 3.10, ceilings 2.90 / 2.80 m clear.
| Ground | Area | | First | Area |
|---|---|---|---|---|
| Sala + jantar (living west, dining centre, alcove east) | 18.09 m² | | Irmãos | 14.36 m² |
| Cozinha (open to the sala) | 7.65 m² | | Protagonista | 6.89 m² |
| Quarto dos pais | 8.16 m² | | Depósito | 3.93 m² |
| Banheiro | 3.33 m² | | Hall + corredor | 10.97 m² |
| Escada (L, 0.90 m wide) | 4.19 m² | | Vão da escada | 3.51 m² |
Living + dining + kitchen = **25.7 m²** (was 17.2 in v5).

## Not changed
Front facade, front door, balcony, east door, exterior stair, terrace and unfinished second storey stay in place. The old front-left column remains as the visible seam of the extension (new west bay in raw-brick ground floor + pale plaster first floor).
