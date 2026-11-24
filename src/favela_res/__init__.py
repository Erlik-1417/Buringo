"""favela_res - reusable residential generation package (Stage A expansion, milestone 1).

Built from the user-approved Composition V2 (favela_neighborhood_composition_test_v2.blend). The frozen
src/build_composition_test_v2.py stays the reference; geometry code here is copied from it verbatim so that the
package reproduces V2 exactly (proved by src/build_composition_v2_repro_r1.py + tools/compare_blend_signatures.py).

Modules
  core       constants, kit / v3-layout imports, opening sizes
  materials  weathered blockout materials                          (verbatim)
  parts      frame floors, parapets/terrace edges, stair rooms, external stairs, laundry   (verbatim)
  unit       unit spec -> component meshes (build_unit), spec helpers fl / M              (verbatim)
  site       local/world transforms, terrain floor level, signatures                      (verbatim)
  services   v3 pole positions, catenary cables                                           (verbatim)
  families   NEW: parametric unit families (C_expand, D_row, D_low, D_sheet, Old_plastered) + rule checker
  checks     composition validation (protected meshes, clearances, overlaps, massing, access, density)
  render     daylight setup, cameras, protected-vs-new map
  compose    orchestration: protected core -> units -> figures -> cables -> checks -> save -> renders
  data       composition data sets (composition_v2 = the approved V2 test area)
Nothing here uses neighborhood_layout_v3.SPECS or any v3-v6 massing code.
"""
__version__ = "1.0.0"
