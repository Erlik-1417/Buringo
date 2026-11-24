# Player home v6 in Unity (2026-11-17)

**Open this scene:** `unity/FavelaURPTest/Assets/Favela/Scenes/FavelaHomeV6Playable.unity` (Unity 6000.3.12f1), press Play. Controls, camera and doors are exactly those of `docs/UNITY_PLAYABLE_PROTOTYPE.md` (same `PlayableController`, `HybridCamera`, `ControlsHud`, `DoorLeaf`).
The v5 scenes (`FavelaHomePlayable.unity`, `FavelaHomeWalkTest.unity`, `FavelaURPTest.unity`), the v5 FBX (`Favela_PlayerHome.fbx`), its data JSON and all earlier scripts are unchanged (checksums compared before and after every run).

## What is new
| File | Purpose |
|---|---|
| `favela_stage1_v6_home.blend` | 6.80 x 7.00 m home, built by `src/build_home_v6.py` from the untouched v5 file (md5 `be4e8fb9…` unchanged) |
| `export/unity_home_v6/Favela_PlayerHome_v6.fbx`, `favela_unity_data.json` | Export (`src/export_unity_test.py --scope home --fbx-name Favela_PlayerHome_v6.fbx`): 30 objects, 17 materials, 24,814 triangles |
| `unity/.../Models/Favela_PlayerHome_v6.fbx`, `Data/favela_home_v6_data.json` | Imported copies |
| `unity/.../Editor/FavelaHomeV6Builder.cs` | Builds the v6 scene (helper code copied from `FavelaHomeWalkTest.cs`, which stays untouched) |
| `unity/.../Scripts/PlayableSelfTestV6.cs` | Play Mode test with the v6 route (only started by `-favelaPlayableV6SelfTest`) |
| `unity/.../Scenes/FavelaHomeV6Playable.unity` | New playable scene |
| `tools/run_unity_home_v6_test.sh [project_dir]` | Export + build + Play Mode test + reports in `previews/home_v6_unity/` |

## Verified in Unity (batch mode, project COPY because your Editor had the project open; verified scene and imports copied back)
- **Compile:** 0 errors. **Build checks 16/16:** URP asset, linear colour space, 29 textures, 17 materials reused (0 created), FBX scale 1 / no axis bake, Blender-to-Unity axis mapping measured with markers, 30 renderers with expected materials, object sizes and positions within 0.00001 m of Blender, door pivots at the hinge (front, east, balcony), 17 static MeshColliders + 3 convex door leaves = 19, scene saved and reopened with all references wired.
- **Play Mode test 59/59** (scripted input through `PlayableController.inputOverride`, 20 ms frames): walk 1.60 m/s, run 3.40 m/s, WASD directions, gravity; front door blocks when closed, prompt, E opens/closes, swings away from the player, closing onto the player bounces back; east and balcony doors likewise; **every room visited through its real door** (parents, bathroom, under-stair niche, kitchen, siblings, storage, protagonist, corridor); internal stair climbed (run) and descended, arriving on the hall at y 3.12; camera: outdoor average 2.91 m, indoor average 1.24 m (minimum 0.30 m at walls), **0 frames inside geometry, 0 occluded**, largest outward step 0.225 m per frame.
- Reports: `previews/home_v6_unity/FavelaHomeV6Report.json`, `FavelaPlayableV6Result.json`; 8 screenshots `previews/home_v6_unity/home6_*.png`.
- The first Play Mode run (53/59) found a **real layout defect that the 2D checker missed**: the stairwell wall started at y 6.48 and left only a 0.46 m gap to the bathroom wall in front of the bathroom door. Fixed in v6 (wall now starts at the kitchen line, a low wall closes the space under the stair where headroom drops below 2 m); re-validated in Blender (27/27) and Unity (59/59).

## Not verified / limits
- Physical keyboard/mouse and HUD pixels (batch mode); you tested those on v5, but not on v6.
- **Camera feel in the new rooms is not measured by feel:** in the screenshots the follow camera is still very close behind the capsule in small rooms (indoor minimum 0.30 m). The enlargement helps, but camera tuning (indoor distance ~1.0 m, higher pivot, FOV, fixed framing volumes for story scenes) is still recommended and was **not** done (no controller change was requested).
- No furniture in Unity (placeholders were only used in the plan checker). Interior doors are openings only; front, east and balcony doors move.
- Interior lighting is still only sun + ambient; no performance measurement.
- `EditorBuildSettings` of the real project was not modified; add the scene via File > Build Profiles if needed.
- The Editor must recompile and import the new files (FBX v6, two scripts, scene) when you focus it.
