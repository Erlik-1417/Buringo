# Unity URP Import Test — Stage 1 hero slice (2026-11-15)

## Setup
- Editor: Unity **6000.3.12f1**, `C:\Program Files\Unity\Hub\Editor\6000.3.12f1\Editor\Unity.exe`, batch mode, no Unity MCP.
- Licence (from batch log): **Unity Personal**, ULF + assigned entitlement, no expiry; initialised in ~2.3 s. One non-fatal line: `Access token is unavailable; failed to update`.
- GPU / API: AMD Radeon RX 6600, Direct3D11. Colour space Linear. URP **17.3.0** (bundled), own URP asset + Universal Renderer.
- Project: `unity/FavelaURPTest/` (new). No other Unity project touched.
- Packages (`Packages/manifest.json`, minimal, md5 `15d8c5d5…0f92a3`): URP 17.3.0 + modules animation, imageconversion, imgui, jsonserialize, physics, ui, uielements. Resolved dependencies: render-pipelines.core/shadergraph/universal-config (built-in), burst, collections, mathematics, nuget.mono-cecil, searcher, test-framework.performance (URP dependencies, from the editor's local package cache).

## Pipeline (repeatable)
`bash tools/run_unity_import_test.sh [favela_stage1_v4_passB.blend]` (~30 s once the Library exists)
1. `src/export_unity_test.py` — Blender exports the hero slice (36 objects, 26,146 tris, 20 materials) to `export/unity_test/Favela_HeroSlice.fbx` + `favela_unity_data.json`; adds test objects in memory only; never saves the .blend.
   FBX: meshes only, `apply_scale_options=FBX_SCALE_UNITS`, `-Z forward / Y up`, `bake_space_transform=True`.
2. Copies FBX, data and 29 textures into `Assets/Favela/`.
3. `FavelaImportTest.Run` (`Assets/Editor/FavelaImportTest.cs`) — URP asset, texture importers, URP/Lit materials from data, FBX remap, axis/scale/material/collider/physics checks, warm lighting, cameras, screenshots, saves `Assets/Favela/Scenes/FavelaURPTest.unity`, writes `FavelaImportReport.json`.
4. `FavelaImportTest.VerifyScene` — reopens the saved scene in a new process, writes `FavelaSceneReopen.json`.
5. Copies reports and screenshots to `previews/unity/`.

## Results (final run, 2026-11-15 23:12) — 24/24 checks passed, exit 0; reopen check passed
| Check | Result |
|---|---|
| Axis mapping (marker cubes) | Blender +X → Unity −X, +Y → −Z, **+Z → +Y**; origin → origin; markers 1.0000 m apart, orthogonal |
| Scale | `TEST_RefCube_1m` = (1, 1, 1); player capsule 1.8000 m; **all 36 object sizes and centres within 0.00001 m** of Blender |
| FBX importer | useFileScale = true, fileScale = 1, globalScale = 1, bakeAxisConversion = false |
| Textures | 29 configured: normals = NormalMap, masks = linear (R metallic, G occlusion, A smoothness), colour = sRGB; atlases clamp + alpha |
| Materials | 20 URP/Lit materials; all 36 renderers use the **same material names as in Blender**; URP keyword setup via URP's own `BaseShaderGUI/LitGUI` |
| Colliders | 22 static MeshColliders (decals, glass, sash, interior cards, fabric, signs and probes excluded) |
| Physics probes | ground ray hits pavement at 0.030 m; alley clear width 2.000 m; 1.8 m / r 0.3 capsule fits at spawn; capsule sweep clear for 11.2 m (0.25 m step offset, colliders only) |
| Lighting | Directional sun 4300 K mapped through the measured axis matrix; Trilight ambient from the Blender gradient; exponential fog 0.006; URP Neutral tonemapping volume |
| Screenshots | street facade, alley east, hero detail + facade without fog (`previews/unity/`), compared in `previews/unity/compare_blender_vs_unity.png` |
| Saved scene reopened | valid; 36 renderers, 22 MeshColliders, 1 light, 3 cameras, 1 volume, 0 missing materials, fog on, Trilight |

## Problems found and fixed during the test
1. **Unity rewrote the minimal manifest on first open** (no `ProjectSettings` yet → default new-project package set: ads, purchasing (deprecated), analytics, ai.navigation, collab-proxy, timeline, IDE plugins, xr.legacyinputhelpers…). Not requested and against the "no extra packages" rule. Reverted to the minimal manifest; it has stayed unchanged in all later runs. Rewritten copy kept in `unity/logs/run1_manifest_as_rewritten_by_unity.json`. Lesson: create the project once, then restore/lock the manifest.
2. **First capture showed placeholder shaders** (async shader compilation): flat materials rendered cyan/blue/black and distant surfaces washed out. It was first misdiagnosed as a fog problem (runs 3–4); the swap test showed the defect followed the first render, not fog. Fix: `ShaderUtil.allowAsyncCompilation = false` during capture + warm-up renders. Fog restored.
3. **Faint squares around decals**: URP transparent Lit "Preserve Specular Lighting" lit the alpha-0 parts of decal quads. Fix: `_BlendModePreserveSpecular = 0` for the decal material (glass keeps it).
4. The original material check only verified "a Favela URP material"; strengthened to compare names with Blender per object.

## Not validated (do not claim)
- No performance measurement (FPS, draw calls, memory). No play-mode test, no CharacterController, no NavMesh (AI Navigation package not installed).
- Visual match was judged from batch off-screen captures only, not the interactive Editor Game view. Sun intensity 1.6 and ambient are uncalibrated starting values; Unity sky is a solid colour (Blender uses a gradient).
- Only the hero slice was exported (no houses 2–4, cables or signs of other houses). No LODs. Decals are transparent mesh quads, not URP Decal Projectors.
