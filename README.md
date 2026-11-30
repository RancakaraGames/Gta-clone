# Fishing Frenzy — Unity reconstruction

This branch is the Unity 2022.3 reconstruction workspace for the supplied Fishing Frenzy: Sea World game data. The original APK identifies Unity 2022.3.62f2 and IL2CPP.

## What is recovered

- The original com.weile.bygame.zip archive from release tag Vroyal is checksum-verified before extraction.
- The previous extraction pass inventoried 75 Unity bundles and 13,677 Unity objects.
- Extracted source material includes Sprite/Texture2D images, static/skinned mesh geometry exports, audio samples, and Unity hierarchy/component/UI inventories.
- Skinned-renderer exports preserve bone Transform path IDs and record mesh bind-pose/bone-hash metadata when exposed by UnityPy; the report cross-checks those references against recovered hierarchies.
- The Unity project skeleton uses the same Unity 2022.3.62f2 editor line identified from the APK.

## Build the Unity project archive

Open Actions → Build Fishing Frenzy Unity project → Run workflow on branch fishing-frenzy-unity. The workflow extracts the original archive and creates a downloadable FishingFrenzy-Unity-Project.zip artifact containing PNG, OBJ, WAV, and CSV source material arranged under Assets/OriginalExtracted.

## Important limitations

This is not yet the original playable Unity project. The supplied APK is compiled with IL2CPP and does not include the editable original C# source. Extracted meshes are geometry exports and do not automatically restore original rigging, materials, animation controllers, scene files, prefab references, or gameplay behavior. Those parts must be reconstructed and tested in Unity.

The original Godot work is preserved separately on branch fishing-frenzy-godot; this branch is the Unity path.


### Fish rig extraction update

The extraction pipeline now records Unity Mesh skinning data when UnityPy exposes it:
- Per-mesh bind-pose and bone metadata counts
- Per-vertex four-influence bone indices and weights in `unity_mesh_skin_weights.csv`
- Vertex count and non-zero influence counts for auditing

These records are diagnostic source data, not a completed rig. The Unity editor reconstruction must still validate the mesh, bone ordering, bind poses, materials, and animation assets before any fish can be called playable.


### Mesh schema diagnostics

The extraction now captures the public UnityPy Mesh attributes and serialized type-tree keys, including fields whose names contain skin, bone, bind, vertex, weight, or index. This helps determine whether the original archive stores rigging data under a different schema. The diagnostic CSV does not itself restore a rig.
