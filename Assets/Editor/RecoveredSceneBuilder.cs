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
    public float[] position; public float[] rotation; public float[] scale;
    public string mesh; public string renderer;
    public string[] components;
    public RecoveredComponentRecord[] component_records;
}
[Serializable] public class RecoveredComponentRecord {
    public string source; public long path_id; public string type;
}
public static class RecoveredSceneBuilder {
    [MenuItem("Recovered APK/Build Scene From Manifest")]
    public static void Build() {
        const string manifestPath = "Assets/Recovered/Metadata/scene_manifest.json";
        if (!File.Exists(manifestPath)) { Debug.LogError("Manifest not found: " + manifestPath); return; }
        var manifest = JsonUtility.FromJson<RecoveredSceneManifest>(File.ReadAllText(manifestPath));
        if (manifest == null || manifest.objects == null) { Debug.LogError("Invalid scene manifest."); return; }
        var root = new GameObject("Recovered_APK_Scene");
        var map = new Dictionary<string,GameObject>();
        foreach (var r in manifest.objects) {
            string key = r.source + "#" + r.transform_id;
            if (map.ContainsKey(key)) continue;
            var go = new GameObject(string.IsNullOrEmpty(r.name) ? "RecoveredObject" : r.name);
            go.layer = Mathf.Clamp(r.layer,0,31);
            go.transform.localPosition = V3(r.position,Vector3.zero);
            go.transform.localRotation = Q(r.rotation);
            go.transform.localScale = V3(r.scale,Vector3.one);
            map[key] = go;
        }
        foreach (var r in manifest.objects) {
            string key = r.source + "#" + r.transform_id;
            if (!map.ContainsKey(key)) continue;
            var go = map[key];
            string parentKey = r.source + "#" + r.parent_transform_id;
            if (r.parent_transform_id != 0 && map.ContainsKey(parentKey)) go.transform.SetParent(map[parentKey].transform,false);
            else go.transform.SetParent(root.transform,false);
            go.SetActive(r.active);
            if (!string.IsNullOrEmpty(r.mesh)) {
                var assets = AssetDatabase.LoadAllAssetsAtPath(r.mesh);
                Mesh mesh = null;
                foreach (var asset in assets) if (asset is Mesh) { mesh = (Mesh)asset; break; }
                if (mesh == null) {
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(r.mesh);
                    if (model) { var mf0 = model.GetComponentInChildren<MeshFilter>(); if (mf0) mesh = mf0.sharedMesh; }
                }
                if (mesh) { var mf = go.AddComponent<MeshFilter>(); mf.sharedMesh = mesh; go.AddComponent<MeshRenderer>(); }
            }
        }
        Selection.activeGameObject = root;
        EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
        int componentRecords = 0;
        foreach (var r in manifest.objects)
            if (r.component_records != null) componentRecords += r.component_records.Length;
        Debug.Log("Created " + manifest.objects.Length + " recovered GameObjects; preserved " +
            componentRecords + " serialized component records in the manifest. " +
            "Component property application, materials, scripts, animations, and scene settings still require reconstruction.");
    }
    static Vector3 V3(float[] a, Vector3 d) { return a != null && a.Length >= 3 ? new Vector3(a[0],a[1],a[2]) : d; }
    static Quaternion Q(float[] a) { return a != null && a.Length >= 4 ? new Quaternion(a[0],a[1],a[2],a[3]) : Quaternion.identity; }
}