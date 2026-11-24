#!/usr/bin/env bash
# Player-home Blender -> Unity integration + scripted walk test (Git Bash on Windows).
#   tools/run_unity_home_test.sh [source.blend]            (default: favela_stage1_v5_home.blend)
# 1. Blender: export the home slice (src/export_unity_test.py --scope home; the .blend is not saved)
# 2. Copy FBX + data (+ any missing textures) into unity/FavelaURPTest/Assets/Favela (other models, scenes and materials are never touched)
# 3. Unity batch: FavelaHomeWalkTest.Build     -> Assets/Favela/Scenes/FavelaHomeWalkTest.unity + FavelaHomeReport.json
# 4. Unity batch: FavelaHomeWalkTest.PlayTest  -> Play Mode scripted walk -> FavelaHomeWalkResult.json + Screenshots/home_*.png
# 5. Copy reports and screenshots to previews/home_unity/. Exit code is non-zero if any step fails.
# The Unity Editor must NOT have the project open.
set -uo pipefail
cd "$(dirname "$0")/.."
BLEND="${1:-favela_stage1_v5_home.blend}"
BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
UNITY="/c/Program Files/Unity/Hub/Editor/6000.3.12f1/Editor/Unity.exe"
PROJ="unity/FavelaURPTest"
STAMP="$(date +%Y%m%d_%H%M%S)"
mkdir -p unity/logs previews/home_unity export/unity_home
win() { cygpath -w "$PWD/$1"; }

[ -f "$PROJ/Packages/manifest.json" ] || { echo "missing $PROJ"; exit 1; }
[ -e "$PROJ/Temp/UnityLockfile" ] && ! rm -f "$PROJ/Temp/UnityLockfile" 2>/dev/null && { echo "project is open in the Unity Editor: close it first"; exit 1; }
md5_before="$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)"

"$BLENDER" --background --factory-startup --python-exit-code 1 --python src/export_unity_test.py -- \
    --base "$BLEND" --out export/unity_home --scope home | grep -E "EXPORT_DONE|scope=|Error"
FBX="export/unity_home/Favela_PlayerHome.fbx"
[ -f "$FBX" ] || { echo "export failed"; exit 1; }
cp "$FBX" "$PROJ/Assets/Favela/Models/"
cp export/unity_home/favela_unity_data.json "$PROJ/Assets/Favela/Data/favela_home_data.json"
cp -n textures/T_*.png "$PROJ/Assets/Favela/Textures/" 2>/dev/null
rm -f "$PROJ"/Screenshots/home_*.png "$PROJ/FavelaHomeReport.json" "$PROJ/FavelaHomeWalkResult.json"

"$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaHomeWalkTest.Build \
    -logFile "$(win "unity/logs/${STAMP}_home_build.log")"; rc1=$?
rc2=99
if [ "$rc1" -eq 0 ]; then
    timeout 420 "$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaHomeWalkTest.PlayTest -favelaHomeSelfTest \
        -logFile "$(win "unity/logs/${STAMP}_home_play.log")"; rc2=$?
fi

md5_after="$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)"
[ "$md5_before" = "$md5_after" ] || echo "WARNING: Packages/manifest.json changed during the run"
cp "$PROJ"/FavelaHomeReport.json "$PROJ"/FavelaHomeWalkResult.json previews/home_unity/ 2>/dev/null
cp "$PROJ"/Screenshots/home_*.png previews/home_unity/ 2>/dev/null
grep -h "FAVELA_HOME_REPORT\|FAVELA_HOME_WALK" "unity/logs/${STAMP}_home_build.log" "unity/logs/${STAMP}_home_play.log" 2>/dev/null
echo "build_rc=$rc1 play_rc=$rc2 manifest_unchanged=$([ "$md5_before" = "$md5_after" ] && echo yes || echo no) stamp=$STAMP"
[ "$rc1" -eq 0 ] && [ "$rc2" -eq 0 ]
