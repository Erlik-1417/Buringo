// Builds Assets/Favela/Scenes/FavelaHomeV6Camera.unity: the v6 playable scene with the adaptive HybridCameraV2.
// FavelaHomeV6Playable.unity (v1 camera) is only opened and NEVER saved; the new scene is saved to its own path.
//
//   Unity.exe -batchmode -projectPath <project> -executeMethod FavelaHomeV6CameraBuilder.Build -logFile <log>
//   Unity.exe -batchmode -projectPath <project> -executeMethod FavelaHomeV6CameraBuilder.PlayScene -favelaScene <scene path> [-favelaCameraTest <tag> | -favelaPlayableV6SelfTest] -logFile <log>
using System;
using System.IO;
using System.Linq;
using Favela;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class FavelaHomeV6CameraBuilder
{
    const string Source = "Assets/Favela/Scenes/FavelaHomeV6Playable.unity";
    const string Target = "Assets/Favela/Scenes/FavelaHomeV6Camera.unity";

    public static void Build()
    {
        int code = 1; string report;
        try
        {
            string root = Directory.GetParent(Application.dataPath).FullName;
            string before = System.BitConverter.ToString(System.Security.Cryptography.MD5.Create().ComputeHash(File.ReadAllBytes(Path.Combine(root, Source))));
            EditorSceneManager.OpenScene(Source, OpenSceneMode.Single);
            var pc = UnityEngine.Object.FindFirstObjectByType<PlayableController>();
            var old = pc.cameraRig;
            if (old == null || old.GetType() != typeof(HybridCamera)) throw new Exception("expected the v1 HybridCamera in the source scene");
            var go = old.gameObject; float yaw = old.yaw;
            UnityEngine.Object.DestroyImmediate(old);
            var v2 = go.AddComponent<HybridCameraV2>();
            v2.target = pc.transform; v2.controller = pc; v2.yaw = yaw;
            pc.cameraRig = v2;
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), Target);   // new path only
            string after = System.BitConverter.ToString(System.Security.Cryptography.MD5.Create().ComputeHash(File.ReadAllBytes(Path.Combine(root, Source))));

            var re = EditorSceneManager.OpenScene(Target, OpenSceneMode.Single);
            var p2 = UnityEngine.Object.FindFirstObjectByType<PlayableController>();
            var all = re.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Component>(true)).Where(c => c != null).ToList();
            bool ok = p2 != null && p2.cameraRig is HybridCameraV2 c2 && c2.target == p2.transform && c2.controller == p2
                      && all.Count(c => c is HybridCamera) == 1 && all.Count(c => c is HybridCameraV2) == 1 && all.Count(c => c is DoorLeaf) == 3 && before == after;
            report = $"{{\"scene\":\"{Target}\",\"passed\":{ok.ToString().ToLower()},\"sourceSceneUnchanged\":{(before == after).ToString().ToLower()}}}";
            code = ok ? 0 : 2;
        }
        catch (Exception e) { report = "{\"passed\":false,\"error\":\"" + e.Message.Replace("\"", "'") + "\"}"; }
        File.WriteAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName, "FavelaCameraBuildReport.json"), report);
        Debug.Log("FAVELA_CAMERA_BUILD " + report);
        EditorApplication.Exit(code);
    }

    public static void PlayScene()
    {
        var args = Environment.GetCommandLineArgs();
        int i = Array.IndexOf(args, "-favelaScene");
        string scene = i >= 0 && i + 1 < args.Length ? args[i + 1] : Target;
        EditorSceneManager.OpenScene(scene, OpenSceneMode.Single);
        EditorApplication.EnterPlaymode();   // a self-test bootstrap takes over when its command-line flag is present
    }
}
