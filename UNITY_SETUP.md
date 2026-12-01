# Fishing Frenzy reconstruction project

Unity Editor target: **2022.3.62f2**.

This branch now contains a Unity project skeleton, Fish308 reconstruction importers, and a first playable gameplay slice. It is not yet a recovered copy of the original game: original Unity scenes and IL2CPP gameplay source were not present in the supplied archive.

## Get the prepared project

1. Open the GitHub Actions run for the `fishing-frenzy-unity` branch.
2. Download the artifact named `fishing-frenzy-unity-project`.
3. Extract it and open the extracted folder in Unity Hub using Unity 2022.3.62f2.
4. Wait for Unity to finish importing the extracted assets.

## Build the Fish308 skinned prefabs

1. In Unity, choose **Fishing Frenzy → Build Fish308 Skinned Prefabs**.
2. Select `Assets/OriginalExtracted/SourceData/fish308_rig_hierarchy.json`.
3. Select `Assets/OriginalExtracted/SourceData/fish308_skinning_data.json`.
4. Select the folder `Assets/OriginalExtracted/Models/Fish308Rig`.
5. Unity creates `Fish308_Original_A.prefab` and `Fish308_Original_B.prefab` under `Assets/Fish308Rebuilt/Prefabs`. Ice variants are disabled by default.

## Import animation and create the first gameplay scene

1. Choose **Fishing Frenzy → Import Fish308 Animation Clips**.
2. Select `Assets/OriginalExtracted/SourceData/unity_fish308_animation_tracks.json`.
3. If the prefabs already exist, the controller is created and assigned automatically. Otherwise run **Fishing Frenzy → Build And Assign Fish308 Animator Controller** after building the prefabs.
4. Choose **Fishing Frenzy → Build Playable MVP Scene**.
5. The scene `Assets/Scenes/FishingFrenzy_MVP.unity` is added to the build scene list.

The MVP scene contains Fish308 target spawning, touch aiming, shooting, hit scoring, and a coin HUD. It is the first reconstructed gameplay slice, not the full original Fishing Frenzy feature set.

## Android APK status

An Android APK has **not** been built or tested yet. Building requires Unity Android Build Support and a valid Unity Editor license in the build environment. The Unity Editor importers and scene builder also still need an actual Unity Editor validation pass.
