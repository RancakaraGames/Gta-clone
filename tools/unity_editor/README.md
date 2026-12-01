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

The idle clip is configured to loop; stand_by_1 and stand_by_2 are not looped.
The clips include resolved Transform position, quaternion rotation, and scale
curves. Unresolved path bindings and non-Transform bindings are skipped and
reported. Assign the clips to a controller and test them on the matching rig.

The original archive does not include the full original scenes, prefabs,
controller, or compiled gameplay source. This importer does not create a
playable fishing game or an APK by itself.
