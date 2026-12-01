#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public static class FishingFrenzyMVPBuilder {
 const string ScenePath="Assets/Scenes/FishingFrenzy_MVP.unity";
 [MenuItem("Fishing Frenzy/Build Playable MVP Scene")]
 public static void Build(){
  GameObject fishPrefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Fish308Rebuilt/Prefabs/Fish308_Original_A.prefab");
  if(fishPrefab==null){Debug.LogError("Build Fish308 Skinned Prefabs first. Missing Fish308_Original_A.prefab.");return;}
  EnsureFolder("Assets/Scenes");EnsureFolder("Assets/Materials");
  EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
  var cameraGO=new GameObject("Main Camera");var cam=cameraGO.AddComponent<Camera>();cameraGO.tag="MainCamera";
  cameraGO.transform.position=new Vector3(0f,0f,-22f);cameraGO.transform.rotation=Quaternion.identity;
  cam.orthographic=true;cam.orthographicSize=7.2f;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(0.015f,0.11f,0.2f);cam.nearClipPlane=0.1f;cam.farClipPlane=100f;
  var lightGO=new GameObject("Key Light");var light=lightGO.AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.25f;lightGO.transform.rotation=Quaternion.Euler(28f,-25f,0f);
  var bg=GameObject.CreatePrimitive(PrimitiveType.Quad);bg.name="Deep Water Background";bg.transform.position=new Vector3(0f,0f,8f);bg.transform.localScale=new Vector3(48f,28f,1f);
  var water=new Material(Shader.Find("Unlit/Color"));water.color=new Color(0.015f,0.16f,0.27f);AssetDatabase.CreateAsset(water,"Assets/Materials/DeepWater.mat");bg.GetComponent<Renderer>().sharedMaterial=water;Object.DestroyImmediate(bg.GetComponent<Collider>());
  var cannonBase=GameObject.CreatePrimitive(PrimitiveType.Cylinder);cannonBase.name="Cannon Base";cannonBase.transform.position=new Vector3(0f,-5.8f,-0.5f);cannonBase.transform.localScale=new Vector3(1.8f,0.35f,1.8f);
  var barrel=GameObject.CreatePrimitive(PrimitiveType.Cylinder);barrel.name="Cannon Barrel";barrel.transform.position=new Vector3(0f,-4.9f,-0.4f);barrel.transform.localScale=new Vector3(0.55f,1.5f,0.55f);
  Object.DestroyImmediate(cannonBase.GetComponent<Collider>());Object.DestroyImmediate(barrel.GetComponent<Collider>());
  var cannon=barrel.AddComponent<FishingCannon>();cannon.viewCamera=cam;cannon.barrel=barrel.transform;
  var spawnerGO=new GameObject("Fish Spawner");var spawner=spawnerGO.AddComponent<Fish308Spawner>();spawner.fishPrefab=fishPrefab;
  var canvasGO=new GameObject("HUD",typeof(Canvas),typeof(CanvasScaler),typeof(GraphicRaycaster));
  var canvas=canvasGO.GetComponent<Canvas>();canvas.renderMode=RenderMode.ScreenSpaceOverlay;
  var scaler=canvasGO.GetComponent<CanvasScaler>();scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;scaler.referenceResolution=new Vector2(1920f,1080f);scaler.matchWidthOrHeight=0.5f;
  var inputGO=new GameObject("Aim Input",typeof(RectTransform),typeof(CanvasRenderer),typeof(Image),typeof(FishingAimInput));inputGO.transform.SetParent(canvasGO.transform,false);
  var inputRect=inputGO.GetComponent<RectTransform>();inputRect.anchorMin=Vector2.zero;inputRect.anchorMax=Vector2.one;inputRect.offsetMin=Vector2.zero;inputRect.offsetMax=Vector2.zero;
  var inputImage=inputGO.GetComponent<Image>();inputImage.color=new Color(1f,1f,1f,0.001f);inputImage.raycastTarget=true;inputGO.GetComponent<FishingAimInput>().cannon=cannon;
  Text score=CreateText(canvasGO.transform,"Score",new Vector2(35f,-30f),new Vector2(450f,70f),TextAnchor.MiddleLeft,40);
  Text coins=CreateText(canvasGO.transform,"Coins",new Vector2(-35f,-30f),new Vector2(500f,70f),TextAnchor.MiddleRight,36);
  var coinsRect=coins.GetComponent<RectTransform>();coinsRect.anchorMin=new Vector2(1f,1f);coinsRect.anchorMax=new Vector2(1f,1f);coinsRect.pivot=new Vector2(1f,1f);coinsRect.anchoredPosition=new Vector2(-35f,-30f);
  var managerGO=new GameObject("Game Manager");var manager=managerGO.AddComponent<FishingGameManager>();manager.scoreText=score;manager.coinText=coins;
  var fireGO=new GameObject("Fire Button",typeof(RectTransform),typeof(CanvasRenderer),typeof(Image),typeof(Button));fireGO.transform.SetParent(canvasGO.transform,false);
  var fireRect=fireGO.GetComponent<RectTransform>();fireRect.anchorMin=new Vector2(1f,0f);fireRect.anchorMax=new Vector2(1f,0f);fireRect.pivot=new Vector2(1f,0f);fireRect.anchoredPosition=new Vector2(-55f,55f);fireRect.sizeDelta=new Vector2(250f,190f);
  var fireImage=fireGO.GetComponent<Image>();fireImage.color=new Color(0.86f,0.35f,0.08f,0.92f);
  var fireButton=fireGO.GetComponent<Button>();fireButton.targetGraphic=fireImage;fireButton.onClick.AddListener(cannon.Fire);
  Text fireLabel=CreateText(fireGO.transform,"Fire Label",Vector2.zero,new Vector2(250f,190f),TextAnchor.MiddleCenter,42);fireLabel.text="TEMBAK";
  var eventSystem=new GameObject("EventSystem",typeof(EventSystem),typeof(StandaloneInputModule));
  PlayerSettings.defaultInterfaceOrientation=UIOrientation.LandscapeLeft;
  PlayerSettings.runInBackground=true;
  EditorSceneManager.SaveScene(SceneManager.GetActiveScene(),ScenePath);
  var scenes=new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);scenes.RemoveAll(x=>x.path==ScenePath);scenes.Insert(0,new EditorBuildSettingsScene(ScenePath,true));EditorBuildSettings.scenes=scenes.ToArray();
  Selection.activeGameObject=spawnerGO;
  Debug.Log("Playable Fishing Frenzy MVP scene created: "+ScenePath+". It includes Fish308 target spawning, touch aiming, shooting, hit scoring and coin HUD. This is a reconstructed first gameplay slice, not the complete original game.");
 }
 static Text CreateText(Transform parent,string name,Vector2 anchored,Vector2 size,TextAnchor alignment,int fontSize){
  var go=new GameObject(name,typeof(RectTransform),typeof(CanvasRenderer),typeof(Text));go.transform.SetParent(parent,false);
  var rect=go.GetComponent<RectTransform>();rect.anchorMin=new Vector2(0f,1f);rect.anchorMax=new Vector2(0f,1f);rect.pivot=new Vector2(0f,1f);rect.anchoredPosition=anchored;rect.sizeDelta=size;
  var text=go.GetComponent<Text>();text.font=Resources.GetBuiltinResource<Font>("Arial.ttf");text.fontSize=fontSize;text.alignment=alignment;text.color=Color.white;text.raycastTarget=false;return text;
 }
 static void EnsureFolder(string folder){if(AssetDatabase.IsValidFolder(folder))return;string parent=System.IO.Path.GetDirectoryName(folder).Replace('\\','/');EnsureFolder(parent);AssetDatabase.CreateFolder(parent,System.IO.Path.GetFileName(folder));}
}
#endif
