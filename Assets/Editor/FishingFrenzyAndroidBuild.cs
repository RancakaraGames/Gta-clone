#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class FishingFrenzyAndroidBuild {
 public static void Build() {
  const string source="Assets/OriginalExtracted";
  string rig=source+"/SourceData/fish308_rig_hierarchy.json";
  string skin=source+"/SourceData/fish308_skinning_data.json";
  string obj=source+"/Models/Fish308Rig";
  string animation=source+"/SourceData/unity_fish308_animation_tracks.json";
  foreach(string file in new[]{rig,skin,animation})if(!File.Exists(file))throw new Exception("Missing extracted project data: "+file);
  if(!Directory.Exists(obj))throw new Exception("Missing Fish308 OBJ folder: "+obj);
  Debug.Log("Step 1/4: Rebuild Fish308 skinned prefabs.");
  Fish308SkinnedMeshImporter.Build(rig,skin,obj);
  AssetDatabase.Refresh();
  foreach(string prefabPath in new[]{"Assets/Fish308Rebuilt/Prefabs/Fish308_Original_A.prefab","Assets/Fish308Rebuilt/Prefabs/Fish308_Original_B.prefab"}) {
   GameObject prefab=AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
   if(prefab==null)throw new Exception("Fish308 prefab import did not produce "+prefabPath);
   if(prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length<4)throw new Exception("Fish308 prefab is missing renderer variants: "+prefabPath);
  }
  Debug.Log("Step 2/4: Import source animation clips and assign controller.");
  Fish308AnimationImporter.Import(animation);
  AssetDatabase.Refresh();
  var controller=AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>("Assets/Animations/Fish308/Fish308_Original.controller");
  if(controller==null)throw new Exception("Fish308 animation controller was not created.");
  Debug.Log("Step 3/4: Build the playable MVP scene.");
  FishingFrenzyMVPBuilder.Build();
  AssetDatabase.Refresh();
  if(AssetDatabase.LoadAssetAtPath<SceneAsset>("Assets/Scenes/FishingFrenzy_MVP.unity")==null)throw new Exception("MVP scene was not created.");
  PlayerSettings.productName="Fishing Frenzy";
  PlayerSettings.companyName="RancakaraGames";
  PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"com.rancakaragames.fishingfrenzy");
  PlayerSettings.bundleVersion="0.1.0";
  PlayerSettings.Android.bundleVersionCode=1;
  PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64;
  PlayerSettings.Android.minSdkVersion=AndroidApiLevel.AndroidApiLevel23;
  PlayerSettings.defaultInterfaceOrientation=UIOrientation.LandscapeLeft;
  PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
  EditorUserBuildSettings.buildAppBundle=false;
  EditorUserBuildSettings.androidBuildSystem=AndroidBuildSystem.Gradle;
  string[] scenes=EditorBuildSettings.scenes.Where(x=>x.enabled).Select(x=>x.path).ToArray();
  if(scenes.Length==0)throw new Exception("No enabled scenes in EditorBuildSettings.");
  Directory.CreateDirectory("build");
  var options=new BuildPlayerOptions{scenes=scenes,locationPathName="build/FishingFrenzy.apk",target=BuildTarget.Android,options=BuildOptions.None};
  Debug.Log("Step 4/4: Build Android APK from "+scenes.Length+" enabled scene(s).");
  BuildReport report=BuildPipeline.BuildPlayer(options);
  if(report.summary.result!=BuildResult.Succeeded)throw new Exception("Android build failed: "+report.summary.result+"; errors="+report.summary.totalErrors);
  Debug.Log("Android APK built: "+options.locationPathName+"; size="+report.summary.totalSize+" bytes.");
 }
}
#endif
