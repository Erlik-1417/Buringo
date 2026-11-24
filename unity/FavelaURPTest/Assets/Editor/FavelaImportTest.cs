// Favela Blender -> Unity URP import test (Editor-only, batch-mode friendly).
//
// Run:
//   Unity.exe -batchmode -projectPath <this project> -executeMethod FavelaImportTest.Run -logFile <log>
//
// Inputs (copied from the Blender side by the pipeline):
//   Assets/Favela/Models/<fbx named in the data file>  (Favela_Stage1_Block.fbx or Favela_HeroSlice.fbx)
//   Assets/Favela/Textures/T_*.png
//   Assets/Favela/Data/favela_unity_data.json   (materials, expected sizes, markers, sun/ambient/fog, cameras)
// Outputs:
//   Assets/Favela/Settings/*  (URP asset, renderer, volume profile)
//   Assets/Favela/Materials/M_*.mat
//   Assets/Favela/Scenes/FavelaURPTest.unity
//   <project>/FavelaImportReport.json, <project>/Screenshots/*.png
// Exit code 0 only if every check passed.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class FavelaImportTest
{
    const string Root = "Assets/Favela";
    static string FbxPath;  // Assets/Favela/Models/<data.fbx>, set from the exported data
    const string DataPath = Root + "/Data/favela_unity_data.json";
    const string ScenePath = Root + "/Scenes/FavelaURPTest.unity";
    const float SizeTolerance = 0.01f;

    // ------------------------------------------------------------------ data model (matches export_unity_test.py)
    [Serializable] class MatSpec { public string name, surface, baseMap, normalMap, maskMap, colorHex; public float[] tiling; public float smoothness, metallic, alpha; }
    [Serializable] class ObjSpec { public string name; public float[] dims, center; public bool collider; public int polygons; public string[] materials; }
    [Serializable] class Marker { public string name; public float[] loc; }
    [Serializable] class CamSpec { public string name; public float[] loc, forward, up; public float lens, sensor; }
    [Serializable] class CapsuleSpec { public float[] @base; public float height, radius; }
    [Serializable]
    class Data
    {
        public string fbx, source_blend, scope;
        public MatSpec[] materials; public ObjSpec[] objects; public Marker[] markers; public CapsuleSpec capsule;
        public float[] sunDir; public float sunTempK, sunIntensity, ambientScale, fogDensity;
        public string ambientSky, ambientEquator, ambientGround, fogColor;
        public CamSpec[] cameras; public string[] textures;
    }

    [Serializable] public class Check { public string name, expected, actual, note; public bool pass; }
    [Serializable]
    public class Report
    {
        public string timestamp, unityVersion, urpVersion, graphicsDevice, graphicsApi, colorSpace, renderPipeline;
        public string sourceBlend, exportScope, fbx, axisMapping, scenePath;
        public bool keywordSyncViaURPEditor;
        public int texturesConfigured, materialsCreated, meshRenderers, collidersAdded;
        public List<Check> checks = new List<Check>();
        public List<string> screenshots = new List<string>();
        public List<string> rendererMaterials = new List<string>();
        public List<string> errors = new List<string>();
        public List<string> warnings = new List<string>();
        public bool passed;
    }

    static Report report;
    static Vector3 uOrigin, ux, uy, uz;

    // ------------------------------------------------------------------ entry point
    public static void Run()
    {
        report = new Report { timestamp = DateTime.Now.ToString("s"), unityVersion = Application.unityVersion };
        int code = 1;
        try
        {
            var data = JsonUtility.FromJson<Data>(File.ReadAllText(DataPath));
            report.sourceBlend = data.source_blend;
            report.exportScope = data.scope;
            report.fbx = data.fbx;
            FbxPath = $"{Root}/Models/{data.fbx}";
            EnsureFolders();
            SetupRenderPipeline();
            ConfigureTextures(data);
            var mats = CreateMaterials(data);
            ImportModel(data, mats);
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath));
            root.name = Path.GetFileNameWithoutExtension(data.fbx);
            var byName = root.GetComponentsInChildren<Transform>(true).GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First());
            VerifyMaterials(root, data);
            ComputeAxisMapping(byName, data);
            VerifySizes(byName, data);
            AddColliders(byName, data);
            PhysicsChecks(data);
            SetupLighting(data);
            var cams = SetupCameras(data);
            HideTestMarkers(byName);
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            report.scenePath = ScenePath;
            Screenshots(cams);
            AssetDatabase.SaveAssets();
            report.checks.Add(new Check { name = "scene_saved", expected = ScenePath, actual = File.Exists(ScenePath) ? "exists" : "missing", pass = File.Exists(ScenePath) });
            report.passed = report.errors.Count == 0 && report.checks.All(c => c.pass);
            code = report.passed ? 0 : 2;
        }
        catch (Exception e)
        {
            report.errors.Add(e.ToString());
            report.passed = false;
        }
        finally
        {
            var path = Path.Combine(ProjectRoot(), "FavelaImportReport.json");
            File.WriteAllText(path, JsonUtility.ToJson(report, true));
            Debug.Log($"FAVELA_IMPORT_REPORT {path} passed={report.passed} checks={report.checks.Count(c => c.pass)}/{report.checks.Count} errors={report.errors.Count}");
        }
        EditorApplication.Exit(code);
    }

    static string ProjectRoot() => Directory.GetParent(Application.dataPath).FullName;

    // Separate run: reopen the saved scene from disk and count what is actually in it.
    public static void VerifyScene()
    {
        int code = 1;
        string result;
        try
        {
            var data = JsonUtility.FromJson<Data>(File.ReadAllText(DataPath));
            int expRenderers = data.objects.Length, expColliders = data.objects.Count(o => o.collider), expCams = data.cameras.Length;
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var all = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Transform>(true)).ToList();
            int renderers = all.Count(t => t.GetComponent<MeshRenderer>() != null);
            int colliders = all.Count(t => t.GetComponent<MeshCollider>() != null && t.GetComponent<MeshCollider>().sharedMesh != null);
            int lights = all.Count(t => t.GetComponent<Light>() != null);
            int cams = all.Count(t => t.GetComponent<Camera>() != null);
            int volumes = all.Count(t => t.GetComponent<Volume>() != null);
            int missingMats = all.Select(t => t.GetComponent<MeshRenderer>()).Where(r => r != null)
                                 .SelectMany(r => r.sharedMaterials).Count(m => m == null);
            bool ok = scene.IsValid() && renderers == expRenderers && colliders == expColliders && lights == 1 && cams == expCams
                      && volumes == 1 && missingMats == 0 && GraphicsSettings.defaultRenderPipeline is UniversalRenderPipelineAsset;
            result = $"{{\"scene\":\"{ScenePath}\",\"scope\":\"{data.scope}\",\"valid\":{scene.IsValid().ToString().ToLower()},\"renderers\":{renderers},\"expectedRenderers\":{expRenderers},\"meshColliders\":{colliders},\"expectedColliders\":{expColliders},\"lights\":{lights},\"cameras\":{cams},\"volumes\":{volumes},\"missingMaterials\":{missingMats},\"fog\":{RenderSettings.fog.ToString().ToLower()},\"ambientMode\":\"{RenderSettings.ambientMode}\",\"pass\":{ok.ToString().ToLower()}}}";
            code = ok ? 0 : 2;
        }
        catch (Exception e) { result = $"{{\"error\":\"{e.Message.Replace("\"", "'")}\",\"pass\":false}}"; }
        File.WriteAllText(Path.Combine(ProjectRoot(), "FavelaSceneReopen.json"), result);
        Debug.Log("FAVELA_SCENE_REOPEN " + result);
        EditorApplication.Exit(code);
    }

    static void EnsureFolders()
    {
        foreach (var f in new[] { "Settings", "Materials", "Scenes" })
            if (!AssetDatabase.IsValidFolder($"{Root}/{f}")) AssetDatabase.CreateFolder(Root, f);
        Directory.CreateDirectory(Path.Combine(ProjectRoot(), "Screenshots"));
    }

    static void Add(string name, string expected, string actual, bool pass, string note = "")
        => report.checks.Add(new Check { name = name, expected = expected, actual = actual, pass = pass, note = note });

    // ------------------------------------------------------------------ URP setup
    static void SetupRenderPipeline()
    {
        PlayerSettings.colorSpace = ColorSpace.Linear;
        GraphicsSettings.lightsUseLinearIntensity = true;
        GraphicsSettings.lightsUseColorTemperature = true;

        const string rdPath = Root + "/Settings/FavelaURP_Renderer.asset";
        const string assetPath = Root + "/Settings/FavelaURP.asset";
        var rd = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(rdPath);
        if (rd == null)
        {
            rd = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(rd, rdPath);
            var so = new SerializedObject(rd);
            var pp = so.FindProperty("postProcessData");
            if (pp != null && pp.objectReferenceValue == null)
            {
                var ppd = AssetDatabase.LoadAssetAtPath<UnityEngine.Object>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
                if (ppd != null) { pp.objectReferenceValue = ppd; so.ApplyModifiedPropertiesWithoutUndo(); }
                else report.warnings.Add("PostProcessData.asset not found; post-processing may be unavailable");
            }
        }
        var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(assetPath);
        if (asset == null)
        {
            asset = UniversalRenderPipelineAsset.Create(rd);
            AssetDatabase.CreateAsset(asset, assetPath);
        }
        asset.shadowDistance = 60f;
        EditorUtility.SetDirty(asset);
        GraphicsSettings.defaultRenderPipeline = asset;
        int current = QualitySettings.GetQualityLevel();
        for (int i = 0; i < QualitySettings.names.Length; i++)
        {
            QualitySettings.SetQualityLevel(i, false);
            QualitySettings.renderPipeline = asset;
        }
        QualitySettings.SetQualityLevel(current, false);
        AssetDatabase.SaveAssets();

        report.colorSpace = PlayerSettings.colorSpace.ToString();
        report.renderPipeline = GraphicsSettings.defaultRenderPipeline != null ? GraphicsSettings.defaultRenderPipeline.GetType().Name : "none";
        report.graphicsDevice = SystemInfo.graphicsDeviceName;
        report.graphicsApi = SystemInfo.graphicsDeviceType.ToString();
        var pkg = UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(UniversalRenderPipelineAsset).Assembly);
        report.urpVersion = pkg != null ? pkg.version : "unknown";
        Add("urp_assigned", "UniversalRenderPipelineAsset", report.renderPipeline, report.renderPipeline == "UniversalRenderPipelineAsset");
        Add("color_space", "Linear", report.colorSpace, PlayerSettings.colorSpace == ColorSpace.Linear);
        Add("urp_lit_shader", "found", Shader.Find("Universal Render Pipeline/Lit") != null ? "found" : "missing", Shader.Find("Universal Render Pipeline/Lit") != null);
    }

    // ------------------------------------------------------------------ textures
    static void ConfigureTextures(Data data)
    {
        int n = 0;
        foreach (var file in data.textures)
        {
            var path = $"{Root}/Textures/{file}";
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti == null) { report.errors.Add($"texture not imported: {path}"); continue; }
            bool atlas = file.Contains("Atlas");
            ti.maxTextureSize = 2048;
            ti.mipmapEnabled = true;
            ti.wrapMode = atlas ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            if (file.EndsWith("_Normal.png")) { ti.textureType = TextureImporterType.NormalMap; ti.sRGBTexture = false; }
            else if (file.EndsWith("_Mask.png")) { ti.textureType = TextureImporterType.Default; ti.sRGBTexture = false; ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = false; }
            else { ti.textureType = TextureImporterType.Default; ti.sRGBTexture = true; ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = atlas; }
            ti.SaveAndReimport();
            n++;
        }
        report.texturesConfigured = n;
        // verify importer state after reimport
        var bad = new List<string>();
        foreach (var file in data.textures)
        {
            var ti = AssetImporter.GetAtPath($"{Root}/Textures/{file}") as TextureImporter;
            if (ti == null) continue;
            bool ok = file.EndsWith("_Normal.png") ? ti.textureType == TextureImporterType.NormalMap
                    : file.EndsWith("_Mask.png") ? !ti.sRGBTexture : ti.sRGBTexture;
            if (!ok) bad.Add(file);
        }
        Add("texture_import_settings", $"{data.textures.Length} configured (normal=NormalMap, mask=linear, color=sRGB)",
            $"{n} configured, {bad.Count} wrong", bad.Count == 0 && n == data.textures.Length, string.Join(",", bad));
    }

    // ------------------------------------------------------------------ materials
    static Texture2D Tex(string file) => string.IsNullOrEmpty(file) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Textures/{file}");

    static Dictionary<string, Material> CreateMaterials(Data data)
    {
        var lit = Shader.Find("Universal Render Pipeline/Lit");
        if (lit == null) throw new Exception("Universal Render Pipeline/Lit shader not found");
        var result = new Dictionary<string, Material>();
        var sync = KeywordSync();
        report.keywordSyncViaURPEditor = sync != null;
        foreach (var s in data.materials)
        {
            var path = $"{Root}/Materials/{s.name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(lit); AssetDatabase.CreateAsset(m, path); }
            m.shader = lit;
            ColorUtility.TryParseHtmlString(s.colorHex, out var col);
            col.a = s.alpha;
            m.SetColor("_BaseColor", col);
            var baseMap = Tex(s.baseMap);
            m.SetTexture("_BaseMap", baseMap);
            m.SetTextureScale("_BaseMap", new Vector2(s.tiling[0], s.tiling[1]));
            var nrm = Tex(s.normalMap);
            m.SetTexture("_BumpMap", nrm);
            m.SetFloat("_BumpScale", 1f);
            var mask = Tex(s.maskMap);
            m.SetTexture("_MetallicGlossMap", mask);
            m.SetTexture("_OcclusionMap", mask);
            m.SetFloat("_OcclusionStrength", 1f);
            m.SetFloat("_SmoothnessTextureChannel", 0f);
            m.SetFloat("_Smoothness", mask != null ? 1f : s.smoothness);
            m.SetFloat("_Metallic", mask != null ? 1f : s.metallic);
            SetKeyword(m, "_NORMALMAP", nrm != null);
            SetKeyword(m, "_METALLICSPECGLOSSMAP", mask != null);
            SetKeyword(m, "_OCCLUSIONMAP", mask != null);
            bool transparent = s.surface == "transparent", cutout = s.surface == "cutout";
            m.SetFloat("_Surface", transparent ? 1f : 0f);
            m.SetFloat("_Blend", 0f);
            m.SetFloat("_AlphaClip", cutout ? 1f : 0f);
            m.SetFloat("_Cutoff", 0.5f);
            m.SetFloat("_ZWrite", transparent ? 0f : 1f);
            m.SetFloat("_SrcBlend", transparent ? (float)BlendMode.SrcAlpha : (float)BlendMode.One);
            m.SetFloat("_DstBlend", transparent ? (float)BlendMode.OneMinusSrcAlpha : (float)BlendMode.Zero);
            m.SetFloat("_SrcBlendAlpha", transparent ? (float)BlendMode.One : (float)BlendMode.One);
            m.SetFloat("_DstBlendAlpha", transparent ? (float)BlendMode.OneMinusSrcAlpha : (float)BlendMode.Zero);
            m.SetFloat("_ReceiveShadows", 1f);
            // URP keeps specular on fully transparent pixels by default ("Preserve Specular Lighting"), which made the
            // invisible part of every decal quad show as a faint lighter square. Keep it only for glass.
            if (transparent) m.SetFloat("_BlendModePreserveSpecular", s.name == "M_Glass_Window" ? 1f : 0f);
            SetKeyword(m, "_SURFACE_TYPE_TRANSPARENT", transparent);
            SetKeyword(m, "_ALPHATEST_ON", cutout);
            m.SetOverrideTag("RenderType", transparent ? "Transparent" : cutout ? "TransparentCutout" : "Opaque");
            m.renderQueue = transparent ? (int)RenderQueue.Transparent : cutout ? (int)RenderQueue.AlphaTest : (int)RenderQueue.Geometry;
            m.SetShaderPassEnabled("ShadowCaster", !transparent);
            sync?.Invoke(m);
            m.renderQueue = transparent ? (int)RenderQueue.Transparent : cutout ? (int)RenderQueue.AlphaTest : (int)RenderQueue.Geometry;
            EditorUtility.SetDirty(m);
            result[s.name] = m;
        }
        AssetDatabase.SaveAssets();
        report.materialsCreated = result.Count;
        var missingTex = data.materials.Where(s => !string.IsNullOrEmpty(s.baseMap) && result[s.name].GetTexture("_BaseMap") == null).Select(s => s.name).ToList();
        Add("materials_created", $"{data.materials.Length} URP/Lit", $"{result.Count}, base maps missing: {missingTex.Count}",
            result.Count == data.materials.Length && missingTex.Count == 0, string.Join(",", missingTex));
        return result;
    }

    static void SetKeyword(Material m, string kw, bool on) { if (on) m.EnableKeyword(kw); else m.DisableKeyword(kw); }

    // Use URP's own editor keyword setup when available (keeps keywords consistent with the inspector).
    static Action<Material> KeywordSync()
    {
        var asms = AppDomain.CurrentDomain.GetAssemblies();
        var baseGui = asms.Select(a => a.GetType("UnityEditor.BaseShaderGUI")).FirstOrDefault(t => t != null);
        var litGui = asms.Select(a => a.GetType("UnityEditor.Rendering.Universal.ShaderGUI.LitGUI")).FirstOrDefault(t => t != null);
        if (baseGui == null || litGui == null) { report.warnings.Add("URP BaseShaderGUI/LitGUI not found; manual keywords only"); return null; }
        var setKw = baseGui.GetMethod("SetMaterialKeywords", BindingFlags.Public | BindingFlags.Static, null,
            new[] { typeof(Material), typeof(Action<Material>), typeof(Action<Material>) }, null);
        var litKw = litGui.GetMethod("SetMaterialKeywords", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(Material) }, null);
        if (setKw == null || litKw == null) { report.warnings.Add("SetMaterialKeywords signature not found; manual keywords only"); return null; }
        var litAction = (Action<Material>)Delegate.CreateDelegate(typeof(Action<Material>), litKw);
        return m => setKw.Invoke(null, new object[] { m, litAction, null });
    }

    // ------------------------------------------------------------------ model import
    static void ImportModel(Data data, Dictionary<string, Material> mats)
    {
        var mi = AssetImporter.GetAtPath(FbxPath) as ModelImporter;
        if (mi == null) throw new Exception($"FBX not imported: {FbxPath}");
        mi.globalScale = 1f;
        mi.useFileScale = true;
        mi.importCameras = false;
        mi.importLights = false;
        mi.importAnimation = false;
        mi.animationType = ModelImporterAnimationType.None;
        mi.addCollider = false;
        mi.importNormals = ModelImporterNormals.Import;
        mi.importTangents = ModelImporterTangents.CalculateMikk;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
        foreach (var kv in mats)
            mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
        Add("fbx_import_settings", "useFileScale=true, globalScale=1, bakeAxisConversion=false",
            $"useFileScale={mi.useFileScale}, globalScale={mi.globalScale}, fileScale={mi.fileScale}, bakeAxisConversion={mi.bakeAxisConversion}",
            mi.useFileScale && Mathf.Approximately(mi.globalScale, 1f));
    }

    static void VerifyMaterials(GameObject root, Data data)
    {
        var renderers = root.GetComponentsInChildren<MeshRenderer>(true);
        report.meshRenderers = renderers.Length;
        var expected = data.objects.ToDictionary(o => o.name, o => o.materials ?? new string[0]);
        var wrong = new List<string>();
        foreach (var r in renderers)
        {
            var names = r.sharedMaterials.Select(m => m == null ? "null" : m.name).ToArray();
            report.rendererMaterials.Add($"{r.name}: {string.Join(", ", names)}");
            foreach (var m in r.sharedMaterials)
                if (m == null || !AssetDatabase.GetAssetPath(m).StartsWith(Root + "/Materials/") || m.shader.name != "Universal Render Pipeline/Lit")
                    wrong.Add($"{r.name}:{(m == null ? "null" : m.name)} not a Favela URP/Lit asset");
            // the material NAMES must match what the object used in Blender (not just 'some Favela material')
            if (!expected.TryGetValue(r.name, out var exp) || !exp.OrderBy(x => x).SequenceEqual(names.OrderBy(x => x)))
                wrong.Add($"{r.name}: expected [{(exp == null ? "?" : string.Join(",", exp))}] got [{string.Join(",", names)}]");
        }
        Add("renderers_use_expected_blender_materials", $"{data.objects.Length} renderers, same material names as Blender, URP/Lit assets",
            $"{renderers.Length} renderers, {wrong.Count} problems", wrong.Count == 0 && renderers.Length == data.objects.Length, string.Join(" | ", wrong.Take(10)));
    }

    // ------------------------------------------------------------------ axes and scale
    static Vector3 CenterOf(Dictionary<string, Transform> byName, string name)
    {
        if (!byName.TryGetValue(name, out var t)) throw new Exception($"object {name} missing in imported model");
        return t.GetComponent<Renderer>().bounds.center;
    }

    static Vector3 U(float[] b) => uOrigin + ux * b[0] + uy * b[1] + uz * b[2];
    static Vector3 D(float[] b) => (ux * b[0] + uy * b[1] + uz * b[2]).normalized;
    static string V(Vector3 v) => $"({v.x:0.###}, {v.y:0.###}, {v.z:0.###})";

    static void ComputeAxisMapping(Dictionary<string, Transform> byName, Data data)
    {
        uOrigin = CenterOf(byName, "TEST_Origin");
        ux = CenterOf(byName, "TEST_Axis_X") - uOrigin;
        uy = CenterOf(byName, "TEST_Axis_Y") - uOrigin;
        uz = CenterOf(byName, "TEST_Axis_Z") - uOrigin;
        report.axisMapping = $"Blender +X -> Unity {V(ux)}, Blender +Y -> Unity {V(uy)}, Blender +Z -> Unity {V(uz)}, Blender origin -> Unity {V(uOrigin)}";
        bool unit = Mathf.Abs(ux.magnitude - 1) < 1e-3f && Mathf.Abs(uy.magnitude - 1) < 1e-3f && Mathf.Abs(uz.magnitude - 1) < 1e-3f;
        bool ortho = Mathf.Abs(Vector3.Dot(ux, uy)) < 1e-3f && Mathf.Abs(Vector3.Dot(uy, uz)) < 1e-3f && Mathf.Abs(Vector3.Dot(ux, uz)) < 1e-3f;
        Add("axis_markers_1m_apart", "1.000 m each, orthogonal", $"|X|={ux.magnitude:0.0000} |Y|={uy.magnitude:0.0000} |Z|={uz.magnitude:0.0000}, orthogonal={ortho}", unit && ortho);
        Add("blender_up_is_unity_up", "Blender +Z -> Unity +Y (0,1,0)", V(uz), Vector3.Distance(uz, Vector3.up) < 1e-3f);
        Add("blender_origin_at_unity_origin", "(0,0,0)", V(uOrigin), uOrigin.magnitude < 1e-3f);
    }

    static void VerifySizes(Dictionary<string, Transform> byName, Data data)
    {
        var fails = new List<string>();
        float worst = 0f;
        foreach (var o in data.objects)
        {
            if (!byName.TryGetValue(o.name, out var t) || t.GetComponent<Renderer>() == null) { fails.Add($"{o.name}: missing"); continue; }
            var size = t.GetComponent<Renderer>().bounds.size;
            var exp = Abs(ux) * o.dims[0] + Abs(uy) * o.dims[1] + Abs(uz) * o.dims[2];
            var err = Vector3.Distance(size, exp);
            worst = Mathf.Max(worst, err);
            if (err > SizeTolerance) fails.Add($"{o.name}: expected {V(exp)} got {V(size)}");
            var c = t.GetComponent<Renderer>().bounds.center;
            var cexp = U(o.center);
            if (Vector3.Distance(c, cexp) > SizeTolerance) fails.Add($"{o.name}: center expected {V(cexp)} got {V(c)}");
        }
        Add("all_object_sizes_and_positions_match_blender", $"{data.objects.Length} objects within {SizeTolerance} m",
            $"{data.objects.Length - fails.Count} ok, worst error {worst:0.00000} m", fails.Count == 0, string.Join(" | ", fails.Take(10)));
        var cube = byName["TEST_RefCube_1m"].GetComponent<Renderer>().bounds.size;
        Add("reference_cube_1m", "(1, 1, 1)", V(cube), (cube - Vector3.one).magnitude < 1e-3f);
        var cap = byName["TEST_PlayerCapsule_1_8m"].GetComponent<Renderer>().bounds.size;
        Add("player_capsule_height", "1.800 m", $"{cap.y:0.0000} m", Mathf.Abs(cap.y - 1.8f) < 1e-3f);
    }

    static Vector3 Abs(Vector3 v) => new Vector3(Mathf.Abs(v.x), Mathf.Abs(v.y), Mathf.Abs(v.z));

    // ------------------------------------------------------------------ colliders and physics
    static void AddColliders(Dictionary<string, Transform> byName, Data data)
    {
        int n = 0;
        foreach (var o in data.objects.Where(o => o.collider))
        {
            var t = byName[o.name];
            var mf = t.GetComponent<MeshFilter>();
            var mc = t.gameObject.GetComponent<MeshCollider>();
            if (mc == null) mc = t.gameObject.AddComponent<MeshCollider>();  // Unity fake-null: no '??'
            mc.sharedMesh = mf.sharedMesh;
            mc.convex = false;
            t.gameObject.isStatic = true;
            n++;
        }
        report.collidersAdded = n;
        int expected = data.objects.Count(o => o.collider);
        Add("mesh_colliders", $"{expected} static MeshColliders (decals, glass, sash, interior cards, fabric, signs, probes excluded)", n.ToString(), n == expected);
        Physics.SyncTransforms();
    }

    static void PhysicsChecks(Data data)
    {
        var cb = data.capsule.@base;
        float r = data.capsule.radius, h = data.capsule.height, step = 0.25f;
        // ground under the capsule
        var from = U(new[] { cb[0], 2.2f, 3.0f });
        bool hitGround = Physics.Raycast(from, -Vector3.up, out var g, 10f);
        Add("ground_raycast_alley", "hits TERRAIN_Stage1_Pavement_Worn at height 0.03",
            hitGround ? $"{g.collider.name} at height {g.point.y:0.000}" : "no hit",
            hitGround && g.collider.name == "TERRAIN_Stage1_Pavement_Worn" && Mathf.Abs(g.point.y - 0.03f) < 0.01f);
        // clear alley width at knee height (Blender y 1.6 .. 3.6 = 2.0 m)
        var mid = U(new[] { cb[0], cb[1], 0.6f });
        var plusY = D(new[] { 0f, 1f, 0f });
        bool a = Physics.Raycast(mid, plusY, out var ha, 5f), b = Physics.Raycast(mid, -plusY, out var hb, 5f);
        float width = (a ? ha.distance : float.PositiveInfinity) + (b ? hb.distance : float.PositiveInfinity);
        Add("alley_clear_width", "2.00 m (retaining wall to hero facade)",
            $"{width:0.000} m ({(a ? ha.collider.name : "none")} / {(b ? hb.collider.name : "none")})", Mathf.Abs(width - 2.0f) < 0.02f);
        // player capsule (r 0.3, h 1.8) with a 0.25 m step offset fits at the spawn point
        var p0 = U(new[] { cb[0], cb[1], cb[2] + step + r });
        var p1 = U(new[] { cb[0], cb[1], cb[2] + h - r });
        bool blockedSpawn = Physics.CheckCapsule(p0, p1, r);
        Add("player_capsule_fits_in_alley", "no overlap", blockedSpawn ? "overlap" : "clear", !blockedSpawn);
        // sweep along the alley (Blender x 1.0 -> 12.2 at y 2.5)
        var s0 = U(new[] { 1.0f, 2.5f, cb[2] + step + r });
        var s1 = U(new[] { 1.0f, 2.5f, cb[2] + h - r });
        var dirX = D(new[] { 1f, 0f, 0f });
        bool hitSweep = Physics.CapsuleCast(s0, s1, r, dirX, out var hs, 11.2f);
        Add("player_capsule_sweep_alley", "clear for 11.2 m along the alley",
            hitSweep ? $"blocked by {hs.collider.name} after {hs.distance:0.00} m" : "clear", !hitSweep,
            "Collider-only test with a 0.25 m step offset; no CharacterController or NavMesh used.");
    }

    // ------------------------------------------------------------------ lighting
    static Color Hex(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c; }
    static Color Scaled(string hex, float k) => (Hex(hex).linear * k).gamma;

    static void SetupLighting(Data data)
    {
        var sunGo = new GameObject("SUN_Warm");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.useColorTemperature = true;
        sun.colorTemperature = data.sunTempK;
        sun.color = Color.white;
        sun.intensity = data.sunIntensity;
        sun.shadows = LightShadows.Soft;
        sunGo.transform.rotation = Quaternion.LookRotation(D(data.sunDir), Vector3.up);
        RenderSettings.sun = sun;
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = Scaled(data.ambientSky, data.ambientScale);
        RenderSettings.ambientEquatorColor = Scaled(data.ambientEquator, data.ambientScale);
        RenderSettings.ambientGroundColor = Scaled(data.ambientGround, data.ambientScale);
        // Runs 1-4 lesson: the FIRST capture showed placeholder shaders (async shader compilation), which was first
        // misread as a fog problem. Screenshots() now disables async compilation and does a warm-up render.
        RenderSettings.fog = data.fogDensity > 0f;
        RenderSettings.fogMode = FogMode.Exponential;
        RenderSettings.fogDensity = data.fogDensity;
        RenderSettings.fogColor = Hex(data.fogColor);

        const string profilePath = Root + "/Settings/FavelaPostFX.asset";
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(profilePath);
        if (profile == null)
        {
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, profilePath);
            var tm = profile.Add<Tonemapping>(true);
            tm.mode.Override(TonemappingMode.Neutral);
            AssetDatabase.AddObjectToAsset(tm, profile);
            AssetDatabase.SaveAssets();
        }
        var vol = new GameObject("PostFX_Global").AddComponent<Volume>();
        vol.isGlobal = true;
        vol.sharedProfile = profile;
        Add("sun_direction_from_blender", "warm sun mapped through the measured axis matrix",
            $"forward {V(sunGo.transform.forward)}, {data.sunTempK} K, intensity {data.sunIntensity}", true,
            "Intensity is an uncalibrated starting value; Blender uses 3.6 W/m2 + AgX.");
    }

    // ------------------------------------------------------------------ cameras and screenshots
    static List<Camera> SetupCameras(Data data)
    {
        var list = new List<Camera>();
        foreach (var c in data.cameras)
        {
            var go = new GameObject(c.name);
            var cam = go.AddComponent<Camera>();
            go.transform.position = U(c.loc);
            go.transform.rotation = Quaternion.LookRotation(D(c.forward), D(c.up));
            float hfov = 2f * Mathf.Atan(c.sensor / (2f * c.lens));
            cam.fieldOfView = 2f * Mathf.Atan(Mathf.Tan(hfov / 2f) * 900f / 1600f) * Mathf.Rad2Deg;
            cam.nearClipPlane = 0.05f;
            cam.farClipPlane = 300f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Hex(data.ambientSky);
            cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            bool main = list.Count == 0;
            go.tag = main ? "MainCamera" : "Untagged";
            cam.enabled = main;
            list.Add(cam);
        }
        return list;
    }

    static void HideTestMarkers(Dictionary<string, Transform> byName)
    {
        foreach (var n in new[] { "TEST_Origin", "TEST_Axis_X", "TEST_Axis_Y", "TEST_Axis_Z" })
            byName[n].GetComponent<Renderer>().enabled = false;
    }

    static void Screenshots(List<Camera> cams)
    {
        // Async shader compilation makes the first renders use placeholder (cyan) shaders; compile synchronously
        // and throw away one warm-up render per camera before capturing.
        bool asyncWas = ShaderUtil.allowAsyncCompilation;
        ShaderUtil.allowAsyncCompilation = false;
        foreach (var cam in cams)
            RenderShot(cam, "_warmup_discard", false, keep: false);
        foreach (var cam in cams)
            RenderShot(cam, cam.name.Replace("CAM_", "").ToLower(), true);
        // diagnostic only: first camera with fog toggled, to show what the fog preset contributes
        bool fog = RenderSettings.fog;
        RenderSettings.fog = !fog;
        RenderShot(cams[0], cams[0].name.Replace("CAM_", "").ToLower() + (fog ? "_diag_nofog" : "_diag_fog"), false);
        RenderSettings.fog = fog;
        ShaderUtil.allowAsyncCompilation = asyncWas;
        report.checks.Add(new Check { name = "async_shader_compilation_off_for_capture", expected = "false during capture",
            actual = "false (restored afterwards)", pass = true, note = "first-render placeholder shaders caused the run 1-4 artefacts" });
    }

    static void RenderShot(Camera cam, string label, bool asCheck, bool keep = true)
    {
        const int w = 1600, h = 900;
        {
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            rt.Create();
            bool wasEnabled = cam.enabled;
            cam.enabled = true;
            var req = new RenderPipeline.StandardRequest { destination = rt };
            string method;
            if (RenderPipeline.SupportsRenderRequest(cam, req)) { RenderPipeline.SubmitRenderRequest(cam, req); method = "SubmitRenderRequest"; }
            else { cam.targetTexture = rt; cam.Render(); cam.targetTexture = null; method = "Camera.Render"; }
            cam.enabled = wasEnabled;
            var prev = RenderTexture.active;
            RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            tex.Apply();
            RenderTexture.active = prev;
            var px = tex.GetPixels32();
            double mean = px.Average(p => (p.r + p.g + p.b) / 3.0);
            double sd = Math.Sqrt(px.Average(p => Math.Pow((p.r + p.g + p.b) / 3.0 - mean, 2)));
            if (!keep)
            {
                UnityEngine.Object.DestroyImmediate(tex);
                rt.Release();
                return;
            }
            var file = Path.Combine(ProjectRoot(), "Screenshots", $"unity_{label}.png");
            File.WriteAllBytes(file, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            rt.Release();
            report.screenshots.Add(file);
            if (asCheck)
                Add($"screenshot_{cam.name}", "non-blank image", $"mean {mean:0.0}, stddev {sd:0.0} ({method})", sd > 8.0);
        }
    }
}
