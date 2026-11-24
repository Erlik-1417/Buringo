using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Favela
{
    public enum StepKind { Walk, ExpectBlocked, OpenDoor, CloseDoor, Shot }

    [Serializable]
    public class WalkStep
    {
        public string label;
        public StepKind kind;
        public Vector3 target;        // Unity world position; only the horizontal part is steered to
        public string door;           // OpenDoor / CloseDoor: object name
        public bool checkY;
        public float yMin, yMax;      // allowed feet height at the end of a Walk leg
        public float timeout = 14f;
        public float minRemaining;    // ExpectBlocked: horizontal distance that must still be left to the target
    }

    [Serializable]
    public class LegResult
    {
        public string label, kind, detail;
        public bool pass;
        public float seconds, endX, endY, endZ, remaining, cameraMin;
    }

    [Serializable]
    public class WalkResult
    {
        public bool passed;
        public string unityVersion, scene, note;
        public int legs, failed, meshColliders, doors;
        public float simSeconds, realSeconds;
        public List<LegResult> results = new List<LegResult>();
        public List<string> screenshots = new List<string>();
    }

    /// <summary>
    /// Scripted walk through the player home, run only when Unity is started with -favelaHomeSelfTest.
    /// Fixed 20 ms steps through HomeWalkController.TickWorld (the real controller path); writes FavelaHomeWalkResult.json and exits.
    /// </summary>
    public class HomeWalkSelfTest : MonoBehaviour
    {
        public HomeWalkController player;
        public Camera shotCamera;
        public List<WalkStep> steps = new List<WalkStep>();

        const float Dt = 0.02f, Arrive = 0.10f, WatchdogSeconds = 240f;
        readonly WalkResult result = new WalkResult();
        bool running;
        float startReal;

        void Start()
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-favelaHomeSelfTest") < 0) return;
            player.manualInput = false;
#if UNITY_EDITOR
            UnityEditor.ShaderUtil.allowAsyncCompilation = false; // first captures must not use placeholder shaders
#endif
            startReal = Time.realtimeSinceStartup;
            running = true;
            StartCoroutine(Run());
        }

        void Update()
        {
            if (running && Time.realtimeSinceStartup - startReal > WatchdogSeconds)
            {
                result.note = "watchdog timeout";
                Finish(3);
            }
        }

        IEnumerator Run()
        {
            yield return null;
            Physics.SyncTransforms();
            var doors = FindObjectsByType<DoorLeaf>(FindObjectsSortMode.None);
            result.unityVersion = Application.unityVersion;
            result.scene = gameObject.scene.name;
            result.doors = doors.Length;
            int colliders = 0;
            foreach (var c in FindObjectsByType<MeshCollider>(FindObjectsSortMode.None)) if (c.sharedMesh != null) colliders++;
            result.meshColliders = colliders;

            foreach (var s in steps)
            {
                var r = new LegResult { label = s.label, kind = s.kind.ToString() };
                switch (s.kind)
                {
                    case StepKind.OpenDoor:
                    case StepKind.CloseDoor:
                    {
                        bool open = s.kind == StepKind.OpenDoor;
                        var d = Array.Find(doors, x => x.name == s.door);
                        if (d == null) { r.pass = false; r.detail = "door not found: " + s.door; }
                        else { d.SetOpen(open, true); r.pass = d.IsOpen == open; r.detail = d.name + (open ? " open" : " closed"); }
                        break;
                    }
                    case StepKind.Shot:
                        r.pass = Capture(s.label);
                        r.detail = "screenshot";
                        break;
                    default:
                    {
                        float t = 0f, lastCheck = 0f, camMin = float.MaxValue;
                        Vector3 lastPos = player.transform.position;
                        bool stuck = false;
                        Vector3 flat;
                        while (t < s.timeout)
                        {
                            flat = s.target - player.transform.position;
                            flat.y = 0f;
                            if (s.kind == StepKind.Walk && flat.magnitude < Arrive) break;
                            Vector3 dir = flat.normalized;
                            player.yaw = Mathf.MoveTowardsAngle(player.yaw, Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg, 240f * Dt);
                            player.TickWorld(dir, Dt);
                            camMin = Mathf.Min(camMin, player.LastCameraDistance);
                            t += Dt;
                            result.simSeconds += Dt;
                            if (t - lastCheck >= 1.5f)
                            {
                                if (s.kind == StepKind.Walk && (player.transform.position - lastPos).magnitude < 0.05f) { stuck = true; break; }
                                lastPos = player.transform.position;
                                lastCheck = t;
                            }
                            yield return null;
                        }
                        Vector3 p = player.transform.position;
                        flat = s.target - p;
                        flat.y = 0f;
                        r.seconds = t; r.endX = p.x; r.endY = p.y; r.endZ = p.z;
                        r.remaining = flat.magnitude;
                        r.cameraMin = camMin == float.MaxValue ? 0f : camMin;
                        if (s.kind == StepKind.ExpectBlocked)
                        {
                            r.pass = r.remaining >= s.minRemaining;
                            r.detail = r.pass ? "blocked as expected" : "PASSED THROUGH the closed door";
                        }
                        else
                        {
                            bool reached = r.remaining < Arrive;
                            bool yOk = !s.checkY || (p.y >= s.yMin && p.y <= s.yMax);
                            r.pass = reached && yOk;
                            r.detail = reached ? (yOk ? "reached" : $"reached but feet y {p.y:0.00} outside [{s.yMin:0.00}, {s.yMax:0.00}]")
                                               : (stuck ? "STUCK" : "timeout") + $", {r.remaining:0.00} m short";
                        }
                        break;
                    }
                }
                result.results.Add(r);
            }
            Finish(0);
        }

        bool Capture(string label)
        {
            var cam = shotCamera;
            if (cam == null) return false;
            const int w = 1280, h = 720;
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            rt.Create();
            for (int pass = 0; pass < 2; pass++) // warm-up render, then the kept one
            {
                var req = new RenderPipeline.StandardRequest { destination = rt };
                if (RenderPipeline.SupportsRenderRequest(cam, req)) RenderPipeline.SubmitRenderRequest(cam, req);
                else { cam.targetTexture = rt; cam.Render(); cam.targetTexture = null; }
            }
            var prev = RenderTexture.active;
            RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            tex.Apply();
            RenderTexture.active = prev;
            var px = tex.GetPixels32();
            double mean = 0;
            foreach (var c in px) mean += (c.r + c.g + c.b) / 3.0;
            mean /= px.Length;
            string dir = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Screenshots");
            Directory.CreateDirectory(dir);
            string file = Path.Combine(dir, $"home_{label}.png");
            File.WriteAllBytes(file, tex.EncodeToPNG());
            result.screenshots.Add(file);
            DestroyImmediate(tex);
            rt.Release();
            return mean > 5.0;
        }

        void Finish(int code)
        {
            running = false;
            result.realSeconds = Time.realtimeSinceStartup - startReal;
            result.legs = result.results.Count;
            result.failed = result.results.FindAll(x => !x.pass).Count;
            result.passed = code == 0 && result.failed == 0 && result.legs == steps.Count;
            string path = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "FavelaHomeWalkResult.json");
            File.WriteAllText(path, JsonUtility.ToJson(result, true));
            Debug.Log($"FAVELA_HOME_WALK passed={result.passed} legs={result.legs} failed={result.failed} sim={result.simSeconds:0.0}s -> {path}");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.Exit(code != 0 ? code : (result.passed ? 0 : 2));
#else
            Application.Quit(code);
#endif
        }
    }
}
