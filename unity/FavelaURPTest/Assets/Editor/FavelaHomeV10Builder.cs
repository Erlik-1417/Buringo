// Player home v10 (7.40 x 7.40 m v10: open ground floor, pantry under the stair, bathroom beyond it): builds the NEW scene Assets/Favela/Scenes/FavelaHomeV10Playable.unity from the Blender export
// of favela_stage1_v10_home.blend. The earlier scenes (FavelaURPTest, FavelaHomeWalkTest, FavelaHomePlayable) are never opened for saving.
//
//   Unity.exe -batchmode -projectPath <project> -executeMethod FavelaHomeV10Builder.Build    -logFile <log>
//   Unity.exe -batchmode -projectPath <project> -executeMethod FavelaHomeV10Builder.PlayTest -favelaPlayableV10SelfTest -logFile <log>
//
// Inputs (copied by tools/run_unity_home_v10_test.sh): Assets/Favela/Models/Favela_PlayerHome_v10.fbx, Assets/Favela/Data/favela_home_v10_data.json.
// Existing materials/textures are REUSED, never overwritten. Helper code below is copied from FavelaHomeWalkTest (kept untouched on purpose).
// Outputs: the scene, <project>/FavelaHomeV10Report.json (build), FavelaPlayableV10Result.json + Screenshots/home10_*.png (play test).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Favela;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class FavelaHomeV10Builder
{
    const string Root = "Assets/Favela";
    const string DataPath = Root + "/Data/favela_home_v10_data.json";
    const string ScenePath = Root + "/Scenes/FavelaHomeV10Playable.unity";
    static string FbxPath;


    [Serializable] class MatSpec { public string name, surface, baseMap, normalMap, maskMap, colorHex; public float[] tiling; public float smoothness, metallic, alpha; }
    [Serializable] class DoorSpec { public float[] hinge, swing; }
    [Serializable] class ObjSpec { public string name, role; public DoorSpec door; public float[] dims, center; public int polygons; public string[] materials; }
    [Serializable] class Marker { public string name; public float[] loc; }
    [Serializable]
    class Data
    {
        public string fbx, source_blend, scope;
        public MatSpec[] materials; public ObjSpec[] objects; public Marker[] markers;
        public float[] sunDir; public float sunTempK, sunIntensity, ambientScale, fogDensity;
        public string ambientSky, ambientEquator, ambientGround, fogColor;
        public string[] textures;
    }
    [Serializable] class Check { public string name, expected, actual, note; public bool pass; }
    [Serializable]
    class Report
    {
        public string timestamp, unityVersion, urpVersion, fbx, sourceBlend, axisMapping, scenePath;
        public int materialsCreated, materialsReused, staticColliders, doorLeaves, visualOnly;
        public List<Check> checks = new List<Check>();
        public List<string> errors = new List<string>(), warnings = new List<string>();
        public bool passed;
    }

    static Report report;
    static Vector3 uOrigin, ux, uy, uz;

    static string ProjectRoot() => Directory.GetParent(Application.dataPath).FullName;
    static void Add(string name, string expected, string actual, bool pass, string note = "") =>
        report.checks.Add(new Check { name = name, expected = expected, actual = actual, pass = pass, note = note });
    static Vector3 U(float[] b) => uOrigin + ux * b[0] + uy * b[1] + uz * b[2];
    static Vector3 D(float[] b) => (ux * b[0] + uy * b[1] + uz * b[2]).normalized;
    static Vector3 B(float x, float y, float z) => U(new[] { x, y, z });
    static string V(Vector3 v) => $"({v.x:0.###}, {v.y:0.###}, {v.z:0.###})";
    static Vector3 Abs(Vector3 v) => new Vector3(Mathf.Abs(v.x), Mathf.Abs(v.y), Mathf.Abs(v.z));
    static Color Hex(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

    // ------------------------------------------------------------------ build
    public static void Build()
    {
        report = new Report { timestamp = DateTime.Now.ToString("s"), unityVersion = Application.unityVersion };
        int code = 1;
        try
        {
            var data = JsonUtility.FromJson<Data>(File.ReadAllText(DataPath));
            FbxPath = $"{Root}/Models/{data.fbx}";
            report.fbx = data.fbx;
            report.sourceBlend = data.source_blend;
            foreach (var f in new[] { "Scenes", "Scripts" })
                if (!AssetDatabase.IsValidFolder($"{Root}/{f}")) AssetDatabase.CreateFolder(Root, f);
            Directory.CreateDirectory(Path.Combine(ProjectRoot(), "Screenshots"));

            CheckPipeline();
            ConfigureTextures(data);
            var mats = EnsureMaterials(data);
            ImportModel(data, mats);

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath));
            root.name = "PlayerHome_v10";
            var byName = root.GetComponentsInChildren<Transform>(true).GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First());
            MapAxes(byName);
            VerifyObjects(root, byName, data);
            var leaves = AddCollidersAndDoors(byName, data);
            leaves.Add(MakeBalconyDoor(leaves));
            foreach (var n in new[] { "TEST_Origin", "TEST_Axis_X", "TEST_Axis_Y", "TEST_Axis_Z" })
                UnityEngine.Object.DestroyImmediate(byName[n].gameObject);  // axis probes are not part of the playable scene
            Physics.SyncTransforms();

            SetupLighting(data);
            int twoSided = 0;
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>()) { if (r.shadowCastingMode == ShadowCastingMode.On) { r.shadowCastingMode = ShadowCastingMode.TwoSided; twoSided++; } }
            Add("home_shadows_two_sided", "every shadow-casting house mesh casts two-sided shadows (thin walls / slabs do not leak light)", $"{twoSided} renderers", twoSided > 0);
            SetupPlayable(leaves);
            EditorSceneManager.SaveScene(scene, ScenePath);   // NEW path only: the earlier scenes are never saved
            report.scenePath = ScenePath;
            var bs = EditorBuildSettings.scenes.ToList();
            if (bs.All(s => s.path != ScenePath)) { bs.Add(new EditorBuildSettingsScene(ScenePath, true)); EditorBuildSettings.scenes = bs.ToArray(); }
            AssetDatabase.SaveAssets();
            Add("scene_saved", ScenePath, File.Exists(ScenePath) ? "exists" : "missing", File.Exists(ScenePath));

            // reopen the saved file and verify what is actually in it
            var re = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var all = re.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Component>(true)).Where(c => c != null).ToList();
            int Count<T>() where T : Component => all.Count(c => c is T);
            var p2 = UnityEngine.Object.FindFirstObjectByType<PlayableController>();
            Add("playable_components", "1 PlayableController, 1 HybridCamera, 1 ControlsHud, 3 DoorLeaf, 1 CharacterController, no old test drivers",
                $"{Count<PlayableController>()}, {Count<HybridCamera>()}, {Count<ControlsHud>()}, {Count<DoorLeaf>()}, {Count<CharacterController>()}, old drivers {Count<HomeWalkSelfTest>() + Count<HomeWalkController>()}",
                Count<PlayableController>() == 1 && Count<HybridCamera>() == 1 && Count<ControlsHud>() == 1 && Count<DoorLeaf>() == 3 && Count<CharacterController>() == 1 && Count<HomeWalkSelfTest>() == 0 && Count<HomeWalkController>() == 0);
            Add("references_wired", "camera <-> controller <-> HUD <-> doors", p2 != null && p2.cameraRig != null && p2.cameraRig.target == p2.transform && p2.cameraRig.controller == p2 && p2.doors.Length == 3 ? "wired" : "broken",
                p2 != null && p2.cameraRig != null && p2.cameraRig.target == p2.transform && p2.cameraRig.controller == p2 && p2.doors.Length == 3 && p2.bodyRenderers.All(b => b != null)
                && UnityEngine.Object.FindFirstObjectByType<ControlsHud>().controller == p2);
            int meshColliders = all.Count(c => c is MeshCollider);
            Add("colliders", $"{report.staticColliders} static MeshColliders (the balcony gate swaps its static collider for a convex one) + 2 door leaves", $"{meshColliders} MeshColliders", meshColliders == report.staticColliders + 2);
            report.passed = report.errors.Count == 0 && report.checks.All(c => c.pass);
            code = report.passed ? 0 : 2;
        }
        catch (Exception e) { report.errors.Add(e.ToString()); report.passed = false; }
        finally
        {
            File.WriteAllText(Path.Combine(ProjectRoot(), "FavelaHomeV10Report.json"), JsonUtility.ToJson(report, true));
            Debug.Log($"FAVELA_HOME_V10_REPORT passed={report.passed} checks={report.checks.Count(c => c.pass)}/{report.checks.Count} errors={report.errors.Count}");
        }
        EditorApplication.Exit(code);
    }

    public static void PlayTest()
    {
        EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        EditorApplication.EnterPlaymode();   // PlayableSelfTestV10Bootstrap takes over (-favelaPlayableV10SelfTest) and exits the editor
    }


    // ------------------------------------------------------------------ pipeline, textures, materials, model
    static void CheckPipeline()
    {
        var urp = GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
        var pkg = UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(UniversalRenderPipelineAsset).Assembly);
        report.urpVersion = pkg != null ? pkg.version : "unknown";
        Add("urp_assigned", "UniversalRenderPipelineAsset (from the earlier import test)", urp != null ? urp.name : "none", urp != null);
        Add("color_space_linear", "Linear", PlayerSettings.colorSpace.ToString(), PlayerSettings.colorSpace == ColorSpace.Linear);
    }

    static void ConfigureTextures(Data data)
    {
        int fixedCount = 0;
        var bad = new List<string>();
        foreach (var file in data.textures)
        {
            var path = $"{Root}/Textures/{file}";
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti == null) { bad.Add(file); continue; }
            bool atlas = file.Contains("Atlas");
            bool normal = file.EndsWith("_Normal.png"), mask = file.EndsWith("_Mask.png");
            bool ok = normal ? ti.textureType == TextureImporterType.NormalMap : mask ? !ti.sRGBTexture : ti.sRGBTexture;
            if (ok) continue;
            ti.maxTextureSize = 2048; ti.mipmapEnabled = true;
            ti.wrapMode = atlas ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            if (normal) { ti.textureType = TextureImporterType.NormalMap; ti.sRGBTexture = false; }
            else if (mask) { ti.textureType = TextureImporterType.Default; ti.sRGBTexture = false; ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = false; }
            else { ti.textureType = TextureImporterType.Default; ti.sRGBTexture = true; ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = atlas; }
            ti.SaveAndReimport();
            fixedCount++;
        }
        Add("texture_import_settings", $"{data.textures.Length} textures with correct types", $"{bad.Count} missing, {fixedCount} corrected", bad.Count == 0);
    }

    static Texture2D Tex(string f) => string.IsNullOrEmpty(f) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Textures/{f}");

    static Dictionary<string, Material> EnsureMaterials(Data data)
    {
        var lit = Shader.Find("Universal Render Pipeline/Lit");
        if (lit == null) throw new Exception("URP/Lit shader not found");
        var sync = KeywordSync();
        var result = new Dictionary<string, Material>();
        foreach (var s in data.materials)
        {
            var path = $"{Root}/Materials/{s.name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) { report.materialsReused++; result[s.name] = m; continue; }  // never overwrite existing project materials
            m = new Material(lit);
            AssetDatabase.CreateAsset(m, path);
            var col = Hex(s.colorHex); col.a = s.alpha;
            m.SetColor("_BaseColor", col);
            m.SetTexture("_BaseMap", Tex(s.baseMap));
            m.SetTextureScale("_BaseMap", new Vector2(s.tiling[0], s.tiling[1]));
            var nrm = Tex(s.normalMap); var mask = Tex(s.maskMap);
            m.SetTexture("_BumpMap", nrm); m.SetFloat("_BumpScale", 1f);
            m.SetTexture("_MetallicGlossMap", mask); m.SetTexture("_OcclusionMap", mask);
            m.SetFloat("_OcclusionStrength", 1f); m.SetFloat("_SmoothnessTextureChannel", 0f);
            m.SetFloat("_Smoothness", mask != null ? 1f : s.smoothness); m.SetFloat("_Metallic", mask != null ? 1f : s.metallic);
            Kw(m, "_NORMALMAP", nrm != null); Kw(m, "_METALLICSPECGLOSSMAP", mask != null); Kw(m, "_OCCLUSIONMAP", mask != null);
            bool transparent = s.surface == "transparent", cutout = s.surface == "cutout";
            m.SetFloat("_Surface", transparent ? 1f : 0f); m.SetFloat("_Blend", 0f);
            m.SetFloat("_AlphaClip", cutout ? 1f : 0f); m.SetFloat("_Cutoff", 0.5f);
            m.SetFloat("_ZWrite", transparent ? 0f : 1f);
            m.SetFloat("_SrcBlend", transparent ? (float)UnityEngine.Rendering.BlendMode.SrcAlpha : 1f);
            m.SetFloat("_DstBlend", transparent ? (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha : 0f);
            m.SetFloat("_SrcBlendAlpha", 1f);
            m.SetFloat("_DstBlendAlpha", transparent ? (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha : 0f);
            m.SetFloat("_ReceiveShadows", 1f);
            if (transparent) m.SetFloat("_BlendModePreserveSpecular", s.name == "M_Glass_Window" ? 1f : 0f);
            Kw(m, "_SURFACE_TYPE_TRANSPARENT", transparent); Kw(m, "_ALPHATEST_ON", cutout);
            m.SetOverrideTag("RenderType", transparent ? "Transparent" : cutout ? "TransparentCutout" : "Opaque");
            m.SetShaderPassEnabled("ShadowCaster", !transparent);
            sync?.Invoke(m);
            m.renderQueue = transparent ? (int)RenderQueue.Transparent : cutout ? (int)RenderQueue.AlphaTest : (int)RenderQueue.Geometry;
            EditorUtility.SetDirty(m);
            result[s.name] = m;
            report.materialsCreated++;
        }
        AssetDatabase.SaveAssets();
        var missingTex = data.materials.Where(s => !string.IsNullOrEmpty(s.baseMap) && result[s.name].GetTexture("_BaseMap") == null).Select(s => s.name).ToList();
        Add("materials", $"{data.materials.Length} URP/Lit materials (existing reused)", $"{report.materialsReused} reused, {report.materialsCreated} created, {missingTex.Count} without base map",
            result.Count == data.materials.Length && missingTex.Count == 0, string.Join(",", missingTex));
        return result;
    }

    static void Kw(Material m, string kw, bool on) { if (on) m.EnableKeyword(kw); else m.DisableKeyword(kw); }

    static Action<Material> KeywordSync()
    {
        var asms = AppDomain.CurrentDomain.GetAssemblies();
        var baseGui = asms.Select(a => a.GetType("UnityEditor.BaseShaderGUI")).FirstOrDefault(t => t != null);
        var litGui = asms.Select(a => a.GetType("UnityEditor.Rendering.Universal.ShaderGUI.LitGUI")).FirstOrDefault(t => t != null);
        if (baseGui == null || litGui == null) return null;
        var setKw = baseGui.GetMethod("SetMaterialKeywords", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(Material), typeof(Action<Material>), typeof(Action<Material>) }, null);
        var litKw = litGui.GetMethod("SetMaterialKeywords", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(Material) }, null);
        if (setKw == null || litKw == null) return null;
        var litAction = (Action<Material>)Delegate.CreateDelegate(typeof(Action<Material>), litKw);
        return m => setKw.Invoke(null, new object[] { m, litAction, null });
    }

    static void ImportModel(Data data, Dictionary<string, Material> mats)
    {
        var mi = AssetImporter.GetAtPath(FbxPath) as ModelImporter;
        if (mi == null) throw new Exception($"FBX not imported: {FbxPath}");
        mi.globalScale = 1f; mi.useFileScale = true;
        mi.importCameras = false; mi.importLights = false; mi.importAnimation = false;
        mi.animationType = ModelImporterAnimationType.None;
        mi.addCollider = false;
        mi.importNormals = ModelImporterNormals.Import; mi.importTangents = ModelImporterTangents.CalculateMikk;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
        foreach (var kv in mats) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
        Add("fbx_import_settings", "useFileScale=true, globalScale=1, bakeAxisConversion=false",
            $"useFileScale={mi.useFileScale}, globalScale={mi.globalScale}, fileScale={mi.fileScale}, bakeAxisConversion={mi.bakeAxisConversion}",
            mi.useFileScale && Mathf.Approximately(mi.globalScale, 1f));
    }

    // ------------------------------------------------------------------ axes, sizes, materials
    static void MapAxes(Dictionary<string, Transform> byName)
    {
        Vector3 C(string n) => byName[n].GetComponent<Renderer>().bounds.center;
        uOrigin = C("TEST_Origin"); ux = C("TEST_Axis_X") - uOrigin; uy = C("TEST_Axis_Y") - uOrigin; uz = C("TEST_Axis_Z") - uOrigin;
        report.axisMapping = $"Blender +X -> Unity {V(ux)}, +Y -> {V(uy)}, +Z -> {V(uz)}, origin -> {V(uOrigin)}";
        bool unit = Mathf.Abs(ux.magnitude - 1) < 1e-3f && Mathf.Abs(uy.magnitude - 1) < 1e-3f && Mathf.Abs(uz.magnitude - 1) < 1e-3f;
        bool ortho = Mathf.Abs(Vector3.Dot(ux, uy)) < 1e-3f && Mathf.Abs(Vector3.Dot(uy, uz)) < 1e-3f && Mathf.Abs(Vector3.Dot(ux, uz)) < 1e-3f;
        Add("axis_mapping", "1 m per axis, orthogonal, Blender +Z -> Unity +Y, origin at (0,0,0)", report.axisMapping,
            unit && ortho && Vector3.Distance(uz, Vector3.up) < 1e-3f && uOrigin.magnitude < 1e-3f);
    }

    static void VerifyObjects(GameObject root, Dictionary<string, Transform> byName, Data data)
    {
        var renderers = root.GetComponentsInChildren<MeshRenderer>(true);
        var expected = data.objects.ToDictionary(o => o.name, o => o.materials ?? new string[0]);
        var matProblems = new List<string>();
        foreach (var r in renderers)
        {
            var names = r.sharedMaterials.Select(m => m == null ? "null" : m.name).ToArray();
            if (!expected.TryGetValue(r.name, out var exp) || !exp.OrderBy(x => x).SequenceEqual(names.OrderBy(x => x)))
                matProblems.Add($"{r.name}: expected [{(exp == null ? "?" : string.Join(",", exp))}] got [{string.Join(",", names)}]");
        }
        Add("renderers_use_expected_materials", $"{data.objects.Length} renderers, same material names as Blender",
            $"{renderers.Length} renderers, {matProblems.Count} problems", matProblems.Count == 0 && renderers.Length == data.objects.Length, string.Join(" | ", matProblems.Take(8)));

        var fails = new List<string>();
        float worst = 0f;
        foreach (var o in data.objects)
        {
            if (!byName.TryGetValue(o.name, out var t) || t.GetComponent<Renderer>() == null) { fails.Add($"{o.name}: missing"); continue; }
            var b = t.GetComponent<Renderer>().bounds;
            var exp = Abs(ux) * o.dims[0] + Abs(uy) * o.dims[1] + Abs(uz) * o.dims[2];
            float err = Vector3.Distance(b.size, exp) + Vector3.Distance(b.center, U(o.center));
            worst = Mathf.Max(worst, err);
            if (err > 0.01f) fails.Add($"{o.name}: size {V(b.size)} vs {V(exp)}, centre {V(b.center)} vs {V(U(o.center))}");
        }
        Add("object_sizes_and_positions_match_blender", $"{data.objects.Length} objects within 0.01 m", $"{data.objects.Length - fails.Count} ok, worst error {worst:0.00000} m",
            fails.Count == 0, string.Join(" | ", fails.Take(6)));
    }

    // ------------------------------------------------------------------ colliders and doors
    static List<DoorLeaf> AddCollidersAndDoors(Dictionary<string, Transform> byName, Data data)
    {
        var leaves = new List<DoorLeaf>();
        var doorNotes = new List<string>();
        foreach (var o in data.objects)
        {
            var t = byName[o.name];
            if (o.role == "static")
            {
                var mc = t.gameObject.GetComponent<MeshCollider>();
                if (mc == null) mc = t.gameObject.AddComponent<MeshCollider>();
                mc.sharedMesh = t.GetComponent<MeshFilter>().sharedMesh;
                mc.convex = false;
                t.gameObject.isStatic = true;
                report.staticColliders++;
            }
            else if (o.role == "door")
            {
                if (o.door == null || o.door.hinge == null || o.door.hinge.Length != 3) throw new Exception($"{o.name}: door data missing");
                var mc = t.gameObject.GetComponent<MeshCollider>();
                if (mc == null) mc = t.gameObject.AddComponent<MeshCollider>();
                mc.sharedMesh = t.GetComponent<MeshFilter>().sharedMesh;
                mc.convex = true;  // required for a moving collider; a leaf is a simple bevelled box
                var rb = t.gameObject.GetComponent<Rigidbody>();
                if (rb == null) rb = t.gameObject.AddComponent<Rigidbody>();
                rb.isKinematic = true; rb.useGravity = false;
                var leaf = t.gameObject.AddComponent<DoorLeaf>();
                // pivot must be the hinge, and the opening sign is the one that swings the leaf INTO the house
                float hingeErr = Vector3.Distance(t.position, U(o.door.hinge));
                Vector3 hinge = t.position, centre = t.GetComponent<Renderer>().bounds.center, swing = D(o.door.swing);
                float plus = Vector3.Dot(hinge + Quaternion.AngleAxis(90f, Vector3.up) * (centre - hinge) - centre, swing);
                float minus = Vector3.Dot(hinge + Quaternion.AngleAxis(-90f, Vector3.up) * (centre - hinge) - centre, swing);
                leaf.openAngle = plus > minus ? 90f : -90f;
                bool good = hingeErr < 0.01f && Mathf.Max(plus, minus) > 0.2f;
                doorNotes.Add($"{o.name}: pivot error {hingeErr:0.0000} m, openAngle {leaf.openAngle}");
                Add($"door_{o.name}", "pivot at hinge (<1 cm), swings inward, separate convex collider + kinematic rigidbody", doorNotes.Last(), good);
                leaves.Add(leaf);
                report.doorLeaves++;
            }
            else report.visualOnly++;
        }
        int expStatic = data.objects.Count(o => o.role == "static");
        int expDoors = data.objects.Count(o => o.role == "door");
        Add("static_colliders", $"{expStatic} static MeshColliders (walls, floors, stair, terrain); {report.visualOnly} visual-only objects without collider",
            $"{report.staticColliders} static, {report.doorLeaves} moving door leaves", report.staticColliders == expStatic && report.doorLeaves == expDoors && expDoors == 2);
        return leaves;
    }

    // ------------------------------------------------------------------ lighting, player, camera, self test
    static void SetupLighting(Data data)
    {
        var sunGo = new GameObject("SUN_Warm");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional; sun.useColorTemperature = true; sun.colorTemperature = data.sunTempK;
        sun.color = Color.white; sun.intensity = data.sunIntensity; sun.shadows = LightShadows.Soft;
        // v10: the saw-tooth light line at the wall/ceiling junctions (user report on v8) came from the shadow-map resolution
        // (one 60 m cascade); fixed in Assets/Favela/Settings/FavelaURP.asset (4 cascades). Bias stays at the pipeline defaults.
        sunGo.transform.rotation = Quaternion.LookRotation(D(data.sunDir), Vector3.up);
        RenderSettings.sun = sun; RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        Color S(string h) => (Hex(h).linear * data.ambientScale).gamma;
        RenderSettings.ambientSkyColor = S(data.ambientSky); RenderSettings.ambientEquatorColor = S(data.ambientEquator); RenderSettings.ambientGroundColor = S(data.ambientGround);
        RenderSettings.fog = data.fogDensity > 0f; RenderSettings.fogMode = FogMode.Exponential;
        RenderSettings.fogDensity = data.fogDensity; RenderSettings.fogColor = Hex(data.fogColor);
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(Root + "/Settings/FavelaPostFX.asset");
        if (profile != null)
        {
            var vol = new GameObject("PostFX_Global").AddComponent<Volume>();
            vol.isGlobal = true; vol.sharedProfile = profile;
        }
        else report.warnings.Add("FavelaPostFX.asset not found: no tonemapping volume in the scene");
    }

    // ------------------------------------------------------------------ balcony gate -> real door (same as the v5 playable scene)
    static DoorLeaf MakeBalconyDoor(List<DoorLeaf> doors)
    {
        var gate = GameObject.Find("BLD_Residential_001_Gate_Balcony");
        if (gate == null) throw new Exception("BLD_Residential_001_Gate_Balcony not found");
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
        const float angle = 70f;   // the balcony is only 0.9 m deep and the railing stands 0.99 m from the wall
        Vector3 gh = gate.transform.position, gc = leaf.Center();
        float plus = Vector3.Dot(gh + Quaternion.AngleAxis(angle, Vector3.up) * (gc - gh) - gc, inward);
        float minus = Vector3.Dot(gh + Quaternion.AngleAxis(-angle, Vector3.up) * (gc - gh) - gc, inward);
        leaf.openAngle = plus > minus ? angle : -angle;
        var expectedHinge = new Vector3(-5.42f, 3.12f, -3.71f);   // Blender (5.42, 3.71, 3.12) with the measured axis mapping (front facade did not move in v6)
        float err = Vector3.Distance(gh, expectedHinge);
        Add("balcony_gate_is_a_door", "pivot at the hinge (<2 cm), convex collider + kinematic rigidbody, swings into the house", $"pivot error {err:0.0000} m, openAngle {leaf.openAngle}", err < 0.02f && Mathf.Max(plus, minus) > 0.2f);
        return leaf;
    }

    // ------------------------------------------------------------------ player, camera, HUD (same components as the v5 playable scene)
    static void SetupPlayable(List<DoorLeaf> leaves)
    {
        var go = new GameObject("Player");
        go.transform.position = B(3.46f, 2.6f, 0.03f);
        var cc = go.AddComponent<CharacterController>();
        cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0f, 0.9f, 0f);
        cc.stepOffset = 0.3f; cc.slopeLimit = 50f; cc.skinWidth = 0.02f; cc.minMoveDistance = 0f;
        var body = GameObject.CreatePrimitive(PrimitiveType.Capsule);   // placeholder character
        UnityEngine.Object.DestroyImmediate(body.GetComponent<Collider>());
        body.name = "PlayerBody"; body.transform.SetParent(go.transform, false);
        body.transform.localPosition = new Vector3(0f, 0.9f, 0f); body.transform.localScale = new Vector3(0.6f, 0.9f, 0.6f);
        var red = AssetDatabase.LoadAssetAtPath<Material>(Root + "/Materials/M_Plastic_Red.mat");
        if (red != null) body.GetComponent<MeshRenderer>().sharedMaterial = red; else report.warnings.Add("M_Plastic_Red not found");
        var marker = GameObject.CreatePrimitive(PrimitiveType.Cube);    // small "face" block: shows the facing direction
        UnityEngine.Object.DestroyImmediate(marker.GetComponent<Collider>());
        marker.name = "PlayerFacingMarker"; marker.transform.SetParent(go.transform, false);
        marker.transform.localPosition = new Vector3(0f, 1.55f, 0.27f); marker.transform.localScale = new Vector3(0.2f, 0.14f, 0.12f);
        var offWhite = AssetDatabase.LoadAssetAtPath<Material>(Root + "/Materials/M_Plastic_OffWhite.mat");
        if (offWhite != null) marker.GetComponent<MeshRenderer>().sharedMaterial = offWhite;

        var pc = go.AddComponent<PlayableController>();
        pc.doors = leaves.ToArray();
        pc.bodyRenderers = new Renderer[] { body.GetComponent<MeshRenderer>(), marker.GetComponent<MeshRenderer>() };

        var camGo = new GameObject("Main Camera") { tag = "MainCamera" };
        var camera = camGo.AddComponent<Camera>();
        camera.fieldOfView = 62f; camera.nearClipPlane = 0.05f; camera.farClipPlane = 200f;
        camera.clearFlags = CameraClearFlags.SolidColor; camera.backgroundColor = new Color(0.43f, 0.56f, 0.72f);
        camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        var rig = camGo.AddComponent<HybridCameraV2>();   // adaptive camera (docs/UNITY_CAMERA_V2.md)
        rig.target = go.transform; rig.controller = pc;
        Vector3 fwd = D(new[] { 0f, 1f, 0f });   // toward the front door
        rig.yaw = Mathf.Atan2(fwd.x, fwd.z) * Mathf.Rad2Deg;
        pc.cameraRig = rig;
        var hud = new GameObject("ControlsHud").AddComponent<ControlsHud>();
        hud.controller = pc;
    }
}
