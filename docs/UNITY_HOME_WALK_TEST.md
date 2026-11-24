# Player Home — Unity Integration and Walk Test (2026-11-17)

Unity 6000.3.12f1, URP 17.3.0, project `unity/FavelaURPTest/`, batch mode, no Unity MCP, no packages added (manifest md5 unchanged).
Source: `favela_stage1_v5_home.blend` (md5 unchanged; v4 unchanged). Scene: **`Assets/Favela/Scenes/FavelaHomeWalkTest.unity`** (new; the earlier import-test scene is separate).

## Pipeline (repeatable, ~25 s, Unity Editor must not have the project open)
`bash tools/run_unity_home_test.sh [source.blend]`
1. Blender exports the home slice (`src/export_unity_test.py --scope home`): player home (walls, interior partitions, liner, floor, internal stair, balcony gate, two door leaves) + ground, 30 objects, 21.6k tris, 17 materials. Each object carries a role: **static**, **door** (hinge = object origin + swing direction) or **visual** (no collider).
2. Copies FBX + data into the project. Existing models, scenes and materials are never overwritten.
3. `FavelaHomeWalkTest.Build` (Editor script): reuses the 16 existing materials, creates the one missing (`M_Paint_Interior`), imports the FBX, maps axes from marker cubes, checks sizes/materials, adds colliders, builds the scene.
4. `FavelaHomeWalkTest.PlayTest`: Play Mode run of a scripted route (`HomeWalkSelfTest`) that drives the real `HomeWalkController.TickWorld` at fixed 20 ms steps and writes `FavelaHomeWalkResult.json` + screenshots.

## Interrupted pipeline repaired
The earlier full-block import test (interrupted when the Editor was open) was re-run: **27/27 checks, scene reopen check passed** (95 renderers, 59 colliders). Runner fixed so it only replaces its own models (`Favela_HeroSlice.fbx`, `Favela_Stage1_Block.fbx`) and never deletes other FBX files. Pre-fix scene/report backed up in `unity/logs/pre_fix/`.

## Results
**Build checks: 13/13 passed** (`FavelaHomeReport.json`): URP + Linear colour space; 29 textures correctly typed; materials; FBX scale 1 / file scale 1; axes (Blender +X → Unity −X, +Y → −Z, **+Z → +Y**, origin → origin); all 30 objects match Blender within 0.00001 m; every renderer has the same material names as in Blender; both door pivots at the hinge (error 0.0000 m) with the swing sign that opens into the house; **17 static MeshColliders, 2 door leaves with separate convex colliders + kinematic Rigidbody**, 11 visual-only objects without collider.

**Play Mode walk: 52/52 legs passed** (`FavelaHomeWalkResult.json`, 42 s simulated, 1 s real time), CharacterController 1.8 m × r 0.30 m, step offset 0.30 m, skin 0.02 m, 1.6 m/s:
- **Closed front door blocks** the player (stopped 1.23 m short of the target); after opening, the player enters. **Closed east door blocks** (0.91 m short); after opening, the player walks out onto the outside-stair landing and back.
- Ground floor: living room, parents' bedroom through D1, bathroom through D2, kitchen; feet height 0.04 m throughout.
- **Internal stair up** (lower flight 0.45 m, landing 0.75 m, upper flight 1.38 m and 2.63 m, first-floor hall 3.12 m) and **down again** (2.74, 1.49, 0.75, 0.56, 0.04 m).
- First floor: siblings' bedroom through D3, storage through D5 (and back), protagonist's bedroom through D4.
- Doorways of 0.70 m (D1, D2, D5) were passed by the 0.60 m capsule; margin about 5 cm per side.
- 3 screenshots (`previews/home_unity/home_*.png`), batch captures.

## Known limitations and findings
1. **Keyboard/mouse input and the E interaction were NOT tested.** The self test drives the same `TickWorld` movement path with scripted directions and opens doors with `SetOpen(immediate)`. The mouse/keyboard reads in `Update()`, the animated door swing and `Interact()` have never been run by a person. Do not treat the scene as playable until you have tried it.
2. **The follow camera is unsuitable for these rooms:** in 28 of 46 walking legs it was pushed to its 0.35 m minimum distance by walls. The test hides the stand-in body when the camera is closer than 0.9 m. Interiors need a camera design decision (closer/over-shoulder, higher angle, or fixed room cameras).
3. **0.70 m doors (D1 parents, D2 bathroom, D5 storage) are tight** for a 0.60 m character with analog movement; 0.80 m would be safer. No change made (design decision).
4. **East door landing:** from the build code the outside-stair landing covers y 5.00–5.68 m while the door opening spans 5.10–5.90 m, so about 0.22 m of the door width has no landing. The test walks along y 5.52 (on the landing) and passes; the geometry itself is unchanged.
5. **Lighting:** the interior is lit only by the sun through windows and the gradient ambient; no interior lights. Screenshots are dim and are not a look validation.
6. Only the home and its ground are in this scene (no neighbours, no furniture). No performance measurement (FPS, draw calls, memory). No NavMesh or AI Navigation package.
7. `FavelaHomeWalkTest.cs` duplicates the material/texture helper code of `FavelaImportTest.cs` (kept separate on purpose); to be unified later.

## Files
New: `Assets/Editor/FavelaHomeWalkTest.cs`, `Assets/Favela/Scripts/{DoorLeaf,HomeWalkController,HomeWalkSelfTest}.cs`, `Assets/Favela/Models/Favela_PlayerHome.fbx`, `Assets/Favela/Data/favela_home_data.json`, `Assets/Favela/Materials/M_Paint_Interior.mat`, `Assets/Favela/Scenes/FavelaHomeWalkTest.unity`, `tools/run_unity_home_test.sh`. Changed: `src/export_unity_test.py` (home scope, roles, doors), `tools/run_unity_import_test.sh` (own-models-only cleanup).
