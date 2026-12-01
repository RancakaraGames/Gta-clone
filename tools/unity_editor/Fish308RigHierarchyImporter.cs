#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

[Serializable] public sealed class Fish308RigFile { public string format; public string[] animator_root_transform_ids; public Fish308TransformData[] transforms; }
[Serializable] public sealed class Fish308TransformData {
 public string transform_id; public string gameobject_id; public string name;
 public string parent_transform_id; public string local_position; public string local_rotation; public string local_scale;
}
public static class Fish308RigHierarchyImporter {
 const string OutputFolder = "Assets/Prefabs";
 const string OutputPath = OutputFolder + "/Fish308_Rig_Hierarchy.prefab";

 [MenuItem("Fishing Frenzy/Build Fish308 Rig Hierarchy")]
 public static void ImportFromFile() {
  string path = EditorUtility.OpenFilePanel("Select Fish308 rig_hierarchy.json", Application.dataPath, "json");
  if (!string.IsNullOrEmpty(path)) Build(path);
 }

 public static void Build(string jsonPath) {
  if (!File.Exists(jsonPath)) { Debug.LogError("Fish308 rig JSON not found: " + jsonPath); return; }
  Fish308RigFile data = JsonUtility.FromJson<Fish308RigFile>(File.ReadAllText(jsonPath));
  if (data == null || data.format != "fish308-rig-hierarchy-v1" || data.transforms == null) {
   Debug.LogError("Unsupported Fish308 rig hierarchy format."); return;
  }
  var objects = new Dictionary<string, GameObject>();
  var rows = new Dictionary<string, Fish308TransformData>();
  foreach (var row in data.transforms) {
   if (row == null || string.IsNullOrEmpty(row.transform_id) || rows.ContainsKey(row.transform_id)) {
    Debug.LogError("Fish308 rig contains an empty or duplicate transform ID."); return;
   }
   rows.Add(row.transform_id, row);
  }
  GameObject root = new GameObject("Fish308_Reconstructed_Rig");
  try {
   foreach (var row in data.transforms) {
    var go = new GameObject(string.IsNullOrEmpty(row.name) ? "Unnamed" : row.name);
    objects.Add(row.transform_id, go);
    go.transform.localPosition = ParseVector3(row.local_position, Vector3.zero);
    go.transform.localRotation = ParseQuaternion(row.local_rotation);
    go.transform.localScale = ParseVector3(row.local_scale, Vector3.one);
   }
   foreach (var row in data.transforms) {
    Transform child = objects[row.transform_id].transform;
    GameObject parentObject;
    if (!string.IsNullOrEmpty(row.parent_transform_id) && objects.TryGetValue(row.parent_transform_id, out parentObject))
     child.SetParent(parentObject.transform, false);
    else
     child.SetParent(root.transform, false);
   }
   if (data.animator_root_transform_ids != null) {
    foreach (string id in data.animator_root_transform_ids) {
     GameObject animatorRoot;
     if (objects.TryGetValue(id, out animatorRoot) && animatorRoot.GetComponent<Animator>() == null)
      animatorRoot.AddComponent<Animator>();
    }
   }
   EnsureFolder(OutputFolder);
   PrefabUtility.SaveAsPrefabAsset(root, OutputPath);
   Debug.Log("Fish308 hierarchy prefab created: " + OutputPath + ". Transforms: " + objects.Count +
    ". This is a bone hierarchy only; mesh skinning, materials, controller and gameplay are separate steps.");
  } catch (Exception ex) {
   Debug.LogException(ex);
  } finally {
   UnityEngine.Object.DestroyImmediate(root);
  }
 }

 static Vector3 ParseVector3(string text, Vector3 fallback) {
  string[] p = (text ?? "").Split(',');
  if (p.Length != 3) return fallback;
  float x, y, z;
  if (!float.TryParse(p[0], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out x) ||
      !float.TryParse(p[1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out y) ||
      !float.TryParse(p[2], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out z)) return fallback;
  return new Vector3(x, y, z);
 }
 static Quaternion ParseQuaternion(string text) {
  string[] p = (text ?? "").Split(',');
  if (p.Length != 4) return Quaternion.identity;
  float x, y, z, w;
  var c = System.Globalization.CultureInfo.InvariantCulture;
  if (!float.TryParse(p[0], System.Globalization.NumberStyles.Float, c, out x) ||
      !float.TryParse(p[1], System.Globalization.NumberStyles.Float, c, out y) ||
      !float.TryParse(p[2], System.Globalization.NumberStyles.Float, c, out z) ||
      !float.TryParse(p[3], System.Globalization.NumberStyles.Float, c, out w)) return Quaternion.identity;
  return new Quaternion(x, y, z, w);
 }
 static void EnsureFolder(string folder) {
  if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder("Assets", "Prefabs");
 }
}
#endif
