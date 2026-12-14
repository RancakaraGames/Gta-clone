using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

[Serializable] public class RecoveredManifest { public int format; public int object_count; public RecoveredObject[] objects; }
[Serializable] public class RecoveredObject {
 public string source; public long path_id; public string name; public bool active; public int layer;
 public long transform_id; public long parent_transform_id; public float[] position; public float[] rotation; public float[] scale;
 public string mesh; public string renderer;
}

public static class RecoveredSceneBuilder {
 [MenuItem("Recovery/Build Recovered Scene")]
 public static void Build() {
  string manifestPath = "Assets/Recovered/Metadata/scene_manifest.json";
  if (!File.Exists(manifestPath)) { EditorUtility.DisplayDialog("Recovery", "scene_manifest.json tidak ditemukan. Jalankan workflow recovery terlebih dahulu.", "OK"); return; }
  var manifest = JsonUtility.FromJson<RecoveredManifest>(File.ReadAllText(manifestPath));
  if (manifest == null || manifest.objects == null || manifest.objects.Length == 0) { Debug.LogError("Manifest kosong atau tidak valid."); return; }
  var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
  var byTransform = new Dictionary<string, GameObject>();
  var pendingParents = new List<RecoveredObject>();
  foreach (var item in manifest.objects) {
   var go = new GameObject(string.IsNullOrEmpty(item.name) ? "RecoveredObject" : item.name);
   go.SetActive(item.active); go.layer = Mathf.Clamp(item.layer,0,31);
   go.transform.localPosition = V3(item.position, Vector3.zero);
   go.transform.localRotation = Q4(item.rotation);
   go.transform.localScale = V3(item.scale, Vector3.one);
   if (item.transform_id != 0) byTransform[Key(item.source,item.transform_id)] = go;
   if (item.parent_transform_id != 0) pendingParents.Add(item);
   if (!string.IsNullOrEmpty(item.mesh)) AttachMesh(go,item.mesh);
  }
  foreach (var item in pendingParents) {
   GameObject child;
   GameObject parent;
   if (item.transform_id != 0 && byTransform.TryGetValue(Key(item.source,item.transform_id),out child) &&
       byTransform.TryGetValue(Key(item.source,item.parent_transform_id),out parent) && child != parent)
       child.transform.SetParent(parent.transform,false);
  }
  Directory.CreateDirectory("Assets/Recovered/Scenes");
  string scenePath="Assets/Recovered/Scenes/Reconstructed.unity";
  EditorSceneManager.SaveScene(scene,scenePath);
  AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
  Debug.Log("Recovered scene created: "+scenePath+" | objects: "+manifest.objects.Length);
  EditorUtility.DisplayDialog("Recovery complete","Scene dibuat: "+scenePath+"\nGameObjects: "+manifest.objects.Length+"\nPeriksa hierarki dan mesh; komponen/script gameplay tidak dipulihkan otomatis.","OK");
 }
 static string Key(string source,long id) { return (source ?? "")+"#"+id; }
 static Vector3 V3(float[] a,Vector3 d) { return a!=null && a.Length>=3 ? new Vector3(a[0],a[1],a[2]) : d; }
 static Quaternion Q4(float[] a) { return a!=null && a.Length>=4 ? new Quaternion(a[0],a[1],a[2],a[3]) : Quaternion.identity; }
 static void AttachMesh(GameObject go,string path) {
  var model=AssetDatabase.LoadAssetAtPath<GameObject>(path);
  if (model==null) { Debug.LogWarning("Mesh asset tidak ditemukan: "+path); return; }
  var sourceFilter=model.GetComponentInChildren<MeshFilter>();
  if (sourceFilter==null || sourceFilter.sharedMesh==null) { Debug.LogWarning("OBJ tanpa MeshFilter: "+path); return; }
  var mf=go.AddComponent<MeshFilter>(); mf.sharedMesh=sourceFilter.sharedMesh;
  go.AddComponent<MeshRenderer>();
 }
}