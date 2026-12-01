from pathlib import Path
import csv
import shutil

ROOT = Path("work/unity_export")
OUT = ROOT / "Fish308Rig"
OUT.mkdir(parents=True, exist_ok=True)

def read_csv(name):
    with (ROOT / name).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))

links = read_csv("unity_fish_animator_link_report.csv")
renderers = {r["renderer_path_id"]: r for r in read_csv("unity_skinned_mesh_inventory.csv")}
selected = {}
for row in links:
    name = row.get("renderer_gameobject_name", "")
    if not name.startswith("Fish_100000308"):
        continue
    renderer_id = row.get("skinned_renderer_path_id", "")
    if renderer_id in renderers:
        selected[renderer_id] = (name, renderers[renderer_id])

if len(selected) < 4:
    raise SystemExit(f"Expected four Fish308 skinned renderer variants; found {len(selected)}")

copied = []
for renderer_id, (name, row) in sorted(selected.items(), key=lambda item: item[1][0]):
    source = Path(row.get("exported_file", ""))
    if not source.is_file():
        raise SystemExit(f"Missing exported skinned mesh for {name}: {source}")
    target = OUT / f"{name}.obj"
    shutil.copy2(source, target)
    copied.append((name, renderer_id, row.get("mesh_path_id", ""), target.stat().st_size))

if len({item[0] for item in copied}) != 4:
    raise SystemExit(f"Expected four distinct Fish308 variants; got {[x[0] for x in copied]}")

with (OUT / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["gameobject_name", "renderer_path_id", "mesh_path_id", "obj_file", "size_bytes"])
    writer.writerows(copied)

(OUT / "README.txt").write_text(
    "Fish308 skinned-mesh geometry extracted from the supplied original Unity bundles.\n"
    "Four variants are included: base, ice, weapon, and ice weapon.\n"
    "The accompanying artifact also contains Fish308 skin weights, bind poses, bone hashes, "
    "hierarchy inventory, renderer links, and decoded animation tracks.\n"
    "OBJ exports contain geometry only; they do not preserve Unity skinning, bind poses, "
    "materials, prefab links, or gameplay. Rebuild those from the supplied metadata in Unity.\n",
    encoding="utf-8",
)
print(f"Packaged {len(copied)} Fish308 skinned meshes ({sum(x[3] for x in copied)} bytes).")
for item in copied:
    print(item)
