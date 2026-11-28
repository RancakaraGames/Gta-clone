from pathlib import Path
from PIL import Image
import csv

ROOT = Path("work/unity_export")
DEST = Path("assets/original")
KINDS = [("Sprite", "sprites"), ("Texture2D", "textures")]
rows = []

for source_kind, dest_kind in KINDS:
    source_dir = ROOT / source_kind
    target_dir = DEST / dest_kind
    target_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(source_dir.glob("*.png"))
    for i, src in enumerate(files, 1):
        target = target_dir / (src.stem + ".webp")
        with Image.open(src) as image:
            image.convert("RGBA").save(target, "WEBP", quality=88, method=0)
        rows.append((source_kind, str(src), str(target), src.stat().st_size, target.stat().st_size))
    print(f"{source_kind}: converted {len(files)} images")

index_path = DEST / "asset_index.csv"
with index_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["kind", "source_file", "godot_file", "source_bytes", "webp_bytes"])
    writer.writerows(rows)

total_source = sum(row[3] for row in rows)
total_webp = sum(row[4] for row in rows)
print(f"Total images: {len(rows)}")
print(f"PNG source: {total_source / 1024 / 1024:.1f} MiB")
print(f"WebP output: {total_webp / 1024 / 1024:.1f} MiB")

# Source image conversion is intentionally lossless in alpha and optimized for mobile loading.
