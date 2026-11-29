from pathlib import Path
import shutil

ROOT = Path("work/unity_export")
ASSETS = Path("Assets/OriginalExtracted")

MAPPINGS = [
    ("Sprite", "Art/Sprites"),
    ("Texture2D", "Art/Textures"),
    ("Mesh", "Models/Meshes"),
    ("SkinnedMeshRenderer", "Models/SkinnedMeshes"),
    ("AudioClip", "Audio"),
    ("ReferencedSprite", "Art/ReferencedSprites"),
]

for source_name, target_name in MAPPINGS:
    source = ROOT / source_name
    target = ASSETS / target_name
    target.mkdir(parents=True, exist_ok=True)
    count = 0
    if source.exists():
        for item in source.iterdir():
            if item.is_file():
                shutil.copy2(item, target / item.name)
                count += 1
    print(f"{source_name}: copied {count} files to {target}")

metadata = [
    "unity_object_inventory.csv",
    "unity_script_inventory.csv",
    "unity_hierarchy_inventory.csv",
    "unity_component_links.csv",
    "unity_skinned_mesh_inventory.csv",
    "unity_ui_component_inventory.csv",
    "unity_renderer_inventory.csv",
    "type_summary.txt",
    "extraction_errors.csv",
]
meta_dir = ASSETS / "SourceData"
meta_dir.mkdir(parents=True, exist_ok=True)
for filename in metadata:
    source = ROOT / filename
    if source.exists():
        shutil.copy2(source, meta_dir / filename)
        print(f"Copied metadata: {filename}")

(ASSETS / "README.md").write_text(
    "# Extracted original Unity assets\n\n"
    "Generated from the supplied Fishing Frenzy Unity data archive. "
    "PNG sprites/textures, OBJ mesh exports, WAV samples, and CSV inventories "
    "are source material for reconstruction. These exports do not restore "
    "the original Unity scenes, prefab links, complete rigging, animation "
    "controllers, or compiled IL2CPP gameplay code.\n",
    encoding="utf-8",
)
