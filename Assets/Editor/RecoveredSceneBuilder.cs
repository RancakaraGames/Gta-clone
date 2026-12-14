using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[Serializable] public class RecoveredSceneManifest { public int format; public int object_count; public RecoveredObject[] objects; }
[Serializable] public class RecoveredObject {
    public string source; public long path_id; public string name; public bool active; public int layer;
    public long transform_id; public long parent_transform_id;
    public bool is_rect_transform;
    public float[] anchor_min; public float[] anchor_max; public float[] anchored_position;
    public float[] size_delta; public float[] pivot; public float[] offset_min; public float[] offset_max;
    public float[] position; public float[] rotation; public float[] scale;
    public string mesh; public string renderer;
    public string[] components;
    public RecoveredComponentRecord[] component_records;
    public RecoveredMaterialRecord[] material_records;
}
[Serializable] public class RecoveredMaterialRecord {
    public string source; public long path_id; public string name;
    public float[] color; public float metallic = 0f; public float smoothness = 0.5f;
    public string main_texture;
}
[Serializable] public class RecoveredComponentRecord {
    public string source; public long path_id; public string type; public string name;
    public bool enabled = true; public bool is_trigger; public bool convex;
    public bool loop; public bool play_on_awake = true; public string mesh_asset;
    public float slope_limit = 45f; public float step_offset = 0.3f; public float skin_width = 0.08f;
    public float suspension_distance = 0.2f; public float volume = 1f; public float pitch = 1f;
    public float spatial_blend;
    public float[] center; public float[] size;
    public float radius = 0.5f; public float height = 2f; public int direction = 1;
    public float mass = 1f; public bool use_gravity = true; public bool is_kinematic;
    public float intensity = 1f; public float range = 10f; public int light_type = 2;
    public float field_of_view = 60f; public float near_clip = 0.3f; public float far_clip = 1000f;
}
public static class RecoveredSceneBuilder {
    [MenuItem("Recovered APK/Build Scene From Manifest")]
    public static void Build() {
        const string manifestPath = "Assets/Recovered/Metadata/scene_manifest.json";
        if (!File.Exists(manifestPath)) { Debug.LogError("Manifest not found: " + manifestPath); return; }
        var manifest = JsonUtility.FromJson<RecoveredSceneManifest>(File.ReadAllText(manifestPath));
        if (manifest == null || manifest.objects == null) { Debug.LogError("Invalid scene manifest."); return; }
        var previous = GameObject.Find("Recovered_APK_Scene");
        if (previous) Undo.DestroyObjectImmediate(previous);
        var root = new GameObject("Recovered_APK_Scene");
        var map = new Dictionary<string,GameObject>();
        int appliedComponents = 0;
        foreach (var r in manifest.objects) {
            string key = ObjectKey(r);
            if (map.ContainsKey(key)) continue;
            var go = r.is_rect_transform
                ? new GameObject(string.IsNullOrEmpty(r.name) ? "RecoveredObject" : r.name, typeof(RectTransform))
                : new GameObject(string.IsNullOrEmpty(r.name) ? "RecoveredObject" : r.name);
            go.layer = Mathf.Clamp(r.layer,0,31);
            go.transform.localPosition = V3(r.position,Vector3.zero);
            go.transform.localRotation = Q(r.rotation);
            go.transform.localScale = V3(r.scale,Vector3.one);
            map[key] = go;
        }
        foreach (var r in manifest.objects) {
            string key = ObjectKey(r);
            if (!map.ContainsKey(key)) continue;
            var go = map[key];
            string parentKey = r.source + "#" + r.parent_transform_id;
            if (r.parent_transform_id != 0 && map.ContainsKey(parentKey)) go.transform.SetParent(map[parentKey].transform,false);
            else go.transform.SetParent(root.transform,false);
            if (r.is_rect_transform) {
                var rect = go.GetComponent<RectTransform>();
                if (rect) {
                    rect.anchorMin = V2(r.anchor_min, new Vector2(0f, 0f));
                    rect.anchorMax = V2(r.anchor_max, new Vector2(1f, 1f));
                    rect.anchoredPosition = V2(r.anchored_position, Vector2.zero);
                    rect.sizeDelta = V2(r.size_delta, Vector2.zero);
                    rect.pivot = V2(r.pivot, new Vector2(0.5f, 0.5f));
                    rect.offsetMin = V2(r.offset_min, Vector2.zero);
                    rect.offsetMax = V2(r.offset_max, Vector2.zero);
                }
            }
            go.SetActive(r.active);
            if (!string.IsNullOrEmpty(r.mesh)) {
                var assets = AssetDatabase.LoadAllAssetsAtPath(r.mesh);
                Mesh mesh = null;
                foreach (var asset in assets) if (asset is Mesh) { mesh = (Mesh)asset; break; }
                if (mesh == null) {
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(r.mesh);
                    if (model) { var mf0 = model.GetComponentInChildren<MeshFilter>(); if (mf0) mesh = mf0.sharedMesh; }
                }
                if (mesh) {
                    if (r.renderer == "SkinnedMeshRenderer") {
                        var skinned = go.GetComponent<SkinnedMeshRenderer>() ?? go.AddComponent<SkinnedMeshRenderer>();
                        skinned.sharedMesh = mesh;
                    } else {
                        var mf = go.GetComponent<MeshFilter>() ?? go.AddComponent<MeshFilter>();
                        mf.sharedMesh = mesh;
                        if (!go.GetComponent<MeshRenderer>()) go.AddComponent<MeshRenderer>();
                    }
                }
            } else if (r.renderer == "MeshRenderer" && !go.GetComponent<MeshRenderer>()) {
                go.AddComponent<MeshRenderer>();
            } else if (r.renderer == "SkinnedMeshRenderer" && !go.GetComponent<SkinnedMeshRenderer>()) {
                go.AddComponent<SkinnedMeshRenderer>();
            }
            if (r.component_records != null) appliedComponents += ApplyBuiltInComponents(go, r.component_records);
            if (r.material_records != null) ApplyRecoveredMaterials(go, r.material_records);
        }
        Selection.activeGameObject = root;
        EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
        Directory.CreateDirectory("Assets/Recovered/Scenes");
        bool saved = EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(),
            "Assets/Recovered/Scenes/Reconstructed.unity");
        int componentRecords = 0;
        foreach (var r in manifest.objects)
            if (r.component_records != null) componentRecords += r.component_records.Length;
        Debug.Log("Created " + manifest.objects.Length + " recovered GameObjects; preserved " +
            componentRecords + " component records; applied " + appliedComponents +
            " supported built-in components. Materials, scripts, animations, audio clips, " +
            "terrain details, and scene settings still require reconstruction. Scene saved: " + saved);
    }


    static string ObjectKey(RecoveredObject r) {
        return r.source + "#" + (r.transform_id != 0 ? r.transform_id.ToString() : "GO" + r.path_id.ToString());
    }

    static void ApplyRecoveredMaterials(GameObject go, RecoveredMaterialRecord[] records) {
        var renderer = go.GetComponent<Renderer>();
        if (!renderer || records == null || records.Length == 0) return;
        var mats = new List<Material>();
        foreach (var record in records) {
            if (record == null) continue;
            Shader shader = Shader.Find("Standard");
            if (shader == null) shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) continue;
            var material = new Material(shader);
            material.name = string.IsNullOrEmpty(record.name) ? "Recovered_Material" : record.name;
            if (record.color != null && record.color.Length >= 4)
                material.color = new Color(record.color[0], record.color[1], record.color[2], record.color[3]);
            if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", Mathf.Clamp01(record.metallic));
            if (material.HasProperty("_Glossiness")) material.SetFloat("_Glossiness", Mathf.Clamp01(record.smoothness));
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", Mathf.Clamp01(record.smoothness));
            if (!string.IsNullOrEmpty(record.main_texture)) {
                var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(record.main_texture);
                if (texture) {
                    if (material.HasProperty("_MainTex")) material.SetTexture("_MainTex", texture);
                    if (material.HasProperty("_BaseMap")) material.SetTexture("_BaseMap", texture);
                }
            }
            mats.Add(material);
        }
        if (mats.Count > 0) renderer.sharedMaterials = mats.ToArray();
    }

    static int ApplyBuiltInComponents(GameObject go, RecoveredComponentRecord[] records) {
        int applied = 0;
        foreach (var c in records) {
            if (c == null || string.IsNullOrEmpty(c.type)) continue;
            switch (c.type) {
                case "BoxCollider": {
                    var x = go.GetComponent<BoxCollider>() ?? go.AddComponent<BoxCollider>();
                    x.enabled = c.enabled; x.isTrigger = c.is_trigger;
                    x.center = V3(c.center, Vector3.zero); x.size = V3(c.size, Vector3.one); applied++; break;
                }
                case "SphereCollider": {
                    var x = go.GetComponent<SphereCollider>() ?? go.AddComponent<SphereCollider>();
                    x.enabled = c.enabled; x.isTrigger = c.is_trigger;
                    x.center = V3(c.center, Vector3.zero); x.radius = Mathf.Max(0.001f, c.radius); applied++; break;
                }
                case "CapsuleCollider": {
                    var x = go.GetComponent<CapsuleCollider>() ?? go.AddComponent<CapsuleCollider>();
                    x.enabled = c.enabled; x.isTrigger = c.is_trigger;
                    x.center = V3(c.center, Vector3.zero); x.radius = Mathf.Max(0.001f, c.radius);
                    x.height = Mathf.Max(c.height, x.radius * 2f); x.direction = Mathf.Clamp(c.direction, 0, 2); applied++; break;
                }
                case "MeshCollider": {
                    var x = go.GetComponent<MeshCollider>() ?? go.AddComponent<MeshCollider>();
                    x.enabled = c.enabled; x.isTrigger = c.is_trigger; x.convex = c.convex;
                    if (!string.IsNullOrEmpty(c.mesh_asset)) {
                        var assets = AssetDatabase.LoadAllAssetsAtPath(c.mesh_asset);
                        foreach (var asset in assets) if (asset is Mesh) { x.sharedMesh = (Mesh)asset; break; }
                    }
                    applied++; break;
                }
                case "CharacterController": {
                    var x = go.GetComponent<CharacterController>() ?? go.AddComponent<CharacterController>();
                    x.enabled = c.enabled; x.center = V3(c.center, Vector3.zero);
                    x.radius = Mathf.Max(0.001f, c.radius); x.height = Mathf.Max(c.height, x.radius * 2f);
                    x.slopeLimit = Mathf.Clamp(c.slope_limit, 0f, 90f);
                    x.stepOffset = Mathf.Max(0f, c.step_offset); x.skinWidth = Mathf.Max(0f, c.skin_width);
                    applied++; break;
                }
                case "Rigidbody": {
                    var x = go.GetComponent<Rigidbody>() ?? go.AddComponent<Rigidbody>();
                    x.mass = Mathf.Max(0.001f, c.mass); x.useGravity = c.use_gravity;
                    x.isKinematic = c.is_kinematic; applied++; break;
                }
                case "Light": {
                    var x = go.GetComponent<Light>() ?? go.AddComponent<Light>();
                    x.enabled = c.enabled; x.intensity = Mathf.Max(0f, c.intensity);
                    x.range = Mathf.Max(0f, c.range); x.type = (LightType)Mathf.Clamp(c.light_type, 0, 3); applied++; break;
                }
                case "Camera": {
                    var x = go.GetComponent<Camera>() ?? go.AddComponent<Camera>();
                    x.enabled = c.enabled; x.fieldOfView = Mathf.Clamp(c.field_of_view, 1f, 179f);
                    x.nearClipPlane = Mathf.Max(0.001f, c.near_clip);
                    x.farClipPlane = Mathf.Max(x.nearClipPlane + 0.01f, c.far_clip); applied++; break;
                }
                case "Canvas": {
                    var x = go.GetComponent<Canvas>() ?? go.AddComponent<Canvas>();
                    x.enabled = c.enabled; x.renderMode = (RenderMode)Mathf.Clamp(c.render_mode, 0, 2);
                    x.planeDistance = Mathf.Max(0.01f, c.plane_distance);
                    x.pixelPerfect = c.pixel_perfect; x.sortingOrder = c.sorting_order;
                    x.targetDisplay = Mathf.Max(0, c.target_display); applied++; break;
                }
                case "CanvasGroup": {
                    var x = go.GetComponent<CanvasGroup>() ?? go.AddComponent<CanvasGroup>();
                    x.alpha = Mathf.Clamp01(c.alpha); x.interactable = c.interactable;
                    x.blocksRaycasts = c.blocks_raycasts; x.ignoreParentGroups = c.ignore_parent_groups;
                    applied++; break;
                }
                case "Animator": {
                    var x = go.GetComponent<Animator>() ?? go.AddComponent<Animator>();
                    x.applyRootMotion = c.apply_root_motion; x.enabled = c.enabled; applied++; break;
                }
                case "AudioListener": {
                    var x = go.GetComponent<AudioListener>() ?? go.AddComponent<AudioListener>();
                    x.enabled = c.enabled; applied++; break;
                }
                case "AudioSource": {
                    var x = go.GetComponent<AudioSource>() ?? go.AddComponent<AudioSource>();
                    x.enabled = c.enabled; x.volume = Mathf.Clamp01(c.volume);
                    x.pitch = Mathf.Clamp(c.pitch, -3f, 3f); x.loop = c.loop;
                    x.playOnAwake = c.play_on_awake; x.spatialBlend = Mathf.Clamp01(c.spatial_blend);
                    applied++; break;
                }
                case "WheelCollider": {
                    var x = go.GetComponent<WheelCollider>() ?? go.AddComponent<WheelCollider>();
                    x.enabled = c.enabled; x.center = V3(c.center, Vector3.zero);
                    x.radius = Mathf.Max(0.001f, c.radius); x.suspensionDistance = Mathf.Max(0f, c.suspension_distance); applied++; break;
                }
            }
        }
        return applied;
    }

    static Vector2 V2(float[] a, Vector2 d) { return a != null && a.Length >= 2 ? new Vector2(a[0],a[1]) : d; }
    static Vector3 V3(float[] a, Vector3 d) { return a != null && a.Length >= 3 ? new Vector3(a[0],a[1],a[2]) : d; }
    static Quaternion Q(float[] a) { return a != null && a.Length >= 4 ? new Quaternion(a[0],a[1],a[2],a[3]) : Quaternion.identity; }
}