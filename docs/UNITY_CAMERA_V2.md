# Third-person camera v2 (2026-11-17)

**Open this scene:** `unity/FavelaURPTest/Assets/Favela/Scenes/FavelaHomeV6Camera.unity` (Unity 6000.3.12f1), press Play. Same controls as before: WASD, mouse, Shift, E, Esc.
Not changed: `FavelaHomeV6Playable.unity` (v1 camera, kept as the A/B reference), all v5 scenes, Blender files, the floor plan, `PlayableController`. Backups of the two scripts that were touched: `backups/camera_v1_2026-11-17/`.

## Why v1 failed in small rooms
v1 only shortened the follow distance (1.3 m indoors, 0.3 m at walls) along the view direction. A 2.5-3 m room has no room behind the player, so the capsule filled the frame (13.9 % of the screen on average, up to 35 % in the bathroom), the camera ended up in a corner, and every doorway or stair turn made the distance snap.

## What v2 does (`Assets/Favela/Scripts/HybridCameraV2.cs`, derives from `HybridCamera`; all numbers are public fields)
1. **Openness blend** (street 1 .. closed room 0): preferred distance 3.6 m outdoors / 2.3 m indoors, shoulder offset 0.45 / 0.30 m, field of view 60 / 68 degrees (more of the room visible), slightly higher base pitch indoors, a small distance and FOV kick while running.
2. **Find room by moving, not by closing in:** if the preferred distance does not fit behind the player the camera changes pitch (up first, then down, alternating in 4 degree steps; up to +42 / -14 degrees) and takes the first pose that fits. A steeper view needs much less horizontal room, so a 1.6 m bathroom keeps a readable view from above; low ceilings and stair soffits use the downward options.
3. **Look-ahead:** the fit is also tested where the player will be in 0.45 s, so doors, lintels and stair turns make the camera ease in before the obstruction arrives.
4. **Shoulder** (character off-centre so it does not hide the room) shrinks in steps (100 / 60 / 30 / 0 %) when a wall or door jamb is on that side; it closes fast and re-opens slowly.
5. **Collision:** targets are tested with a 12 cm fatter "feeler" sphere; the final pose is checked with the real radius, tries less shoulder before any zoom, then pulls in, and finally shrinks the pose if a moving door leaf enters it. Distance eases in (0.18 s) quickly and out (0.45 s) slowly; pitch and shoulder are damped; the vertical pivot is smoothed so stairs do not bob.
6. **No hiding tricks:** walls and the character stay visible; the placeholder body only disappears when the camera is closer than 0.45 m (rare). No transparency was added: with the higher view the character no longer blocks the room (max 11 % of the screen).

## Measured (Play Mode, real camera component, same poses for v1 and v2: `previews/camera_v2/FavelaCameraTest_v1.json`, `..._v2.json`)
Final run (batch Play Mode, 34 poses in 10 locations + orbit + door walk + stair climb; the dynamic numbers vary by roughly +/-0.1 between runs):

| | v1 (before) | v2 (now) |
|---|---|---|
| Average indoor follow distance | 1.22 m | **1.59 m** |
| Closest indoor pose | 0.54 m (bathroom) | **0.85 m** |
| Character share of the screen, average / worst | 13.9 % / 35.1 % | **6.3 % / 11.0 %** |
| Camera inside geometry / view blocked (548 frames + 34 poses) | 0 / 0 | **0 / 0** |
| Largest distance change per 20 ms frame: orbit / door walk | 0.047 / 0.151 m | 0.066 / **0.226 m** |
| Stair climb, camera height acceleration | 0.235 | **0.284** |
| Gameplay regression (`PlayableSelfTestV6` on the v2 scene) | 59/59 | **59/59** |

Per room (v1 -> v2 follow distance, worst direction): bathroom 0.54 -> 0.85 m, protagonist 0.94 -> 1.20, hall 0.96 -> 1.11, kitchen 1.02 -> 1.31, parents 1.02 -> 1.32, living 1.05 -> 1.29 (open directions 1.5-2.4 m), siblings 1.48 -> 1.61. Outdoors 3.3 m (unchanged).
Honest reading: framing and room visibility are clearly better; the two dynamic smoothness numbers are NOT better than v1 (the camera squeezes about 0.2 m in one frame at a door jamb or at the stair landing). Judge those by feel.

## What cannot be measured here (please test by hand)
- How the camera FEELS with a real mouse: sensitivity, motion comfort, whether the higher "look-down" view in tight rooms suits the game.
- HUD pixels (OnGUI does not run in batch mode).
- The stair landing under the first-floor slab is still the tightest spot: the camera closes to about 0.3-0.5 m for a fraction of a second there (no clipping). A fixed or scripted camera for that corner would be the next step if it bothers you.
- Character transparency and fixed cinematic framing volumes for story scenes were considered but not implemented.

## Files
`Assets/Favela/Scripts/HybridCameraV2.cs` (new), `HybridCamera.cs` (only `virtual`/`protected` added; behaviour identical), `CameraSelfTest.cs` (new), `Assets/Editor/FavelaHomeV6CameraBuilder.cs` (new), `Assets/Favela/Scenes/FavelaHomeV6Camera.unity` (new), `tools/run_unity_camera_v2_test.sh`.
