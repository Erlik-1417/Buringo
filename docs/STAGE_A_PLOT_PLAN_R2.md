# Stage A — Residential Plot Plan R2 (Milestone 3 revision, planning only)

Status: **FOR USER REVIEW** (2026-11-19). No Blender geometry was built or changed. The terrain, roads, stairs, retaining walls, connections, the V10.1 player home, the other Stage 1 buildings, the Mercadinho and the V2 units are unchanged. No Stage B work, no Unity export, no O4.

## Files
| What | Path |
|---|---|
| R2 plan data (plots, annexes, clusters, open land, checks) | `plans/stageA_plot_plan_r2.json` |
| Top-down plan (protected buildings, plots, clusters, annexes, storeys, key views, connections) | `previews/plot_plan_r2/plot_plan_r2_overview.png` |
| Area zooms A–F | `previews/plot_plan_r2/plot_plan_r2_area_{A..F}.png` |
| **R1 vs R2, same top-down view** | `previews/plot_plan_r2/plot_plan_r1_vs_r2.png` |
| Land diagnosis (where any house could fit at all) | `previews/plot_plan_r2/plot_plan_r2_land_diagnosis.png` |
| Generator R2 (new file) | `src/favela_res/parcels_r2.py` |
| Plan tool R2 / comparison tool (new files) | `tools/plot_plan_stageA_r2.py`, `tools/make_plot_plan_compare.py` |

R1's generator, tool and outputs are unchanged. `parcels.py` md5 is `ff5b8947…`, and `plans/stageA_plot_plan_r1.json` md5 is `c0586f6d…`. Two R2 runs gave identical results.

## 1. Why R1 left land empty (investigated before changing rules)
| Finding | Measured |
|---|---|
| Free buildable land, after streets, aprons, protected zones, retaining-wall bands, V2 / market / Stage 1 clearances and connection buffers | 1,699 m² |
| Of that, land that **any** credible house rectangle (4.6 × 5.2, 6.0 × 4.3 or 4.0 × 7.0 m) can cover, at any position and any angle (5° steps) | **1,259 m²** |
| The remaining 440 m² | strips too thin for any house (yellow in the land-diagnosis image) |
| After R1, and again after R2: leftover land where a credible house still fits | **0 m²** |

**Physical limits (most of it).** The free land is about 20 separate pockets. Each pocket is bounded by streets, stairs, retaining-wall bands, protected clearances or the map edge, and most can hold only one house. The large hatched areas in R1 are strips, not usable plots.

**Rules that did cost homes or contact in R1, and were changed in R2:**
1. The V2 houses had a 0.6 m clearance on every side. They now have none on their recorded blank party walls, and keep 0.6 m elsewhere.
2. Houses had to be at least 5.0 m deep. Wide, shallow street houses are now allowed: at least 6.0 × 4.3 m and 26 m².
3. In narrow blocks, the nearest-street split left less than 5 m on each side, so neither street could build. A plot may now run through the block, with a blank back wall on the lane behind (2 plots: B02, F02).
4. There were no narrow homes. Homes 4.0–4.6 m wide are now allowed when attached, at least 7.0 m deep and at least 28 m².
5. Houses attached only by chance (a score bonus). Candidates are now also generated at a neighbour's front corner, with pivots up to 16° and front staggers of −0.3 to +0.6 m. A one-step lookahead also prefers a plot that leaves room for a second attached home.
6. R1 could leave unusable gaps of 0.1–0.9 m between side walls. R2 forbids them: parallel side walls are either shared or at least 0.9 m apart.

## 2. Results
| | R1 | **R2** |
|---|---|---|
| New homes (buildings) | 19 | **19** |
| Residential units (from floor area, see below) | 21 | **26** |
| Shops / kiosks | 6 | 5 |
| Attached clusters (homes in them) | 5 (11) | **4 (10)** |
| Isolated houses | 8 | **9** |
| Homes with 3 storeys | 2 | 5 |
| New building footprint, including annexes | 684 m² | **760 m²** |
| Annexes / puxadinhos (1 storey) | 0 | 6 |
| Ground coverage of non-street land, including existing buildings | — | **43 %** |

Both plans are counted with the same rule: a cluster is a group of buildings sharing a wall (including annexes, shops and V2 party walls), and an isolated house touches no other building.

**Honest assessment:**
- R2 adds 5 units, about 11 % more built area, and more varied heights.
- It **does not reduce isolation**. The R1 house-plus-shop pair at F01/F02 became a 3-storey house, and the single houses are still single because of their pockets (section 5).
- The join, gap-infill and beco passes all found nothing to do. The narrow-home rule was available but no pocket needed it; B02, D06 and F02 are exactly 4.6 m wide.

**Clusters in R2:**
- CL08: 4 homes (D01–D04), around a bend on Rua S3/S1.
- CL10: 2 homes (D05, D06).
- CL01: 2 homes (B01 and B02, a through-block house).
- CL03: 2 homes (B03 and B04 on Rua Principal).

**Units rule.** Units are derived from floor area, not a quota:
- 1 unit below 80 m² gross floor area, 2 below 130 m², otherwise 3, and never more units than storeys;
- a 3-storey C_expand building has 2 units, reached by its external stair;
- the result is 7 buildings with 2 flats (each about 40–58 m²) and 12 single-family houses.

## 3. Plots, families and storeys
| Plot | Use | Street | Plot W × D (m) | Building W × D (m) | Family | Storeys | Units | Cluster | Annex (m) | FFL (m) | Risers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A01 | kiosk | P | 3.0 × 3.4 | 3.0 × 3.4 | D_low | 1 | – | CL06 | – | 1.61 | 3 |
| A02 | kiosk | S1 | 3.6 × 3.4 | 3.6 × 3.4 | D_low | 1 | – | CL09 | – | 3.01 | 1 |
| A03 | kiosk | S1 | 4.2 × 4.2 | 4.2 × 4.2 | D_low | 1 | – | CL11 | – | 3.09 | 1 |
| A04 | kiosk | P | 3.6 × 3.4 | 3.6 × 3.4 | D_low | 1 | – | CL13 | – | 0.59 | 1 |
| A05 | kiosk | S1 | 3.0 × 3.8 | 3.0 × 3.8 | D_low | 1 | – | CL16 | – | 1.28 | 2 |
| B01 | home | S12 | 5.4 × 5.0 | 5.4 × 5.0 | Old_plastered | 2 | 1 | CL01 attached | – | 1.51 | 2 |
| B02 | home | S12 | 4.6 × 8.4 | 4.6 × 7.6 | D_row | 3 | 2 | CL01 attached | side 1.6 × 6.6 | 1.34 | 1 |
| B03 | home | P | 5.0 × 5.8 | 5.0 × 5.8 | D_low | 1 | 1 | CL03 attached | – | 0.72 | 1 |
| B04 | home | P | 6.6 × 5.8 | 6.6 × 5.8 | D_row | 2 | 1 | CL03 attached | – | 0.72 | 1 |
| C01 | home | S2 | 6.6 × 5.0 | 6.6 × 5.0 | D_sheet | 2 | 1 | isolated | side 2.4 × 3.0 | 5.58 | 2 |
| C02 | home | S2 | 6.6 × 5.2 | 6.6 × 5.2 | D_row | 3 | 2 | isolated | side 1.6 × 4.2 | 4.94 | 2 |
| C03 | home | S8 | 6.6 × 4.8 | 6.6 × 4.8 | Old_plastered | 2 | 1 | isolated | – | 5.70 | 3 |
| C04 | home | S3 | 6.6 × 5.8 | 6.6 × 5.8 | D_row | 3 | 2 | isolated | – | 4.99 | 3 |
| D01 | home | S3 | 5.0 × 6.8 | 5.0 × 6.8 | D_row | 3 | 2 | CL08 attached | side 1.6 × 2.2 | 4.86 | 2 |
| D02 | home | S3 | 6.6 × 7.4 | 6.6 × 7.0 | D_row | 2 | 2 | CL08 attached | – | 4.48 | 2 |
| D03 | home | S1 | 6.6 × 5.0 | 6.6 × 5.0 | D_row | 2 (key view) | 1 | CL08 attached | side 2.4 × 4.0, rear 6.6 × 3.0 | 3.39 | 1 |
| D04 | home | S3 | 6.6 × 4.4 | 6.6 × 4.4 | D_sheet | 2 | 1 | CL08 attached | – | 3.77 | 2 |
| D05 | home | S4 | 6.6 × 6.2 | 6.6 × 6.2 | Old_plastered | 2 | 2 | CL10 attached | – | 4.43 | 3 |
| D06 | home | S4 | 4.6 × 5.6 | 4.6 × 5.6 | D_row | 2 | 1 | CL10 attached | – | 4.84 | 2 |
| E01 | home | S5 | 6.0 × 4.4 | 6.0 × 4.4 | D_row | 2 | 1 | isolated | – | 3.20 | 2 |
| E02 | home | S10 | 6.6 × 5.2 | 6.6 × 5.2 | D_row | 2 | 1 | isolated | – | 6.24 | 2 |
| E03 | home | S10 | 6.6 × 5.0 | 6.6 × 5.0 | D_row | 2 (key view) | 1 | isolated | – | 5.96 | 2 |
| F01 | home | A4 | 6.6 × 5.0 | 6.6 × 5.0 | D_row | 3 | 2 | isolated | – | 0.79 | 3 |
| F02 | home | S6 | 4.6 × 8.0 | 4.6 × 8.0 | Old_plastered | 2 | 1 | isolated | – | 2.48 | 2 |

All roofs are flat (the approved V2 language). Rotation, door point, party sides, slope and gross floor area for every plot are in the JSON.

## 4. Landmark sightlines (revised)
- Only two **key views** remain:
  - **Plaza → landmark**, from the public largo;
  - **Rua do Alto → landmark**, from the upper junction.
- Only buildings that the view line actually crosses (±1.2 m) are capped at 2 storeys. That applies to D03 and E03.
- R1's third corridor (Ladeira Leste → C7) is dropped: it pointed at C7, not at the landmark.
- Everywhere else, the landmark may be seen partially between rooftops.
- R1 capped 7 plots; R2 caps 2.

## 5. Isolated houses — what isolates each one
The R2 tool probes 4.6 m outward from both side walls of each house.

| House | Left side | Right side |
|---|---|---|
| C01 | map edge (1.3 m) | street edge (0.6 m) |
| C02 | retaining-wall band (1.9 m) | map edge (0.1 m) |
| C03 | retaining-wall band (0.5 m) | retaining-wall band (1.7 m) |
| C04 | street edge (0.8 m) | map edge (0.3 m) |
| E01 | stair / street (0.4 m) | retaining-wall band (0.7 m) |
| E02 | map edge (0.7 m) | street edge (0.8 m) |
| E03 | retaining-wall band (1.1 m) | retaining-wall band (0.5 m) |
| F01 | street edge (0.3 m) | map edge (0.3 m) |
| F02 | street edge (1.6 m) | map edge (2.4 m) |

- **None is isolated by a plot-selection rule.**
- **5 of 9 back onto the map edge** (C01, C02, C04, E02, F01). In the 150 × 150 m expansion, these can be joined by neighbours across the boundary.
- **4 of 9 sit between retaining-wall bands or stairs** (C03, E01, E03, and C02 on one side). Only building in or against those bands (O4) can attach them.

## 6. Access and circulation (automated, all 12 passed)
1. No plot or annex is in a street. Fronts are at least 0.2 m from every street, and annexes at least 0.5 m.
2. No lots or annexes overlap.
3. The V2 units are kept: at least 0.6 m to their fronts, backs and window sides, with contact only on blank party walls.
4. All 24 doors reach a street on open ground within 1.8 m.
5. Becos are clear (none are needed in R2).
6. Protected entrances stay clear: H1 player home 5.42 m, H2 13.29 m, Mercadinho opening 5.22 m.
7. All 13 connections stay clear (closest: C6 1.58 m).
8. The network from the H1 doorstep reaches all 13 connections.
9. All 24 entrances connect to that network.
10. House shapes meet the R2 rules.
11. There are no unusable side slivers.
12. The key views are respected.

**Not checked:**
- eye-level views, because there is no geometry yet;
- interior stair layouts of the 4.6 m houses and the wide-shallow houses;
- whether the V2 party walls in Blender are truly blank. The `party` field in the V2 data says they are, but I did not check the Blender file;
- drainage.

## 7. Remaining open land
- 933 m² of free land is unbuilt. A credible house fits on none of it (verified at any angle).
- The largest pieces are OS01 (D, 79 m²), OS02 (D, 59 m²), OS03 (F, 57 m²), OS04 (C, 52 m²) and OS05 (E, 49 m²). All are strips between lanes and retaining-wall bands. Their proposed use is gardens, laundry courts, stair landings and play corners; the small ones serve as quintais.

## 8. Narrow or special plots
| Plot | Special solution needed |
|---|---|
| B02 | 4.6 × 7.6 m, 3 storeys, through-block: blank back wall on the lane behind; straight stair along the party wall |
| F02 | 4.6 × 8.0 m through-block: blank back wall on the lane |
| D06 | 4.6 × 5.6 m attached: compact stair at the rear |
| C03, D04, E01 | wide-shallow 6.0–6.6 × 4.4–4.8 m: stair along the back wall, rooms across the width |
| A01 | 3.0 m kiosk with a 1.03 m fall under it: stepped base, 3 risers |
| C03, C04, D05, F01, A01 | 3 entrance risers |

## 9. Decision for the user
Within the protected layout, R2 is close to the limit: no further credible house fits anywhere. The fabric can only become denser or more attached through one of the following:
- **(a) Approve R2 as the Stage A residential plan.** The 5 map-edge houses would be joined to neighbours later, in the 150 × 150 m expansion.
- **(b) Allow more annexes or kiosks that connect neighbouring buildings** across open strips, with passages of at least 0.9 m kept. This is visual density only, not more homes.
- **(c) Revisit protected elements:** retaining-wall bands (O4, later), the 1.0 m clearance around the Stage 1 block, or the 0.6 m Mercadinho clearance. This needs your explicit approval.
