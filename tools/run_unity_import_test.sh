#!/usr/bin/env bash
# Repeatable Blender -> Unity URP import test (Git Bash on Windows).
#   tools/run_unity_import_test.sh [source.blend] [full|hero]     (default: favela_stage1_v4_passB.blend full)
# 1. Blender: export the block (or hero slice) + data JSON (src/export_unity_test.py; the .blend is not saved)
# 2. Copy FBX, data and textures into unity/FavelaURPTest/Assets/Favela
# 3. Unity (batch): FavelaImportTest.Run   -> FavelaImportReport.json, Screenshots/, saved scene
# 4. Unity (batch): FavelaImportTest.VerifyScene -> FavelaSceneReopen.json (reopens the saved scene)
# 5. Copy reports + screenshots to previews/unity/
# Exits non-zero if any step fails. Does not touch any other Unity project.
set -euo pipefail
cd "$(dirname "$0")/.."
BLEND="${1:-favela_stage1_v4_passB.blend}"
SCOPE="${2:-full}"
BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
UNITY="/c/Program Files/Unity/Hub/Editor/6000.3.12f1/Editor/Unity.exe"
PROJ="unity/FavelaURPTest"
STAMP="$(date +%Y%m%d_%H%M%S)"
mkdir -p unity/logs previews/unity

[ -f "$PROJ/Packages/manifest.json" ] || { echo "missing $PROJ (create it first)"; exit 1; }
md5_before="$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)"

"$BLENDER" --background --factory-startup --python-exit-code 1 --python src/export_unity_test.py -- \
    --base "$BLEND" --out export/unity_test --scope "$SCOPE" | grep -E "EXPORT_DONE|scope=|Error" || true
FBX="$(ls export/unity_test/*.fbx 2>/dev/null | head -1)"
[ -n "$FBX" ] || { echo "export failed"; exit 1; }

# keep exactly one model in the project: remove previously copied FBX files (and their .meta) of other scopes
for old in "$PROJ"/Assets/Favela/Models/Favela_HeroSlice.fbx "$PROJ"/Assets/Favela/Models/Favela_Stage1_Block.fbx; do
    [ -e "$old" ] || continue   # only this test's own models; other models (e.g. Favela_PlayerHome.fbx) are never touched
    [ "$(basename "$old")" = "$(basename "$FBX")" ] && continue
    rm -f "$old" "$old.meta"
    echo "removed stale model $(basename "$old")"
done
cp "$FBX" "$PROJ/Assets/Favela/Models/"
cp export/unity_test/favela_unity_data.json "$PROJ/Assets/Favela/Data/"
cp textures/T_*.png "$PROJ/Assets/Favela/Textures/"
rm -f "$PROJ"/Screenshots/*.png

win() { cygpath -w "$PWD/$1"; }
"$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaImportTest.Run \
    -logFile "$(win "unity/logs/${STAMP}_import.log")" && rc1=0 || rc1=$?
"$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaImportTest.VerifyScene \
    -logFile "$(win "unity/logs/${STAMP}_reopen.log")" && rc2=0 || rc2=$?

md5_after="$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)"
[ "$md5_before" = "$md5_after" ] || echo "WARNING: Packages/manifest.json changed during the run"

rm -f previews/unity/unity_*.png
cp "$PROJ"/Screenshots/*.png "$PROJ/FavelaImportReport.json" "$PROJ/FavelaSceneReopen.json" previews/unity/
grep -h "FAVELA_IMPORT_REPORT\|FAVELA_SCENE_REOPEN" "unity/logs/${STAMP}_import.log" "unity/logs/${STAMP}_reopen.log"
echo "import_rc=$rc1 reopen_rc=$rc2 manifest_unchanged=$([ "$md5_before" = "$md5_after" ] && echo yes || echo no)"
[ "$rc1" -eq 0 ] && [ "$rc2" -eq 0 ]
