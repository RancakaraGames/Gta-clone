#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

[Serializable] public sealed class Fish308AnimationFile { public string format; public Fish308ClipData[] clips; }
[Serializable] public sealed class Fish308ClipData { public string name; public Fish308TrackData[] tracks; }
[Serializable] public sealed class Fish308TrackData {
    public int bindingIndex; public string path; public int pathHash; public int attribute;
    public string property; public int typeId; public int componentCount; public Fish308ComponentData[] components;
}
[Serializable] public sealed class Fish308ComponentData { public int index; public Fish308KeyData[] keys; }
[Serializable] public sealed class Fish308KeyData {
    public float time; public float value; public float inSlope; public float outSlope;
    public bool hasTangents; public bool stepped; public string storage;
}

public static class Fish308AnimationImporter {
    private const string OutputFolder="Assets/Animations/Fish308";
    private static readonly string[] Position={"m_LocalPosition.x","m_LocalPosition.y","m_LocalPosition.z"};
    private static readonly string[] Rotation={"m_LocalRotation.x","m_LocalRotation.y","m_LocalRotation.z","m_LocalRotation.w"};
    private static readonly string[] Scale={"m_LocalScale.x","m_LocalScale.y","m_LocalScale.z"};

    [MenuItem("Fishing Frenzy/Import Fish308 Animation Clips")]
    public static void ImportFromFile() {
        string defaultPath=Path.GetFullPath("work/unity_export/unity_fish308_animation_tracks.json");
        string path=EditorUtility.OpenFilePanel("Select decoded Fish308 animation tracks",
            File.Exists(defaultPath)?Path.GetDirectoryName(defaultPath):Application.dataPath,"json");
        if(!string.IsNullOrEmpty(path)) Import(path);
    }

    public static void Import(string jsonPath) {
        if(!File.Exists(jsonPath)){Debug.LogError("Fish308 animation JSON not found: "+jsonPath);return;}
        Fish308AnimationFile data=JsonUtility.FromJson<Fish308AnimationFile>(File.ReadAllText(jsonPath));
        if(data==null||data.clips==null||data.format!="fish308-unity-animation-import-v1"){
            Debug.LogError("Unsupported Fish308 animation JSON format.");return;
        }
        EnsureFolder(OutputFolder);
        int created=0, skippedPaths=0, skippedBindings=0;
        foreach(Fish308ClipData sourceClip in data.clips) {
            AnimationClip clip=new AnimationClip{name=sourceClip.name,frameRate=30f,legacy=false};
            foreach(Fish308TrackData track in sourceClip.tracks) {
                if(track.typeId!=4||track.attribute<1||track.attribute>3){skippedBindings++;continue;}
                if(string.IsNullOrEmpty(track.path)){skippedPaths++;continue;}
                string[] properties=PropertiesFor(track.attribute);
                if(properties==null||track.components==null)continue;
                foreach(Fish308ComponentData component in track.components) {
                    if(component.index<0||component.index>=properties.Length||component.keys==null||component.keys.Length==0)continue;
                    EditorCurveBinding binding=EditorCurveBinding.FloatCurve(track.path,typeof(Transform),properties[component.index]);
                    AnimationUtility.SetEditorCurve(clip,binding,BuildCurve(component.keys));
                }
            }
            AnimationClipSettings settings=AnimationUtility.GetAnimationClipSettings(clip);
            settings.loopTime=sourceClip.name=="idle"; settings.loopBlend=false;
            AnimationUtility.SetAnimationClipSettings(clip,settings);
            string assetPath=AssetDatabase.GenerateUniqueAssetPath(OutputFolder+"/Fish308_"+sourceClip.name+".anim");
            AssetDatabase.CreateAsset(clip,assetPath); created++;
            Debug.Log("Created "+assetPath+" with "+AnimationUtility.GetCurveBindings(clip).Length+" transform curves.");
        }
        AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
        Debug.Log("Fish308 import finished. Clips: "+created+"; unresolved hierarchy tracks skipped: "+
            skippedPaths+"; non-Transform bindings skipped: "+skippedBindings+
            ". Confirm the Animator root contains the matching Fish308 hierarchy before playback.");
    }

    private static string[] PropertiesFor(int attribute) {
        switch(attribute){case 1:return Position;case 2:return Rotation;case 3:return Scale;default:return null;}
    }

    private static AnimationCurve BuildCurve(Fish308KeyData[] source) {
        List<Fish308KeyData> keys=new List<Fish308KeyData>(source);
        keys.Sort((a,b)=>a.time.CompareTo(b.time));
        List<Keyframe> output=new List<Keyframe>(keys.Count);
        for(int i=0;i<keys.Count;i++) {
            Fish308KeyData key=keys[i]; float inTangent,outTangent;
            if(key.stepped){inTangent=float.PositiveInfinity;outTangent=float.PositiveInfinity;}
            else if(key.hasTangents){
                inTangent=i==0?key.outSlope:key.inSlope; outTangent=key.outSlope;
            } else {
                inTangent=i>0?SegmentSlope(keys[i-1],key):(keys.Count>1?SegmentSlope(key,keys[i+1]):0f);
                outTangent=i+1<keys.Count?SegmentSlope(key,keys[i+1]):inTangent;
            }
            if(float.IsNaN(inTangent))inTangent=0f;
            if(float.IsNaN(outTangent))outTangent=0f;
            output.Add(new Keyframe(key.time,key.value,inTangent,outTangent));
        }
        AnimationCurve curve=new AnimationCurve(output.ToArray());
        curve.preWrapMode=WrapMode.ClampForever; curve.postWrapMode=WrapMode.ClampForever;
        return curve;
    }
    private static float SegmentSlope(Fish308KeyData a,Fish308KeyData b) {
        float delta=b.time-a.time; return Mathf.Abs(delta)<0.000001f?0f:(b.value-a.value)/delta;
    }
    private static void EnsureFolder(string folder) {
        string[] parts=folder.Split('/'); string current=parts[0];
        for(int i=1;i<parts.Length;i++){string next=current+"/"+parts[i];
            if(!AssetDatabase.IsValidFolder(next))AssetDatabase.CreateFolder(current,parts[i]); current=next;}
    }
}
#endif
