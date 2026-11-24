# Codex handoff — Favela (written 2026-11-19 by Claude)

Read `CLAUDE.md` (project rules) first, then `docs/PROJECT_STATUS.md` (source of truth for state). This file only points to existing documentation. Do not treat anything here as newer than `PROJECT_STATUS.md`.

## 1. Project and paths
- Project root: `C:\Users\erlik\Desktop\favela`. The goal is a stylized-realism Brazilian favela narrative game, built in Blender 5.3 with reproducible `bpy` scripts, targeting Unity URP on Windows PC. It is currently a 60 × 60 m "Stage A", and a 150 × 150 m map follows later.
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Headless pattern: `blender.exe -b --factory-startup --python-exit-code 1 --python <script> -- <args>`.
- Unity: editor `C:\Program Files\Unity\Hub\Editor\6000.3.12f1\Editor\Unity.exe` (URP 17.3.0). Project: `unity/FavelaURPTest/`.
- Key folders: `src/` (builders and layouts), `src/favela_res/` (reusable package), `tools/` (validators and runners), `docs/`, `plans/`, `previews/`, `verification/`, `backups/`, `export/`, `unity/`.
- The `Library` folder of the Unity project (~1.7 GB) is regenerable.

## 2. Approved and protected assets (do not modify; save new versions instead)
| Asset | File | Notes |
|---|---|---|
| **Player home V10.1** (7.40 × 7.40 m) | `favela_stage1_v10_home.blend` (md5 `e4e82b802c729d761a9648562bb64483`) | Authoritative. Backup copy in `backups/`. The reverted pre-alignment file is in `backups/` and must **not** be used. |
| Other Stage 1 buildings H2–H4 | in the same Stage 1 block (`L.EXISTING` H1–H4) | Protected, with the block keep-out around them. |
| Mercadinho (market) | v3 `BLD_M1_Mercadinho_Shell`, its signs and roof stair | Protected. Must stay recognisable and accessible. |
| **Stage A v3 street network**: streets, terrain, retaining walls, exterior stairs, connections C1–C13 | `favela_neighborhood_60x60_stageA_v3.blend` + `.layout.json` (md5 `dc38fc368944d849c5a61ab3476ecd3a`); layout code `src/neighborhood_layout_v3.py` | Approved foundation. v1–v6 are frozen. v3 and v6 are not reproducible: never rebuild or repair their builders. |
| **Composition V2** (the approved architecture) | `favela_neighborhood_composition_test_v2.blend` (md5 `dbbc540cbca4bdfcd4ea0281bcef0492`), `src/build_composition_test_v2.py`; reproduction `favela_neighborhood_composition_v2_repro_r1.blend` | 8 units: W1, W2, S1–S4, E1, E2. Data in `src/favela_res/data/composition_v2*.py`. Preserve this language. |
| Street-Edge Prototype **R2** method | `favela_street_edge_prototype_r2.blend` (+ `.report.json`), `src/build_street_edge_prototype_r2.py`, `src/favela_res/street_surface.py` | Approved method; **not yet applied map-wide** (user decision: integrate during neighbourhood implementation after review). Keep sharp edges on stair treads, retaining walls and intentional concrete boundaries. |

Also see `docs/PROJECT_STATUS.md` → "Version-integrity findings". In short: neighborhood v2–v6 contain the **pre-alignment** home, so every later neighborhood must be built from the V10.1 file.

## 3. Reusable generation package: `src/favela_res/`
- `unit.py` / `families.py`: build one residential unit (families C_expand, D_row, D_low, D_sheet, Old_plastered).
- Other modules: `core`, `parts`, `materials`, `site`, `services`, `checks`, `render`, `compose`.
- `street_surface.py`: street-edge method (the r1 part is byte-identical; the r2 functions were appended).
- `parcels.py`: R1 plot generator (unchanged). **`parcels_r2.py`: R2 plot generator.**
- Milestone 1 reproduced Composition V2 exactly from this package (`verification/milestone1_composition_v2_repro_r1.json`).
- Tests and tools: `tools/test_favela_res_families.py`, `tools/blend_signature.py`, `tools/compare_blend_signatures.py`.

## 4. Plot Plan R2 (accepted as the working plan, 2026-11-19)
- Report: `docs/STAGE_A_PLOT_PLAN_R2.md`.
- Data: `plans/stageA_plot_plan_r2.json`. Each plot has its origin, axes, plot and building size, family, storeys, units, annexes, door point, FFL, risers and flags.
- Images: `previews/plot_plan_r2/` (`plot_plan_r2_overview.png`, `plot_plan_r2_area_A..F.png`, `plot_plan_r1_vs_r2.png`, `plot_plan_r2_land_diagnosis.png`).
- Regenerate: `python tools/plot_plan_stageA_r2.py`, then `python tools/make_plot_plan_compare.py`. Needs `numpy` and `PIL`. A run takes about 1 minute. **Do not run another optimization cycle** (user instruction).
- Contents: 19 new homes, 26 units, 5 kiosks, 6 annexes.
  - Clusters: 4 attached clusters (10 homes) and 9 isolated houses.
  - The 12 automated checks all passed.
- **The counts are provisional, not mandatory.** The isolated houses and lower-density areas must be reviewed visually while the Blender buildings are built.
- Design finding: of 1,699 m² of free buildable land, about 1,259 m² can hold any credible house. About 20 land pockets hold one house each.
  - 5 of the 9 isolated houses back onto the map edge (they can gain neighbours in the 150 × 150 m expansion).
  - 4 of the 9 are boxed in by retaining walls or stairs.
- Rejected: R1 (too sparse). Option O4 (building against retaining-wall bands) was **not** approved.

## 5. Art direction, landmark and signage
- `docs/ART_DIRECTION.md` is the visual target. It covers the "Approved residential language" (flat roofs, lajes, parapets, tanks, rough brick and patched plaster), the "Exterior visual target", and the "Future landmark".
- Exterior reference: the Leartes Studios *South American Slums – Favela* screenshots (Unity Asset Store 370572) that the user supplied earlier.
  - They set the **atmosphere, density and surface richness** only. Do not copy their assets, layouts, signage or textures. Original geometry, textures and layouts only.
  - The look is polished stylized realism (readability like *Life is Strange: True Colors*), judged from third-person gameplay distances, not photorealism.
- **Future tall landmark building** (150 × 150 m milestone, not Stage A): it is planned beyond the 60 × 60 m north-east corner. Its brief is in `ART_DIRECTION.md` → "Future landmark". Keep a few key views toward it.
  - Plot Plan R2 keeps two key view lines open (the plaza → landmark and Rua do Alto → landmark), capping only the 2 buildings they cross at 2 storeys. Elsewhere partial visibility between rooftops is acceptable.
  - Do **not** build the landmark yet.
- Environment signage is in Brazilian Portuguese (pt-BR).

## 6. Unity project state
- Project `unity/FavelaURPTest/` (Unity 6000.3.12f1, URP 17.3.0). Do not add packages without approval.
- Existing scenes in `Assets/Favela/Scenes/`: `FavelaURPTest`, `FavelaHomeWalkTest`, `FavelaHomePlayable`, `FavelaHomeV6Camera`, `FavelaHomeV6Playable` … `FavelaHomeV9Playable`, and **`FavelaHomeV10Playable.unity` (the V10.1 home)**. Never overwrite them.
- Re-usable systems in `Assets/Favela/Scripts/`:
  - `PlayableController.cs` (third-person movement);
  - `HybridCamera.cs` / `HybridCameraV2.cs` (camera);
  - `DoorLeaf.cs` (door interaction, E key);
  - `ControlsHud.cs`, `PlayableSelfTest*.cs`.
- Builders in `Assets/Editor/` (e.g. `FavelaHomeV10Builder.cs`) generate scenes from the FBX plus the data JSON.
- Existing runners: `tools/run_unity_home_v10_test.sh`, which is the V10.1 pipeline (Blender export → copy into the project → batch build → Play Mode test). The exporter is `src/export_unity_test.py`.
- Docs: `docs/UNITY_IMPORT_TEST.md` (axes: Blender +Z → Unity +Y, +X → −X, +Y → −Z), `UNITY_PLAYABLE_PROTOTYPE.md`, `UNITY_CAMERA_V2.md`, `UNITY_HOME_V6.md`, `UNITY_HOME_V7.md`, `UNITY_HOME_WALK_TEST.md`.
- The project URP shadow asset uses 4 cascades (changed in v9 to fix shadow-map lines).
- **Run Unity batch tests on a copy of the project if the Editor is open** (the runner refuses to run on a locked project).
- The V10 Unity home was reported as tested (build 17/17, Play Mode 64/64); I did not re-check it in this session.

## 7. TASK for Codex: early playable Unity URP test of the Composition V2 section
This is a separate validation milestone. It can run before the full neighborhood exists.

**Goal.** Make an early playable Unity URP test of the approved Composition V2 neighborhood section.

**Reuse** the existing Unity project, player movement, camera and door-interaction systems where feasible.

**It should include:**
- the approved V10.1 player home;
- the nearby approved residential architecture (Composition V2 units);
- the existing streets and stairs;
- realistic collision and pedestrian access;
- functional third-person movement and camera.

**Rules:**
- Use a **NEW Unity scene** (e.g. `FavelaCompositionV2Playable.unity`). Do not overwrite any previous scene, model or data file.
- Final Stage B materials are **not** required: blockout or existing materials are fine.
- **Before editing Unity, inspect the existing import workflow** (the runner, the exporter, the builders and the data JSON in section 6) and **present an implementation plan.**
- Do not modify Blender geometry. If a new export is needed, write a new FBX and data file under new names.
- Do not start Stage B or the full-neighborhood export.

**Open points to settle in that plan:**
- Which Blender file is the source: the Composition V2 file has the pre-alignment home or the V10.1 home? Check `docs/PROJECT_STATUS.md` → "Approved" and the integrity findings first.
- Collision proxies for the streets, stairs and retaining walls.
- Whether the Stage 1 block, the home and Composition V2 are exported as one FBX or as several FBXs.

## 8. Recommended order for Codex
1. Read this handoff, then inspect the actual project (files, md5s, Blender and Unity versions). Do not trust paths blindly.
2. Review the R2 residential plot distribution (`docs/STAGE_A_PLOT_PLAN_R2.md` + images).
3. Build a small representative residential area from the approved Composition V2 architecture, using `src/favela_res/` and R2 plots. Save it as a new versioned `.blend`.
4. Validate it visually: density, proportions, access. Use real Blender renders from eye level (1.7 m) and from above. A passing automated check is not approval.
5. Continue populating the rest of the 60 × 60 m neighborhood in controlled sections, with a user gate after each.
6. Apply the approved street-edge correction method (map-wide terrain v4 and street surface) during that implementation.
7. Integrate the environment into Unity URP and test gameplay (collision, access, camera, doors, performance).
8. Begin Stage B exterior detailing only after the user approves the architecture.

The early Composition V2 Unity test (section 7) may run in parallel, as a separate milestone.

## 9. Known risks, unresolved questions and validation limits
- **Sparse and isolated housing.** R2 keeps 9 isolated houses. The reasons are physical (map edge and retaining walls). The user may later accept options b or c of the R2 report, or build against retaining-wall bands (O4). **None of that is approved.**
- **Eye-level validation is missing.** R2 is only a plan. Nothing was rendered from eye level. The stair layouts of the narrow (4.6 m) and wide-shallow houses are unchecked.
- **V2 party walls** were treated as blank because the `party` field in the V2 data says so. Not verified in the Blender file.
- **Plot-generator results are order-dependent.** The generator is deterministic, but changing its parameters can shift many plots. Do not tune it further without being asked.
- **Street edges.** The v3 terrain still has the jagged 0.15 m grid edge. The r2 method fixes this on one section only.
- **Not reproducible v3 and v6** (see `PROJECT_STATUS.md`). Close historical `.blend` files in Blender without saving. An open Blender GUI re-saved v6 once.
- **Never overwrite** a `.blend` or script: version new files and back up inputs. `.blend1` files are Blender autosaves (they are in `.gitignore`).
- **Hardware / performance target** is still undecided (GPU on this PC: AMD RX 6600). Open questions are listed in `PROJECT_STATUS.md`.
- Test-pass counts in the docs were produced by scripts. I verified the R2 plan outputs in this session, but I did not re-verify the Unity results.
- The project is **not a git repository** (git: no). Use `backups/` for safety.
