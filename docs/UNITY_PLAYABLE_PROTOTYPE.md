# Manually Playable Home Prototype (2026-11-17)

**Open this scene:** `unity/FavelaURPTest/Assets/Favela/Scenes/FavelaHomePlayable.unity` (Unity 6000.3.12f1), press Play.
The earlier automated-test scene `FavelaHomeWalkTest.unity` and its scripts are unchanged (checksums verified before and after the build).

## Controls
| Key | Action |
|---|---|
| **W A S D** | Move, relative to the camera |
| **Mouse** | Orbit the camera |
| **Shift** | Run (1.6 m/s walk, 3.4 m/s run) |
| **E** | Open / close the door you are **facing** (prompt names it, e.g. "[E] Open balcony door"; front, east and balcony doors) |
| **Esc** | Release the mouse; click in the Game view to capture it again |

The character is a placeholder red capsule with a small white "face" block that shows its facing direction. Instructions are shown top-left; the door prompt appears bottom-centre.

## Behaviour
- **Movement:** CharacterController (1.8 m x r 0.30 m, step 0.30 m), smooth acceleration, gravity, collision with the existing static colliders, no jump.
- **Hybrid camera** (`HybridCamera`): the follow distance blends between 3.4 m (open) and 1.3 m (small room) from an openness probe (8 horizontal rays + a ceiling ray). A sphere cast keeps it out of walls: it is pulled in at once and eased back out (0.3 s). The placeholder body is hidden when the camera is closer than 0.8 m. Tunable fields are public on the component.
- **Doors:** three interactive doors (front, east, balcony). The prompt appears only for the door in front of the player (within ~70 degrees of the camera direction, or closer than 0.6 m). A door always swings **away from the player** (so it never opens into you). A door that would close onto the player bounces back open instead of pushing through.
- **HUD:** IMGUI, no package; the text is the constant in `ControlsHud.cs`.

## Update after the first hands-on play (2026-11-17)
User feedback: HUD, movement and passing doors worked; the prompt appeared in front of a window but E seemed to do nothing, and the balcony door was not interactive.
- Probable cause of the first (not proven): the prompt was for the east door out of view; it now names the door and requires facing it.
- The balcony door was a static barred gate in Blender; in the playable scene it is now a real door (hinge = its origin, opens 70 degrees, no Blender change).
- Also noted by the user: the doors look narrow and may look small next to a real character model. Open design decision (see status); nothing changed.
- Re-tested on a copy of the project (the Editor was open): compile 0 errors, build checks 6/6, Play Mode **41/41**; the verified scene was copied back.

## What was actually tested (Play Mode, batch, scripted input)
Build checks 5/5 and compile with 0 errors. The test injects input through `PlayableController.inputOverride`, so the real controller, camera, door and prompt code ran:
- Walk 1.60 m/s and run 3.40 m/s measured; W/A/S/D move in the camera-relative directions; diagonal is not faster.
- Gravity: a 2 m drop lands on the floor in 0.36 s.
- Front door: blocks when closed; prompt "[E] Open door"; E opens it with a 0.35 s swing (90°); walk in; E closes it; it blocks from inside; E opens it **outward** and the player walks out; closing it onto the player bounces it back open (player not moved).
- Running through the house and up the internal stair to the first floor; protagonist's room reached; east door blocks, opens away from the player, the player walks out onto the landing and back, E closes it.
- Camera over 1,789 frames: outdoor distance averages 2.98 m, indoors 1.24 m (min 0.30 m at walls); **never inside geometry, never occluded**; the largest outward step is 0.225 m per 20 ms frame (eased, no snapping).
- Two screenshots from the new camera: `previews/playable/playable_outdoor.png`, `playable_protagonist_room.png`.

## NOT tested (please try these)
1. **Physical keyboard and mouse** (`ReadDevices`): the automated test injects input, but the user has played with a real keyboard and mouse (movement and doors worked). Mouse sensitivity and Esc cursor release were not specifically reported.
2. ~~HUD~~ Seen working by the user in the Editor (instructions and prompt visible). Readability on other resolutions untested.
3. Closing a door onto the player was tested for the front door only. The east door opens outward over a 0.9 m landing; closing it from outside would sweep the landing, so step down the outside stair first (not tested).
4. Feel of the camera in the smallest rooms: it reaches its 0.30 m minimum at walls, so very small rooms may still feel cramped; the 0.8 m body-hide threshold, distances and sensitivity are first guesses.
5. No jump, crouch or sprint stamina; no performance measurement; interior lighting is only sun through windows plus ambient light.

## Files
New: `Assets/Favela/Scripts/{PlayableController,HybridCamera,ControlsHud,PlayableSelfTest}.cs`, `Assets/Editor/FavelaHomePlayableBuilder.cs`, `Assets/Favela/Scenes/FavelaHomePlayable.unity`, `tools/run_unity_playable_test.sh`. No Blender file touched; no packages added (manifest unchanged).
Rebuild and re-test (Unity Editor closed): `bash tools/run_unity_playable_test.sh`. The playable scene is generated from `FavelaHomeWalkTest.unity`; if that scene is rebuilt by `tools/run_unity_home_test.sh`, run the playable script again. Manual edits made in the playable scene are overwritten by the next build.
