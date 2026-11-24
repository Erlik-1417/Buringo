> STYLE OVERRIDE: Read `docs/ART_DIRECTION.md` first. The new target is stylized realism, not photorealism. Begin with one hero house and alley, seek visual approval before 3–4 houses, and do not expand without approval.

---
name: favela-stage1
description: Build and iteratively validate the 15x15 meter high-fidelity Brazilian favela Blender prototype from design.md using bpy, visual previews, and quality checks. Use for the project's initial Blender environment work.
disable-model-invocation: true
---

# Mission: 15 x 15 m proof of quality, NOT the complete map

Read `CLAUDE.md`, `docs/PROJECT_STATUS.md` and sections 1, 4, 5, 6, 7, 8, 12, 15, 17 and 18 of `design.md` before acting. Target Windows PC and Blender version actually installed. Final footprint is 150 x 150 m; this skill only builds its 15 x 15 m pilot.

## Acceptance targets
- One coherent, navigable alley and **3–4 genuinely distinct residences** in a 15 x 15 m test block.
- At least one clearly convincing street-level hero façade with varied doors/windows, balconies or roof elements, construction details, coherent scale, believable weathering and detailed props.
- Electricity cables, utility elements, a few personal objects/clotheslines, visible pt-BR sign, no real commercial logos.
- Edited geometry inside `.blend`, with reusable `bpy` functions and reproducible seed, not a single anonymous uneditable mesh.
- Generated orthographic overview and 2+ human-height preview renders; exact render quality depends on available compute.
- Machine-checkable validation report, scene save and output inventory; no false claims of export/quality approval.

## Execution sequence
1. **Preflight.** Identify installed Blender via command/tool; record version, OS, GPU capability (only if accessible), Blender executable and actual project root. Examine existing scripts and files before creating replacements. If Blender isn't callable, create source and precise runnable instructions instead of pretending to render.
2. **Blockout.** Create consistent coordinate layout for the 15 x 15 m pilot. Define floor heights, approximate path width (start ~1.5–2.0 m where possible), stairs/entrances, height differences and believable streets. Put terrain, path and building footprints in distinct collections. Keep routes continuous.
3. **One hero building first.** Implement a structure using constructive parts: plausible masonry shell, beams/columns, wall reveals, actual window recesses, roof, doors, drainpipes, awning, selected clutter. Verify scale from player eye-height, not just aerial camera. Add second and third buildings with different footprints and façade grammar, not scaled clones.
4. **Materials and UVs.** Use reusable weathered brick/concrete/plaster/metal materials with visually useful variation, bevels and normal detail. When needed for Unity, bake deterministic image-based maps. Procedural Blender nodes alone are NOT shippable Unity textures.
5. **Environmental details.** Wires and utility poles physically connect; water tanks and laundry have sensible supports; drains, pavement and clutter respect character pathways. Signage uses valid Brazilian Portuguese and survives mesh/texture export.
6. **Preview/render.** Make `previews/` images from a pedestrian eye-level commercial/alley angle, a close material/facade angle and an overview. Include an uncluttered daylight render; no atmosphere tricks masking bad geo.
7. **Quality check.** Save `output/Favela_Stage1.blend`. Re-open in a separate Blender background process and execute `tools/validate_blend.py -- --stage stage1`, capture exit code. Use actual renders to inspect visual issues and iterate. Validate scale, named mesh objects, materials, basic UVs, missing linked resources and nonzero polygons. The validator is a baseline, **not proof of artistic quality**.
8. **Report/checkpoint.** Record actual paths and check results in `docs/PROJECT_STATUS.md`. Give the user preview images and ask a focused art-direction question before copying assets across 150 x 150 m. Do not mark the full map complete.

## File outputs (create only what actually exists)
- `src/build_stage1.py` (or modular `src/favela/*.py` with a clear CLI entrypoint)
- `output/Favela_Stage1.blend`
- `previews/stage1_*.png`
- `docs/PROJECT_STATUS.md` updated with checks and review notes
- Optional: `output/Favela_Stage1_Test.fbx` only after a real exported/import-tested slice

## Stop / review criteria
- Stop expanding assets if quality looks like identical boxes; improve the hero building instead.
- Do not procedurally invent 55–80 buildings before the pilot is approved.
- Say **not verified** when a visual, collision or Unity test cannot be run.
- Only call a stage "complete" when files exist, validator passes, and the user has approved visual quality.
