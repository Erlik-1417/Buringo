# Stage A — 60 × 60 m residential expansion plan

Status: **APPROVED by the user on 2026-11-19, with three refinements (R1–R3 below).** Work proceeds one milestone at a time, with the user gates in §7.

**User refinements:**
- **R1:** The minimum dimensions (4.3 m shortest side, 24 m² ground floor) are practical guidelines for independent family homes, not universal limits. Small shops, utility structures and extensions attached to a larger home may be smaller when architecturally justified.
- **R2:** The 40–55 % coverage figure is a planning guideline, not a target. Organic density, credible spatial relationships and visual quality come first.
- **R3:** Before any map-wide road or terrain rebuild, the smooth street-edge method is demonstrated on one small representative section. It is compared with the original v3 geometry (slopes, road widths, retaining walls, stair connections), and rolled out only after user approval.
Architectural language and visual targets: `docs/ART_DIRECTION.md`. Project state and gates: `docs/PROJECT_STATUS.md`.

## 0. Starting point (all verified)
- **Approved architecture:** `favela_neighborhood_composition_test_v2.blend`, with 8 units in the test area x 13–53, y 0–37.
- **Protected:** the V10.1 home and houses 2–4 (block root at (22, 14, 2.4)), the Mercadinho, and the v3 streets, terrain, stairs, retaining walls, poles, plaza and edge connections C1–C13.
- **Remaining land:** the rest of the 60 × 60 m area, in five bands outside the test area plus two small pockets inside it.

## 1. A clean, reusable building system
The v2 builder is a single script, and that script stays frozen so v2 can always be rebuilt exactly. Its proven parts move into a small package, `src/favela_res/`. The package has no dependency on v3–v6 buildings or house counts.

| Module | Content | Source |
|---|---|---|
| `kit` | Walls with real openings, frames, grilles, slabs, parapets, railings, tanks, rebar, figure | imports `residential_kit_v1.py` unchanged |
| `parts` | Concrete frame + brick infill floors, terrace and parapet edges (including uneven ones), stair rooms, hatches, external stairs, door steps, awnings, laundry, tank stands and towers, sheet-metal upper rooms | copied from `build_composition_test_v2.py` |
| `types` | **Unit families**, each a function that turns plot width, depth and slope into a unit spec | formalises the approved v2 units |
| `parcels` | Plots from the v3 street field (section 3) | new |
| `services` | v3 pole positions; cable router with roof-collision checks | from v2 |
| `materials` | Weathered blockout materials (plaster, exposed brick, concrete, worn metal) | from v2 |
| `checks` | Protected-mesh check, street/obstacle clearance, overlap, massing, dimensions, access, density, nav | from v2 plus a new nav check |

**Unit families.** All are derived from approved v2 units, and none uses a pitched roof.
- **C_expand** (S3, E2): built in phases, with a frame-and-brick rear upper floor, a front terrace and an optional external stair.
- **D_row** (W1, S1, E1): attached unit, raw brick upstairs, hatch or small stair room, laundry roof.
- **D_low** (S2): one storey with a shop or bar front and a waiting laje (starter bars ready for another floor).
- **D_sheet** (S4): newest room under a corrugated roof, with the tank on a tower.
- **Old_plastered** (W2): a more finished older house with a capped parapet.

**Rules every family enforces** (dimension minimums are guidelines per R1: errors for independent homes, warnings for justified small shops, utility rooms and attached extensions):
- At least 4.3 m on the shortest side and at least 24 m² ground floor.
- 1–3 storeys. A fourth storey is allowed at most once per section, and only on plots at least 6 × 7 m.
- Upper floors keep at least 3 of the ground floor's wall lines, with at most 1 setback.
- Roof structures must be functional: stair room, laundry, tank, or a sheet-metal room.
- Frame columns sit at corners and at spans over 4.3 m.

## 2. Protecting existing work (same method as v1 and v2)
- **Base file:** each section build opens the authoritative V10.1 file (its md5 is checked first) and only parents the block to the v3 root.
- **v3 objects** are appended unchanged from the v3 file, which is only read.
- **Collections:** protected and new objects live in separate collections (`PROTECTED_*` and `NEW_*`), and every build renders the colour-coded protected-vs-new map.
- **Every build checks:**
  - The block's meshes, materials and transforms are identical to V10.1.
  - The v3 objects are identical to the v3 file.
  - An independent re-check in a second Blender process.
  - Checksums of the historical files.
- **Protected zones** that plots may never use: the block keep-out, ≥ 2 m in front of every protected entrance, the market and its roof stair, the plaza, the platform edges, and a 1.5 m buffer around every edge connection.
- **Files:** every build writes a new versioned file, never an existing one.

## 3. Distributing the new clusters
Plots come from the streets, not from a house quota:
1. **Frontage strips:** trace both edges of every street from the v3 field and offset them inward by a 0.6–1.5 m apron.
2. **Plot cutting:** cut the strips into plots 4.8–7.5 m wide, using the free depth (5–9 m) up to the next obstacle.
3. **Back plots:** allowed only where a passage of at least 0.9 m reaches them.
4. **Leftovers:** pieces under the minimum merge into a neighbouring plot. Otherwise they become a deliberate quiet space (yard, laundry court, small garden, stair landing), never a toy house.
5. **Choosing families by position:**
   - Corners and stair heads: C_expand with an external stair.
   - Mid-row: D_row, shared walls.
   - Next to stairs, the plaza or the market: D_low with a shop front.
   - Uphill edges and platform tops: taller C_expand, where the one 4th storey per section may go.
   - About 1 in 6: Old_plastered, for calm.
6. **Determinism:** each section has a fixed seed, and plots are stored as data (`.json`) so a single plot can be edited without regenerating the others.

**Sections, built and reviewed one at a time:**

| # | Section | Area (m) | Streets | Character |
|---|---|---|---|---|
| A | Core pockets | north of the block (x 17–26, y 30–34); west strip south of Beco da Casa (x 16–21, y 12–16) | Rua da Volta, Beco da Casa, plaza | Finishes the centre around the existing v2 units; quiet plaza edge |
| B | West band | x 0–15, y 0–31 | Rua Principal W, Beco da Lavanderia, Beco do Muro (C1, C12, C13) | Low and dense D rows; laundry courts |
| C | North-west platform | x 0–20, y 31–60 (PLT_A, +1.5 m) | Ladeira Oeste, Viela Norte (C5, C10) | C_expand on the platform edge facing downhill; retaining walls kept |
| D | North-centre | x 18–42, y 36–60 | Rua da Volta arc, Beco da Caixa (C6) | Mixed; one quieter yard to break repetition |
| E | North-east platform | x 40–60, y 36–60 (PLT_B, +1.4 m) | Ladeira Leste, Rua do Alto, Viela do Alto (C7, C8, C11) | Highest ground; taller C units frame the future landmark approach |
| F | East and south-east | x 50–60, y 0–36; x 37–60, y 0–9 | ring road, Beco do Leste, Escada Sul 2 (C2, C4, C9) | Street-front D rows; small shops near the market |

**Density targets**, measured per section and with streets excluded:
- About 40–55 % of the non-street ground built.
- At least 8 % left as deliberate open space.
- Storey mix: roughly 25 % one storey, 50 % two, 20 % three, and at most one with four.

These targets are review guides, not quotas (R2). If a section looks crowded, it gets fewer, wider houses.

## 4. Preserving the roads and terrain
- **Streets and heights:** `neighborhood_layout_v3` is used only for the street field, terrain height, obstacles, platforms and connections. Its `SPECS` building list is never used.
- **Floor levels** follow the terrain (front ground + 0.12 m, never more than 0.45 m below the highest ground), with door steps of at most 0.18 m.
- **Stairs, retaining walls and the market** are the unchanged v3 objects.
- **New external stairs** may only stand on private land (checked against the street field).

## 5. Fixing the jagged street edges (proposed method)
**Cause:** the v3 terrain is a 0.15 m heightfield, and each grid face takes the road, path or dirt material by the sign of the street distance at its centre. Every boundary therefore follows the grid. The heights themselves are smooth.

**Fix: a new terrain surface `TERRAIN_District_v4`.** It is generated from the same `ground_z` and street definitions, with these steps:
1. **Smooth boundaries:** sample the street signed-distance field at 0.05 m. Extract its zero line and the road/sidewalk lines (marching squares with sub-cell interpolation), giving smooth polylines that follow the exact v3 street widths and junctions.
2. **Constrained mesh:** triangulate the terrain with those polylines as constrained edges (Blender's `mathutils.geometry.delaunay_2d_cdt`). Road, sidewalk, path, plaza and dirt become separate face groups that share boundary vertices, so there are no cracks, T-junctions or floating strips.
3. **Heights:** every vertex z comes from the same `ground_z`, so the surface heights are unchanged.
4. **Curbs:** add 0.12 m curb strips along the Rua Principal edges as separate meshes. Drains and edge wear come in Stage B.
5. **Checks:**
   - Vertex z equals `ground_z` within 1 mm.
   - Boundary lines deviate from the street-field zero line by at most 2 cm.
   - Sampled street widths equal the v3 widths within 2 cm.
   - The mesh is manifold, with no gaps.
   - The nav flood-fill reaches the same doors and connections as v3.
   - A before/after eye-level render from the existing cameras.
6. **Rollout:** the v3 terrain stays in the file, hidden and excluded from render, for A/B comparison. The v4 surface becomes the protected terrain only after you approve it.

**Fallback** if constrained triangulation proves unreliable: keep the v3 mesh and store the street distance per vertex. The material then uses a threshold on the interpolated value, which gives piecewise-straight edges in Blender and in Unity (vertex colour + Shader Graph). This needs no topology change, but its edges are less exact.

## 6. Safe to reuse / not to reuse
**Reuse:**
- `residential_kit_v1.py`, unchanged.
- The functions of `build_composition_test_v2.py`, copied into the package; the script itself stays frozen.
- `neighborhood_layout_v3.py`, for streets, terrain and protected cells only.
- The 8 v3 objects in `favela_neighborhood_60x60_stageA_v3.blend`.
- The authoritative V10.1 file.
- The nav ray-cast idea in `tools/validate_neighborhood_stageA_v3.py`, adapted.
- The blend-comparison tools from the integrity pass, promoted to `tools/verify_protected.py`.

**Do not reuse:**
- `neighborhood_layout_v4/v5/v6.py` and the `build_neighborhood_stageA_v4–v6.py` wrappers.
- The v3 `SPECS` and `D60_04_Buildings`.
- `tools/audit_buildings.py`.
- The v1–v6 `.blend` files except as read-only sources.

## 7. Sequence and approval gates
| Step | Output | Gate |
|---|---|---|
| 1 | Package refactor; rebuild v2 through it in scratch and prove it matches (same unit meshes). **DONE 2026-11-19: identical to V2** | Automatic: must match v2; user approval |
| 2 | **DONE 2026-11-19 (r1, awaiting approval):** street-edge **prototype on one representative section only**, compared with v3 for slopes, widths, retaining walls and stairs (R3); map-wide terrain v4 only after approval | **User approves the prototype, then the rollout** |
| 3 | Parcel plan for all sections (top-down plan image, plot data, no geometry) | **User approves the plot layout** |
| 4–9 | Sections A → F, one versioned file each (`favela_neighborhood_stageA_r1_sec<A–F>.blend`), each including all earlier approved sections | **User review after every section** |
| 10 | Whole-map pass: cables across sections, consistency, full validation | **User approves Stage A** → Stage B planning |

Small iterations happen inside a section (a single plot or family tweak), never across the whole map.

## 8. Validation and previews for every section
- **Automated checks:**
  - Protected meshes identical (in the build and in a separate process).
  - Footprints clear of streets (≥ 0.2 m), stairs, platform edges, protected zones and connection buffers.
  - No overlaps.
  - Family rules hold (dimensions, storeys, wall lines, setbacks, functional roofs).
  - Door steps of at most 0.18 m and stair risers of at most 0.19 m.
  - Every new and protected door reachable on foot from the street network.
  - All edge connections still reachable.
  - Density and storey-mix figures.
  - Cables clear of roofs.
- **Previews (EEVEE, fixed cameras per section, kept for comparison):**
  - A section aerial (3/4) and a top-down plot plan coloured by family.
  - 2–3 eye-level street views with 1.75 m figures, and one rooftop-level view.
  - The protected-vs-new map and a whole-map progress aerial.
  - A before/after sheet when a section is revised.
- **No hidden problems:** cameras are chosen before the build, from the plot plan, so they can't be tuned afterwards to hide problems.

## 9. Stage B approach (later, after Stage A approval)
The target is the richness of the Leartes reference. Its geometry, layouts and textures are never copied: every model, texture and composition stays original. Detailed priorities are in `ART_DIRECTION.md`. The approach:
- **Detail allocation:** player-facing areas first:
  - The front-door alley and Rua Principal by the home.
  - The Mercadinho.
  - The Escada Sul stairs.
  - The plaza.
  - Background clusters get modular shells.
- **Materials:** a small reusable URP library.
  - Tileable plaster, brick, concrete and metal.
  - A per-vertex mask that blends plaster into exposed brick (replacing the procedural noise).
  - Decal atlases for stains, cracks, drain marks, repairs and graffiti-free wear.
- **Modular props:** satellite dishes, air conditioners, antennas, tank plumbing, tarps, awnings, meters, conduits, cable bundles with proper pole attachments, street lights, clutter sets, potted and wall plants.
- **Performance:** LODs, merged static batches per cluster, colliders separate from visuals, and a measured URP budget before scaling up.

## 10. Future landmark (150 × 150 m milestone, not part of Stage A)
- **What it is:** an original hero building of 4–6 levels, built up over several phases. Its brief is in `ART_DIRECTION.md` under "Future landmark".
- **Reserved zone:** just outside the north-east corner of the 60 × 60 m area, on the hilltop (terrain about 6 m at (55, 55)). It is reached by edge connections C7 (Ladeira Leste, (44, 60)) and C11 (Viela do Alto, (60, 52)). It would be visible uphill from Rua Principal, the plaza and the north-east platform.
- **Effect on current work:** none. No 60 × 60 m geometry changes, and section E only keeps C7 and C11 open with clear sightlines.

## 11. Main risks
| Risk | Mitigation |
|---|---|
| Terrain v4 changes walkability or misaligns with the v3 stairs and walls | Heights from the same function, nav and stair-alignment checks, A/B kept, user gate |
| Plot generator recreates rows of identical houses | Family choice by position, width spread, Old_plastered calm units, review per section |
| Narrow or irregular leftovers become dwarf houses | Hard minimums; leftovers merge or become open space |
| Platform-edge plots (C, E) clash with retaining walls | Platform-edge cells are forbidden; extra eye-level camera at each wall |
| Cable router cannot reach every house (as with E1) | Allow house-to-house chains across alleys; leave unconnected rather than clip through roofs |
| File size and render time grow | Sections reviewed separately; whole-map file only at step 10 |
| Blender procedural brick and plaster do not export | Accepted for Stage A blockout; replaced by URP materials in Stage B |
