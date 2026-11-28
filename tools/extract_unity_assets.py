from pathlib import Path
import csv
import re
import traceback
import UnityPy

SOURCE = Path("work/extracted/com.weile.bygame/files/Bundles")
OUT = Path("work/unity_export")
OUT.mkdir(parents=True, exist_ok=True)

def safe_name(value, fallback):
    value = str(value or fallback)
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return (value[:100] or fallback)

rows = []
errors = []
counts = {}

bundle_files = sorted(p for p in SOURCE.rglob("*") if p.is_file())
for bundle in bundle_files:
    try:
        env = UnityPy.load(str(bundle))
    except Exception as exc:
        errors.append((str(bundle), "BUNDLE_LOAD", repr(exc)))
        continue

    for obj in env.objects:
        typ = getattr(obj.type, "name", str(obj.type))
        try:
            data = obj.read()
            obj_name = getattr(data, "name", "") or f"{typ}_{obj.path_id}"
            name = safe_name(obj_name, f"{typ}_{obj.path_id}")
            base = OUT / typ
            base.mkdir(parents=True, exist_ok=True)
            prefix = f"{bundle.stem}_{obj.path_id}_{name}"
            exported = ""

            if typ in ("Texture2D", "Sprite"):
                image = getattr(data, "image", None)
                if image is not None:
                    target = base / f"{prefix}.png"
                    image.save(target)
                    exported = str(target)
            elif typ == "AudioClip":
                samples = getattr(data, "samples", {}) or {}
                for sample_name, sample in samples.items():
                    sample_file = safe_name(sample_name, f"{prefix}.audio")
                    target = base / f"{prefix}_{sample_file}"
                    if hasattr(sample, "save"):
                        sample.save(str(target))
                    elif isinstance(sample, (bytes, bytearray)):
                        target.write_bytes(sample)
                    else:
                        continue
                    exported = str(target)
            elif typ == "TextAsset":
                raw = getattr(data, "script", b"")
                if isinstance(raw, str):
                    raw = raw.encode("utf-8", errors="replace")
                if raw:
                    target = base / f"{prefix}.txt"
                    target.write_bytes(raw)
                    exported = str(target)
            elif typ == "Mesh":
                try:
                    mesh_text = data.export()
                    if isinstance(mesh_text, str) and mesh_text.strip():
                        target = base / f"{prefix}.obj"
                        target.write_text(mesh_text, encoding="utf-8")
                        exported = str(target)
                except Exception:
                    pass

            rows.append((bundle.name, typ, obj.path_id, obj_name, exported))
            counts[typ] = counts.get(typ, 0) + 1
        except Exception as exc:
            errors.append((bundle.name, f"{typ}:{obj.path_id}", repr(exc)))

with (OUT / "unity_object_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "type", "path_id", "object_name", "exported_file"])
    w.writerows(rows)

with (OUT / "extraction_errors.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "object", "error"])
    w.writerows(errors)

with (OUT / "type_summary.txt").open("w", encoding="utf-8") as f:
    f.write(f"Bundles scanned: {len(bundle_files)}\n")
    f.write(f"Objects inventoried: {len(rows)}\n")
    f.write(f"Export errors: {len(errors)}\n\n")
    for typ, count in sorted(counts.items()):
        f.write(f"{typ}: {count}\n")

print(f"Bundles scanned: {len(bundle_files)}")
print(f"Objects inventoried: {len(rows)}")
print(f"Export errors: {len(errors)}")
for typ, count in sorted(counts.items()):
    print(f"{typ}: {count}")
