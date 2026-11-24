# Player home v7 in Unity (2026-11-17)

**Open this scene:** `unity/FavelaURPTest/Assets/Favela/Scenes/FavelaHomeV7Playable.unity` (Unity 6000.3.12f1), press Play. Same controls as before (WASD, mouse, Shift, E, Esc). It uses the adaptive camera `HybridCameraV2` (`docs/UNITY_CAMERA_V2.md`).
Untouched: `favela_stage1_v5_home.blend` (md5 `be4e8fb9…`) and `favela_stage1_v6_home.blend` (md5 `0f31387f…`), all earlier Unity scenes (`FavelaHomeV6Playable`, `FavelaHomeV6Camera`, v5 scenes), FBX v5/v6 and their data (checksums compared before and after the run), the Unity manifest.
Layout and reasoning: `docs/PLAYER_HOME_PLAN_V7.md`.

## What was built
| File | Purpose |
|---|---|
| `favela_stage1_v7_home.blend` | v7 home (`src/build_home_v7.py` from the untouched v5 file, data `src/home_v7_layout.py`) |
| `tools/validate_home_v7.py` → `previews/home_v7/validation_v7.json` | 3D ray-cast validation (28 checks) |
| `export/unity_home_v7/Favela_PlayerHome_v7.fbx` + `favela_unity_data.json` | export (30 objects, 17 materials, 26,690 triangles) |
| `Assets/Favela/{Models/Favela_PlayerHome_v7.fbx, Data/favela_home_v7_data.json, Scenes/FavelaHomeV7Playable.unity}` | Unity side |
| `Assets/Editor/FavelaHomeV7Builder.cs`, `Assets/Favela/Scripts/{PlayableSelfTestV7,CameraSelfTestV7}.cs` | builder, Play Mode tests (flags `-favelaPlayableV7SelfTest`, `-favelaCameraTestV7 v7`) |
| `tools/run_unity_home_v7_test.sh [project_dir]` | export + build + Play Mode test (Editor must be closed; a project copy was used because your Editor was open, verified files were copied back) |

## Verified
- **Blender 3D (ray casts on the real mesh): 28/28.** Room clear sizes match the plan within 3 cm; all 5 interior doors 0.80 x 2.10 m; pantry opening 0.70 x 1.70 m; internal stair unchanged (17 risers 0.182 m, tread 0.25 m, 0.90 m wide, headroom 2.35 m, arrives on the first floor); ground / first-floor ceilings 2.90 / 2.80 m; back passage to house 3 ≥ 0.91 m; no intersection with other objects. `validate_blend.py --stage stage1`: passed.
- **Unity build 16/16** (URP, linear, 29 textures, 17 materials reused, FBX scale, axis mapping, 30 renderers, sizes within 0.00001 m, door pivots, 19 colliders, scene reopened and wired). Compile 0 errors.
- **Play Mode 60/60** (scripted input): front, east and balcony doors; **every room reached through its own door**: sofa, dining and kitchen zones straight from the entrance without any door, parents (door on the east side), bathroom, pantry-door front, stair foot, then upstairs hall, siblings, multiuse, protagonist and corridor end each via its independent door; stair climbed and descended; camera never inside geometry, never occluded.
- **Plan checker (furniture placeholders):** all 17 main routes ≥ 0.78 m (door-limited), open-room routes 0.85-1.00 m.
- **Camera** (`CameraSelfTestV7`, 46 poses in 13 locations): average indoor follow distance 1.61 m, character covers 6.9 % of the screen on average; no clipping/occlusion in 557 frames; no distance snapping (max 0.106 m per frame while walking in, 0.068 m orbiting); smooth stair climb. Living room 1.3-2.4 m depending on direction (4-7 % of the screen), dining 1.7-2.5 m, kitchen 1.3-2.5 m. **Two poses fail my framing criterion**: facing east in the 1.4 m bathroom (0.52 m, 24 % of the screen) and facing east in the stair lobby (0.46 m, 27 %): the wall is only 0.5 m behind the player there. Everything else is ≥ 0.86 m.
  To get there I raised the camera's pitch limit (`maxExtraPitch` 42 → 54, new `maxPitchHard` 76); this changes `HybridCameraV2` defaults only for NEW scenes (`FavelaHomeV7Playable`); `FavelaHomeV6Camera.unity` keeps its serialized values.

## Not verified / remaining issues
- Feel with a real mouse and keyboard, HUD pixels (batch mode).
- Bathroom and stair-lobby corner views described above; very top-down views in the tightest rooms.
- The 2D routes use furniture placeholders that do not exist in Unity; interior doors are openings (only front, east and balcony move).
- Pantry: modelled as a 0.70 x 1.70 m opening into the space under the stair (headroom 1.85 → 1.3 m): reachable with the hands, not a walk-in room (the player capsule cannot enter).
- Parents' bedroom (6.6 m²) and bathroom (2.8 m²) are smaller than in v6, siblings' room 10.3 m² (was 14.4): the price of the open living room and the third room inside the same footprint.
- No performance measurement; interior lighting is still sun + ambient only.
- `EditorBuildSettings` of the real project not modified.
