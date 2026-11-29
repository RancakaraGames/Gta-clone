# Fishing Frenzy Unity reconstruction

This folder is the Unity 2022.3 project workspace. The supplied original APK identifies Unity 2022.3.62f2 and IL2CPP.

Run the GitHub Actions workflow **Build Fishing Frenzy Unity project** to extract the supplied original game-data archive and package import-ready PNG sprites/textures, OBJ mesh exports, WAV samples, and CSV inventories into a downloadable Unity project ZIP. The extracted binary assets are generated as a workflow artifact rather than duplicated in Git history.

**Status:** this is a reconstruction workspace, not the recovered original playable project. The APK does not contain editable C# source. Original scenes, prefab references, complete rigging/animation controllers, and gameplay logic still need to be reconstructed and validated.

## Unity Editor asset gallery

After extracting the ZIP and opening it in Unity 2022.3.62f2, wait for asset import to finish. Choose **Fishing Frenzy → Build Original Asset Gallery** from the Unity menu. The editor tool configures extracted PNG textures as sprites and generates `Assets/Scenes/OriginalAssetGallery.unity` with a scrollable sprite browser. This is an asset-inspection scene, not the original playable lobby or battle scene.
