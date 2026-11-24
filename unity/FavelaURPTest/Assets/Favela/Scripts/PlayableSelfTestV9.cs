using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Favela
{
    /// <summary>Creates the self test only when Unity is started with -favelaPlayableSelfTest (so the playable scene itself stays clean).</summary>
    public static class PlayableSelfTestV9Bootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Init()
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-favelaPlayableV9SelfTest") < 0) return;
            var pc = UnityEngine.Object.FindFirstObjectByType<PlayableController>();
            if (pc == null) return;
            new GameObject("PlayableSelfTestV9").AddComponent<PlayableSelfTestV9>().Begin(pc);
        }
    }

    /// <summary>
    /// Scripted Play Mode test of the playable controller in the v9 home (6.80 x 7.00 m open-plan layout): injects input through PlayableController.inputOverride, so movement,
    /// run, gravity, collision, door interaction, camera and HUD logic run for real. It does NOT exercise the physical keyboard/mouse
    /// reads in PlayableController.ReadDevices.
    /// </summary>
    public class PlayableSelfTestV9 : MonoBehaviour
    {
        const float Frame = 0.02f;
        PlayableController pc;
        HybridCamera cam;
        ControlsHud hud;
        CharacterController cc;
        PlayerInput cur;
        readonly PlayableResult r = new PlayableResult();
        readonly List<float> outdoorDist = new List<float>(), indoorDist = new List<float>(), outdoorOpen = new List<float>(), indoorOpen = new List<float>();
        float lastDistance = -1f;
        bool sampling;
        string phase = "";

        public void Begin(PlayableController controller)
        {
            pc = controller;
            pc.inputOverride = () => { var f = cur; cur.interactPressed = false; return f; };  // E is consumed after one read
            StartCoroutine(Run());
        }

        // Blender local metres -> Unity world (measured in the import tests: x -> -x, y -> -z, z -> y)
        static Vector3 B(float x, float y, float z = 0f) => new Vector3(-x, z, -y);
        static float BlenderY(Vector3 p) => -p.z;
        static float YawTo(Vector3 from, Vector3 to) { Vector3 d = to - from; d.y = 0; return Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; }

        void Check(string name, bool pass, string detail) => r.checks.Add(new PlayableCheck { name = name, pass = pass, detail = detail });

        IEnumerator Frames(float seconds) { for (int i = 0, n = Mathf.RoundToInt(seconds / Frame); i < n; i++) { Sample(); yield return null; } }

        IEnumerator Hold(Vector2 move, bool run, float seconds)
        {
            cur.move = move; cur.run = run;
            yield return Frames(seconds);
            cur.move = Vector2.zero; cur.run = false;
        }

        IEnumerator Press() { cur.interactPressed = true; yield return null; yield return null; }

        void Teleport(Vector3 p, float yaw)
        {
            cur = default;
            cc.enabled = false; pc.transform.position = p; cc.enabled = true;
            cam.yaw = yaw; pc.ResetMotion(); Physics.SyncTransforms();
        }

        bool Inside(Vector3 p) => p.x < -0.1f && p.x > -7.9f && p.z < -3.7f && p.z > -11.5f;   // Blender x 0.1-7.9, y 3.7-11.5: inside the 8 x 8 m v9 house

        void Sample()
        {
            if (!sampling) return;
            r.cameraFrames++;
            Vector3 cp = cam.transform.position, pivot = pc.transform.position + Vector3.up * cam.pivotHeight;
            foreach (var c in Physics.OverlapSphere(cp, 0.1f, ~0, QueryTriggerInteraction.Ignore))
                if (c != cc)
                {
                    if (r.cameraInsideGeometry++ == 0)
                        r.firstCameraViolation = $"{c.name} at frame {r.cameraFrames}, camera Blender ({-cp.x:0.00}, {-cp.z:0.00}, {cp.y:0.00}), player ({-pc.transform.position.x:0.00}, {-pc.transform.position.z:0.00}), distance {cam.Distance:0.00}, phase {phase}";
                    break;
                }
            if (Physics.Linecast(pivot, cp, out var hit, ~0, QueryTriggerInteraction.Ignore) && hit.collider != cc) r.cameraViewBlocked++;
            if (lastDistance >= 0f) r.maxCameraOutwardStepPerFrame = Mathf.Max(r.maxCameraOutwardStepPerFrame, cam.Distance - lastDistance);
            lastDistance = cam.Distance;
            (Inside(pc.transform.position) ? indoorDist : outdoorDist).Add(cam.Distance);
            (Inside(pc.transform.position) ? indoorOpen : outdoorOpen).Add(cam.Openness);
        }

        IEnumerator Steer(Vector3 target, bool run, float arrive, float timeout = 14f)
        {
            float t = 0f, lastCheck = 0f; Vector3 lastPos = pc.transform.position;
            while (t < timeout)
            {
                Vector3 flat = target - pc.transform.position; flat.y = 0f;
                if (flat.magnitude < arrive) break;
                cam.yaw = Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg;
                cur.move = Vector2.up; cur.run = run;
                Sample(); yield return null; t += Frame;
                if (t - lastCheck >= 1.5f) { if ((pc.transform.position - lastPos).magnitude < 0.05f) break; lastPos = pc.transform.position; lastCheck = t; }
            }
            cur.move = Vector2.zero; cur.run = false;
        }

        bool lastOk;

        IEnumerator Visit(string name, (float x, float y, float tol)[] path, float yMin, float yMax, bool run = false)
        {
            lastOk = true; string where = "";
            foreach (var w in path)
            {
                yield return Steer(B(w.x, w.y), run, w.tol);
                if (!Reached(B(w.x, w.y), w.tol + 0.06f)) { lastOk = false; where = $"stuck before Blender ({w.x:0.00}, {w.y:0.00}), at ({-pc.transform.position.x:0.00}, {-pc.transform.position.z:0.00}), feet y {pc.transform.position.y:0.00}"; break; }
            }
            float fy = pc.transform.position.y;
            bool inRange = fy >= yMin && fy <= yMax;
            Check($"visit_{name}", lastOk && inRange, lastOk ? $"reached, feet y {fy:0.00} (expected {yMin:0.00}..{yMax:0.00})" : where);
            lastOk = lastOk && inRange;
        }

        bool Reached(Vector3 target, float tol) { Vector3 f = target - pc.transform.position; f.y = 0; return f.magnitude <= tol; }

        IEnumerator Run()
        {
            Time.captureFramerate = 50;   // fixed 20 ms frames: deterministic and fast
#if UNITY_EDITOR
            UnityEditor.ShaderUtil.allowAsyncCompilation = false;
#endif
            yield return null; yield return null;
            cam = pc.cameraRig; hud = UnityEngine.Object.FindFirstObjectByType<ControlsHud>(); cc = pc.GetComponent<CharacterController>();
            r.unityVersion = Application.unityVersion; r.scene = gameObject.scene.name;
            DoorLeaf front = null, east = null, gate = null;
            r.notVerified.Add("physical keyboard and mouse reads (PlayableController.ReadDevices): not exercised, input is injected");
            r.notVerified.Add("on-screen HUD pixels: OnGUI is not executed in batch mode, so its rendering was not seen");
            foreach (var d in pc.doors) { if (d.name.EndsWith("Door_Front")) front = d; if (d.name.EndsWith("Door_East")) east = d; if (d.name.EndsWith("Gate_Balcony")) gate = d; }
            float frontInward = Mathf.Sign(front.openAngle), eastInward = Mathf.Sign(east.openAngle), gateInward = gate != null ? Mathf.Sign(gate.openAngle) : 0f;
            Check("scene_wiring", cam != null && hud != null && front != null && east != null && gate != null && cam.target == pc.transform,
                  $"camera={(cam != null)}, hud={(hud != null)}, doors={pc.doors.Length}, camera target is the player={(cam != null && cam.target == pc.transform)}");

            phase = "alley speeds";
            // ---- speeds and directions in the alley (alley runs along Unity -X)
            sampling = true;
            Teleport(B(1.5f, 2.6f, 0.03f), -90f);
            yield return Frames(0.3f);
            Check("placeholder_body_visible_outdoors", pc.bodyRenderers != null && pc.bodyRenderers.Length > 0 && pc.bodyRenderers[0].enabled, $"camera distance {cam.Distance:0.00} m");
            Vector3 p0 = pc.transform.position;
            yield return Hold(Vector2.up, false, 1.2f);
            yield return Hold(Vector2.up, false, 0.6f);   // measure the last 0.6 s at steady state
            r.walkSpeed = (pc.transform.position - p0).magnitude;  // placeholder, refined below
            Teleport(B(1.5f, 2.6f, 0.03f), -90f);
            cur.move = Vector2.up; yield return Frames(1.2f);
            p0 = pc.transform.position; yield return Frames(0.6f);
            r.walkSpeed = (pc.transform.position - p0).magnitude / 0.6f;
            Teleport(B(1.5f, 2.6f, 0.03f), -90f);
            cur.move = Vector2.up; cur.run = true; yield return Frames(1.2f);
            p0 = pc.transform.position; yield return Frames(0.6f);
            r.runSpeed = (pc.transform.position - p0).magnitude / 0.6f;
            cur.move = Vector2.zero; cur.run = false;
            Check("walk_speed", Mathf.Abs(r.walkSpeed - pc.walkSpeed) < 0.15f, $"{r.walkSpeed:0.00} m/s (set {pc.walkSpeed})");
            Check("shift_runs", Mathf.Abs(r.runSpeed - pc.runSpeed) < 0.3f && r.runSpeed > r.walkSpeed * 1.8f, $"{r.runSpeed:0.00} m/s (set {pc.runSpeed})");

            var dirs = new (string name, Vector2 input, Vector3 expect)[]
            {
                ("W forward", Vector2.up, Vector3.forward), ("S back", Vector2.down, Vector3.back),
                ("D right", Vector2.right, Vector3.right), ("A left", Vector2.left, Vector3.left),
            };
            foreach (var d in dirs)
            {
                Teleport(B(5.0f, 2.6f, 0.03f), -90f);
                yield return Frames(0.2f);
                Vector3 a = pc.transform.position;
                yield return Hold(d.input, false, 0.4f);
                Vector3 moved = pc.transform.position - a; moved.y = 0f;
                Vector3 expect = Quaternion.Euler(0f, -90f, 0f) * d.expect;
                float dot = moved.magnitude > 0.1f ? Vector3.Dot(moved.normalized, expect) : -1f;
                Check($"direction_{d.name}", dot > 0.95f, $"moved {moved.magnitude:0.00} m, alignment {dot:0.00}");
            }
            // diagonal must not be faster than straight
            Teleport(B(5.0f, 2.6f, 0.03f), -90f);
            cur.move = new Vector2(1f, 1f); yield return Frames(1.0f);
            p0 = pc.transform.position; yield return Frames(0.4f);
            Vector3 dm = pc.transform.position - p0; dm.y = 0f;
            cur.move = Vector2.zero;
            Check("diagonal_not_faster", dm.magnitude / 0.4f < pc.walkSpeed * 1.1f, $"{dm.magnitude / 0.4f:0.00} m/s");

            // ---- gravity
            Teleport(B(8.0f, 2.6f, 2.03f), -90f);
            float fall = 0f; bool landed = false;
            for (; fall < 2f; fall += Frame) { yield return null; Sample(); if (pc.Grounded) { landed = true; break; } }
            yield return Frames(0.2f);
            float y = pc.transform.position.y;
            Check("gravity_lands_on_floor", landed && fall > 0.3f && y > -0.02f && y < 0.08f, $"fell 2 m in {fall:0.00} s, feet y {y:0.000}");

            yield return Shot("outdoor");

            phase = "front door";
            // ---- front door: blocks when closed, prompt, E opens (animated), walk in, E closes, blocks, E opens, walk out
            Teleport(B(3.46f, 2.6f, 0.03f), 180f);
            yield return Hold(Vector2.up, false, 2.5f);
            Check("closed_front_door_blocks", BlenderY(pc.transform.position) < 3.55f, $"stopped at Blender y {BlenderY(pc.transform.position):0.00}");
            Check("prompt_open_front", pc.NearbyDoor == front && pc.Prompt.Contains("Open"), $"nearby={(pc.NearbyDoor != null ? pc.NearbyDoor.name : "none")}, prompt '{pc.Prompt}'");
            Quaternion closed = front.transform.rotation;
            yield return Press(); yield return Frames(0.6f);
            float ang = Quaternion.Angle(closed, front.transform.rotation);
            Check("E_opens_front_door_animated", front.IsOpen && Mathf.Abs(ang - 90f) < 2f && Mathf.Sign(front.openAngle) == frontInward, $"IsOpen={front.IsOpen}, swung {ang:0.0} deg, from outside it swings inward");
            Check("prompt_close_front", pc.Prompt.Contains("Close"), $"prompt '{pc.Prompt}'");
            yield return Hold(Vector2.up, false, 1.4f);
            Check("walk_through_open_front_door", BlenderY(pc.transform.position) > 4.4f, $"Blender y {BlenderY(pc.transform.position):0.00}");
            Check("no_prompt_while_facing_away_from_door", pc.NearbyDoor == null, $"nearby={(pc.NearbyDoor != null ? pc.NearbyDoor.name : "none")} (door is behind the player)");
            cam.yaw = 0f; yield return Frames(0.3f);   // turn around: only the door you face can be used
            Check("prompt_after_turning_to_door", pc.NearbyDoor == front, $"prompt '{pc.Prompt}'");
            yield return Press(); yield return Frames(0.6f);
            Check("E_closes_front_door", !front.IsOpen && Quaternion.Angle(closed, front.transform.rotation) < 2f, $"IsOpen={front.IsOpen}");
            cam.yaw = 0f;
            yield return Hold(Vector2.up, false, 1.8f);   // yaw 0 = Unity +Z = Blender -y: back toward the (closed) door
            Check("closed_door_blocks_from_inside", BlenderY(pc.transform.position) > 3.9f, $"Blender y {BlenderY(pc.transform.position):0.00}");
            yield return Press(); yield return Frames(0.6f);
            yield return Hold(Vector2.up, false, 1.4f);
            Check("door_swings_away_from_player_inside", front.IsOpen && Mathf.Sign(front.openAngle) == -frontInward, $"openAngle {front.openAngle}");
            Check("reopened_door_lets_player_out", BlenderY(pc.transform.position) < 3.4f, $"Blender y {BlenderY(pc.transform.position):0.00}");
            // closing a door onto the player must bounce it back open
            Teleport(B(3.46f, 3.35f, 0.03f), 180f); yield return Frames(0.3f);
            Check("prompt_close_when_standing_in_swing", pc.NearbyDoor == front && pc.Prompt.Contains("Close"), $"prompt '{pc.Prompt}'");
            Vector3 startFlat = new Vector3(3.46f, 0f, 3.35f);
            yield return Press(); yield return Frames(1.2f);
            float drift = (new Vector3(-pc.transform.position.x, 0f, -pc.transform.position.z) - startFlat).magnitude;
            Check("closing_door_onto_player_bounces_back", front.IsOpen && drift < 0.3f, $"IsOpen={front.IsOpen}, player moved {drift:0.00} m");

            phase = "rooms and stair";
            // ---- v9 room tour (walls only: no furniture in the scene). Straight legs between waypoints that follow src/home_v9_layout.py.
            const float g0 = -0.05f, g1 = 0.12f, f0 = 3.0f, f1 = 3.2f;
            yield return Steer(B(3.46f, 4.6f), true, 0.3f);
            cam.yaw = 180f; yield return Frames(0.8f);   // yaw 180 = Blender +y: look north across the open living room
            yield return Shot("entrance_living_room");   // Game View from the front entrance looking into the open living room
            cam.yaw = 135f; yield return Frames(0.8f);   // Blender (-x,+y) = Unity (+x,-z): look north-west, the living-room side
            yield return Shot("entrance_living_west");
            cam.yaw = 225f; yield return Frames(0.8f);   // Blender (+x,+y): look north-east, dining, kitchen, stair
            yield return Shot("entrance_kitchen_east");
            cam.yaw = 180f;
            bool all = true;
            // the open-plan room: every zone is reached from the entrance WITHOUT passing a door, and the whole room is crossed in straight lines
            yield return Visit("open_room_sofa_zone", new[] { (1.50f, 7.20f, 0.25f) }, g0, g1); all &= lastOk;
            yield return Visit("open_room_west_window", new[] { (0.80f, 5.60f, 0.25f) }, g0, g1); all &= lastOk;
            yield return Visit("cross_open_room_west_to_kitchen", new[] { (7.20f, 4.40f, 0.25f) }, g0, g1); all &= lastOk;
            yield return Frames(0.6f); yield return Shot("kitchen_zone");
            yield return Visit("cross_open_room_kitchen_to_sofa", new[] { (1.20f, 8.00f, 0.25f) }, g0, g1); all &= lastOk;
            yield return Visit("open_room_dining_zone", new[] { (4.70f, 7.00f, 0.25f) }, g0, g1); all &= lastOk;
            yield return Visit("parents_bedroom", new[] { (3.00f, 8.00f, 0.25f), (3.00f, 8.64f, 0.12f), (1.80f, 10.20f, 0.20f) }, g0, g1); all &= lastOk;
            yield return Frames(0.6f); yield return Shot("parents_room");
            yield return Visit("back_from_parents", new[] { (3.00f, 8.64f, 0.12f), (3.00f, 7.60f, 0.25f) }, g0, g1); all &= lastOk;
            cam.yaw = 180f; yield return Frames(0.8f); yield return Shot("back_line_bath_pantry");   // living room facing the back line: bath door, stair lobby, pantry
            yield return Visit("bathroom", new[] { (4.45f, 8.00f, 0.20f), (4.45f, 8.64f, 0.12f), (4.45f, 9.90f, 0.20f) }, g0, g1); all &= lastOk;
            yield return Frames(0.6f); yield return Shot("bathroom");
            yield return Visit("back_from_bathroom", new[] { (4.45f, 8.64f, 0.12f), (4.60f, 8.00f, 0.20f) }, g0, g1); all &= lastOk;
            yield return Visit("pantry_door_front", new[] { (7.33f, 8.10f, 0.20f) }, g0, g1); all &= lastOk;
            cam.yaw = 180f; yield return Frames(0.8f); yield return Shot("pantry");
            yield return Visit("stair_foot", new[] { (6.00f, 8.10f, 0.25f), (5.70f, 9.60f, 0.25f), (5.70f, 10.93f, 0.25f) }, g0, g1); all &= lastOk;
            yield return Frames(0.5f); yield return Shot("stair_foot");
            yield return Visit("up_the_stair_to_the_hall", new[] { (6.50f, 10.93f, 0.25f), (7.33f, 10.93f, 0.25f), (7.33f, 9.30f, 0.25f), (7.33f, 7.70f, 0.25f), (7.33f, 6.95f, 0.15f) }, f0, f1, true); all &= lastOk;
            yield return Visit("corridor_east_end", new[] { (6.30f, 7.02f, 0.15f) }, f0, f1); all &= lastOk;
            cam.yaw = 90f; cam.pitch = 4f; yield return Frames(1.5f); yield return Shot("upstairs_corridor");   // looking west down the 1.20 m corridor
            yield return Visit("protagonist_room", new[] { (4.70f, 6.95f, 0.20f), (4.70f, 6.36f, 0.12f), (2.80f, 5.00f, 0.25f) }, f0, f1); all &= lastOk;
            yield return Frames(0.6f); yield return Shot("protagonist_room");
            yield return Visit("back_to_corridor_1", new[] { (4.70f, 6.36f, 0.12f), (4.70f, 6.95f, 0.20f) }, f0, f1); all &= lastOk;
            yield return Visit("multiuse_room", new[] { (2.20f, 6.95f, 0.20f), (2.20f, 7.68f, 0.12f), (1.60f, 9.50f, 0.20f) }, f0, f1); all &= lastOk;
            yield return Frames(0.8f); yield return Shot("multiuse_room");
            yield return Visit("back_to_corridor_2", new[] { (2.20f, 7.68f, 0.12f), (2.20f, 6.95f, 0.20f) }, f0, f1); all &= lastOk;
            yield return Visit("corridor_west_end", new[] { (0.60f, 6.95f, 0.20f) }, f0, f1); all &= lastOk;
            yield return Visit("siblings_room", new[] { (5.00f, 6.95f, 0.20f), (5.00f, 7.68f, 0.12f), (4.90f, 9.50f, 0.20f) }, f0, f1); all &= lastOk;
            yield return Frames(0.8f); yield return Shot("siblings_room");
            yield return Visit("back_to_hall_again", new[] { (5.00f, 7.68f, 0.12f), (5.00f, 6.95f, 0.20f), (6.20f, 5.60f, 0.20f) }, f0, f1); all &= lastOk;
            Check("all_rooms_reached", all, "ground: sofa, west window, straight crossings of the open room (west <-> kitchen), dining, parents, bathroom, pantry door, stair foot; first: corridor, protagonist, multiuse, corridor west end, siblings, hall (each room through its own door)");
            // ---- back down the stair and to the front door, then up again for the east and balcony doors
            yield return Visit("down_the_stair", new[] { (7.33f, 5.60f, 0.15f), (7.33f, 7.70f, 0.25f), (7.33f, 9.30f, 0.25f), (7.33f, 10.93f, 0.25f), (6.50f, 10.93f, 0.25f), (5.60f, 10.93f, 0.20f) }, g0, g1, true);
            bool downOk = lastOk;
            yield return Visit("stair_foot_to_front_door", new[] { (5.70f, 9.60f, 0.25f), (5.90f, 8.10f, 0.25f), (3.46f, 4.60f, 0.25f) }, g0, g1, true);
            Check("stair_down_and_back_to_entrance", downOk && lastOk, "descended the internal stair and reached the entrance");
            yield return Visit("up_again", new[] { (5.90f, 8.10f, 0.25f), (5.70f, 9.60f, 0.25f), (5.70f, 10.93f, 0.25f), (6.50f, 10.93f, 0.25f), (7.33f, 10.93f, 0.25f), (7.33f, 9.30f, 0.25f), (7.33f, 7.70f, 0.25f), (7.33f, 5.60f, 0.15f) }, f0, f1, true);
            bool ok = lastOk;
            if (ok)
            {
                yield return Steer(B(6.0f, 5.40f), false, 0.15f);
                yield return Steer(B(7.2f, 5.52f), false, 0.12f);
                cam.yaw = -90f;
                yield return Frames(0.2f);
                yield return Hold(Vector2.up, false, 1.5f);
                Check("closed_east_door_blocks", -pc.transform.position.x < 7.7f, $"stopped at Blender x {-pc.transform.position.x:0.00}");
                Check("prompt_open_east", pc.NearbyDoor == east && pc.Prompt.Contains("Open"), $"nearby={(pc.NearbyDoor != null ? pc.NearbyDoor.name : "none")}");
                Quaternion eastClosed = east.transform.rotation;
                yield return Press(); yield return Frames(0.6f);
                Check("E_opens_east_door_away_from_player", east.IsOpen && Mathf.Abs(Quaternion.Angle(eastClosed, east.transform.rotation) - 90f) < 2f && Mathf.Sign(east.openAngle) == -eastInward, $"IsOpen={east.IsOpen}, openAngle {east.openAngle}");
                yield return Hold(Vector2.up, false, 1.5f);
                Check("walk_out_east_door", -pc.transform.position.x > 8.2f && pc.transform.position.y > 3.0f, $"Blender x {-pc.transform.position.x:0.00}, feet y {pc.transform.position.y:0.00}");
                yield return Steer(B(7.2f, 5.52f), false, 0.15f);   // back inside: closing swings the leaf over the outside landing only
                cam.yaw = 180f;   // looking away from the east door (it is behind the player)
                yield return Frames(0.3f);
                Check("no_prompt_for_door_behind_player", pc.NearbyDoor == null, $"nearby={(pc.NearbyDoor != null ? pc.NearbyDoor.name : "none")}, prompt '{pc.Prompt}'");
                cam.yaw = -90f;   // face the east door again
                yield return Frames(0.3f);
                Check("prompt_names_east_door", pc.NearbyDoor == east && pc.Prompt.Contains("east door"), $"prompt '{pc.Prompt}'");
                yield return Press(); yield return Frames(0.6f);
                Check("E_closes_east_door", !east.IsOpen, $"IsOpen={east.IsOpen}");

                // ---- balcony door: prompt, blocks when closed, E opens it away from the player, walk out onto the balcony, back, E closes
                phase = "balcony door";
                yield return Steer(B(6.1f, 4.7f), false, 0.12f);
                cam.yaw = 0f;   // Unity +Z = Blender -y: toward the balcony
                yield return Frames(0.3f);
                Check("prompt_names_balcony_door", pc.NearbyDoor == gate && pc.Prompt.Contains("Open balcony door"), $"prompt '{pc.Prompt}'");
                yield return Hold(Vector2.up, false, 1.2f);
                Check("closed_balcony_door_blocks", BlenderY(pc.transform.position) > 3.9f, $"stopped at Blender y {BlenderY(pc.transform.position):0.00}");
                Quaternion gateClosed = gate.transform.rotation;
                yield return Press(); yield return Frames(0.8f);
                Check("E_opens_balcony_door_away_from_player", gate.IsOpen && Mathf.Abs(Quaternion.Angle(gateClosed, gate.transform.rotation) - 70f) < 2f && Mathf.Sign(gate.openAngle) == -gateInward,
                      $"IsOpen={gate.IsOpen}, swung {Quaternion.Angle(gateClosed, gate.transform.rotation):0.0} deg, openAngle {gate.openAngle}");
                yield return Hold(Vector2.up, false, 1.6f);
                Check("walk_out_onto_balcony", BlenderY(pc.transform.position) < 3.4f && pc.transform.position.y > 3.0f, $"Blender y {BlenderY(pc.transform.position):0.00}, feet y {pc.transform.position.y:0.00}");
                yield return Steer(B(6.1f, 4.7f), false, 0.15f);
                cam.yaw = 0f; yield return Frames(0.3f);
                yield return Press(); yield return Frames(0.8f);
                Check("E_closes_balcony_door", !gate.IsOpen && Quaternion.Angle(gateClosed, gate.transform.rotation) < 2f, $"IsOpen={gate.IsOpen}");
            }
            sampling = false;

            // ---- camera and HUD summary
            r.outdoorCameraAvg = Avg(outdoorDist); r.indoorCameraAvg = Avg(indoorDist); r.indoorCameraMin = Min(indoorDist);
            r.outdoorOpennessAvg = Avg(outdoorOpen); r.indoorOpennessAvg = Avg(indoorOpen);
            Check("camera_adapts_indoor_vs_outdoor", indoorDist.Count > 50 && outdoorDist.Count > 50 && r.indoorCameraAvg < r.outdoorCameraAvg - 0.8f,
                  $"outdoor avg {r.outdoorCameraAvg:0.00} m (openness {r.outdoorOpennessAvg:0.00}), indoor avg {r.indoorCameraAvg:0.00} m (min {r.indoorCameraMin:0.00}, openness {r.indoorOpennessAvg:0.00})");
            Check("camera_never_inside_geometry", r.cameraInsideGeometry == 0 && r.cameraViewBlocked == 0, $"{r.cameraFrames} frames, inside geometry {r.cameraInsideGeometry}, view blocked {r.cameraViewBlocked}");
            Check("camera_eases_outward", r.maxCameraOutwardStepPerFrame < 0.3f, $"max outward step {r.maxCameraOutwardStepPerFrame:0.000} m per 20 ms frame");
            yield return null;
            r.hudDraws = hud != null ? hud.DrawCount : -1;
            Check("hud_text_defined", !string.IsNullOrEmpty(ControlsHud.Instructions), ControlsHud.Instructions.Replace("\n", " | "));
            Finish();
        }

        static float Avg(List<float> l) { if (l.Count == 0) return 0f; float s = 0; foreach (var v in l) s += v; return s / l.Count; }
        static float Min(List<float> l) { float m = float.MaxValue; foreach (var v in l) m = Mathf.Min(m, v); return l.Count == 0 ? 0f : m; }

        IEnumerator Shot(string label)
        {
            var camera = cam.GetComponent<Camera>();
            const int w = 1280, h = 720;
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            rt.Create();
            for (int pass = 0; pass < 2; pass++)
            {
                var req = new RenderPipeline.StandardRequest { destination = rt };
                if (RenderPipeline.SupportsRenderRequest(camera, req)) RenderPipeline.SubmitRenderRequest(camera, req);
                else { camera.targetTexture = rt; camera.Render(); camera.targetTexture = null; }
            }
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply(); RenderTexture.active = prev;
            string dir = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Screenshots");
            Directory.CreateDirectory(dir);
            string file = Path.Combine(dir, $"home9_{label}.png");
            File.WriteAllBytes(file, tex.EncodeToPNG());
            r.screenshots.Add(file);
            DestroyImmediate(tex); rt.Release();
            yield return null;
        }

        void Finish()
        {
            r.passed = r.checks.TrueForAll(c => c.pass);
            string path = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "FavelaPlayableV9Result.json");
            File.WriteAllText(path, JsonUtility.ToJson(r, true));
            Debug.Log($"FAVELA_PLAYABLE_V9 passed={r.passed} checks={r.checks.FindAll(c => c.pass).Count}/{r.checks.Count} -> {path}");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.Exit(r.passed ? 0 : 2);
#else
            Application.Quit(r.passed ? 0 : 2);
#endif
        }
    }
}
