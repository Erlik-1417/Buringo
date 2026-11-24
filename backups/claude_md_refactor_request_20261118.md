Please refactor the existing `CLAUDE.md` into a concise, high-priority project instruction file of approximately **200–250 words**.

The current file is unnecessarily long and contains information that belongs in other project documentation.

**Requirements:**

1. Keep only essential, persistent instructions that Claude must follow across sessions.
2. Move detailed architectural requirements, visual specifications and technical standards into `design.md` or `docs/ART_DIRECTION.md`, without losing important information.
3. Keep current project progress, approved versions and unresolved issues in `docs/PROJECT_STATUS.md`.
4. Avoid duplicating information already maintained in other files.
5. Ensure `CLAUDE.md` points to the relevant documentation and instructs Claude to read only the sections needed for the current task.

**Essential rules to preserve:**

- The project is a stylized-realism Brazilian favela narrative game developed with Blender and Unity URP.
- Use actual Blender geometry and reproducible `bpy` scripts.
- Preserve approved assets, especially the player home, unless explicitly authorized to modify them.
- The current 60×60 m neighborhood layout must not be redesigned without approval.
- Residential architecture must use believable human-scale dimensions. Building counts are flexible; avoid miniature houses, unrealistic stacked boxes and repetitive apartment-like structures.
- Preserve existing files through versioned saves and backups.
- Validate geometry and visually inspect actual Blender results.
- Never claim work or tests were completed without verification.
- Stop at requested approval gates before proceeding to later stages.
- Maintain quality while avoiding redundant planning, repeated file reads and unnecessary renders.

**Important:** Do not blindly delete valuable instructions. Relocate detailed information before shortening `CLAUDE.md`.

Do not modify Blender models, Unity scenes or project geometry during this task.

After completing the documentation refactor, report the final word count and which information was moved to which file.