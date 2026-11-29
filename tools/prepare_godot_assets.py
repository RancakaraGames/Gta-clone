# Rebuilds Godot-ready assets and the original battle UI prefab scene from Unity inventories.
# Trigger full extraction and rebuild with unique Godot resource IDs.
from pathlib import Path
from PIL import Image
import csv
import shutil

ROOT = Path("work/unity_export")
DEST = Path("assets/original")
KINDS = [("Sprite", "sprites"), ("Texture2D", "textures")]
rows = []

for source_kind, dest_kind in KINDS:
    source_dir = ROOT / source_kind
    target_dir = DEST / dest_kind
    target_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(source_dir.glob("*.png"))
    for src in files:
        target = target_dir / (src.stem + ".webp")
        with Image.open(src) as image:
            image.convert("RGBA").save(target, "WEBP", quality=88, method=0)
        rows.append((source_kind, str(src), str(target), src.stat().st_size, target.stat().st_size))
    print(f"{source_kind}: converted {len(files)} images")

for source_kind, dest_kind in [("Mesh", "models"), ("SkinnedMeshRenderer", "models/skinned"), ("AudioClip", "audio"), ("ReferencedSprite", "sprites")]:
    source_dir = ROOT / source_kind
    target_dir = DEST / dest_kind
    target_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in source_dir.iterdir() if p.is_file())
    for src in files:
        target = target_dir / src.name
        shutil.copy2(src, target)
        rows.append((source_kind, str(src), str(target), src.stat().st_size, target.stat().st_size))
    print(f"{source_kind}: copied {len(files)} files")

for metadata_name in [
    "unity_script_inventory.csv",
    "unity_hierarchy_inventory.csv",
    "unity_component_links.csv",
    "unity_ui_component_inventory.csv",
    "unity_renderer_inventory.csv",
]:
    source = ROOT / metadata_name
    if source.exists():
        shutil.copy2(source, DEST / metadata_name)
        print(f"Copied {metadata_name}")

# Build a cross-bundle map from Unity UI components to their referenced sprites.
object_inventory_path = ROOT / "unity_object_inventory.csv"
script_inventory_path = ROOT / "unity_script_inventory.csv"
ui_inventory_path = ROOT / "unity_ui_component_inventory.csv"
if object_inventory_path.exists() and script_inventory_path.exists() and ui_inventory_path.exists():
    with object_inventory_path.open(encoding="utf-8", newline="") as f:
        object_rows = list(csv.DictReader(f))
    with script_inventory_path.open(encoding="utf-8", newline="") as f:
        script_rows = list(csv.DictReader(f))
    with ui_inventory_path.open(encoding="utf-8", newline="") as f:
        ui_rows = list(csv.DictReader(f))

    gameobject_names = {
        (row["bundle"], row["path_id"]): row["object_name"]
        for row in object_rows if row["type"] == "GameObject"
    }
    script_classes = {
        (row["bundle"], row["path_id"]): row["class_name"]
        for row in script_rows if row["class_name"]
    }
    sprite_files = {}
    for row in object_rows:
        if row["type"] == "Sprite" and row["exported_file"]:
            sprite_files.setdefault(
                row["path_id"],
                "assets/original/sprites/" + Path(row["exported_file"]).name.replace(".png", ".webp")
            )

    mapping_path = DEST / "ui_asset_mapping.csv"
    mapped = []
    for row in ui_rows:
        component_class = script_classes.get((row["bundle"], row["script_path_id"]), "")
        sprite_file = ("assets/original/sprites/" + Path(row["sprite_export_file"]).name.replace(".png", ".webp")) if row.get("sprite_export_file") else sprite_files.get(row["sprite_path_id"], "")
        text_content = row["text_content"]
        if component_class in {"Image", "RawImage", "Text", "LanguageText", "LanguageImage", "Button", "TextGradient", "Gradient2"} or sprite_file or text_content:
            mapped.append((
                row["bundle"],
                row["gameobject_path_id"],
                gameobject_names.get((row["bundle"], row["gameobject_path_id"]), ""),
                component_class,
                row["component_path_id"],
                text_content,
                row["sprite_path_id"],
                sprite_file,
                row["font_size"],
                row["color"],
                row["image_type"],
                row["target_graphic_path_id"],
            ))
    with mapping_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bundle", "gameobject_path_id", "gameobject_name", "component_class", "component_path_id", "text_content", "sprite_path_id", "godot_sprite_file", "font_size", "color", "image_type", "target_graphic_path_id"])
        writer.writerows(mapped)
    print(f"Created UI asset mapping with {len(mapped)} component rows")

for filename in ["unity_object_inventory.csv", "unity_script_inventory.csv", "unity_hierarchy_inventory.csv", "unity_component_links.csv", "unity_skinned_mesh_inventory.csv", "unity_ui_component_inventory.csv", "unity_renderer_inventory.csv", "type_summary.txt", "extraction_errors.csv"]:
    source_file = ROOT / filename
    if source_file.exists():
        shutil.copy2(source_file, DEST / filename)
        print(f"Copied {filename}")


# Resolve MonoBehaviour script references to their original MonoScript names.
object_inventory = ROOT / "unity_object_inventory.csv"
component_inventory = ROOT / "unity_script_inventory.csv"
if object_inventory.exists() and component_inventory.exists():
    import re
    script_names = {}
    with object_inventory.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("type") == "MonoScript":
                script_names[(row.get("bundle", ""), row.get("path_id", ""))] = row.get("object_name", "")
    mapped_rows = []
    with component_inventory.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            refs = row.get("references_or_execution_order", "")
            ref_values = dict(part.strip().split("=", 1) for part in refs.split(";") if "=" in part)
            if "script_path_id" in ref_values:
                script_id = ref_values["script_path_id"]
                mapped_rows.append([
                    row.get("bundle", ""), row.get("path_id", ""),
                    script_id, script_names.get((row.get("bundle", ""), script_id), "UNRESOLVED"),
                    ref_values.get("gameobject_path_id", "")
                ])
    with (DEST / "unity_component_map.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bundle", "component_path_id", "script_path_id", "script_name", "gameobject_path_id"])
        writer.writerows(mapped_rows)
    print(f"Resolved {len(mapped_rows)} MonoBehaviour script references")


# Build a readable sprite catalog that links Godot files to original Unity names.
if object_inventory.exists():
    sprite_rows = []
    with object_inventory.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("type") == "Sprite" and row.get("exported_file"):
                source_name = Path(row["exported_file"]).name
                godot_name = source_name.rsplit(".", 1)[0] + ".webp"
                godot_dir = "sprites"
                target = DEST / godot_dir / godot_name
                if target.exists():
                    sprite_rows.append([
                        row.get("bundle", ""), row.get("path_id", ""),
                        row.get("object_name", ""), str(target.relative_to(Path(".")))
                    ])
    with (DEST / "sprite_catalog.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bundle", "unity_path_id", "unity_sprite_name", "godot_path"])
        writer.writerows(sprite_rows)
    fish_rows = [row for row in sprite_rows if row[2].lower().startswith(("tj_", "fishavatar", "fish_"))]
    with (DEST / "fish_sprite_catalog.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bundle", "unity_path_id", "unity_sprite_name", "godot_path"])
        writer.writerows(fish_rows)
    print(f"Catalogued {len(sprite_rows)} original sprites; {len(fish_rows)} fish-related sprites")

index_path = DEST / "asset_index.csv"
with index_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["kind", "source_file", "godot_file", "source_bytes", "output_bytes"])
    writer.writerows(rows)

total_source = sum(row[3] for row in rows)
total_output = sum(row[4] for row in rows)
print(f"Total exported files: {len(rows)}")
print(f"Source bytes: {total_source / 1024 / 1024:.1f} MiB")
print(f"Godot-ready bytes: {total_output / 1024 / 1024:.1f} MiB")


# Map original SpriteRenderer components (including cannon/battlefield props) to Godot sprite files.
renderer_inventory_path = ROOT / "unity_renderer_inventory.csv"
if renderer_inventory_path.exists() and object_inventory_path.exists():
    with renderer_inventory_path.open(encoding="utf-8", newline="") as f:
        renderer_rows = list(csv.DictReader(f))
    with object_inventory_path.open(encoding="utf-8", newline="") as f:
        object_rows = list(csv.DictReader(f))
    sprite_files = {
        (row["bundle"], row["path_id"]): "assets/original/sprites/" + Path(row["exported_file"]).name.replace(".png", ".webp")
        for row in object_rows
        if row["type"] == "Sprite" and row["exported_file"]
    }
    mapped = []
    for row in renderer_rows:
        if row["renderer_type"] != "SpriteRenderer":
            continue
        mapped.append([
            row["bundle"], row["gameobject_path_id"], row["object_name"],
            row["path_id"], row["sprite_path_id"],
            sprite_files.get((row["bundle"], row["sprite_path_id"]), ""),
            ("assets/original/sprites/" + Path(row["sprite_export_file"]).name.replace(".png", ".webp")) if row.get("sprite_export_file") else "",
            row["sorting_order"], row["flip_x"], row["flip_y"], row["color"]
        ])
    with (DEST / "unity_sprite_renderer_map.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bundle", "gameobject_path_id", "renderer_name", "renderer_path_id", "sprite_path_id", "godot_sprite_file", "referenced_sprite_file", "sorting_order", "flip_x", "flip_y", "color"])
        writer.writerows(mapped)
    print(f"Mapped {len(mapped)} original SpriteRenderer components")
