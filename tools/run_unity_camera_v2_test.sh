#!/usr/bin/env bash
# Camera v2: builds FavelaHomeV6Camera.unity, measures v1 (baseline) and v2 cameras, re-runs the v6 gameplay regression on the v2 scene.
#   tools/run_unity_camera_v2_test.sh [project_dir]      (Editor must not have the project open; otherwise pass a project copy)
set -uo pipefail
cd "$(dirname "$0")/.."
UNITY="/c/Program Files/Unity/Hub/Editor/6000.3.12f1/Editor/Unity.exe"
PROJ="${1:-unity/FavelaURPTest}"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT=previews/camera_v2
mkdir -p unity/logs "$OUT"
win() { cygpath -w "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }
[ -e "$PROJ/Temp/UnityLockfile" ] && ! rm -f "$PROJ/Temp/UnityLockfile" 2>/dev/null && { echo "project open in the Editor: pass a copy"; exit 1; }
KEEP=("$PROJ/Assets/Favela/Scenes/FavelaHomeV6Playable.unity" "$PROJ/Assets/Favela/Scenes/FavelaHomePlayable.unity" "$PROJ/Assets/Favela/Scenes/FavelaHomeWalkTest.unity" "$PROJ/Assets/Favela/Scripts/PlayableController.cs")
before="$(md5sum "${KEEP[@]}")"
rm -f "$PROJ"/FavelaCameraTest_*.json "$PROJ/FavelaCameraBuildReport.json" "$PROJ/FavelaPlayableV6Result.json" "$PROJ"/Screenshots/cam_*.png "$PROJ"/Screenshots/home6_*.png

run() { # name, args...
    local name="$1"; shift
    timeout 900 "$UNITY" -batchmode -projectPath "$(win "$PROJ")" "$@" -logFile "$(win "unity/logs/${STAMP}_cam_${name}.log")"; echo "$name rc=$?"
}
run build -executeMethod FavelaHomeV6CameraBuilder.Build
run v1 -executeMethod FavelaHomeV6CameraBuilder.PlayScene -favelaScene Assets/Favela/Scenes/FavelaHomeV6Playable.unity -favelaCameraTest v1
run v2 -executeMethod FavelaHomeV6CameraBuilder.PlayScene -favelaScene Assets/Favela/Scenes/FavelaHomeV6Camera.unity -favelaCameraTest v2
run regression -executeMethod FavelaHomeV6CameraBuilder.PlayScene -favelaScene Assets/Favela/Scenes/FavelaHomeV6Camera.unity -favelaPlayableV6SelfTest

[ "$before" = "$(md5sum "${KEEP[@]}")" ] && keep=yes || keep=NO
cp "$PROJ"/FavelaCameraTest_*.json "$PROJ/FavelaCameraBuildReport.json" "$OUT/" 2>/dev/null
cp "$PROJ/FavelaPlayableV6Result.json" "$OUT/FavelaPlayableV6Result_on_camera_scene.json" 2>/dev/null
cp "$PROJ"/Screenshots/cam_*.png "$OUT/" 2>/dev/null
mkdir -p "$OUT/regression_shots"; cp "$PROJ"/Screenshots/home6_*.png "$OUT/regression_shots/" 2>/dev/null
echo "compile errors: $(cat unity/logs/${STAMP}_cam_*.log | grep -c 'error CS')"
grep -h "FAVELA_CAMERA\|FAVELA_PLAYABLE_V6" unity/logs/${STAMP}_cam_*.log
echo "earlier_assets_unchanged=$keep stamp=$STAMP"
