#!/usr/bin/env bash
# Player home v7: Blender export -> Unity URP -> new playable scene + scripted Play Mode test (Git Bash on Windows).
#   tools/run_unity_home_v7_test.sh [project_dir]     (default project: unity/FavelaURPTest; the Unity Editor must NOT have it open,
#                                                      otherwise pass a copy of the project, see docs/UNITY_HOME_V7.md)
# 1. Blender: export the home (src/export_unity_test.py --scope home --fbx-name Favela_PlayerHome_v7.fbx) from favela_stage1_v7_home.blend (not saved)
# 2. Copy FBX + data into <project>/Assets/Favela (earlier models, scenes and materials are never touched)
# 3. Unity batch: FavelaHomeV7Builder.Build    -> Assets/Favela/Scenes/FavelaHomeV7Playable.unity + FavelaHomeV7Report.json
# 4. Unity batch: FavelaHomeV7Builder.PlayTest -> Play Mode scripted test -> FavelaPlayableV7Result.json + Screenshots/home7_*.png
# 5. Copy reports and screenshots to previews/home_v7_unity/. Exit code is non-zero if any step fails.
set -uo pipefail
cd "$(dirname "$0")/.."
BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
UNITY="/c/Program Files/Unity/Hub/Editor/6000.3.12f1/Editor/Unity.exe"
PROJ="${1:-unity/FavelaURPTest}"
STAMP="$(date +%Y%m%d_%H%M%S)"
mkdir -p unity/logs previews/home_v7_unity export/unity_home_v7
win() { cygpath -w "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }

[ -f "$PROJ/Packages/manifest.json" ] || { echo "missing project $PROJ"; exit 1; }
[ -e "$PROJ/Temp/UnityLockfile" ] && ! rm -f "$PROJ/Temp/UnityLockfile" 2>/dev/null && { echo "project is open in the Unity Editor: close it or pass a copy"; exit 1; }
KEEP=("$PROJ/Assets/Favela/Scenes/FavelaHomeWalkTest.unity" "$PROJ/Assets/Favela/Scenes/FavelaHomePlayable.unity" "$PROJ/Assets/Favela/Scenes/FavelaURPTest.unity"
      "$PROJ/Assets/Favela/Models/Favela_PlayerHome.fbx" "$PROJ/Assets/Favela/Data/favela_home_data.json" "$PROJ/Assets/Editor/FavelaHomeWalkTest.cs"
      "$PROJ/Assets/Editor/FavelaHomePlayableBuilder.cs" "$PROJ/Assets/Favela/Scripts/PlayableSelfTest.cs" "$PROJ/Assets/Favela/Scripts/PlayableController.cs"
      "$PROJ/Assets/Favela/Scripts/HybridCamera.cs" "$PROJ/Assets/Favela/Scripts/DoorLeaf.cs" "$PROJ/Assets/Favela/Scenes/FavelaHomeV6Playable.unity" "$PROJ/Assets/Favela/Scenes/FavelaHomeV6Camera.unity" "$PROJ/Assets/Favela/Models/Favela_PlayerHome_v6.fbx" "$PROJ/Assets/Favela/Data/favela_home_v6_data.json")
sums_before="$(md5sum "${KEEP[@]}")"
md5_before="$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)"

"$BLENDER" --background --factory-startup --python-exit-code 1 --python src/export_unity_test.py -- \
    --base favela_stage1_v7_home.blend --out export/unity_home_v7 --scope home --fbx-name Favela_PlayerHome_v7.fbx | grep -E "EXPORT_DONE|scope=|Error"
FBX="export/unity_home_v7/Favela_PlayerHome_v7.fbx"
[ -f "$FBX" ] || { echo "export failed"; exit 1; }
cp "$FBX" "$PROJ/Assets/Favela/Models/"
cp export/unity_home_v7/favela_unity_data.json "$PROJ/Assets/Favela/Data/favela_home_v7_data.json"
cp -n textures/T_*.png "$PROJ/Assets/Favela/Textures/" 2>/dev/null
rm -f "$PROJ"/Screenshots/home7_*.png "$PROJ/FavelaHomeV7Report.json" "$PROJ/FavelaPlayableV7Result.json"

"$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaHomeV7Builder.Build -logFile "$(win "unity/logs/${STAMP}_home7_build.log")"; rc1=$?
rc2=99
if [ "$rc1" -eq 0 ]; then
    timeout 480 "$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaHomeV7Builder.PlayTest -favelaPlayableV7SelfTest \
        -logFile "$(win "unity/logs/${STAMP}_home7_play.log")"; rc2=$?
fi

[ "$sums_before" = "$(md5sum "${KEEP[@]}")" ] && keep=yes || keep=NO
[ "$md5_before" = "$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)" ] && man=yes || man=NO
cp "$PROJ"/FavelaHomeV7Report.json "$PROJ"/FavelaPlayableV7Result.json previews/home_v7_unity/ 2>/dev/null
cp "$PROJ"/Screenshots/home7_*.png previews/home_v7_unity/ 2>/dev/null
echo "compile errors: $(grep -c 'error CS' "unity/logs/${STAMP}_home7_build.log" 2>/dev/null)"
grep -h "FAVELA_HOME_V7_REPORT\|FAVELA_PLAYABLE_V7" "unity/logs/${STAMP}_home7_build.log" "unity/logs/${STAMP}_home7_play.log" 2>/dev/null
echo "build_rc=$rc1 play_rc=$rc2 earlier_assets_unchanged=$keep manifest_unchanged=$man stamp=$STAMP"
[ "$rc1" -eq 0 ] && [ "$rc2" -eq 0 ] && [ "$keep" = yes ]
