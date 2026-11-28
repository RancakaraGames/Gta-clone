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

for source_kind, dest_kind, extension in [
    ("Mesh", "models", ".obj"),
    ("AudioClip", "audio", None),
]:
    source_dir = ROOT / source_kind
    target_dir = DEST / dest_kind
    target_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in source_dir.iterdir() if p.is_file())
    for src in files:
        target = target_dir / src.name
        shutil.copy2(src, target)
        rows.append((source_kind, str(src), str(target), src.stat().st_size, target.stat().st_size))
    print(f"{source_kind}: copied {len(files)} files")

script_inventory = ROOT / "unity_script_inventory.csv"
if script_inventory.exists():
    shutil.copy2(script_inventory, DEST / "unity_script_inventory.csv")
    print("Copied Unity script/component inventory")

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

# Rebuild the exported Unity metadata and model/audio copies with the same source checksum.
