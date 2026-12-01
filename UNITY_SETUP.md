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

## Android APK build

The repository now has an optional GitHub Actions Android build job. It is intentionally disabled until a Unity license is configured, so extraction runs do not fail or waste build minutes.

1. Run **Actions → Request Unity Personal License Activation File**.
2. Download the `unity-personal-activation-file` artifact. It contains a `.alf` request file.
3. Follow Unity/GameCI's current activation process to obtain a `.ulf` license file. Upload the `.alf` at [Unity manual license activation](https://license.unity3d.com/manual) if Personal activation is offered; Unity's current licensing flow may restrict manual Personal activation, so this step is not guaranteed.
4. In GitHub repository **Settings → Secrets and variables → Actions**, add `UNITY_LICENSE` with the full contents of the `.ulf` file. Add `UNITY_EMAIL` and `UNITY_PASSWORD` only as GitHub secrets if the GameCI activation flow requests them. Never commit or send these credentials in chat.
5. Add repository Actions variable `ENABLE_ANDROID_BUILD` with value `true`.
6. Re-run the extraction workflow. It will prepare the Unity project and then build/upload `fishing-frenzy-android-apk` if the license works.

The build script reconstructs the Fish308 prefabs and animation controller, generates the MVP scene, then asks Unity to build an ARM64 Android APK. The APK is not available until a real licensed Unity build succeeds.
