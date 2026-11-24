# Stage A — Residential Plot Plan r1 (Milestone 3, planning only)

Status: **AWAITING USER APPROVAL** (2026-11-19). No Blender geometry was built or changed. No Stage B work, no Unity export.

## Files
| What | Path |
|---|---|
| Plot plan data (every plot, open space, check) | `plans/stageA_plot_plan_r1.json` |
| Top-down plan, whole 60 × 60 m | `previews/plot_plan_r1/plot_plan_r1_overview.png` |
| Area zooms A–F | `previews/plot_plan_r1/plot_plan_r1_area_{A..F}.png` |
| Generator (deterministic, no randomness) | `src/favela_res/parcels.py` |
| Plan tool (ids, families, levels, checks, drawing) | `tools/plot_plan_stageA.py` |

Inputs (read only): v3 street network and terrain (`neighborhood_layout_v3`), the protected Stage 1 block H1–H4 (H1 = V10.1 player home), Mercadinho, the 8 approved Composition V2 units (kept unchanged), connections C1–C13, and the landmark sightlines.

## 1. Method (no target count)
- Every free point 0.25–1.2 m from a street is a possible frontage. The generator places the best credible plot it can find, then repeats. It prefers plots that attach to a neighbour, which forms clusters.
- Plots face their street. The front can be set back up to 1.2 m on curves. Widths are 4.6–5.8 m. Each plot uses the real free depth: up to a 7 m house plus a 1 m quintal.
- Beyond 5 m depth, a plot may only use land whose nearest street is its own street. This stops one street's lots from taking the frontage of the street behind.
- Plots never enter any of the following: a street or its apron, a platform edge or retaining-wall band, Mercadinho + 0.6 m, the protected block + 1.0 m, a V2 unit + 0.6 m, or a connection + 1.5 m.
- Interior land is reached only through reserved 1.0 m becos (≤ 12 m long). This run found no interior plot worth a beco.
- Small plots that miss the home guideline (4.3 m / 24 m², R1) become shops or utility plots, and only on busy fronts.

## 2. Plots, dimensions and building families
| Plot | Use | Street | Plot W × D (m) | Building W × D (m) | Family | Storeys | Units | FFL (m) | Risers |
|---|---|---|---|---|---|---|---|---|---|
| A01 | shop | P | 3.0 × 3.4 | 3.0 × 3.4 | D_low | 1 | – | 1.61 | 3 |
| A02 | shop | P | 3.6 × 3.4 | 3.6 × 3.4 | D_low | 1 | – | 0.59 | 1 |
| A03 | shop | S1 | 3.6 × 3.4 | 3.6 × 3.4 | D_low | 1 | – | 3.01 | 1 |
| A04 | shop | S1 | 4.2 × 4.2 | 4.2 × 4.2 | D_low | 1 | – | 3.09 | 1 |
| A05 | shop | S1 | 3.0 × 3.8 | 3.0 × 3.8 | D_low | 1 | – | 1.28 | 2 |
| B01 | home | P | 5.8 × 5.6 | 5.8 × 5.6 | D_row | 2 | 1 | 0.72 | 1 |
| B02 | home | P | 5.8 × 5.8 | 5.8 × 5.8 | D_row | 2 | 1 | 0.72 | 1 |
| B03 | home | S11 | 5.8 × 5.0 | 5.8 × 5.0 | D_sheet | 2 | 1 | 1.88 | 2 |
| B04 | home | S12 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 1.34 | 1 |
| C01 | home | S2 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 5.49 | 2 |
| C02 | home | S2 | 5.8 × 5.4 | 5.8 × 5.4 | Old_plastered | 2 | 1 | 4.96 | 2 |
| C03 | home | S3 | 5.8 × 6.0 | 5.8 × 6.0 | C_expand | 3 | 2 | 4.99 | 3 |
| C04 | home | S8 | 5.8 × 4.8 | 5.8 × 4.8 | D_row | 2 | 1 | 5.62 | 3 |
| D01 | home | S1 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 3.47 | 2 |
| D02 | home | S3 | 4.6 × 7.2 | 4.6 × 7.0 | D_row | 2 | 1 | 4.76 | 2 |
| D03 | home | S3 | 5.8 × 7.4 | 5.8 × 7.0 | C_expand | 3 | 2 | 4.42 | 2 |
| D04 | home | S4 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 3.80 | 2 |
| D05 | home | S4 | 5.8 × 7.0 | 5.8 × 7.0 | D_row | 2 | 1 | 4.19 | 2 |
| D06 | home | S4 | 5.8 × 7.8 | 5.8 × 7.0 | D_row | 2 | 1 | 4.67 | 3 |
| E01 | home | S10 | 5.8 × 5.6 | 5.8 × 5.6 | C_expand | 2 | 1 | 6.17 | 2 |
| E02 | home | S10 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 5.90 | 2 |
| E03 | home | S5 | 5.8 × 4.6 | 5.8 × 4.6 | Old_plastered | 2 | 1 | 3.25 | 2 |
| F01 | home | A4 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 0.73 | 2 |
| F02 | shop | P | 3.0 × 5.0 | 3.0 × 5.0 | D_low | 1 | – | 0.83 | 1 |
| F03 | home | S1 | 5.8 × 5.0 | 5.8 × 5.0 | D_row | 2 | 1 | 2.56 | 2 |

Rotation, origin, door point, party walls and slope for every plot are in the JSON. All roofs are flat (the approved V2 language), with lajes, parapets and tanks as in V2. D_sheet means a flat-roof house with one sheet-roof upper room.

## 3. Unit count (derived from the layout)
| | Count |
|---|---|
| New residential plots (homes) | 19 |
| New residential units (C_expand 3F = 2 units) | **21** |
| New shop / utility plots | 6 |
| Approved V2 units kept | 8 buildings (unchanged) |
| Protected Stage 1 block H1–H4 + Mercadinho | unchanged |

By area (units): A 0 (core: shops only), B 4, C 5, D 7, E 3, F 2.
Mean new home footprint is 31.9 m². With 2 storeys that gives about 64 m² of floor area per home.

## 4. Access and circulation checks (all passed, automated)
1. No plot touches a street (front edge ≥ 0.2 m from every street).
2. No overlapping lots.
3. Every approved V2 unit is kept ≥ 0.6 m from new lots.
4. All 25 plot doors reach a street on open ground within 1.8 m (measured door-to-street distance 0.2–1.4 m). No beco was needed.
5. Reserved becos are clear (none reserved in r1).
6. Protected entrances stay clear: H1 player home 5.42 m, H2 13.29 m, Mercadinho opening 5.22 m (≥ 2 m required).
7. All 13 edge connections stay clear (closest: C6 1.58 m, C5 1.63 m, C13 1.84 m; ≥ 1.5 m required).
8. The street network from the H1 doorstep reaches all 13 connections.
9. All 25 entrances connect to that network.
10. Every independent home meets the 4.3 m / 24 m² guideline. The smaller plots are shops only.

Terrain: each plot's finished floor level (FFL) is set at its front ground level. Entrances need 1–3 risers. The fall under each building is 0.19–1.03 m, so stepped foundations are needed and noted per plot.

**Not checked yet:** eye-level views (there is no geometry), interior or stair routes inside the houses, and drainage.

## 5. Density and visual composition
- **Land is the limit, not a quota.** After the streets, the terrain platform edges, the protected block, Mercadinho, the plaza, the V2 units and the connection buffers are removed, the free buildable land is mostly narrow strips and wedges between curving lanes. The new building footprint is 684 m².
- Building share of non-street ground, including existing buildings: A 49 %, B 40 %, C 26 %, D 48 %, E 27 %, F 39 %. That is dense in the core and along Rua Principal, and looser on the upper terraces (C, E).
- **Height reads the slope.** Houses are mostly 2 storeys. Two 3-storey C_expand homes (C03, D03) mark the upper bends. Inside the three landmark sightline corridors, every plot is capped at 2 storeys (A04, D04, D05, D06, E01–E03). The view from the plaza to the NE landmark zone stays open.
- **Mix.** 13 D_row, 3 C_expand, 2 Old_plastered, 1 D_sheet and 6 D_low shops follow the V2 rhythm. Old_plastered is limited to about 1 in 6, and C_expand goes at free cluster ends, where an external stair can stand.
- **Weakness (honest):** clustering is weak. Of 18 clusters, 13 are single plots, 4 are pairs and 1 is a row of 4 (D01/D04/D05/D06). On the upper terraces the plan reads as freestanding houses among open ground, not as the dense attached fabric the brief asks for. See options below.

## 6. Difficult or unusually small plots
| Plot / space | Issue |
|---|---|
| A01 | 3.0 m shop with a 1.03 m fall under it: stepped foundation, 3 risers |
| A01, A05, F02 | 3.0 m wide: utility or kiosk only |
| C04, E03 | building depth only 4.8 m and 4.6 m |
| B03, B04, C01, D01, D04, E02, F01, F03 | 5.0 m deep (shallow but believable for 2 storeys) |
| D02 | 4.6 m frontage (narrow; needs to attach to D03) |
| C03, C04, D06, A01 | 3 entrance risers (a steeper front) |
| Area A | no new homes possible: the core is taken by the protected block, V2, the plaza and Mercadinho |
| OS01 (D, 152 m²), OS02 (D, 68 m²), OS03 (F, 65 m²) | large irregular leftovers between lanes: REVIEW |
| 21 other open spaces (16–56 m²) | used as quintais, small gardens, laundry courts or play corners |

Total remaining open (non-street) ground is about 932 m² in 24 pieces of ≥ 15 m².

## 7. Options for the user (decision needed)
The estimates below are rough and **not verified**. Each would be a new plan run (r2) followed by the same checks.
- **O1. Accept r1 as is:** 21 new units, low risk, but a looser fabric on the terraces.
- **O2. Infill the big leftovers (recommended first).** Allow casas de fundos and short becos into OS01/OS02/OS03, and allow land over the 5 m "nearest street" rule where the other street has no plot. Estimated +4–6 units and more attached pairs. No protected element changes.
- **O3. Narrow attached sobrados.** Allow 4.0–4.3 m wide, 3-storey attached homes in rows. This goes below the R1 guideline, so it needs your approval. Estimated +5–8 units and much stronger clusters.
- **O4. Build against the platform edges.** Houses would use the retaining-wall band as their lower storey. This gives the biggest gain and the most favela-like stepping, but it changes v3 retaining walls and needs explicit approval under rule 2.
