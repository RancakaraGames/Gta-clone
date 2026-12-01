from pathlib import Path
import shutil

ROOT=Path("work/unity_export")
ASSETS=Path("Assets/OriginalExtracted")
MAPPINGS=[("Sprite","Art/Sprites"),("Texture2D","Art/Textures"),("Mesh","Models/Meshes"),
("SkinnedMeshRenderer","Models/SkinnedMeshes"),("AudioClip","Audio"),("ReferencedSprite","Art/ReferencedSprites")]
for source_name,target_name in MAPPINGS:
    source=ROOT/source_name; target=ASSETS/target_name; target.mkdir(parents=True,exist_ok=True); count=0
    if source.exists():
        for item in source.iterdir():
            if item.is_file(): shutil.copy2(item,target/item.name); count+=1
    print(f"{source_name}: copied {count} files to {target}")
metadata=["unity_object_inventory.csv","unity_script_inventory.csv","unity_hierarchy_inventory.csv",
"unity_component_links.csv","unity_skinned_mesh_inventory.csv","unity_mesh_skinning_inventory.csv",
"unity_mesh_skin_weights.csv","unity_mesh_bind_poses.csv","unity_mesh_bone_hashes.csv",
"unity_mesh_vertex_stream_inventory.csv","unity_animation_inventory.csv","unity_animation_detail.csv",
"unity_mesh_schema_inventory.csv","unity_ui_component_inventory.csv","unity_renderer_inventory.csv",
"unity_fish308_animation_curves.csv","unity_fish308_animation_decode_summary.csv",
"unity_fish308_animation_tracks.json","type_summary.txt","extraction_errors.csv"]
meta=ASSETS/"SourceData"; meta.mkdir(parents=True,exist_ok=True)
for filename in metadata:
    source=ROOT/filename
    if source.exists(): shutil.copy2(source,meta/filename); print("Copied metadata:",filename)
# Preserve the four aligned OBJ exports consumed by the Fish308 skinned-mesh importer.
fish_rig_source=ROOT/"Fish308Rig"
fish_rig_target=ASSETS/"Models"/"Fish308Rig"
fish_rig_target.mkdir(parents=True,exist_ok=True)
if fish_rig_source.exists():
    for item in fish_rig_source.iterdir():
        if item.is_file() and item.suffix.lower() in {".obj",".csv",".txt"}:
            shutil.copy2(item,fish_rig_target/item.name)
            print("Copied Fish308 geometry:",fish_rig_target/item.name)
source_root=Path("work/extracted/com.weile.bygame/files")
log=source_root/"ClientLog"/"fishing.txt"
if log.exists(): shutil.copy2(log,meta/"fishing_runtime_log.txt")
bundles=source_root/"Bundles"
if bundles.exists():
    manifest=bundles/"versions.json"
    if manifest.exists(): shutil.copy2(manifest,meta/manifest.name)
    for source in bundles.glob("build_*.json"): shutil.copy2(source,meta/source.name)
for source, target_name in [(ROOT/"Fish308Rig"/"rig_hierarchy.json","fish308_rig_hierarchy.json"),(ROOT/"Fish308Rig"/"skinning_data.json","fish308_skinning_data.json")]:
    if source.exists():
        shutil.copy2(source,meta/target_name)
        print("Copied Fish308 reconstruction metadata:",meta/target_name)
for editor_name in ["Fish308AnimationImporter.cs","Fish308RigHierarchyImporter.cs","Fish308SkinnedMeshImporter.cs","Fish308AnimatorControllerBuilder.cs"]:
    editor_source=Path("tools/unity_editor")/editor_name
    editor_target=Path("Assets/Editor")/editor_name
    if editor_source.exists():
        editor_target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(editor_source,editor_target)
        print("Installed Unity editor importer:",editor_target)
(ASSETS/"README.md").write_text("# Extracted original Unity assets\n\n"
"Generated from the supplied Fishing Frenzy Unity data archive. PNG sprites/textures, OBJ mesh exports, "
"WAV samples, CSV inventories, and decoded Fish308 animation data are reconstruction source material. "
"They do not restore the original scenes, prefab links, original animation controllers, or compiled IL2CPP gameplay code.\n",encoding="utf-8")
