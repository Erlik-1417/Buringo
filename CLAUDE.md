# Favela — Project Instructions

Stylized-realism Brazilian favela narrative game. Geometry is built in Blender 5.3 with reproducible `bpy` scripts. The engine is Unity URP on Windows PC.

## Read first (only the sections you need)
- `docs/PROJECT_STATUS.md`: current milestone, approved files, open integrity issues and the next task. This file is the source of truth for project state.
- `design.md` §22: current Stage A rules for residential buildings. Read other sections only when the task needs them.
- `docs/ART_DIRECTION.md`: visual target and acceptance checklist.

## Rules
1. Use real Blender geometry made by deterministic, versioned scripts. Never overwrite an existing `.blend` or script; save a new version and back up the inputs first.
2. Do not modify the approved V10.1 player home or the 60×60 m Stage A street layout (streets, terrain, stairs, market, connections) without explicit approval. Check `PROJECT_STATUS.md` for which home file is authoritative.
3. Houses must be believable at human scale. The number of buildings can change. Avoid miniature houses, stacked "wedding-cake" boxes and repetitive apartment-like blocks.
4. Check measured geometry with validators, and look at real Blender renders from eye level (1.7 m) and from above. A passing automated check does not mean the design is approved.
5. Never report work or tests as done unless you have verified them. Say what was not checked.
6. Stop at every approval gate the user asks for. Do not start the next stage, such as Stage B or a Unity export, early.
7. Work efficiently: no redundant planning, repeated file reads or unnecessary renders.
8. Environment signage is in Brazilian Portuguese. Assets are original; references guide the mood only.
