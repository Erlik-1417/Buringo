#!/usr/bin/env bash
# Builds the manually playable scene (Assets/Favela/Scenes/FavelaHomePlayable.unity) and runs the scripted Play Mode test of its controller.
#   tools/run_unity_playable_test.sh
# Needs Assets/Favela/Scenes/FavelaHomeWalkTest.unity (run tools/run_unity_home_test.sh once first). That scene and the automated-test
# scripts are only read; their checksums are verified before and after. The Unity Editor must NOT have the project open.
set -uo pipefail
cd "$(dirname "$0")/.."
UNITY="/c/Program Files/Unity/Hub/Editor/6000.3.12f1/Editor/Unity.exe"
PROJ="unity/FavelaURPTest"
STAMP="$(date +%Y%m%d_%H%M%S)"
mkdir -p unity/logs previews/playable
win() { cygpath -w "$PWD/$1"; }

[ -f "$PROJ/Assets/Favela/Scenes/FavelaHomeWalkTest.unity" ] || { echo "missing FavelaHomeWalkTest.unity: run tools/run_unity_home_test.sh first"; exit 1; }
[ -e "$PROJ/Temp/UnityLockfile" ] && ! rm -f "$PROJ/Temp/UnityLockfile" 2>/dev/null && { echo "project is open in the Unity Editor: close it first"; exit 1; }
KEEP=("$PROJ/Assets/Favela/Scenes/FavelaHomeWalkTest.unity" "$PROJ/Assets/Favela/Scripts/DoorLeaf.cs" "$PROJ/Assets/Favela/Scripts/HomeWalkController.cs"
      "$PROJ/Assets/Favela/Scripts/HomeWalkSelfTest.cs" "$PROJ/Assets/Editor/FavelaHomeWalkTest.cs" "$PROJ/Assets/Editor/FavelaImportTest.cs" "$PROJ/Assets/Favela/Scenes/FavelaURPTest.unity")
sums_before="$(md5sum "${KEEP[@]}")"
manifest_before="$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)"
rm -f "$PROJ/FavelaPlayableReport.json" "$PROJ/FavelaPlayableResult.json" "$PROJ"/Screenshots/playable_*.png

"$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaHomePlayableBuilder.Build -logFile "$(win "unity/logs/${STAMP}_playable_build.log")"; rc1=$?
rc2=99
if [ "$rc1" -eq 0 ]; then
    timeout 420 "$UNITY" -batchmode -projectPath "$(win "$PROJ")" -executeMethod FavelaHomePlayableBuilder.PlayTest -favelaPlayableSelfTest \
        -logFile "$(win "unity/logs/${STAMP}_playable_play.log")"; rc2=$?
fi

[ "$sums_before" = "$(md5sum "${KEEP[@]}")" ] && keep=yes || keep=NO
[ "$manifest_before" = "$(md5sum "$PROJ/Packages/manifest.json" | cut -d' ' -f1)" ] && man=yes || man=NO
cp "$PROJ"/FavelaPlayableReport.json "$PROJ"/FavelaPlayableResult.json previews/playable/ 2>/dev/null
cp "$PROJ"/Screenshots/playable_*.png previews/playable/ 2>/dev/null
echo "compile errors: $(grep -c 'error CS' "unity/logs/${STAMP}_playable_build.log" 2>/dev/null)"
grep -h "FAVELA_PLAYABLE" "unity/logs/${STAMP}_playable_build.log" "unity/logs/${STAMP}_playable_play.log" 2>/dev/null
echo "build_rc=$rc1 play_rc=$rc2 originals_unchanged=$keep manifest_unchanged=$man stamp=$STAMP"
[ "$rc1" -eq 0 ] && [ "$rc2" -eq 0 ] && [ "$keep" = yes ]
