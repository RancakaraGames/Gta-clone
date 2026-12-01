from pathlib import Path
import csv
import json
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


# Export a complete named transform hierarchy for the Fish308 Animator root.
hierarchy = read_csv("unity_hierarchy_inventory.csv")
components = read_csv("unity_component_links.csv")
links = read_csv("unity_fish_animator_link_report.csv")
names = {(r["bundle"], r["gameobject_path_id"]): r["gameobject_name"] for r in components}
bundle = "25f18528e85b4768f986e02b37caa959.unity3d"
fish_links = [r for r in links if r["bundle"] == bundle and r["animator_gameobject_name"] == "Fish308"]
if not fish_links:
    raise SystemExit("Fish308 Animator root was not found")
root_ids = sorted({r["animator_transform_path_id"] for r in fish_links})
all_rows = [r for r in hierarchy if r["bundle"] == bundle]
by_id = {r["transform_path_id"]: r for r in all_rows}
included = set()
for root_id in root_ids:
    if root_id not in by_id:
        raise SystemExit(f"Animator root transform missing: {root_id}")
    stack = [root_id]
    while stack:
        current = stack.pop()
        if current in included or current not in by_id:
            continue
        included.add(current)
        stack.extend(x for x in by_id[current]["child_transform_path_ids"].split(";") if x)
rig_transforms = []
for transform_id in sorted(included):
    row = by_id[transform_id]
    rig_transforms.append({
        "transform_id": transform_id,
        "gameobject_id": row["gameobject_path_id"],
        "name": names.get((bundle, row["gameobject_path_id"]), "Unnamed"),
        "parent_transform_id": row["parent_transform_path_id"],
        "local_position": row["local_position"],
        "local_rotation": row.get("local_rotation", ""),
        "local_scale": row["local_scale"],
    })
fish_renderers = []
for row in links:
    if row["bundle"] == bundle and row["animator_gameobject_name"] == "Fish308":
        fish_renderers.append({
            "gameobject_name": row["renderer_gameobject_name"],
            "renderer_path_id": row["skinned_renderer_path_id"],
            "mesh_path_id": row["mesh_path_id"],
            "root_bone_transform_id": row["root_bone_transform_path_id"],
            "bone_count": int(row["bone_count"]),
            "bone_transform_ids": next(
                (x["bone_transform_path_ids"].split(";") for x in read_csv("unity_skinned_mesh_inventory.csv")
                 if x["bundle"] == bundle and x["renderer_path_id"] == row["skinned_renderer_path_id"]), []
            ),
        })
if not rig_transforms or not any(x["local_rotation"] for x in rig_transforms):
    raise SystemExit("Fish308 hierarchy rotation data is missing")
(OUT / "rig_hierarchy.json").write_text(json.dumps({
    "format": "fish308-rig-hierarchy-v1",
    "animator_root_transform_ids": root_ids,
    "transforms": rig_transforms,
    "skinned_renderers": fish_renderers,
}, separators=(",", ":")), encoding="utf-8")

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
    "The accompanying artifact also contains Fish308 skin weights, bind poses, bone hashes, named transform hierarchy and renderer links, "
    "hierarchy inventory, renderer links, and decoded animation tracks.\n"
    "OBJ exports contain geometry only; they do not preserve Unity skinning, bind poses, "
    "materials, prefab links, or gameplay. Rebuild those from the supplied metadata in Unity.\n",
    encoding="utf-8",
)
print(f"Packaged {len(copied)} Fish308 skinned meshes ({sum(x[3] for x in copied)} bytes).")
for item in copied:
    print(item)
