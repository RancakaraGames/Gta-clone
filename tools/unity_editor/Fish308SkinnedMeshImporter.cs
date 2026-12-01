#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;

[Serializable] public sealed class FFSkins { public string format; public FFRenderer[] renderers; }
[Serializable] public sealed class FFRenderer {
 public string name, renderer_path_id, mesh_path_id, root_bone_transform_id, gameobject_id, exported_file;
 public string[] bone_transform_ids; public int vertex_count, bone_count; public float[] weights, bindposes;
}
[Serializable] public sealed class FFRig { public string format; public string[] animator_root_transform_ids; public FFTransform[] transforms; }
[Serializable] public sealed class FFTransform {
 public string transform_id, gameobject_id, name, parent_transform_id, local_position, local_rotation, local_scale;
}

public static class Fish308SkinnedMeshImporter {
 const string Base="Assets/Fish308Rebuilt";
 [MenuItem("Fishing Frenzy/Build Fish308 Skinned Prefabs")]
 public static void ChooseFiles() {
  string rig=EditorUtility.OpenFilePanel("Fish308 rig_hierarchy.json",Application.dataPath,"json"); if(string.IsNullOrEmpty(rig))return;
  string skin=EditorUtility.OpenFilePanel("Fish308 skinning_data.json",Path.GetDirectoryName(rig),"json"); if(string.IsNullOrEmpty(skin))return;
  string objs=EditorUtility.OpenFolderPanel("Folder containing original Fish308 OBJ exports",Path.GetDirectoryName(rig),""); if(!string.IsNullOrEmpty(objs))Build(rig,skin,objs);
 }
 public static void Build(string rigFile,string skinFile,string objFolder) {
  var rig=JsonUtility.FromJson<FFRig>(File.ReadAllText(rigFile)); var skin=JsonUtility.FromJson<FFSkins>(File.ReadAllText(skinFile));
  if(rig==null||rig.format!="fish308-rig-hierarchy-v1"||skin==null||skin.format!="fish308-skinning-data-v1"||rig.transforms==null||skin.renderers==null){Debug.LogError("Fish308 JSON format mismatch.");return;}
  Folder(Base);Folder(Base+"/Meshes");Folder(Base+"/Prefabs");
  var rows=new Dictionary<string,FFTransform>();var children=new Dictionary<string,List<string>>();
  foreach(var x in rig.transforms){if(rows.ContainsKey(x.transform_id))throw new Exception("Duplicate transform ID "+x.transform_id);rows.Add(x.transform_id,x);children[x.transform_id]=new List<string>();}
  foreach(var x in rig.transforms)if(!string.IsNullOrEmpty(x.parent_transform_id)&&children.ContainsKey(x.parent_transform_id))children[x.parent_transform_id].Add(x.transform_id);
  int total=0;
  for(int instance=0;instance<rig.animator_root_transform_ids.Length;instance++){
   string rootId=rig.animator_root_transform_ids[instance];if(!rows.ContainsKey(rootId))throw new Exception("Animator root missing: "+rootId);
   var included=new HashSet<string>();var stack=new Stack<string>();stack.Push(rootId);
   while(stack.Count>0){string id=stack.Pop();if(!included.Add(id))continue;foreach(string child in children[id])stack.Push(child);}
   var rootGO=new GameObject("Fish308_Original_"+(instance==0?"A":"B"));
   var tr=new Dictionary<string,Transform>();var goById=new Dictionary<string,GameObject>();tr[rootId]=rootGO.transform;goById[rows[rootId].gameobject_id]=rootGO;
   try{
    rootGO.transform.localPosition=Vector3.zero;rootGO.transform.localRotation=Quaternion.identity;rootGO.transform.localScale=Vector3.one;
    foreach(string id in included){if(id==rootId)continue;var x=rows[id];var g=new GameObject(string.IsNullOrEmpty(x.name)?"Unnamed":x.name);tr.Add(id,g.transform);goById.Add(x.gameobject_id,g);}
    foreach(string id in included){if(id==rootId)continue;var x=rows[id];Transform parent;if(!tr.TryGetValue(x.parent_transform_id,out parent))throw new Exception("Parent missing for "+x.name);Transform t=tr[id];t.SetParent(parent,false);t.localPosition=Vec(x.local_position,Vector3.zero);t.localRotation=Quat(x.local_rotation);t.localScale=Vec(x.local_scale,Vector3.one);}
    var animator=rootGO.AddComponent<Animator>();animator.applyRootMotion=false;animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;
    int instanceRenderers=0;
    foreach(var r in skin.renderers){
     if(!included.Contains(FindTransformId(rows,r.gameobject_id)))continue;
     GameObject host;if(!goById.TryGetValue(r.gameobject_id,out host))throw new Exception("Renderer GameObject missing: "+r.name);
     string obj=Path.Combine(objFolder,r.exported_file??"");if(!File.Exists(obj))throw new Exception("Missing OBJ: "+obj);
     if(r.weights==null||r.weights.Length!=r.vertex_count*8||r.bindposes==null||r.bindposes.Length!=r.bone_count*16||r.bone_transform_ids==null||r.bone_transform_ids.Length!=r.bone_count)throw new Exception("Skin array length mismatch: "+r.name);
     Mesh m=ReadObj(obj,r.name);if(m.vertexCount!=r.vertex_count){UnityEngine.Object.DestroyImmediate(m);throw new Exception("OBJ vertex count mismatch: "+r.name);}
     var bones=new Transform[r.bone_count];for(int i=0;i<bones.Length;i++)if(!tr.TryGetValue(r.bone_transform_ids[i],out bones[i]))throw new Exception("Bone not in this Fish308 instance: "+r.bone_transform_ids[i]);
     Transform rootBone;if(!tr.TryGetValue(r.root_bone_transform_id,out rootBone))throw new Exception("Root bone not in this Fish308 instance: "+r.root_bone_transform_id);
     var bw=new BoneWeight[r.vertex_count];for(int i=0;i<bw.Length;i++){int k=i*8;bw[i]=new BoneWeight{boneIndex0=(int)r.weights[k],weight0=r.weights[k+1],boneIndex1=(int)r.weights[k+2],weight1=r.weights[k+3],boneIndex2=(int)r.weights[k+4],weight2=r.weights[k+5],boneIndex3=(int)r.weights[k+6],weight3=r.weights[k+7]};}
     m.boneWeights=bw;var bp=new Matrix4x4[r.bone_count];for(int i=0;i<bp.Length;i++){int k=i*16;for(int y=0;y<4;y++)for(int x=0;x<4;x++)bp[i][y,x]=r.bindposes[k+y*4+x];}m.bindposes=bp;m.RecalculateBounds();
     string asset=Base+"/Meshes/"+Clean(r.name)+"_"+r.mesh_path_id+".asset";var old=AssetDatabase.LoadAssetAtPath<Mesh>(asset);if(old!=null)AssetDatabase.DeleteAsset(asset);AssetDatabase.CreateAsset(m,asset);
     var smr=host.AddComponent<SkinnedMeshRenderer>();smr.sharedMesh=m;smr.bones=bones;smr.rootBone=rootBone;smr.updateWhenOffscreen=true;
     // The ice renderer is an alternate skin, not a second fish body. Keep it hidden in the default prefab.
     if(r.name.EndsWith("_ice",StringComparison.Ordinal))host.SetActive(false);
     instanceRenderers++;
    }
    if(instanceRenderers==0)throw new Exception("No Fish308 renderers found below animator root "+rootId);
    AssetDatabase.SaveAssets();string prefab=Base+"/Prefabs/Fish308_Original_"+(instance==0?"A":"B")+".prefab";
    PrefabUtility.SaveAsPrefabAsset(rootGO,prefab);total+=instanceRenderers;
    Debug.Log("Created "+prefab+" with "+instanceRenderers+" source renderer variants. Ice alternatives are disabled by default; assign an Animator Controller to play imported clips.");
   }catch(Exception e){Debug.LogException(e);}finally{UnityEngine.Object.DestroyImmediate(rootGO);}
  }
  AssetDatabase.SaveAssets();AssetDatabase.Refresh();
  Debug.Log("Fish308 import finished. Renderer instances placed in prefabs: "+total+". Materials and Animator Controller are separate.");
 }
 static string FindTransformId(Dictionary<string,FFTransform> rows,string gameObjectId){foreach(var x in rows.Values)if(x.gameobject_id==gameObjectId)return x.transform_id;return "";}
 static Mesh ReadObj(string file,string label){
  var v=new List<Vector3>();var n=new List<Vector3>();var uv=new List<Vector2>();var groups=new List<List<int>>{new List<int>()};
  foreach(string raw in File.ReadLines(file)){string s=raw.Trim();if(s.Length==0||s[0]=='#')continue;string[] p=s.Split((char[])null,StringSplitOptions.RemoveEmptyEntries);if(p.Length==0)continue;
   if(p[0]=="v"&&p.Length>=4)v.Add(new Vector3(F(p[1]),F(p[2]),F(p[3])));
   else if(p[0]=="vn"&&p.Length>=4)n.Add(new Vector3(F(p[1]),F(p[2]),F(p[3])));
   else if(p[0]=="vt"&&p.Length>=3)uv.Add(new Vector2(F(p[1]),F(p[2])));
   else if(p[0]=="g"||p[0]=="o"){if(groups[groups.Count-1].Count>0)groups.Add(new List<int>());}
   else if(p[0]=="f"&&p.Length>=4){int a=Idx(p[1]);for(int i=2;i<p.Length-1;i++){groups[groups.Count-1].Add(a);groups[groups.Count-1].Add(Idx(p[i]));groups[groups.Count-1].Add(Idx(p[i+1]));}}
  }
  if(n.Count!=v.Count||uv.Count!=v.Count)throw new Exception("OBJ v/vt/vn arrays do not align: "+file);
  var mesh=new Mesh{name=Clean(label)};mesh.indexFormat=v.Count>65535?UnityEngine.Rendering.IndexFormat.UInt32:UnityEngine.Rendering.IndexFormat.UInt16;mesh.SetVertices(v);mesh.SetNormals(n);mesh.SetUVs(0,uv);
  var valid=groups.FindAll(g=>g.Count>0);mesh.subMeshCount=valid.Count;for(int i=0;i<valid.Count;i++)mesh.SetTriangles(valid[i],i,false);return mesh;
 }
 static int Idx(string s){int i=int.Parse(s.Split('/')[0],CultureInfo.InvariantCulture);if(i<1)throw new Exception("Negative OBJ index");return i-1;}
 static float F(string s){return float.Parse(s,CultureInfo.InvariantCulture);}
 static Vector3 Vec(string s,Vector3 d){try{var p=s.Split(',');return p.Length==3?new Vector3(F(p[0]),F(p[1]),F(p[2])):d;}catch{return d;}}
 static Quaternion Quat(string s){try{var p=s.Split(',');return p.Length==4?new Quaternion(F(p[0]),F(p[1]),F(p[2]),F(p[3])):Quaternion.identity;}catch{return Quaternion.identity;}}
 static string Clean(string s){foreach(char c in Path.GetInvalidFileNameChars())s=s.Replace(c,'_');return s.Replace('/','_').Replace('\\','_');}
 static void Folder(string p){if(AssetDatabase.IsValidFolder(p))return;string parent=Path.GetDirectoryName(p).Replace('\\','/');if(!AssetDatabase.IsValidFolder(parent))Folder(parent);AssetDatabase.CreateFolder(parent,Path.GetFileName(p));}
}
#endif
