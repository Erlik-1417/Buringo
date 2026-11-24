using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Favela
{
    [Serializable]
    public class CameraPoseResult
    {
        public string pose;
        public float distance, desired, extraPitch, pitch, fov, shoulder;
        public float playerScreenCoverage, playerHeightFraction, avgDepth, minDepthAhead;
        public bool constrained, insideGeometry, viewBlocked;
    }

    [Serializable]
    public class CameraTestResult
    {
        public string tag, cameraType, scene, unityVersion;
        public bool passed;
        public List<CameraPoseResult> poses = new List<CameraPoseResult>();
        public float orbitMaxDistanceStep, orbitMaxPositionStep, walkMaxDistanceStep, stairMaxCameraYAcceleration, minDistanceAnyPose, avgDistanceIndoorPoses, maxCoverageIndoor, avgCoverageIndoor;
        public int framesChecked, framesInsideGeometry, framesViewBlocked;
        public List<PlayableCheck> checks = new List<PlayableCheck>();
        public List<string> screenshots = new List<string>();
        public List<string> notVerified = new List<string>();
        public List<string> snapLog = new List<string>();
    }

    /// <summary>Starts the camera test only with -favelaCameraTest [tag] (tag labels the output: v1 / v2).</summary>
    public static class CameraTestBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Init()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-favelaCameraTest");
            if (i < 0) return;
            var pc = UnityEngine.Object.FindFirstObjectByType<PlayableController>();
            if (pc == null) return;
            string tag = i + 1 < args.Length && !args[i + 1].StartsWith("-") ? args[i + 1] : "cam";
            new GameObject("CameraSelfTest").AddComponent<CameraSelfTest>().Begin(pc, tag);
        }
    }

    /// <summary>
    /// Measures the third-person camera in every room of the v6 home with the REAL camera component (v1 or v2): follow distance,
    /// how much of the screen the character covers, how deep the visible room is, collisions, snapping and stair smoothness,
    /// and captures screenshots of the same poses. The numbers support, but do not replace, a manual look.
    /// </summary>
    public class CameraSelfTest : MonoBehaviour
    {
        const float Frame = 0.02f;
        PlayableController pc;
        HybridCamera cam;
        CharacterController cc;
        Camera camera;
        PlayerInput cur;
        string tag;
        readonly CameraTestResult r = new CameraTestResult();
        bool sampling;
        string phase = "";
        float lastDistance = -1f; Vector3 lastPos; bool hasLast;
        float lastY1 = float.NaN, lastY2 = float.NaN; bool trackStair;

        public void Begin(PlayableController controller, string t)
        {
            pc = controller; tag = t;
            pc.inputOverride = () => { var f = cur; cur.interactPressed = false; return f; };
            StartCoroutine(Run());
        }

        static Vector3 B(float x, float y, float z = 0f) => new Vector3(-x, z, -y);
        void Check(string name, bool pass, string detail) => r.checks.Add(new PlayableCheck { name = name, pass = pass, detail = detail });
        IEnumerator Settle(float s) { bool was = sampling; sampling = false; yield return Frames(s); sampling = was; }   // no sampling while the camera converges after a teleport
        IEnumerator Frames(float s) { for (int i = 0, n = Mathf.RoundToInt(s / Frame); i < n; i++) { Sample(); yield return null; } }

        // view directions in Blender terms (Unity yaw): north +y = 180, east +x = -90, south = 0, west = 90
        const float N = 180f, E = -90f, S = 0f, W = 90f;

        void Teleport(Vector3 p, float yaw)
        {
            cur = default; cc.enabled = false; pc.transform.position = p; cc.enabled = true;
            cam.yaw = yaw; pc.ResetMotion(); Physics.SyncTransforms();
        }

        void Sample()
        {
            if (!sampling) return;
            r.framesChecked++;
            Vector3 cp = cam.transform.position, pivot = pc.transform.position + Vector3.up * cam.pivotHeight;
            foreach (var c in Physics.OverlapSphere(cp, 0.1f, ~0, QueryTriggerInteraction.Ignore)) if (c != cc) { r.framesInsideGeometry++; break; }
            if (Physics.Linecast(pivot, cp, out var hit, ~0, QueryTriggerInteraction.Ignore) && hit.collider != cc)
            {
                if (r.framesViewBlocked++ < 6) r.snapLog.Add($"BLOCKED [{phase}] by {hit.collider.name}: player Blender ({-pc.transform.position.x:0.00}, {-pc.transform.position.z:0.00}, y {pc.transform.position.y:0.00}), camera ({-cp.x:0.00}, {-cp.z:0.00}, {cp.y:0.00}), distance {cam.Distance:0.00}");
            }
            lastDistance = cam.Distance;
            if (trackStair)
            {
                float y = cp.y;
                if (!float.IsNaN(lastY1) && !float.IsNaN(lastY2)) r.stairMaxCameraYAcceleration = Mathf.Max(r.stairMaxCameraYAcceleration, Mathf.Abs(y - 2f * lastY1 + lastY2));
                lastY2 = lastY1; lastY1 = y;
            }
        }

        IEnumerator Steer(Vector3 target, bool run, float arrive, float timeout = 14f)
        {
            float t = 0f, lastCheck = 0f; Vector3 lastP = pc.transform.position;
            while (t < timeout)
            {
                Vector3 flat = target - pc.transform.position; flat.y = 0f;
                if (flat.magnitude < arrive) break;
                cam.yaw = Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg;
                cur.move = Vector2.up; cur.run = run;
                Sample(); yield return null; t += Frame;
                if (t - lastCheck >= 1.5f) { if ((pc.transform.position - lastP).magnitude < 0.05f) break; lastP = pc.transform.position; lastCheck = t; }
            }
            cur.move = Vector2.zero; cur.run = false;
        }

        // ---------------------------------------------------------------- measurements
        CameraPoseResult Measure(string name)
        {
            var res = new CameraPoseResult { pose = name, distance = cam.Distance, desired = cam.DesiredDistance, pitch = cam.pitch, fov = camera.fieldOfView };
            if (cam is HybridCameraV2 v2) { res.extraPitch = v2.ExtraPitch; res.shoulder = v2.Shoulder; res.constrained = v2.Constrained; }
            Vector3 cp = cam.transform.position, pivot = pc.transform.position + Vector3.up * cam.pivotHeight;
            foreach (var c in Physics.OverlapSphere(cp, 0.1f, ~0, QueryTriggerInteraction.Ignore)) if (c != cc) { res.insideGeometry = true; break; }
            res.viewBlocked = Physics.Linecast(pivot, cp, out var lh, ~0, QueryTriggerInteraction.Ignore) && lh.collider != cc;
            const int gx = 24, gy = 14;
            int hitsPlayer = 0, total = 0; float depthSum = 0f; int depthN = 0; float minAhead = 99f;
            for (int ix = 0; ix < gx; ix++)
                for (int iy = 0; iy < gy; iy++)
                {
                    var ray = camera.ViewportPointToRay(new Vector3((ix + 0.5f) / gx, (iy + 0.5f) / gy, 0f));
                    total++;
                    if (Physics.Raycast(ray, out var h, 30f, ~0, QueryTriggerInteraction.Ignore))
                    {
                        if (h.collider == cc) { hitsPlayer++; }
                        else { depthSum += h.distance; depthN++; }
                        if (ix >= gx / 3 && ix < 2 * gx / 3 && iy >= gy / 3 && iy < 2 * gy / 3 && h.collider != cc) minAhead = Mathf.Min(minAhead, h.distance);
                    }
                }
            res.playerScreenCoverage = hitsPlayer / (float)total;
            res.avgDepth = depthN > 0 ? depthSum / depthN : 0f;
            res.minDepthAhead = minAhead;
            Vector3 head = camera.WorldToViewportPoint(pc.transform.position + Vector3.up * 1.8f), feet = camera.WorldToViewportPoint(pc.transform.position);
            res.playerHeightFraction = Mathf.Clamp01(Mathf.Abs(head.y - feet.y));
            return res;
        }

        IEnumerator Pose(string name, Vector3 feet, float yaw, bool shot)
        {
            Teleport(feet, yaw);
            yield return Settle(2.0f);
            var m = Measure(name);
            r.poses.Add(m);
            if (shot) yield return Shot(name);
        }

        IEnumerator Run()
        {
            Time.captureFramerate = 50;
#if UNITY_EDITOR
            UnityEditor.ShaderUtil.allowAsyncCompilation = false;
#endif
            yield return null; yield return null;
            cam = pc.cameraRig; cc = pc.GetComponent<CharacterController>(); camera = cam.GetComponent<Camera>();
            r.tag = tag; r.cameraType = cam.GetType().Name; r.scene = gameObject.scene.name; r.unityVersion = Application.unityVersion;
            r.notVerified.Add("how it FEELS with a real mouse (sensitivity, motion comfort): automated metrics only");
            r.notVerified.Add("HUD pixels: OnGUI does not run in batch mode");
            sampling = true;
            const float g = 0.03f, f = 3.13f;

            // ---- static poses: every room, four view directions (shots for the first direction listed)
            var rooms = new (string name, float x, float y, float z, float[] yaws, float[] shotYaws)[]
            {
                ("living", 3.2f, 5.0f, g, new[] { N, E, S, W }, new[] { N }),
                ("kitchen", 5.5f, 8.6f, g, new[] { N, E, S, W }, new[] { S }),
                ("bathroom", 6.95f, 4.9f, g, new[] { N, E, S, W }, new[] { N }),
                ("parents", 2.9f, 8.9f, g, new[] { N, E, S, W }, new[] { E }),
                ("siblings", 3.3f, 5.5f, f, new[] { N, E, S, W }, new[] { E }),
                ("protagonist", 4.3f, 8.9f, f, new[] { N, E, S, W }, new[] { W }),
                ("corridor", 6.25f, 9.0f, f, new[] { N, S }, new[] { S }),
                ("hall", 6.3f, 5.0f, f, new[] { N, E, S, W }, new[] { W }),
                ("stair", 7.33f, 8.3f, 1.8f, new[] { N, S }, new[] { S }),
                ("exterior", 3.46f, 2.6f, g, new[] { N, E }, new[] { N }),
            };
            foreach (var rm in rooms)
                foreach (float yaw in rm.yaws)
                {
                    string dir = yaw == N ? "north" : yaw == E ? "east" : yaw == S ? "south" : "west";
                    bool shot = Array.IndexOf(rm.shotYaws, yaw) >= 0;
                    yield return Pose($"{rm.name}_{dir}", B(rm.x, rm.y, rm.z), yaw, shot);
                }

            Flush("poses");
            // ---- dynamic 1: full orbit in the living room (mouse-look injection, 90 deg/s)
            phase = "orbit";
            Teleport(B(3.2f, 5.0f, g), N); yield return Settle(1.5f);
            hasLast = false; float maxStepD = 0f, maxStepP = 0f; Vector3 lp = cam.transform.position; float ld = cam.Distance;
            float sens = cam.lookSensitivity;
            for (int i = 0, n = Mathf.RoundToInt(4.0f / Frame); i < n; i++)
            {
                cur.look = new Vector2(90f * Frame / sens, 0f);
                Sample(); yield return null;
                maxStepD = Mathf.Max(maxStepD, Mathf.Abs(cam.Distance - ld)); ld = cam.Distance;
                // position step relative to the pivot-relative expectation: report raw step (a 90 deg/s orbit at 2 m radius moves ~0.03 m/frame)
                maxStepP = Mathf.Max(maxStepP, Vector3.Distance(cam.transform.position, lp)); lp = cam.transform.position;
            }
            cur.look = Vector2.zero;
            r.orbitMaxDistanceStep = maxStepD; r.orbitMaxPositionStep = maxStepP;
            Flush("orbit");
            phase = "walk through the front door";

            // ---- dynamic 2: walk from the street through the front door into the living room (door opened first)
            DoorLeaf front = null; foreach (var d in pc.doors) if (d.name.EndsWith("Door_Front")) front = d;
            front.SetOpen(true);
            Teleport(B(3.46f, 1.8f, g), N); yield return Settle(1.2f);
            float walkD = cam.Distance, maxWalkStep = 0f;
            for (float t = 0; t < 4.5f; t += Frame)
            {
                cam.yaw = N; cur.move = Vector2.up; cur.run = t > 1.0f && t < 2.5f;
                Sample(); yield return null;
                maxWalkStep = Mathf.Max(maxWalkStep, Mathf.Abs(cam.Distance - walkD)); walkD = cam.Distance;
            }
            cur.move = Vector2.zero; cur.run = false;
            r.walkMaxDistanceStep = maxWalkStep;
            Flush("walk");
            phase = "stair";

            // ---- dynamic 3: climb the internal stair (run) and measure camera height smoothness
            Teleport(B(5.6f, 9.93f, g), -90f); yield return Settle(1.2f);
            trackStair = true; lastY1 = lastY2 = float.NaN;
            foreach (var w in new[] { (6.5f, 9.93f), (7.33f, 9.93f), (7.33f, 8.3f), (7.33f, 6.7f), (7.33f, 5.6f) })
                yield return Steer(B(w.Item1, w.Item2), true, 0.25f);
            trackStair = false;
            yield return Frames(0.5f);
            bool upstairs = pc.transform.position.y > 3.0f;
            Flush("stair");
            sampling = false;

            // ---- evaluation. Thresholds are set relative to the measured v1 baseline (avg indoor distance 1.22 m, character covering up to 35% of the screen, stair camera acceleration 0.235): v2 must be clearly better, not merely pass.
            float minDist = 99f, sumDist = 0f, maxCov = 0f, sumCov = 0f; int nIn = 0;
            foreach (var p in r.poses)
            {
                if (p.pose.StartsWith("exterior")) continue;
                minDist = Mathf.Min(minDist, p.distance); sumDist += p.distance; maxCov = Mathf.Max(maxCov, p.playerScreenCoverage); sumCov += p.playerScreenCoverage; nIn++;
            }
            r.minDistanceAnyPose = minDist; r.avgDistanceIndoorPoses = sumDist / Mathf.Max(1, nIn); r.maxCoverageIndoor = maxCov; r.avgCoverageIndoor = sumCov / Mathf.Max(1, nIn);
            bool anyInside = r.poses.Exists(p => p.insideGeometry), anyBlocked = r.poses.Exists(p => p.viewBlocked);
            Check("poses_measured", r.poses.Count >= 30, $"{r.poses.Count} poses in 10 locations");
            Check("camera_never_inside_geometry", !anyInside && r.framesInsideGeometry == 0, $"{r.framesChecked} dynamic frames, inside geometry {r.framesInsideGeometry}, static poses inside {r.poses.FindAll(p => p.insideGeometry).Count}");
            Check("character_never_hidden_by_walls", !anyBlocked && r.framesViewBlocked == 0, $"view blocked: {r.framesViewBlocked} dynamic frames, {r.poses.FindAll(p => p.viewBlocked).Count} static poses");
            Check("no_distance_snapping_orbit", r.orbitMaxDistanceStep < 0.12f, $"max distance step {r.orbitMaxDistanceStep:0.000} m per 20 ms frame during a 360 degree orbit");
            Check("no_distance_snapping_walk", r.walkMaxDistanceStep < 0.25f, $"max distance step {r.walkMaxDistanceStep:0.000} m per frame while walking/running through the door");
            Check("stair_camera_smooth", upstairs && r.stairMaxCameraYAcceleration < 0.30f, $"reached first floor={upstairs}, max camera height acceleration {r.stairMaxCameraYAcceleration:0.0000} m/frame^2");
            Check("indoor_framing_readable", r.avgDistanceIndoorPoses >= 1.5f && r.maxCoverageIndoor <= 0.20f && r.minDistanceAnyPose >= 0.8f,
                  $"indoor avg distance {r.avgDistanceIndoorPoses:0.00} m (min {r.minDistanceAnyPose:0.00}); character covers avg {r.avgCoverageIndoor * 100:0.0}% / max {r.maxCoverageIndoor * 100:0.0}% of the screen");
            Finish();
        }

        void Flush(string section)
        {
            if (cam is HybridCameraV2 v2)
            {
                foreach (var l in v2.SnapLog) r.snapLog.Add($"[{section}] {l}");
                v2.SnapLog.Clear();
            }
        }

        IEnumerator Shot(string label)
        {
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
            string file = Path.Combine(dir, $"cam_{tag}_{label}.png");
            File.WriteAllBytes(file, tex.EncodeToPNG());
            r.screenshots.Add(file);
            DestroyImmediate(tex); rt.Release();
            yield return null;
        }

        void Finish()
        {
            r.passed = r.checks.TrueForAll(c => c.pass);
            string path = Path.Combine(Directory.GetParent(Application.dataPath).FullName, $"FavelaCameraTest_{tag}.json");
            File.WriteAllText(path, JsonUtility.ToJson(r, true));
            Debug.Log($"FAVELA_CAMERA_TEST tag={tag} type={r.cameraType} passed={r.passed} checks={r.checks.FindAll(c => c.pass).Count}/{r.checks.Count} -> {path}");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.Exit(r.passed ? 0 : 2);
#else
            Application.Quit(r.passed ? 0 : 2);
#endif
        }
    }
}
