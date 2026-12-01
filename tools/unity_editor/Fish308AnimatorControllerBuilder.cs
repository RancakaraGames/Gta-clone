#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

public static class Fish308AnimatorControllerBuilder {
 const string ControllerPath="Assets/Animations/Fish308/Fish308_Original.controller";
 const string ClipFolder="Assets/Animations/Fish308";
 [MenuItem("Fishing Frenzy/Build And Assign Fish308 Animator Controller")]
 public static void BuildAndAssignMenu(){BuildAndAssign();}
 public static void BuildAndAssign(){
  AnimationClip idle=FindClip("idle"), standby1=FindClip("stand_by_1"), standby2=FindClip("stand_by_2");
  if(idle==null||standby1==null||standby2==null){Debug.LogError("Import Fish308 animation clips first. Required: idle, stand_by_1, stand_by_2.");return;}
  EnsureFolder("Assets/Animations");EnsureFolder(ClipFolder);
  var old=AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath);if(old!=null)AssetDatabase.DeleteAsset(ControllerPath);
  AnimatorController controller=AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
  controller.AddParameter("StandBy1",AnimatorControllerParameterType.Trigger);
  controller.AddParameter("StandBy2",AnimatorControllerParameterType.Trigger);
  var sm=controller.layers[0].stateMachine;
  var idleState=sm.AddState("Idle");idleState.motion=idle;sm.defaultState=idleState;
  var one=sm.AddState("StandBy_1");one.motion=standby1;
  var two=sm.AddState("StandBy_2");two.motion=standby2;
  AddTriggerTransition(idleState,one,"StandBy1");
  AddTriggerTransition(idleState,two,"StandBy2");
  AddReturnTransition(one,idleState);AddReturnTransition(two,idleState);
  AssetDatabase.SaveAssets();
  int assigned=0;
  foreach(string prefabPath in new[]{"Assets/Fish308Rebuilt/Prefabs/Fish308_Original_A.prefab","Assets/Fish308Rebuilt/Prefabs/Fish308_Original_B.prefab"}){
   GameObject prefab=AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);if(prefab==null){Debug.LogWarning("Build skinned Fish308 prefab first: "+prefabPath);continue;}
   GameObject contents=PrefabUtility.LoadPrefabContents(prefabPath);
   try{Animator animator=contents.GetComponent<Animator>();if(animator==null)animator=contents.AddComponent<Animator>();animator.runtimeAnimatorController=controller;animator.applyRootMotion=false;animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;PrefabUtility.SaveAsPrefabAsset(contents,prefabPath);assigned++;}
   finally{PrefabUtility.UnloadPrefabContents(contents);}
  }
  AssetDatabase.SaveAssets();AssetDatabase.Refresh();
  Debug.Log("Fish308 Animator Controller created and assigned to "+assigned+" prefab(s). Idle loops; standby clips return to Idle.");
 }
 static AnimationClip FindClip(string token){
  string[] ids=AssetDatabase.FindAssets("Fish308_"+token+" t:AnimationClip",new[]{ClipFolder});
  foreach(string id in ids){string path=AssetDatabase.GUIDToAssetPath(id);AnimationClip clip=AssetDatabase.LoadAssetAtPath<AnimationClip>(path);if(clip!=null&&clip.name.IndexOf(token,StringComparison.OrdinalIgnoreCase)>=0)return clip;}
  return null;
 }
 static void AddTriggerTransition(AnimatorState from,AnimatorState to,string trigger){
  var t=from.AddTransition(to);t.hasExitTime=false;t.hasFixedDuration=true;t.duration=0.12f;t.AddCondition(AnimatorConditionMode.If,0,trigger);
 }
 static void AddReturnTransition(AnimatorState from,AnimatorState to){
  var t=from.AddTransition(to);t.hasExitTime=true;t.exitTime=0.98f;t.hasFixedDuration=true;t.duration=0.12f;
 }
 static void EnsureFolder(string folder){
  if(AssetDatabase.IsValidFolder(folder))return;
  string parent=System.IO.Path.GetDirectoryName(folder).Replace('\\','/');EnsureFolder(parent);AssetDatabase.CreateFolder(parent,System.IO.Path.GetFileName(folder));
 }
}
#endif
