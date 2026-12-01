# Fish308 animation importer

The editor utility converts decoded Fish308 Transform channels into Unity
AnimationClip assets. It is copied into `Assets/Editor` by
`tools/prepare_unity_project.py`.

1. Run the GitHub asset extraction workflow and download its
   `fishing-frenzy-animation-analysis` artifact.
2. Place the extracted data in `work/unity_export`.
3. Run `python tools/prepare_unity_project.py` from the Unity project root.
4. Open Unity and choose **Fishing Frenzy → Import Fish308 Animation Clips**.
5. Select `work/unity_export/unity_fish308_animation_tracks.json`.
6. Unity creates `.anim` assets under `Assets/Animations/Fish308`.
7. If the skinned prefabs already exist, the importer also creates and assigns a controller automatically. Otherwise run **Fishing Frenzy → Build And Assign Fish308 Animator Controller** after creating the prefabs.

The idle clip is configured to loop; stand_by_1 and stand_by_2 are not looped.
The clips include resolved Transform position, quaternion rotation, and scale
curves. Unresolved path bindings and non-Transform bindings are skipped and
reported. Assign the clips to a controller and test them on the matching rig.

The original archive does not include the full original scenes, prefabs,
controller, or compiled gameplay source. This importer does not create a
playable fishing game or an APK by itself.


## Reconstructed skinned prefabs

1. Extract the workflow artifact ZIP so `Fish308Rig/rig_hierarchy.json`, `Fish308Rig/skinning_data.json`, and the four OBJ files are together in one folder.
2. In Unity choose **Fishing Frenzy → Build Fish308 Skinned Prefabs** and select the rig JSON, skinning JSON, then the `Fish308Rig` folder containing the OBJ files.
3. Unity creates separate `Fish308_Original_A` and `Fish308_Original_B` prefabs. The ice meshes are kept as inactive alternate skins; the regular body and weapon meshes remain available.
4. Import the animation clips. The controller builder assigns the looping idle and triggered standby clips to any generated prefabs.

These editor tools are reconstruction utilities and still require validation in Unity Editor before an Android build.
