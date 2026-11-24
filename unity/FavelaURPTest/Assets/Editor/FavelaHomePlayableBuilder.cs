// Builds the manually playable scene Assets/Favela/Scenes/FavelaHomePlayable.unity from the automated-test scene
// (FavelaHomeWalkTest.unity is only READ and never saved; re-running is safe).
//
//   Unity.exe -batchmode -projectPath <project> -executeMethod FavelaHomePlayableBuilder.Build    -logFile <log>
//   Unity.exe -batchmode -projectPath <project> -executeMethod FavelaHomePlayableBuilder.PlayTest -favelaPlayableSelfTest -logFile <log>
//
// Outputs: the scene, <project>/FavelaPlayableReport.json (build), FavelaPlayableResult.json + Screenshots/playable_*.png (Play Mode test).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Favela;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class FavelaHomePlayableBuilder
{
    const string Root = "Assets/Favela";
    const string SourceScene = Root + "/Scenes/FavelaHomeWalkTest.unity";
    const string ScenePath = Root + "/Scenes/FavelaHomePlayable.unity";

    [Serializable] class Check { public string name, detail; public bool pass; }
    [Serializable] class Report { public string timestamp, unityVersion, scene; public List<Check> checks = new List<Check>(); public List<string> errors = new List<string>(); public bool passed; }
    static Report report;

    static void Add(string name, bool pass, string detail) => report.checks.Add(new Check { name = name, pass = pass, detail = detail });
    static string ProjectRoot() => Directory.GetParent(Application.dataPath).FullName;
    static string Hash(string assetPath) => System.BitConverter.ToString(System.Security.Cryptography.MD5.Create().ComputeHash(File.ReadAllBytes(Path.Combine(ProjectRoot(), assetPath))));

    public static void Build()
    {
        report = new Report { timestamp = DateTime.Now.ToString("s"), unityVersion = Application.unityVersion, scene = ScenePath };
        int code = 1;
        try
        {
            if (!File.Exists(Path.Combine(ProjectRoot(), SourceScene))) throw new Exception($"{SourceScene} missing: run tools/run_unity_home_test.sh first");
            string before = Hash(SourceScene);
            var scene = EditorSceneManager.OpenScene(SourceScene, OpenSceneMode.Single);

            var selfTest = UnityEngine.Object.FindFirstObjectByType<HomeWalkSelfTest>();
            if (selfTest != null) UnityEngine.Object.DestroyImmediate(selfTest.gameObject);   // automated-test driver is not part of the playable scene
            var player = GameObject.Find("Player");
            var old = player.GetComponent<HomeWalkController>();
            var doors = old.doors.ToList(); var camTransform = old.cam; float yaw = old.yaw; var oldBody = old.body;
            UnityEngine.Object.DestroyImmediate(old);

            doors.Add(MakeBalconyDoor(doors));

            var offWhite = AssetDatabase.LoadAssetAtPath<Material>(Root + "/Materials/M_Plastic_OffWhite.mat");
            var marker = GameObject.CreatePrimitive(PrimitiveType.Cube);          // placeholder "face" so the facing direction is visible
            UnityEngine.Object.DestroyImmediate(marker.GetComponent<Collider>());
            marker.name = "PlayerFacingMarker"; marker.transform.SetParent(player.transform, false);
            marker.transform.localPosition = new Vector3(0f, 1.55f, 0.27f); marker.transform.localScale = new Vector3(0.2f, 0.14f, 0.12f);
            if (offWhite != null) marker.GetComponent<MeshRenderer>().sharedMaterial = offWhite;

            var pc = player.AddComponent<PlayableController>();
            pc.doors = doors.ToArray();
            pc.bodyRenderers = new Renderer[] { oldBody, marker.GetComponent<MeshRenderer>() };

            var rig = camTransform.gameObject.AddComponent<HybridCamera>();
            rig.target = player.transform; rig.controller = pc; rig.yaw = yaw;
            pc.cameraRig = rig;

            var hud = new GameObject("ControlsHud").AddComponent<ControlsHud>();
            hud.controller = pc;

            EditorSceneManager.SaveScene(scene, ScenePath);   // saves to the NEW path only
            var list = EditorBuildSettings.scenes.ToList();
            if (list.All(s => s.path != ScenePath)) { list.Add(new EditorBuildSettingsScene(ScenePath, true)); EditorBuildSettings.scenes = list.ToArray(); }

            Add("source_scene_untouched", Hash(SourceScene) == before, "FavelaHomeWalkTest.unity byte-identical after the build");

            // reopen the saved file and verify what is actually in it
            var re = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var all = re.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Component>(true)).Where(c => c != null).ToList();
            int Count<T>() where T : Component => all.Count(c => c is T);
            var p2 = UnityEngine.Object.FindFirstObjectByType<PlayableController>();
            Add("playable_components", Count<PlayableController>() == 1 && Count<HybridCamera>() == 1 && Count<ControlsHud>() == 1 && Count<DoorLeaf>() == 3 && Count<CharacterController>() == 1,
                $"PlayableController {Count<PlayableController>()}, HybridCamera {Count<HybridCamera>()}, ControlsHud {Count<ControlsHud>()}, DoorLeaf {Count<DoorLeaf>()}, CharacterController {Count<CharacterController>()}");
            Add("old_test_components_removed", Count<HomeWalkSelfTest>() == 0 && Count<HomeWalkController>() == 0, "no HomeWalkSelfTest / HomeWalkController in the playable scene");
            Add("references_wired", p2 != null && p2.cameraRig != null && p2.cameraRig.target == p2.transform && p2.cameraRig.controller == p2 && p2.doors.Length == 3 && p2.bodyRenderers.All(b => b != null)
                                    && UnityEngine.Object.FindFirstObjectByType<ControlsHud>().controller == p2, "camera <-> controller <-> HUD <-> doors");
            Add("colliders_preserved", all.Count(c => c is MeshCollider) == 19, $"{all.Count(c => c is MeshCollider)} MeshColliders (16 static + 3 door leaves)");
            report.passed = report.errors.Count == 0 && report.checks.All(c => c.pass);
            code = report.passed ? 0 : 2;
        }
        catch (Exception e) { report.errors.Add(e.ToString()); report.passed = false; }
        finally
        {
            File.WriteAllText(Path.Combine(ProjectRoot(), "FavelaPlayableReport.json"), JsonUtility.ToJson(report, true));
            Debug.Log($"FAVELA_PLAYABLE_BUILD passed={report.passed} checks={report.checks.Count(c => c.pass)}/{report.checks.Count} errors={report.errors.Count}");
        }
        EditorApplication.Exit(code);
    }

    /// <summary>
    /// The barred balcony gate is a separate object whose origin is already its hinge (Blender (5.42, 3.71, 3.12)), so it only needs
    /// a convex collider, a kinematic Rigidbody and a DoorLeaf. It swings into the house like the front door (same wall orientation).
    /// </summary>
    static DoorLeaf MakeBalconyDoor(List<DoorLeaf> doors)
    {
        var gate = GameObject.Find("BLD_Residential_001_Gate_Balcony");
        if (gate == null) throw new Exception("BLD_Residential_001_Gate_Balcony not found in the source scene");
        var front = doors.First(d => d.name.EndsWith("Door_Front"));
        var oldCollider = gate.GetComponent<MeshCollider>();
        if (oldCollider != null) UnityEngine.Object.DestroyImmediate(oldCollider);
        gate.isStatic = false;   // a statically batched object cannot move at runtime
        var mc = gate.AddComponent<MeshCollider>();
        mc.sharedMesh = gate.GetComponent<MeshFilter>().sharedMesh;
        mc.convex = true;
        var rb = gate.AddComponent<Rigidbody>();
        rb.isKinematic = true; rb.useGravity = false;
        var leaf = gate.AddComponent<DoorLeaf>();
        Vector3 fh = front.transform.position, fc = front.Center();
        Vector3 inward = fh + Quaternion.AngleAxis(front.openAngle, Vector3.up) * (fc - fh) - fc;
        inward.y = 0f;
        inward.Normalize();
        const float angle = 70f;   // not 90: the balcony is only 0.9 m deep and the railing stands 0.99 m from the wall
        Vector3 gh = gate.transform.position, gc = leaf.Center();
        float plus = Vector3.Dot(gh + Quaternion.AngleAxis(angle, Vector3.up) * (gc - gh) - gc, inward);
        float minus = Vector3.Dot(gh + Quaternion.AngleAxis(-angle, Vector3.up) * (gc - gh) - gc, inward);
        leaf.openAngle = plus > minus ? angle : -angle;
        var expectedHinge = new Vector3(-5.42f, 3.12f, -3.71f);   // Blender (5.42, 3.71, 3.12) with the measured axis mapping
        float err = Vector3.Distance(gh, expectedHinge);
        Add("balcony_gate_is_a_door", err < 0.02f && Mathf.Max(plus, minus) > 0.2f, $"pivot error {err:0.0000} m, openAngle {leaf.openAngle}, convex collider + kinematic rigidbody");
        return leaf;
    }

    public static void PlayTest()
    {
        EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        EditorApplication.EnterPlaymode();   // PlayableSelfTestBootstrap takes over (-favelaPlayableSelfTest) and exits the editor
    }
}
