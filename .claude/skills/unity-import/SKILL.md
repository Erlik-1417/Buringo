---
name: unity-import
description: Transfer a verified Blender favela environment slice to a Windows Unity URP project, test scale, materials, collision and performance. Use only after a Blender slice exists.
disable-model-invocation: true
---

# Blender -> Unity URP transfer checklist

1. Read `CLAUDE.md`, the Unity sections of `design.md`, and `docs/PROJECT_STATUS.md`. Inspect actual installed Unity editor version, URP version and project `Assets/` structure; never assume they exist.
2. Make a **small** control export (1-meter cube, one door, one wall, one sign) before transferring the full scene. Export FBX with explicit axis/scale settings suitable for the detected Blender version. Inspect 1 m scale and orientation in Unity rather than assuming an FBX axis preset.
3. Keep exteriors, enterable interiors, collision meshes and prop instances separately organized. Use a tile-based hierarchy friendly to culling; do not flatten the whole neighborhood into one mesh.
4. Bake or export actual BaseColor, Normal and Metallic/Smoothness textures. Use URP/Lit and choose a documented masking workflow: BaseColor sRGB; normal/masks non-sRGB; smoothness in alpha; metallic in red, optional occlusion in green when channel-packed correctly. Map shader settings based on the installed URP version.
5. Test signage for accents (`ã, ç, é, ô`) and compare its readability in Blender vs Unity. Convert Blender text to mesh or bake when needed.
6. Start with primitive/simple colliders, player controller and an unobstructed path; verify door width, stairs, curb height, collisions and player movement in Play mode. Mark any gameplay validation unverified if Unity is unavailable.
7. Check LOD transitions, lighting, material counts, triangle counts, overdraw and frame timings using Unity Profiler/Frame Debugger on the target Windows PC. Record measurements rather than inventing budgets. Add batching/instancing and occlusion where measured useful.
8. Only after a successful pilot import automate repetitive material assignment and prefab creation using C# Editor scripts in `Assets/Editor/`. Never overwrite existing Unity scene/assets without backup and user approval.
9. Deliver exact exported FBX, texture files, Unity import notes, known visual differences and screenshots from the real Unity scene. Update `docs/PROJECT_STATUS.md` truthfully.
