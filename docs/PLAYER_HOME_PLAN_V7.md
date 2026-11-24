# Player Home v7 — targeted interior correction of v6

Footprint unchanged (**6.80 x 7.00 m**, inner 6.36 x 6.56 m, same exterior, front door, balcony, east door, exterior stair and internal L stair). Only the interior distribution and a few window positions changed.
Data (single source): `src/home_v7_layout.py` · checker + drawing: `src/player_home_plan_v7.py` → `docs/player_home/v7/player_home_plan_v7.{svg,json}` · Blender: `src/build_home_v7.py` → `favela_stage1_v7_home.blend` (built from the untouched v5 file exactly like v6; v6 and all earlier files untouched).

## What was wrong in v6 (your review) and what changed
| Problem | v7 |
|---|---|
| Entrance area undefined, walls between entrance and living room, bathroom blocking the front-east corner | The bathroom moved to the **back** (next to the parents' room). Ground floor interior walls are now only: parents' room, bathroom, stair enclosure. The front door (x 3.0-3.9) opens straight into **one open room of 27.8 m²**: living (west, sofa + TV, window), dining (centre, table for five), kitchen (east/front-east: L counter along the east and front walls, windows on both) |
| Kitchen behind a wall | Kitchen is part of the open room (no wall); east wall gets a new kitchen window (0.80 x 0.90 m) |
| Under-stair storage | A **pantry under the upper stair flight**: 0.70 x 1.70 m opening in a low wall at the stair's high end; the space behind has shelf depth 1.8 m (headroom falls from 1.85 to 1.3 m, so it is a cupboard, not a room) |
| Upstairs storage room reached through the siblings' room | Replaced by a **multiuse room** with its own door |
| Rooms upstairs must open onto circulation | New **0.90 m corridor** along the middle of the back half; siblings (from the hall), multiuse and protagonist (from the corridor) each have an independent 0.80 m door |

## Ground floor (clear sizes between faces)
| Space | Size | Area |
|---|---|---|
| Open living + dining + kitchen | front band 6.36 x 3.50 m + back strip 2.96 x 1.0 + stair lobby 1.44 x 1.1 | **27.8 m²** (v6: 25.7) |
| Parents' bedroom (door on the east side, so the sofa wall stays free) | 2.26 x 2.94 | 6.6 (v6: 8.2) |
| Bathroom (door from the open room) | 1.40 x 2.00, high window in the back wall | 2.8 (v6: 3.3) |
| Stair (L, 0.90 m, unchanged) + pantry under it | – | 4.2 |
**Trade-offs:** the parents' room (-1.5 m²) and the bathroom (-0.5 m²) are smaller than in v6 — that is the price of the open living room without enlarging the house. The bathroom is a compact 1.4 x 2.0 m (WC, basin, 0.8 x 0.8 shower). Both still meet your "believable, modest" brief; I did not enlarge the footprint.

## First floor
| Space | Size | Area |
|---|---|---|
| Irmãos (two beds) — door from the hall | 3.78 x 2.72 | 10.3 (v6: 14.4) |
| Multiuse (desk 0.6 x 1.2, chair, cabinet, window) — own door | 2.50 x 2.70 | 6.75 (replaces the 3.9 m² storage) |
| Protagonista — own door | 2.72 x 2.70 | 7.3 (v6: 6.9) |
| Hall + pocket | 2.46 x 2.66 + 1.44 x 1.08 | 8.1 |
| Corridor (0.90 m wide, window at its west end) | 3.90 x 0.90 | 3.5 |
The siblings' room lost 4 m² because the corridor now cuts across the back half: this is the minimum that gives three independent doors in a 6.4 m wide house.

## Verification
- **Plan checker (furniture placeholders, capsule test):** all 17 main routes ≥ 0.78 m (door-limited routes read 0.78 = the 0.80 m doors; open-room routes 0.85-1.00 m); camera free-space on the ground floor 58 % at 1.3 m / 43 % at 2.0 m (v6: 55 % / 37 %).
- **3D (Blender ray casts) 28/28, Unity build 16/16, Play Mode 60/60:** see `docs/UNITY_HOME_V7.md` and `previews/home_v7/validation_v7.json`.
- Furniture placeholders exist only in the plan checker/drawing; there are no furniture assets in Blender or Unity.
