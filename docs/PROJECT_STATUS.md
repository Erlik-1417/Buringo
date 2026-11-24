# Favela Project Status

## Current milestone (updated 2026-11-19)
**60 × 60 m Stage A: residential expansion.** The plan (`docs/STAGE_A_EXPANSION_PLAN.md`) was APPROVED 2026-11-19 with refinements R1–R3. Milestone 1 (the reusable package) was APPROVED. Milestone 2 (the street-edge method, r2) was APPROVED 2026-11-19. **Milestone 3, the residential plot plan.**
- **DECISION (user, 2026-11-19): Plot Plan R2 is ACCEPTED as the current working plan.** This is a planning approval only, not final visual or architectural approval.
  - The 19 new residential buildings and 26 residential units are **provisional**, not mandatory final counts.
  - The remaining isolated buildings and the lower-density areas must be reviewed visually during the actual Blender construction.
  - The approved Composition V2 architectural language must be preserved.
  - Stage B and the full-neighborhood Unity export have **not** started.
  - No further plot-optimization cycle is to be run.
  - Development continues in OpenAI Codex. Start from `docs/CODEX_HANDOFF.md`. It also holds the next task: an early playable Unity URP test of the Composition V2 section, as a separate milestone.
- **R1 was NOT approved** (user, 2026-11-19): too sparse, too many isolated houses. Its files (`docs/STAGE_A_PLOT_PLAN.md`, `plans/stageA_plot_plan_r1.json`, `previews/plot_plan_r1/`) are kept unchanged.
- **R2 (accepted as the working plan; planning only):** `docs/STAGE_A_PLOT_PLAN_R2.md`, `plans/stageA_plot_plan_r2.json`, `previews/plot_plan_r2/` (including `plot_plan_r1_vs_r2.png`). The generator is `src/favela_res/parcels_r2.py`; the tools are `tools/plot_plan_stageA_r2.py` and `tools/make_plot_plan_compare.py`.
  - R2 has 19 homes and 26 units (R1: 21), 760 m² built (R1: 684), and 5 three-storey homes. Sightline caps were cut to two key views.
  - All 12 checks passed.
  - Isolation did NOT improve: 4 attached clusters and 9 isolated houses (R1: 5 and 8). The land diagnosis shows no further credible house fits anywhere, and every isolated house is bounded by the map edge, a street, a stair or a retaining-wall band. The user accepted R2 as the working plan (option a of the R2 report); options b and c were not chosen. No expansion geometry has been built. Stage B and the 60 × 60 m Unity export have NOT started. A passing automated check is not artistic approval.

### Approved
- **Player home V10.1** (7.40 × 7.40 m) includes the approved pantry/service-wall alignment: one straight service wall at x 6.40–6.52 from y 3.82 to 9.88.
  - **Authoritative file: `favela_stage1_v10_home.blend`**, restored on 2026-11-19 by the user's decision (md5 `e4e82b802c729d761a9648562bb64483`).
    - It is byte-identical to `backups/favela_stage1_v10_1_home_APPROVED_from_blend1_20261118-1826.blend` and to the `.blend1` autosave.
    - Verification in a separate Blender 5.3 process: 0 of 124 objects differ from the approved backup. `tools/validate_home_v10.py` passed 60/60, including `service_wall_flush` (one line at x 6.40).
  - The reverted pre-alignment file (md5 `3552e87b…`) is kept as `backups/favela_stage1_v10_home_REVERTED_prealign_resaved_20261118-2025.blend`. Do not use it.
  - The Unity home (`Favela_PlayerHome_v10.fbx`, `FavelaHomeV10Playable.unity`, both dated 18:30) was exported from v10.1. Docs report it as tested, but its geometry was not re-checked in this pass.
- **Organic street layout from Stage A v3** is the approved foundation: street hierarchy, terrain, retaining walls, exterior stairs, market site and expansion connections C1–C13. v4–v6 kept it. Do not redesign it without approval.
  - **Known defect to fix:** the street and terrain material edges are jagged (they follow the 0.15 m terrain grid). The fix is planned in `STAGE_A_EXPANSION_PLAN.md` §5, and the heights and paths stay unchanged.
- **Mercadinho market** (v3 `BLD_M1_Mercadinho_Shell`, its signs and its roof stair) is protected, and it must stay recognisable and accessible.
- **Composition V2 is the approved architectural foundation** (user, 2026-11-19): `favela_neighborhood_composition_test_v2.blend`.
  - The residential language is defined once in `docs/ART_DIRECTION.md`, under "Approved residential language".
  - The exterior visual target (the Leartes reference, original work only) is in `ART_DIRECTION.md`, under "Exterior visual target".
- **Future milestone, the landmark hero building** (150 × 150 m map, not Stage A):
  - Its brief is in `ART_DIRECTION.md` under "Future landmark".
  - Its reserved zone, the hilltop beyond the north-east corner reached by C7 and C11, is in `STAGE_A_EXPANSION_PLAN.md` §10.

### Historical neighborhood versions (frozen)
- Stage A v1–v6 `.blend` files, scripts and layout reports are **historical records**. Do not overwrite, rebuild or repair them, and do not repair their builders.
- v3 and v6 cannot be reproduced exactly with the current scripts (see the integrity findings). The `.blend` files are the only exact record of them.
- v2–v6 contain the pre-alignment home. Treat them as history, not as a base for new work.

### Latest working neighborhood (NOT approved; not the foundation)
- **`favela_neighborhood_60x60_stageA_v6.blend`** is not the foundation for the final residential architecture. It has 26 new residential buildings (16 one-storey, 10 two-storey), median ground area 35.8 m², building coverage 29.8 %. Its validator passed.
- **Overcorrection:** v6 fixed v5's tiny boxes (median 12 m²) and seven "wedding-cake" stacks by merging 35 masses and deleting 16. The aerial and street renders now read as a sparse village with large empty dirt plots, not a dense favela. Some stacked or setback upper parts remain, for example the NE yellow cluster and the tall east building with exposed columns. Most homes are plain boxes with protruding window panels. Street and path material edges look stair-stepped at eye level.
- **Generator design limits:**
  - Four patch layers sit on top of each other. `neighborhood_layout_v4`, `v5` and `v6` each modify `neighborhood_layout_v3.SPECS` in place. One shared builder (`build_neighborhood_stageA_v3.py`) is edited for every version, and the `_layout_v3.pkl` cache masks generator changes.
  - v6 repairs bad output by merging, deleting and re-massing spec volumes. It never designs house types.
  - `tools/audit_buildings.py` and the validator check footprint and stacking thresholds in the specs only. They cannot judge whether a house is architecturally believable, how dense the area feels, or how it reads from the street.

### User review of archetypes v1 (2026-11-19)
- A REJECTED: suburban detached house with a pitched roof; not the direction.
- B conditionally accepted: the grey placeholder neighbours must become designed houses.
- C APPROVED: the strongest reference (incremental construction, exposed brick upper floor, laje, roof terrace).
- D conditionally accepted: the attached cluster is right but needs a more modest, weathered, lower-income identity.
- Direction: flat concrete lajes, simple parapets, functional roof terraces, water tanks, exposed columns and occasional rebar, partly unfinished upper floors, brick and plaster from different phases, corrugated metal only on small additions. No gable roofs, detached suburban layouts, wedding cakes or toy houses.

### Approved direction (user, 2026-11-19)
- Composition test v1 is APPROVED as the new visual direction: favela feel, denser believable composition, flat slab (laje) houses, main buildings integrated as anchors, and the overall massing logic.
- Rules going forward:
  - Continue mainly with the logic of C and D, with D rougher and more informal ("varoş").
  - Protected buildings are the anchors, and the approved street network logic is preserved.
  - House count is flexible; believable massing beats density.
  - Mostly 1–3 storeys, and 4 storeys only rarely.
  - Flat concrete roofs and terraces. No suburban pitched roofs (A rejected) and no grey context blocks (B's placeholders).
  - No wedding-cake or bird-nest massing, skinny towers or dwarf houses.

### Neighbourhood composition test v2 (built 2026-11-19; APPROVED 2026-11-19 as the architectural foundation)
- **File:** `favela_neighborhood_composition_test_v2.blend`, a new file; v1 is unchanged. Builder: `src/build_composition_test_v2.py`, a versioned copy of the v1 builder. Report: `favela_neighborhood_composition_test_v2.report.json`, 50/50 checks passed. Previews: `previews/composition_test_v2/` (9 renders plus `comp_v2_10_v1_vs_v2_comparison.png`).
- **Same as v1:** the protected core (an independent re-check found V10.1 94/94 meshes and 8/8 v3 layout objects identical), the 8 plots and the cameras.
- **Changes from v1:**
  - **W2:** reduced from 3 storeys to 2, so there is no skinny tower on the 4.4 m deep strip. It is now an older plastered house with a capped parapet, a small corner stair room and a corrugated laundry roof.
  - **Roof access varied:** W1 and S1 now use roof hatches instead of stair rooms, so stair rooms remain only on W2 and E1. The roofs of W1 and S1 are working laundry terraces with tanks on steel stands.
  - **Rougher D character:**
    - Uneven unfinished parapets, crisper patches where the plaster has come off, and mismatched window sizes (0.6 m, 0.8 m high-sill and 1.0 m square openings).
    - Corrugated awnings over doors.
    - S4's tank on a steel tower, because its roof is only corrugated sheet.
    - Laundry lines on W1, S1, S2, S3 and E2.
    - 9 service cables, collision-checked against roofs, connected to the 6 v3 poles in the area. These poles were reproduced from the v3 rule and matched 6/6 to the v3 mesh. E1 has no clear cable route and is left unconnected.
  - **Report:** heights are now measured from the actual meshes (S2 4.75 m to S3 9.8 m above floor level).
- **Not done / limits:** same as v1 (blockout materials, no interiors, internal stairs assumed, the front-door view dominated by the approved block wall, the v3 terrain's stepped street edges). No Stage B and no Unity export.

### Integrated neighbourhood composition test v1 (built 2026-11-19; APPROVED as the visual direction)
- **File:** `favela_neighborhood_composition_test_v1.blend`, a new file. Builder: `src/build_composition_test_v1.py`, which uses `src/residential_kit_v1.py`. The kit gained a steel roll-up shutter for openings wider than 1.8 m; the archetypes v1 geometry is unaffected. Report: `favela_neighborhood_composition_test_v1.report.json`, 51/51 checks passed. Previews: `previews/composition_test_v1/` (9 renders).
- **Protected, reused unchanged:**
  - The V10.1 home and houses 2–4, opened from the authoritative `favela_stage1_v10_home.blend` (md5 verified) and only parented to `BLOCK_Existing_Root` at (22, 14, 2.4), as in Stage A v3.
  - 8 v3 layout objects appended from the v3 file: terrain/streets, exterior stairs, retaining walls, Mercadinho + signs, plaza props, poles.
  - An independent re-check in a separate Blender process found 94/94 block meshes identical to V10.1 and 8/8 v3 objects identical to the v3 file. The home's interior-wall mesh has 192 vertices, the V10.1 pantry alignment. No historical file changed: the v3 md5 is the same, and the v1–v6 timestamps are unchanged.
- **New:** 8 units around the block, on non-street, non-protected v3 ground in the test area x 13–53, y 0–37. The v3 building specs were not used.
  - W1 and W2 on the west strip facing Rua da Volta.
  - S1, S2, S3 and S4 along the south side of Rua Principal, with S3's external stair forming a beco against S4.
  - E1 and E2 back-to-back between Beco do Mercado and the ring road.
- **Mix:** 1, 2 and 3 storeys; party walls; stair rooms on roofs; external stairs; a partial third floor; one corrugated-roof upper room. Floor levels follow the v3 terrain, with door steps of ≤ 0.18 m risers.
- **Checks:** footprints clear of streets (≥ 0.2 m), stairs, plaza, platform edges and the block keep-out. ≥ 1 m to existing houses, ≥ 2 m to existing entrances, ≥ 0.6 m to the market. No wedding-cake massing, credible dimensions, stair rooms supported on two outer walls. Built share of non-street ground in the test area: 43.5 %.
- **Known limits:** blockout materials only. The plaster patches are procedural and read soft. No interiors, and internal stairs are assumed (W2/S3 third floors). The front-door view is dominated by the approved block's own 1.5 m boundary wall, which was not changed. The v3 terrain's stair-stepped street edges are unchanged. Areas outside the test area are still empty v3 terrain.
- No neighbourhood-wide generation, Stage B or Unity export.

### Residential archetypes v1 (built 2026-11-19; reviewed: A rejected, B/D conditional, C approved)
- **Blender file:** `favela_residential_archetypes_v1.blend`. New file; no existing neighborhood, home or Unity file was touched (home md5 still `e4e82b80…`).
- **Scripts:** `src/residential_kit_v1.py` (geometry kernel: walls with real openings, frames, glass, grilles, sills, lintels, slabs, parapets, railings, tank, starter bars, 1.75 m figure) and `src/build_archetypes_v1.py` (four archetypes, scene, cameras, renders, report). Deterministic, with no random numbers. The builder refuses to overwrite its output file.
- **Organisation:** each archetype is its own collection with an `ARCH_*_Root` empty and separate Structure / Walls / Openings / Roof / Details objects. Also in the file: `REF_Human_Scale` (four 1.75 m figures), `CONTEXT_Ground` (street, sidewalk, lots, A–D labels, 3 m scale pole, grey neighbour stubs beside B only).
- **Report:** `favela_residential_archetypes_v1.report.json`. 15/15 checks passed: figure heights 1.750 m, no overlaps, doors ≥ 0.80 × 2.10 m, clear storey height ≥ 2.70 m. These are measurement checks only, not design approval.
- **Previews:** `previews/archetypes_v1/`, 10 EEVEE renders: overview, a street-level 3/4 view and an aerial roof view per archetype, and an orthographic front elevation with figures and the scale pole.
- **Archetypes:**
  - A: single storey, 6.20 × 8.00 m, tile gable roof, ridge 4.72 m.
  - B: two-storey attached house, 5.60 × 9.00 m, roof terrace.
  - C: expanded house, 6.60 × 8.40 m ground floor plus a 6.60 × 5.20 m brick-and-frame upper floor, external stair.
  - D: cluster of 5.0 / 5.8 / 5.2 m units with 2 / 1 / 2 storeys, 16.0 × 9.0 m overall.
- **Not done (by design):** interiors, internal stairs (B, D), access to D2's roof terrace, final textures. The brick is a Blender-only procedural pattern for evaluation. No Unity export.

### Milestone 1: reusable residential package `src/favela_res/` (built 2026-11-19; APPROVED by the user)
- **Modules:**
  - Copied verbatim from the frozen v2 builder: `core`, `materials`, `parts`, `unit`, `site`, `services`.
  - Restructured: `checks` (with R1), `render`, `compose`.
  - New: `families` (C_expand, D_row, D_low, D_sheet and Old_plastered generators, plus the `check_unit` rule checker).
  - Data: `data/composition_v2`.
- **Proof build:** `src/build_composition_v2_repro_r1.py` produced `favela_neighborhood_composition_v2_repro_r1.blend`, its `.report.json` and `previews/composition_v2_repro_r1/` (9 renders).
- **Result:** IDENTICAL to the approved `favela_neighborhood_composition_test_v2.blend`.
  - 208/208 objects and 96/96 materials (including node trees), plus worlds and render settings (`tools/blend_signature.py` + `tools/compare_blend_signatures.py`).
  - Renders differ by at most 1/255 (EEVEE sampling noise), and the Workbench map is pixel-exact.
  - The report's 41 shared checks give identical values. Additions: family/use labels, the R1-worded dimension check, and 8 family-rule checks (all passed).
- **Families test:** `tools/test_favela_res_families.py` ran 253/253 cases as expected. 235 units are valid; 18 undersized homes are correctly rejected per R1, and a small shop is only warned.
- **Untouched:** the approved V2 file, its report, `build_composition_test_v1/v2.py` and `residential_kit_v1.py` (same md5), the V10.1 home and v3 files.
- **Results:** `verification/` (signatures, comparison, family test).
- **Limitation:** the family generators are geometry- and rule-tested only; they have not yet been visually reviewed. That happens with the parcel plan and sections. There is no parcel generator yet (plan §7 step 3).

### Milestone 2: smooth street-edge prototype, one section (r1, built 2026-11-19; technically accepted, approved in principle)
- **Section:** x 8.4–21.0, y 24.0–39.0, aligned to the v3 0.15 m grid. It covers the Rua da Volta bend, Ladeira Oeste climbing onto platform PLT_A by the 10-riser v3 stair S2_PLT_A (+1.6 m), three PLT_A retaining-wall pieces, and the front door of V2 unit W2.
- **Files:**
  - New module `src/favela_res/street_surface.py`; no existing package module changed.
  - Build script `src/build_street_edge_prototype_r1.py`.
  - Output `favela_street_edge_prototype_r1.blend` and its `.report.json`.
  - Previews in `previews/street_edge_prototype_r1/`: 5 identical-camera before/after pairs, plus a side-by-side sheet for each.
- **Method:**
  - The exact v3 street distance is evaluated continuously, and its zero line is traced smoothly (marching squares at 0.05 m, simplified to ≤ 8 mm).
  - A constrained triangulation keeps every v3 grid vertex, cell edge and Blender diagonal, and only *splits* v3 facets along the new edge lines.
  - New vertices are placed on the original v3 surface. Each triangle takes its material from the exact field (same categories and thresholds as v3).
  - The original `TERRAIN_District_Zones` stays unchanged in the file (shown BEFORE, hidden AFTER). AFTER uses a derived copy with the section's faces removed plus the new patch.
- **Measured (13/13 checks passed):**
  - Heights: identical to v3 over 10,355 samples (max 0.015 mm; 0 samples over 1 mm).
  - Seam to the untouched v3 terrain: max 0.2 mm.
  - Street edge vs the exact v3 definition: max 1.6 cm (mean 1.7 mm). The v3 grid edge was off by up to 7.3 cm (mean 2.8 cm).
  - Road width (32 samples on S1, S2, S11, away from junctions): within 1.0 cm of the exact width. v3 was off by up to 13.8 cm.
    - The exact width itself differs from the nominal 2 × half-width by up to 3.7 cm on tight curves and between segments; this is a property of the v3 street definition and was not changed.
  - Stair S2_PLT_A ends meet the surface at the v3 height (0.02 mm). All 50 stair-tread points lie on the street surface; in v3 it was 41/50.
  - Retaining walls: never on the street surface, at least 1.45 m from the edge, bottoms buried 0.17–0.35 m.
  - Connectivity: both streets, both stair ends and the W2 door are on one network, the same as v3.
  - Mesh: one closed surface, no non-manifold edges.
- **Deviations and limits (reported, not hidden):**
  - **Thin triangles:** 267 thin triangles (< 5°, minimum 0.15°) where v3 facets are split exactly at the new edge. They have no visual effect, but they should be cleaned up before a game export, for example by snapping v3 grid nodes within about 3 cm onto the edge line.
  - **Ramp shading:** the steep PLT_A ramp shows saw-tooth flat-shading facets beside the stair, in BEFORE as well as AFTER. Its heights are exactly v3's. It is more visible now because the jagged path colour no longer covers it. It can be fixed without changing any height with smooth or custom vertex normals; this is the user's decision.
  - **Outside the section:** the street and plaza edges outside the section are still jagged v3 edges, and there is a visible change from smooth to jagged at the section border.
  - **No curbs:** no primary road (with its road/sidewalk split) runs through this section. That part of the method is implemented but has not been demonstrated.

### Milestone 2: user decisions (2026-11-19, APPROVED)
- r2 is the accepted street-edge correction method; keep `favela_street_edge_prototype_r2.blend` and the r2 code unchanged.
- **(a) Junction wedge:** modest rounding of the sharp path/sidewalk wedge at the Rua da Volta junction is allowed. It must stay realistic for favela street construction and keep routes, entrances and usable widths.
- **(b) Sidewalk waviness:** subtle smoothing is allowed, about 2 cm of local deviation where needed. No redesign of the street network.
- **(c) Shading:** improved terrain shading is approved. Stair treads, retaining walls and intentional concrete boundaries keep their sharp edges.
- **(d) Thin triangles:** the remaining ones are acceptable if they cause no invalid topology, rendering artifacts or export problems. Never trade geometric accuracy to remove them.
- **(e) Rollout timing:** no full-map terrain replacement yet. It is integrated during the neighbourhood implementation stage, after further review.

### Milestone 2 extension: street-edge prototype r2 (built 2026-11-19; APPROVED)
- **Files:**
  - `favela_street_edge_prototype_r2.blend` and its `.report.json`. Script: `src/build_street_edge_prototype_r2.py`.
  - New functions *appended* to `src/favela_res/street_surface.py`; the r1 part is byte-identical, so r1 stays reproducible.
  - New `tools/make_compare_sheets.py`.
  - Previews in `previews/street_edge_prototype_r2/`: 9 cameras × 3 states (before = v3, after_r1, after_r2), plus three-panel sheets in `compare/`.
- **Sections:**
  - A: the r1 section.
  - B (new): Rua Principal road and sidewalk, the Rua da Volta junction and the S2 bar door (x 13.5–25.5, y 6.6–13.8).
- **Shading:** custom split normals from the analytic `ground_z` gradient, on the terrain patch only. Vertex positions are unchanged (verified). Stairs and retaining walls are separate objects and keep their hard edges. The saw-tooth facets on the PLT_A ramp are gone in the eye-level view A3.
- **Topology cleanup:** removes most slivers without changing heights.
  - Welds are allowed only along the same boundary line (≤ 2 cm) or into a v3 grid node (≤ 1 cm), and are refused if a face would flip or end up under 1°.
  - Edges are flipped only inside a single v3 facet.
  - v3 grid nodes never move.
  - Thin triangles (< 5°): A 267 → 35, B 238 → 56. The rest are needles that stay because welding them would break the rules above.
  - Material labels: faces at least 2 cm from a boundary are classified exactly; slivers inherit from their own side of the line.
- **Sidewalk / junction method:** adds the road/sidewalk line (Rua Principal half-width −0.55 m) and the street-*type* switch line, where v3 assigns materials by the nearest street. Lines overshoot the street edge by 2 cm so regions are closed. The first attempt leaked 6 m² of path into the sidewalk through a gap; this was fixed and verified.
- **Measured r2 (17/17 checks):**
  - Heights identical to v3 (A max 0.02 mm, B max 0.3 mm; 0 samples over 1 mm).
  - Seam to v3: ≤ 0.2 mm.
  - Boundaries vs exact: street edge 1.6 cm (A) and 1.2 cm (B); road/sidewalk 1.1 cm; junction line 1.1 cm. v3 was off by 7.3–7.4 cm; the r1 method had 6.5 cm (A slivers) and 5.3 cm at the junction.
  - Street width within 1.2 cm (v3: 13.8 cm).
  - Sidewalk width within 0.7 cm (v3: 10.4 cm) and carriageway within 1.2 cm (v3: 11.2 cm), over 15 samples.
  - Stair ends at the v3 height, 50/50 stair-tread points on the street surface, walls buried and never on the street.
  - Both networks connected, including the W2, bar and house doors.
- **Observations needing a user decision:**
  - **(a) Junction wedge:** v3's nearest-street rule produces a sharp path wedge into the sidewalk at the junction. Now that it is drawn crisply, it is clearly visible; real curb returns or corner radii would be a design change.
  - **(b) Line waviness:** v3 half-widths change in small steps every 0.5 m along each centre line. This gives slight waviness at very close range, which could be smoothed by up to about 2 cm.
  - **(c) Shading scope:** smooth shading is limited to the sections; the outside terrain is still flat-shaded v3.
- **Not done (out of scope):** curb or kerb geometry, outside-section terrain, and Unity export.

### Next task (authoritative; updated 2026-11-19)
0. **Hand-off:** development moves to OpenAI Codex. Read `docs/CODEX_HANDOFF.md` first. It lists the recommended order of work and the separate early Unity playable test of Composition V2.
1. Milestones 1, 2 and 3 (R2 working plan) are accepted. The next gates are the representative Blender area and the early Unity test, in the order given in the handoff. Each step still has a user gate (plan §7).
2. No Stage B, full-neighborhood Unity export or landmark building until instructed. (The early Composition V2 Unity test is a separate validation milestone that the user has requested; it is not the full export.)

### Version-integrity findings (2026-11-19)
Method: each `.blend` was compared with its `.blend1` in a separate Blender 5.3 process from scratch copies (per-object transforms, mesh vertex/topology/UV hashes, materials). v3–v6 were also rebuilt into scratch with the current scripts. No project file was opened for writing.
- **Timestamps:** each builder writes the `.blend` and the `.layout.json` together, so the `.blend1` file carries the original build time. A later `.blend` time means the file was saved again afterwards.
- **I-1 (RESOLVED 2026-11-19: V10.1 restored, see Approved above):** the approved home was reverted on disk. `favela_stage1_v10_home.blend` was re-saved at 20:25 on 11-18 with the pre-alignment interior. Only `BLD_Residential_001_Int_Walls` (pantry wall back at x 6.76–6.88; 200 vs 192 verts) and `BLD_Residential_001_Wood_Weathered` (pantry door casing) differ. The cause is not recorded. Neighborhood **v1 contains V10.1, but v2–v6 contain the PRE-alignment home** (their checks for an "identical home" compared against the reverted base). Every later neighborhood must be rebuilt from the V10.1 file.
- **I-2:** `favela_neighborhood_60x60_stageA_v1.blend` was re-saved at 20:43 with one manual change: the `BLD_R17_Mass` transform was moved. The original build is in `.blend1`. v1 is superseded, so this has low impact.
- **I-3:** v2, v3, v4 and v5 were re-saved later (v5 at 23:36, after v6 existed) with **no content change**. These were harmless saves.
- **I-4:** the v6 final build (22:48, md5 `9ed9d94e…`) matches its `.layout.json`.
  - On 2026-11-19 at 00:48 something outside this session (probably an open Blender GUI) saved `favela_neighborhood_60x60_stageA_v6.blend` again (md5 `0d35d5a3…`). Content is unchanged: 0 of 278 objects differ.
  - That save moved the 22:48 build into `.blend1` and pushed out the earlier 22:42 iteration, which was recovered to `backups/favela_neighborhood_60x60_stageA_v6_earlier_iteration_20261118-2242.blend`.
  - **Close the historical .blend files in Blender without saving.**
- **Reproducibility with current scripts:**
  - v4 and v5 rebuild with **identical geometry** (0 of 429 objects differ).
  - v3 is **not reproducible**: the shared builder was later changed for v4–v6, and all 76 building objects differ. Streets and terrain still rebuild identically.
  - v6 is **not reproducible**: `neighborhood_layout_v6.py` was edited at 22:50, after the build. The rebuild produces `N005` instead of `B028`, and 48 objects differ.
  - v1 and v2 were not rebuild-tested.
  - User decision (2026-11-19): v3 and v6 stay as frozen, non-reproducible historical binaries. Their builders will not be rewritten.
- **Hygiene:** `.gitignore` excludes `*.blend1`, and the V10.1 home existed only as a `.blend1` that Blender overwrites on the next save. It was copied to `backups/` on 2026-11-19 (an added file only, nothing overwritten).

### Open questions (do not silently invent answers)
- Whether `unity/FavelaURPTest/Library` (~1.7 GB, regenerable) should be excluded from backups and version control.
- Target PC/GPU hardware and a preliminary performance objective; hillside steepness; player camera and traversable alley/doorway constraints; default gameplay lighting.

### Long-term scope
150 × 150 m final map on Windows PC / Unity URP, gated by approvals. The football court, school, church and landmark tower belong to a later expansion. Art direction: stylized realism (`docs/ART_DIRECTION.md`, `design.md` §21–22); environment signage in pt-BR.

## Current files
| File | Role | State |
|---|---|---|
| favela_stage1_v10_home.blend | Approved player home V10.1 (restored 2026-11-19) | Authoritative; protected; md5 e4e82b80… |
| backups/favela_stage1_v10_1_home_APPROVED_from_blend1_20261118-1826.blend | Verified V10.1 backup | Identical to the authoritative file |
| backups/favela_stage1_v10_home_REVERTED_prealign_resaved_20261118-2025.blend | Reverted pre-alignment home | Archive only |
| favela_neighborhood_60x60_stageA_v1–v6.blend | Historical Stage A versions | Frozen; v6 is the latest but unapproved, too sparse, and contains the pre-alignment home |
| favela_neighborhood_60x60_stageA_v3.blend | Source of the approved street layout | Streets/terrain approved; buildings not |
| unity/FavelaURPTest/Assets/Favela/Scenes/FavelaHomeV10Playable.unity | Unity player-home scene (V10.1) | Home only |
| src/neighborhood_layout_v3.py … _v6.py, src/build_neighborhood_stageA_v3.py (+ v4–v6 wrappers) | Chained Stage A generator | v6 script edited after its build; see the reproducibility findings |
| tools/validate_neighborhood_stageA_v3.py (--variant), tools/audit_buildings.py | Stage A validator and spec audit | Threshold checks only |
| previews/neighborhood_stageA_v6/ | v6 renders, validation, modifications_v6.json | Reference |

## Historical Stage 1 files (15 × 15 m look-dev; kept for audit)
File	Role	State
favela_stage1.blend	Pass 3 baseline (4 houses)	Unchanged by Pass A (md5 13e460f1…a935ed448 before and after)
favela_stage1_v6_home.blend	Player home 6.80 x 7.00 m (plan v3.1), from v5 via src/build_home_v6.py	Validated (27/27 + stage1); v5 favela_stage1_v5_home.blend untouched (md5 be4e8fb9…)
unity/FavelaURPTest/Assets/Favela/Scenes/FavelaHomeV6Playable.unity	v6 playable scene	Build 16/16, Play Mode 59/59
favela_stage1_v3_passA.blend	Pass A benchmark (hero + alley restyled)	Generated by src/lookdev_pass_a.py, validated
backups/pass3_2026-11-15/	Versioned backup of pass 3 blend, build script, validation JSON and 12 renders	md5-verified copies
favela_stage1_v1.blend, favela_stage1_v2.blend	Earlier approved/archived passes	Untouched
src/build_stage1.py	Pass 3 geometry builder	Unchanged
src/gen_textures_passA.py	Deterministic tileable URP texture generator (seed 20261115)	New
src/lookdev_pass_a.py	Non-destructive Pass A look-dev (base → new versioned file, optional renders)	New
tools/contact_sheet.py	Before / warm / neutral comparison sheet	New
textures/	29 PNGs + material_manifest_passA.json (Unity URP/Lit settings per material)	New
previews/passA/	12 renders (6 cameras x warm/neutral) + passA_comparison_sheet.png	New


Verified work
- [x] Blender 5.3.0 MCP connection verified; binary C:\Program Files\Blender Foundation\Blender 5.3\blender.exe.
- [x] Pass 1–2: hero house + alley; user approved pass 2 visual quality on 2026-11-15 (favela_stage1_v2.blend, previews/v2/, src/build_stage1_v2_backup.py).
- [x] Pass 3: four residences (BLD_Residential_001–`004`), side and back passages. Re-validated 2026-11-15 in a separate Blender process: exit 0, 79 meshes, 44,821 polygons (72,788 tris), 28 materials, 0 failures / 0 warnings. Full-block quality NOT approved.
- [x] Art-direction assessment of pass 3 against stylized realism (2026-11-15): washed-out lighting, uniform procedural noise, wallpaper-like brick, boxy silhouettes, flat windows, per-house/per-material merged meshes, 23 % of triangles in text-mesh signs.
- [x] Pass A (hero house + adjacent alley only), favela_stage1_v3_passA.blend:
  - 15 new URP-style materials (M_*): image textures via UV (BaseColor sRGB, OpenGL Normal, Mask R=metallic G=occlusion A=smoothness) + palette tint as Base Color. No procedural noise, no vertex colours. Applied only to hero objects and alley terrain/props (20 slots); houses 2–4 keep pass-3 materials.
  - Brick replaced with Brazilian ceramic block (29 x 19 cm, thick sloppy mortar), tile 1.22 x 1.23 m.
  - Window defect fixed for the hero: pass-3 Interior_Dark panels sat 14 cm OUTSIDE the wall (dress_opening used mid + o*0.25), covering glass and bars. Replaced by recessed room boxes + alpha-clip curtain cards (*_Interior_Cards, 66 quads); glass non-metallic, alpha 0.35, no shadow; sash ring + mullion/transom (*_Window_Sash). 12 windows.
  - Localized weathering via decal quads on one atlas (hero 44, alley 25 quads): ground grime, sill runoff, slab drips, rust streaks, peeled paint, rising damp, cracks, floor dirt at wall bases.
  - Two light rigs: warm (4300 K sun, 25° elevation, gradient ambient, light haze) and neutral (5800 K, 52°, no haze). Ambient is a sky/equator/ground gradient = Unity "Gradient" environment lighting. Haze cube FX_Haze_PreviewOnly is Blender preview only (Unity: URP fog).
  - Validation: tools/validate_blend.py --stage stage1 in a separate Blender 5.3.0 process: exit 0, 83 meshes, 44,992 polygons (73,226 tris), 41 materials in use (pass-3 materials remain on houses 2–4), 0 failures, 0 warnings, all 29 images found with relative paths.
  - Renders inspected by Claude: previews/passA/passA_{warm,neutral}_{street_facade,eye_alley_east,eye_alley_west,eye_alley_long,elevated_3q,hero_detail}.png. Two review iterations: brick desaturated (first try too orange), peeled-paint decal toned down (read as rust blobs), galvanized white-rust reduced (camouflage look on balcony panels).
- [x] Pass A file re-verified after reopening (2026-11-15): all 29 images use relative //textures/ paths, exist on disk and fully decode in a fresh Blender 5.3.0 process; colour spaces BaseColor = sRGB, Normal/Mask = Non-Color. Warm rig (WORLD_Warm, SUN_Warm, haze) displays correctly in the live Blender Rendered View through CAM_Street_Facade (viewport restored afterwards; file not saved).
- [x] User approved Pass A on 2026-11-15 as the initial stylized-realism benchmark — NOT final production art.
- [x] Pass A file backed up to backups/passA_2026-11-15/ (blend + scripts, md5-verified) before Pass B.
- [x] Pass B (houses 2–4 + passages), favela_stage1_v4_passB.blend, built by src/lookdev_pass_b.py from the Pass A file (Pass A and pass-3 files md5-unchanged):
  - Wall faces/openings recorded from src/build_stage1.py (builders run against a recording stub); recorder cross-checked against the Pass A hero opening list.
  - Window fix applied to houses 2–4 (16 windows): Interior_Dark outside-wall panels removed, room boxes + curtain cards + sashes added, glass non-metallic/no shadow.
  - Rule-based decals from recorded faces: house 2 = 43, house 3 = 27, house 4 = 45 quads; passage floor dirt 15 quads (ALLEY_Decals_002).
  - All pass-3 materials remapped (55 slots) to the M_* library; new tints ochre #CBAC76, coral #C99A8C, faded blue #A6B4BF, sign red #B5574A; flat M_* for plastics, rubber, cables, fabrics, sign text. One manifest for the whole file: textures/material_manifest.json (28 materials).
  - Validation (separate Blender 5.3.0 process): exit 0, 90 meshes, 45,273 polygons (73,916 tris), 29 materials in use (28 M_* + Blender-only FX_Haze_Volume), 0 failures, 0 warnings. Reopen check: 29/29 images relative, present and decoded; WORLD_Warm and WORLD_Neutral both persist.
  - Renders inspected: previews/passB/passB_{warm,neutral}_*.png (10 cameras x 2) + passB_comparison_sheet.png (pass 3 / warm / neutral). One review iteration: the three new paint tints were muted after reading too saturated in sky-lit shade.
- [x] User approved Pass B on 2026-11-15.
- [x] Unity URP import test (hero slice), details in docs/UNITY_IMPORT_TEST.md: Unity 6000.3.12f1 batch mode, Unity Personal licence OK; new project unity/FavelaURPTest/ (minimal manifest, URP 17.3.0). Final run 24/24 checks + separate scene-reopen check passed: axes (Blender +Z → Unity +Y, +X → −X, +Y → −Z), 1 m cube = 1 m, all 36 objects within 0.00001 m, correct per-object materials, texture import types, 22 MeshColliders, alley width 2.000 m, capsule fit/sweep. Saved scene Assets/Favela/Scenes/FavelaURPTest.unity. Repeatable runner tools/run_unity_import_test.sh. Screenshots + Blender comparison in previews/unity/.
- [ ] Performance, play-mode/CharacterController, NavMesh, interactive Game-view look: NOT tested.
Known limitations (Pass B)
- favela_stage1_v3_passA.blend does not contain WORLD_Neutral (0 users at save, so Blender dropped it); the Pass A neutral renders were valid (same session). Pass B recreates it and pins both worlds with a fake user.
- In wide overview shots the warm haze (approved Pass A rig, density 0.006) tints the background brown at ~25 m; left unchanged.
- Rule-based decal placement avoids openings and listed sign/awning areas, but is not hand-art-directed per wall.
- Seam lines, text-mesh signs, flat terrain: unchanged (see below).
Known limitations (Pass A)
- Thin horizontal seam lines on hero walls come from pass-3 geometry (each wall is split into separate bevelled boxes around openings). Geometry was preserved per instruction; fix = merge coplanar wall panels / bevel only outer edges (planned for the geometry pass).
- Mixed look in wide shots: houses 2–4 still use pass-3 procedural materials, and their windows still have the outside-panel defect.
- Signs remain text-converted meshes (~16.6k tris); sign boards restyled only.
- Hero still uses pass-3 flat Fabric_* materials for laundry; Sign_Text_* unchanged.
- Blender's Principled BSDF has no AO input, so the Mask G (occlusion) is not visible in Blender renders; Unity will apply it to indirect light.
- Decals are mesh quads with an alpha-blended material; in Unity either keep as transparent quads or convert to URP Decal Projectors (requires the Decal renderer feature). Not yet tested.
- Renders use EEVEE screen-space ray tracing / fast GI; Unity equivalents (SSAO, baked or APV GI) not yet configured or compared.
- No colliders, LODs, FBX export, or Unity test yet. Terrain still flat.
Historical Unity environment checks (2026-11-15; may be obsolete)
- Editors (Unity Hub): C:\Program Files\Unity\Hub\Editor\{2022.3.62f1, 2022.3.62f3, 6000.3.12f1, 6000.4.0f1}\Editor\Unity.exe.
- 6000.3.12f1\Editor\Unity.exe -version -batchmode -nographics → printed 6000.3.12f1, exit 0. No project was opened, so licence validity in batch mode is NOT yet verified (licence files are present).
- 6000.3.12f1 bundles URP 17.3.0 (core package) and has local cached tarballs of com.unity.ai.navigation 2.0.11 and com.unity.formats.fbx 5.1.4; Windows standalone module installed. Adding either package to a project still needs user approval.
- No Unity project exists in the favela folder. Unrelated user projects exist elsewhere (e.g. Desktop\dice\diceshit, Desktop\FlameCore-*, C:\Dev\RC brains) and must not be touched.
- No Unity MCP configured. GPU: AMD Radeon RX 6600 (+ integrated Radeon).
Superseded next-action list (2026-11-18) removed on 2026-11-19; the current next task is at the top of this file. The full previous file is in backups/PROJECT_STATUS_before_integrity_pass_20261119.md.
Historical milestone notes (superseded; not operative instructions)
The entries below were previously under Current milestone. Their old “awaiting approval”, “no geometry generated” and “next goal” wording describes the state at that time, not the present state. Preserve them as audit history only.
- Stage A v6 (realistic building proportions) built and validated (2026-11-18) - awaiting approval; Stage B not started. File favela_neighborhood_60x60_stageA_v6.blend. Audit of v5 found median ground floor 12 m2 (51/76 'houses' <14 m2 or <3.2 m wide) and 7 wedding-cake stacks; v6 merges undersized masses into attached residences, removes/enlarges isolated miniatures, re-masses with one primary volume + at most one aligned upper extension. Building count 76 -> 26 (footprints changed by merging/removal only; streets/terrain/stairs/market/home untouched). New src/neighborhood_layout_v6.py, src/build_neighborhood_stageA_v6.py, tools/audit_buildings.py, validator --variant v6 (plausible dimensions, no cake stacks, market identical to v5). Details per building in previews/neighborhood_stageA_v6/modifications_v6.json.
- Stage A v5 (targeted massing refinement of locked v4) built and validated (2026-11-18) - awaiting approval; Stage B not started. File favela_neighborhood_60x60_stageA_v5.blend; layout, footprints, doors, terrain, market, home identical to v4 (validator proves footprints/entrances identical + supported upper volumes). New src/neighborhood_layout_v5.py (construction histories for ~46 selected buildings, list in previews/neighborhood_stageA_v5/modifications_v5.json), src/build_neighborhood_stageA_v5.py; v3 builder gained awning, rebar-slab roof, partial parapet/rooftop walls, asymmetric windows; validator --variant v5. Previews + V4/V5 comparison in previews/neighborhood_stageA_v5/.
- Stage A v4 (massing correction on the approved v3 layout) built and validated (2026-11-18) - awaiting approval; Stage B not started. File favela_neighborhood_60x60_stageA_v4.blend; streets/terrain/footprints/doors unchanged from v3; new src/neighborhood_layout_v4.py (storey allocation ~38/49/9/4 % for 1/2/3/4 closed storeys, nested partial upper floors, unfinished brick+column tops, bare-slab/parapet/tile roofs, varied floor heights and facade styles), src/build_neighborhood_stageA_v4.py (wraps the v3 builder, which gained heights/col_up/parapet/window-style support), validator --variant v4, previews previews/neighborhood_stageA_v4/ incl. v3-vs-v4 comparison. Validation PASS 0/0.
- 60 x 60 m STAGE A v3 (fundamental layout redesign: dense, irregular, generated) built and validated (2026-11-18) - awaiting user approval; Stage B not started. User rejected v2 ("planned suburban grid with bent roads"). v3 replaces terraces/parcels with a street hierarchy + hillside heightfield + growth-generated building clusters. File favela_neighborhood_60x60_stageA_v3.blend (v1/v2 and the base home file untouched), scripts src/neighborhood_layout_v3.py (pure-python generator, seed 20261120, cached in src/_layout_v3.pkl), src/build_neighborhood_stageA_v3.py, tools/validate_neighborhood_stageA_v3.py, tools/preview_layout_v3.py (2-D plan debug), src/render_neighborhood_stageA.py --layout v3, previews previews/neighborhood_stageA_v3/.
- 60 x 60 m STAGE A v2 (organic revision) built and validated (2026-11-18; originally mis-dated 11-19) - awaiting user approval; Stage B not started. User rejected v1 as too orthogonal. File favela_neighborhood_60x60_stageA_v2.blend (v1 kept untouched; base = approved favela_stage1_v10_home.blend, unchanged), scripts src/neighborhood_layout_v2.py, src/build_neighborhood_stageA_v2.py (reuses v1 builder pieces), tools/validate_neighborhood_stageA_v2.py, src/render_neighborhood_stageA.py --layout v2, previews previews/neighborhood_stageA_v2/. Superseded v1 line below is kept for history.
- 60 x 60 m neighbourhood STAGE A blockout built (2026-11-18) - awaiting user approval; Stage B not started. File favela_neighborhood_60x60_stageA_v1.blend (base = approved favela_stage1_v10_home.blend, md5 e4e82b80... unchanged), scripts src/neighborhood_layout.py, src/build_neighborhood_stageA.py, src/render_neighborhood_stageA.py, tools/validate_neighborhood_stageA.py, previews previews/neighborhood_stageA/. Details in the change log.
- Milestone revised by the user (2026-11-16): next goal is a 60 × 60 m playable neighbourhood section (not 150 × 150 yet). Major community locations (football court, landmark tower, school, church) are reserved for the future 150 × 150 map. Layout plan v2 in docs/LAYOUT_60x60.md + docs/layout60/layout_60x60.svg (v1 kept in docs/layout60/v1/) — awaiting approval; no geometry generated; L1 not started. Player-home floor plan proposed in docs/PLAYER_HOME_PLAN.md (also awaiting approval).
- Stage 1 (15 × 15 m) results: Pass A and Pass B approved (initial benchmark, not final art); first Unity URP import test passed for the hero slice.
- Unity project is consistent again (2026-11-17): the interrupted full-block import test was re-run (27/27 checks, scene reopen passed) and the runner now only replaces its own models. Player-home Unity integration + scripted walk test done (docs/UNITY_HOME_WALK_TEST.md): new scene Assets/Favela/Scenes/FavelaHomeWalkTest.unity, build checks 13/13, Play Mode walk 52/52 legs (all rooms via the real doorways, internal stair up and down, closed front/east doors block, open doors pass). Not tested: keyboard/mouse input, animated door swing and E interaction by a person; performance; interior lighting. Camera is squeezed to its minimum in 28 of 46 legs (design decision needed). 60 x 60 layout v2 still awaiting approval.
- Art direction: stylized realism (docs/ART_DIRECTION.md, design.md §21). Not photorealism.
- Full target: 150 x 150 m favela for Windows PC / Unity URP — expansion only after explicit approval at each gate.
Change log
- 2026-11-18: 60 x 60 m Stage A blockout (layout v3 from docs/LAYOUT_60x60.md v2, which was a reference, not an approved plan). Built from the v10 home file by src/build_neighborhood_stageA.py (Blender 5.3 bpy; also opened in the live Blender via MCP): the approved 15 x 15 m block (home v10 + houses 2-4, 124 objects) is only parented to BLOCK_Existing_Root at (22, 14, +2.4); mesh data/materials/local transforms verified identical to the base file. District = 20 buildings (4 existing + 15 new + Mercadinho), 12 exterior stairs (riser <= 0.179, tread >= 0.28), terraces +2.39 / +3.6 / ~+4.8 / ~+7.2 (T2/T3 and the street with a 1.5-1.7 % grade), 13 future-expansion connections C1-C13. Collections D60_* (prefix needed: the base file already has 00_Terrain etc.). Blockout materials BO_* (flat colours, no UVs/textures yet). tools/validate_neighborhood_stageA.py: PASS, 0 failures, 0 warnings: extent exactly 60 x 60, no footprint overlaps, keep-out around the home respected, 3-D ray-cast flood fill from the home doorstep reaches all 39 targets (doors, E1-E8, C1-C13, market interior and roof), stays connected when any one of 7 key stairs is closed. Previews (real Blender EEVEE renders): A1 aerial, A2/A2b from the home doorstep (west/east), A3 alley, A4 market, A5 Escadaria, TopDown. Not done / limits: street skeleton is still largely orthogonal (terrace-driven; only 5 footprints rotated 3-5 deg); windows/doors are protruding panels, not holes; signs are text meshes (MERCADINHO, OFICINA, Agua gelada); no collision proxies, UV, LOD or Unity export; the new houses' interiors are solid. Stage B and Unity export NOT started.
- 2026-11-18: v10.1 pantry wall alignment (user approved v10, asked for one fix): the pantry front wall moved from x 6.82 to the bathroom wall line x 6.46 -> one straight service wall (living-room face x 6.40 from y 3.82 to 9.88) with the bathroom door and the 0.64 m pantry door; short wall closes the pantry beside the lower flight. Pantry now 1.26 x 3.00 m, still the whole underside of the upper flight; open room 38.84 m2; bathroom, stair, exterior, upstairs unchanged. Backups backups/favela_stage1_v10_home_before_pantry_align_20261118.blend, backups/home_v10_layout_before_pantry_align_20261118.py, backups/unity_v10_before_pantry_align_20261118/. validate_home_v10.py 60/60 (new service_wall_flush), stage1 passed; Unity (copy): build 17/17, Play Mode 64/64, copied into the real project (same file names / GUIDs).
- 2026-11-18: Player home v10 - Blender only, awaiting approval (user: v9 too large, no ground-floor bedroom, pantry under the stair, bathroom beyond it on the same wall, stair direction unchanged; stop before Unity). src/home_v10_layout.py, src/build_home_v10.py (Blender MCP, from the untouched v5 file) -> favela_stage1_v10_home.blend (v5-v9 md5 unchanged). Outer 8.00 x 8.00 -> 7.40 x 7.40 m (west wall x 0.60, back wall y 11.00; front facade, east wall, east door, exterior stair, balcony unchanged); house 3 compressed less than in v9 (back passage 0.946 m). Stair: v9 configuration recorded from the mesh and kept (first tread west end of the back flight, lower flight +x, NE landing, upper flight -y along the east wall), moved 0.60 m south. Ground: open living/dining/kitchen ~39.6 m2 (kitchen on the back wall), pantry = the volume under the upper flight (0.90 x 3.00 m, soffit 2.59 -> 0.58 m, 0.64 m door from the living room), bathroom 1.26 x 2.94 m south of it on the east wall, no stair above it, 2.90 m ceiling, 0.80 m door from the living room. First: protagonist 10.17, siblings 11.15, multiuse 7.94 m2, corridor 1.14 m. tools/validate_home_v10.py 59/59, validate_blend.py --stage stage1 passed. Previews A-D with temporary labels / furniture boxes (not saved): previews/home_v10/. Approved by the user, then Unity (project copy): export 32,420 tris, compile 0 errors, build 17/17, Play Mode 64/64 (open room crossings, bathroom and pantry each through their own door, stair, all upstairs rooms, all exterior doors, camera never inside geometry); new FavelaHomeV10Playable.unity references only Favela_PlayerHome_v10.fbx; copied into the real project; screenshots previews/home_v10_unity/. Not verified: real mouse/keyboard feel; the camera squeezes inside the 0.9 m pantry (screenshot shows only walls).
- 2026-11-18: Player home v9 (user rejected v8 after a walkthrough: entrance-side partitions, missing/unclear bathroom + pantry, dead strip behind the stair, narrow awkward upstairs corridor, two upstairs wall/ceiling defects). src/home_v9_layout.py, src/build_home_v9.py (run via Blender MCP from the untouched v5 file) -> favela_stage1_v9_home.blend (v5-v7 md5 unchanged; v8 was re-saved once for a viewport-only fix, pre-fix copy in backups/). Same 8 x 8 m shell. Changes: L stair moved 1.00 m north (lower flight against the back wall: no strip behind it); ground floor = one 7.56 x 4.76 m living/dining/kitchen room (36.0 m2; the stair top passes over its NE corner, 0.25 m2 there has < 2.0 m headroom) with ONE back line y 8.64: parents 9.33 m2 (door), bathroom 3.43 m2 (door), open stair lobby, under-stair pantry 1.60 m2 (0.70 x 1.70 m doorway); first floor = straight 1.20 m corridor wall-to-wall (west window) + east hall (balcony, east door): protagonist 12.45 m2 (front-west), multiuse 10.26 m2, siblings 13.10 m2, each own door; wooden casings on all interior doorways. Defects found and fixed: (1) first-floor east extension wall was built without the window whose liner hole existed -> turquoise patch (builder now passes the openings); (2) saw-tooth light line at wall/ceiling junctions in Unity: diagnosed with test renders (gone with a 12 m shadow distance) = shadow-map resolution of the project URP asset (1 cascade over 60 m) -> Assets/Favela/Settings/FavelaURP.asset shadow cascades 1 -> 4 (project-wide; backup backups/unity_settings_20261118/); also partitions run 0.10 m into the slabs, ring beam under every slab edge, 0.15 m slab lips (north, roof east); (3) frame columns 2-3 cm proud of the inner face -> flush; window reveals painted inside. Checks: tools/validate_home_v9.py 59/59 (incl. openings are real holes, wall/ceiling junction closed, partitions into slab, corridor 1.20 m, no door between rooms), validate_blend.py --stage stage1 passed (94 meshes). Unity (copy): export 32,816 tris, compile 0 errors, build 17/17, Play Mode 64/64; FavelaHomeV9Playable.unity references only Favela_PlayerHome_v9.fbx; copied into the real project. Previews previews/home_v9/, previews/home_v9_unity/. Not verified: real mouse/keyboard feel; the third-person camera still rises in the narrow corridor/bathroom (camera not changed).
- 2026-11-18: Player home v8 = 8.00 x 8.00 m (second v8 brief; replaces the 7.60 x 7.00 draft). Outer 6.80 x 7.00 (v7) -> 8.00 x 8.00 m: west wall x 1.20 -> 0.00 (stage-1 block edge), back wall y 10.60 -> 11.60; front facade, front door, balcony, east door and exterior stair unchanged. Neighbour adjustment: house 3 (background, not enterable) compressed in depth (y' = 12.16 + (y-11)*0.723, back edge 15.12 fixed; facade 11.60 -> 12.59), its facade props, sign and the passage pavement follow; two electrical cables re-strung; back passage min 0.925 m (was 0.908). Built in Blender 5.3.0 via the Blender MCP with src/build_home_v8.py + src/home_v8_layout.py (same pipeline that produced v7 from the untouched v5 file) -> favela_stage1_v8_home.blend (md5 9457b744...; v5/v6/v7 unchanged). Ground: continuous full-height living + dining + American kitchen 33.84 m2 (6.54 x 4.76 + 1.02 x 2.66 kitchen strip; + 4.13 m2 nook/stair lobby), only enclosed rooms parents 8.52 m2, bathroom 3.29 m2, under-stair pantry, open service nook behind the stair. First: siblings 15.23 m2 (13.19 + 2.04 wardrobe alcove), multiuse 12.15 m2, protagonist 13.27 m2, each with its own 0.80 m door on hall/corridor, no door between rooms; hall + corridor 10.21 m2. Checks: tools/validate_home_v8.py 52/52 (incl. 145 front-door sight lines with 0 blocked, open area 32-36 m2, no-door-between-rooms flood test, furniture footprints for a 5-seat table, kitchen run + peninsula, beds), validate_blend.py --stage stage1 passed (94 meshes, 48,146 polys). Unity (project copy): export 30,532 tris, compile 0 errors, build 16/16, Play Mode 65/65 (incl. straight crossings of the open room, every room, service nook, stair, all doors, camera never inside geometry); FavelaHomeV8Playable.unity references only the new Favela_PlayerHome_v8.fbx (md5 acd5a655...); copied into the real project. Previews previews/home_v8/, previews/home_v8_unity/. Not tested: real keyboard/mouse feel; the close indoor camera partly hides the north view behind the placeholder capsule; jagged shadow edge on the inner front wall in Unity.
- 2026-11-18: (superseded) first v8 draft 7.60 x 7.00 m, archived in backups/v8_draft_7.6x7.0_20261118/ (blend, scripts, Unity scene/FBX, previews). User then required ~8 x 8 m.
- 2026-11-17: Player home v7 (docs/PLAYER_HOME_PLAN_V7.md, docs/UNITY_HOME_V7.md): targeted interior correction after hands-on review of v6 - open-plan ground floor (living + dining + kitchen 27.8 m2, bathroom moved to the back, parents 6.6 m2), pantry under the stair, first-floor storage replaced by a multiuse room (6.75 m2) with three independent doors off a 0.90 m corridor. Same 6.80 x 7.00 m footprint. favela_stage1_v7_home.blend (v5 and v6 untouched), 3D validation 28/28, Unity build 16/16, Play Mode 60/60, camera test: 2 of 46 poses (bathroom and stair lobby facing east) still tight. New scene FavelaHomeV7Playable.unity, HybridCameraV2 pitch limits raised. Awaiting user review.
- 2026-11-17: Camera v2 (docs/UNITY_CAMERA_V2.md): new HybridCameraV2 (derives from HybridCamera; adaptive distance/pitch/shoulder/FOV, look-ahead, feeler collision), new scene FavelaHomeV6Camera.unity (v1 scene kept as reference), CameraSelfTest + tools/run_unity_camera_v2_test.sh. Indoor avg distance 1.22 -> 1.59 m, character covers 6.3 % (was 13.9 %, worst 35 % -> 11 %), no clipping/occlusion, gameplay regression 59/59, camera test 7/7 (thresholds set relative to the v1 baseline). Limits: door-jamb/stair-landing squeeze ~0.2 m/frame (not better than v1), tight view from above in small rooms, feel with a real mouse untested.
- 2026-11-17: Player home v6 built and tested (user approved 6.80 x 7.00 m with two refinements): plan v3.1 (docs/PLAYER_HOME_PLAN_V3_1.md; hall+corridor 12.4 -> 10.97 m2, siblings 14.36, protagonist 6.89, storage 3.93; main routes >= 0.75-1.00 m with furniture placeholders) -> favela_stage1_v6_home.blend (src/build_home_v6.py, data src/home_v31_layout.py; v5 untouched). 3D validation tools/validate_home_v6.py 27/27 (room sizes, 0.80 x 2.10 doors, stair 17 risers 0.182 m / headroom 2.35 m / 0.90 m wide, back passage to house 3 0.91 m, no intersections), validate_blend.py --stage stage1 passed. Unity: new FavelaHomeV6Playable.unity (docs/UNITY_HOME_V6.md), build 16/16, Play Mode 59/59 (all rooms, doors, stair up/down, camera never inside geometry). The 2D checker had missed a 0.46 m gap in front of the bathroom door; found by the Unity walk, fixed. Camera still tight in small rooms (not tuned). Awaiting user review.
- 2026-11-17: Player-home interior revision v3 PROPOSED, awaiting approval (docs/PLAYER_HOME_PLAN_V3.md, src/player_home_plan_v3.py, docs/player_home/v3/): after hands-on play the home feels cramped; analysis: rearranging cannot close the ~8 m² gap; proposal outer 6.00x6.40 -> 6.80x7.00 (+0.80 west, +0.60 north), living+dining+kitchen 17.2 -> 26.0 m², 0.80 m doors, 0.90 m stair, camera changes recommended. Fits the 60x60 layout (west gap 2.0->1.2 m, north 1.6->1.0 m). Plan only: no Blender/Unity file changed.
- 2026-11-17: First hands-on play by the user: HUD visible and working, movement and doors fine, no passing problems. Fixed after feedback: door prompt now names the door and requires facing it; balcony gate became a real door (70 degrees) in the playable scene. Verified on a project COPY (Editor was open): compile 0 errors, 6/6 + 41/41; scene copied back. User noted interior doors look narrow / may look small next to a real character model: open design decision (widen to 0.80-0.90 m in a Blender v6), nothing changed yet.
- 2026-11-17: Manually playable prototype Assets/Favela/Scenes/FavelaHomePlayable.unity (WASD, mouse camera, Shift run, E doors, hybrid indoor/outdoor camera with collision and smoothing, IMGUI instructions, placeholder capsule). Compiles with 0 errors; scripted Play Mode test 32/32 (movement, run, gravity, doors incl. swing-away and bounce-back, stair, camera never inside geometry). NOT tested: physical keyboard/mouse, HUD pixels (OnGUI does not run in batch). Automated-test scene/scripts, Blender files and package manifest unchanged. Details: docs/UNITY_PLAYABLE_PROTOTYPE.md.
- 2026-11-17: Unity home integration: new Editor/runtime scripts (FavelaHomeWalkTest, DoorLeaf, HomeWalkController, HomeWalkSelfTest), exporter --scope home with static/door/visual roles, tools/run_unity_home_test.sh (~25 s). Interrupted full-block import test repaired (27/27). Results and limitations in docs/UNITY_HOME_WALK_TEST.md. No packages added; v4/v5 blends unchanged.
- 2026-11-16: Player-home interior SHELL built (src/build_home_interior.py -> favela_stage1_v5_home.blend; v4 md5-unchanged): changes C1-C6 applied, partitions, wall liner, ground screed, internal L-stair, separate door leaves + balcony gate, preview-only bulbs/cameras (FX_*, CAM_Home_*). Renders in previews/home/ inspected (cutaways match the approved plan). Structural validation run (see session). NOT done: Unity export/walk test of v5 (export script + Unity test still need door/liner collider exclusions and the walk probe; Unity project still in the interrupted in-between state), no furniture.
- 2026-11-16: User approved player-home floor plan v2 (docs/PLAYER_HOME_PLAN.md). Approval covers the plan only; no interior geometry modelled yet. 60 x 60 layout v2 still awaiting approval.
- 2026-11-16: Player-home floor plan v2 (user revisions): internal L-shaped stair in the NE corner (17 x 0.182 m risers, 0.25 m treads, 0.85 m wide, min headroom 2.35 m, 3.9 m2 ground footprint + 3.3 m2 slab opening); living+kitchen 17.2 m2, parents 7.4, bathroom 3.2, siblings 12.0, protagonist 5.9, storage 3.7, hall 6.6. Planned changes C1-C6 (kitchen window, two doors to 2.10 m, working front door, slab opening, remove 'Aluga-se quarto' sign). Third level stays inaccessible. Checks: 0 errors, 12 openings each in one room, whole house reachable from the front door. v1 kept in docs/player_home/v1/. Awaiting approval; nothing modelled.
- 2026-11-16: Player-home floor plan proposed (docs/PLAYER_HOME_PLAN.md, src/player_home_plan.py): family of 5; ground floor living+kitchen 22.1 m2, parents 7.4, bathroom 2.6; first floor siblings 12.8, protagonist 7.3, landing, storage. Checked against the recorded shell (inner 5.56 x 5.96 m per floor): 0 errors, all 11 existing openings land in one room. Found: two first-floor openings only 1.80 m high, kitchen has no window, front door is a closed slab, no roof-terrace access. User decisions recorded: turquoise not exclusive to the home; "47" and market name stay placeholders. Awaiting approval; no interior modelled.
- 2026-11-16: Layout v2 after user clarification: 19 residential buildings (4 existing + 15 new, mostly exterior-only); enterable only player home + small market; workshop exterior-only; kiosk and south shells removed; plaza reduced to a Largo; vacant lot; 10 edge connections (C1–C10) for the future 150 × 150 map. L1 approval from v1 was superseded by this clarification.
- 2026-11-16: 60 × 60 m layout plan proposed (24 residential buildings incl. the 4 existing; enterable player home, market, partial workshop; Pracinha; terraces 0 → +7.2 m; existing block at offset (22, 14, +2.4) with the hero house as player home). src/layout60_plan.py generates the SVG/JSON. Full-block export option added to src/export_unity_test.py / runner (--scope full); its Unity run is pending (Editor was open).
- 2026-11-15: Unity URP import test (hero slice) passed after fixing: Unity's default-package rewrite of the manifest (reverted), async-shader placeholder captures (first misread as fog), decal specular squares. See docs/UNITY_IMPORT_TEST.md.
- 2026-11-15: Pass B built for houses 2–4 (see Verified work); awaiting approval. User approved Unity 6000.3.12f1 via command line + Editor scripts, no Unity MCP.
- 2026-11-15: Pass A re-verified after reopen (paths, decode, Rendered View) and approved by the user as the initial benchmark.
- 2026-11-15: Pass A hero-house visual benchmark (see Verified work). Backups in backups/pass3_2026-11-15/. favela_stage1.blend not modified.
- 2026-11-15: Art direction changed to stylized realism (docs/ART_DIRECTION.md); pass 3 re-validated and assessed.
- 2026-11-15: Pass 3: houses 2–4, passages, gutter, clothesline, cables, 7 new cameras; hero corner columns.
- 2026-11-15: Pass 2 fixes: horizontal brick courses, window frames/glass/sill, 8 mm bevel, new street-facade camera.
- 2026-11-15: Pass 1 hero house + alley built.
- 2026-11-15: Workflow starter created.
2026-11-19 - Stage A v2 organic revision
- Same 60x60 m boundary, market, terrace elevations, 12 stairs (ST03 shifted to x 13.2-16.2) and 13 future connections; home block untouched (124 base objects identical apart from the parent offset).
- Plan changes: terrain zones are now bent polygons (street edges, T1/T2/T3 terrace edges), lanes are bands following them (Rua Principal, Rua do Largo, Rua de Cima, Beco do Muro meander 0.7-1.6 m), 2 parallel back lanes removed, new Beco do Alto Leste. 15 residential buildings are now 36 convex volumes (skewed fronts that follow the street, stepped facades, attached chains R05-R06 / R07-R08 / R19-R20, 2 cantilevered upper floors R06/R07, 6 unfinished upper storeys, jutting bay R10, 8 balconies).
- Validation tools/validate_neighborhood_stageA_v2.py: PASS, 0 failures, 0 warnings (no volume overlaps, none in the home keep-out, no lane/wall through a building, all 39 nav targets reachable from the home doorstep, 7 single-stair-closure scenarios OK, min lane width 2.07 m).
- Known limits: terrace-driven street skeleton still reads partly orthogonal in plan; blockout only (no openings, textures, UVs, colliders, Unity export).
- Base-file note (found 2026-11-18 20:41): favela_stage1_v10_home.blend was re-saved at 20:25 by something outside the Stage A scripts (md5 now 3552e87b..., previous state kept by Blender in favela_stage1_v10_home.blend1, md5 e4e82b80...). Only 2 meshes differ from that backup: BLD_Residential_001_Int_Walls (192 -> 200 verts) and BLD_Residential_001_Wood_Weathered (same topology, small vertex shift). Stage A v1 was built from the older state, v2 from the current file. Not reverted; awaiting the user's decision on which state is the approved one.
2026-11-18 - Stage A v3 (dense irregular redesign)
- Method: 15 smoothed streets in a hierarchy (primary Rua Principal 3.8 m, looping secondary ring "Rua da Volta" 2.4 m, 6 secondary lanes ~1.9 m, 8 narrow alleys 1.4-1.6 m, 13 boundary exits = future-expansion connections); heightfield terrain (0.15 m mesh) with pads for the home block and the Mercadinho and 2 raised platforms (retaining walls + auto stairs); buildings grown as rows that follow street edges with shared walls and stepped facades, then second-row / extension / infill volumes attached to existing walls (non-touching neighbours keep >= 1.0 m); door on an accessible connected cell else the building is dropped; floor level from the ground in front of the door (raised entrances with 1-4 risers).
- Result: 76 new building masses (97 convex volumes, 65 properties) + Mercadinho + 4 approved block houses = 81; storeys 1:14 2:29 3:15 4:18; 21 partial upper floors, 7 unfinished tops, 15 balconies; 50 shared-wall pairs, 20 deliberate narrow alleys; building footprints 33 % of the 60x60 m, streets 21 %.
- Validation tools/validate_neighborhood_stageA_v3.py: PASS, 0 failures, 0 warnings. Home block identical to the current base file (124 objects). Nav flood now treats walls as blocking: all 79 building doors + 102 nav targets reachable from the home doorstep, market interior + roof, both ends of all 4 platform stairs + market roof stair, all 232 street centre-line samples, ring loop stays connected when closed at 4 places.
- Known limits: blockout only (flat colours, no openings/UVs/colliders/Unity export); street/dirt material edges follow a 0.15 m grid (jagged close up); mostly flat roofs; only 2 platforms / 5 stairs of terrain layering, no bridges; no football field / school / church (not in Stage A); a debug plan previews/neighborhood_stageA_v3/plan_debug.png is a dev aid, not a deliverable.
- 2026-11-19: Integrity and documentation pass (no geometry changed). Found the V10 home file re-saved with the pre-alignment interior (I-1), and v2–v6 built on it. v4/v5 reproducible; v3/v6 not. Backed up V10.1 from .blend1. Restored CLAUDE.md (the old lowercase claude.md held a refactor request and was moved to backups/claude_md_refactor_request_20261118.md).
- 2026-11-19: User decisions applied. V10.1 restored as favela_stage1_v10_home.blend: byte copy of the verified backup, md5 e4e82b80…, 0/124 objects differ, validate_home_v10.py 60/60. The reverted file was archived in backups/ first. Stage A v1–v6 frozen as history (v3 and v6 not reproducible; builders not repaired). v3 streets stay approved; v6 is unapproved and not the foundation. Next: 3–4 independent residential prototypes. No geometry, neighborhood or Unity files changed.
- 2026-11-19: Residential archetypes v1 (A casa térrea, B sobrado geminado, C casa ampliada, D conjunto geminado) built in the new file favela_residential_archetypes_v1.blend by src/build_archetypes_v1.py + src/residential_kit_v1.py. Report 15/15; 10 renders in previews/archetypes_v1/. No neighborhood, home or Unity file changed. Awaiting visual approval before any neighborhood generator.
- 2026-11-19: Integrated neighbourhood composition test v1: favela_neighborhood_composition_test_v1.blend (V10.1 block + v3 layout objects unchanged, 8 new laje-based units W1 W2 S1-S4 E1 E2), 51/51 checks, 9 previews. Awaiting visual approval.
- 2026-11-19: Composition test v1 approved as the direction. Composition test v2 built (favela_neighborhood_composition_test_v2.blend): W2 lowered to 2 storeys, varied roof access, rougher D character, service cables to the v3 poles; 50/50 checks; protected core re-verified; 10 previews incl. v1-vs-v2 sheet. Awaiting review.
- 2026-11-19: User approved Composition V2 as the architectural foundation and the Leartes screenshots as the exterior visual target (reference only, original work). Wrote docs/STAGE_A_EXPANSION_PLAN.md (awaiting approval); added the approved residential language, exterior target and future landmark brief to ART_DIRECTION.md. No geometry changed.
- 2026-11-19: Plan approved with refinements R1–R3. Milestone 1: favela_res package built; it reproduces Composition V2 identically (208/208 objects, 96/96 materials, renders ≤ 1/255); family test 253/253. Awaiting approval before the street-edge prototype.
- 2026-11-19: Milestone 1 approved. Milestone 2: smooth street-edge prototype on one section (favela_street_edge_prototype_r1.blend); heights identical to v3, edges within 1.6 cm and widths within 1 cm of the exact v3 definition (v3: 7.3 cm / 13.8 cm); 13/13 checks; 5 before/after render pairs. v3 terrain untouched. Awaiting visual approval.
- 2026-11-19: Milestone 2 r2 extension: favela_street_edge_prototype_r2.blend. Smooth ground_z normals (positions unchanged) remove the ramp faceting; safe weld/flip cleanup cuts thin triangles 267→35 / 238→56 with heights identical to v3; new Rua Principal sidewalk + junction section within 1.2 cm (v3: 7–11 cm); 17/17 checks; 27 renders + 9 three-panel sheets. Awaiting review.
