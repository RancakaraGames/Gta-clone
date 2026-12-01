from pathlib import Path
import ast, csv, json

ROOT = Path("work/unity_export")
RIG = ROOT / "Fish308Rig"
OUT = RIG / "skinning_data.json"

def rows(name):
    with (ROOT / name).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

hier = json.loads((RIG / "rig_hierarchy.json").read_text(encoding="utf-8"))
known = {x["transform_id"] for x in hier["transforms"]}
weight_rows = rows("unity_mesh_skin_weights.csv")
bind_rows = rows("unity_mesh_bind_poses.csv")
inventory = rows("unity_skinned_mesh_inventory.csv")
renderers = []
for renderer in hier["skinned_renderers"]:
    name = renderer["gameobject_name"]
    inv = next((r for r in inventory if r["renderer_path_id"] == renderer["renderer_path_id"]), None)
    if inv is None:
        raise SystemExit("Missing renderer inventory row: " + renderer["renderer_path_id"])
    mesh_id = inv["mesh_path_id"]
    mesh_weights = [r for r in weight_rows if r["mesh_path_id"] == mesh_id]
    mesh_bind = [r for r in bind_rows if r["mesh_path_id"] == mesh_id]
    bones = renderer["bone_transform_ids"]
    if len(bones) != int(renderer["bone_count"]) or not all(x in known for x in bones):
        raise SystemExit("Bone mapping incomplete for " + name)
    expected = 6596 if "wuqi" in name else 14234
    if len(mesh_weights) != expected or len(mesh_bind) != len(bones):
        raise SystemExit(f"Data mismatch for {name}: weights={len(mesh_weights)}, bindposes={len(mesh_bind)}, bones={len(bones)}")
    weights = []
    for i, r in enumerate(mesh_weights):
        if int(r["vertex_index"]) != i:
            raise SystemExit(f"Non-contiguous weight vertices for {name} at {i}")
        row = []
        for j in range(4):
            bi, w = int(r[f"bone_index_{j}"]), float(r[f"weight_{j}"])
            if bi < 0 or bi >= len(bones):
                raise SystemExit(f"Bone index out of range for {name}: {bi}")
            row.extend([bi, w])
        weights.append(row)
    bindposes = []
    for r in sorted(mesh_bind, key=lambda x: int(x["bind_pose_index"])):
        m = ast.literal_eval(r["matrix"])
        bindposes.append([float(m[f"e{row}{col}"]) for row in range(4) for col in range(4)])
    renderers.append({
        "name": name,
        "renderer_path_id": renderer["renderer_path_id"],
        "mesh_path_id": mesh_id,
        "gameobject_id": inv["gameobject_path_id"],
        "exported_file": name + ".obj",
        "root_bone_transform_id": renderer["root_bone_transform_id"],
        "bone_transform_ids": bones,
        "vertex_count": len(weights),
        "bone_count": len(bones),
        "weights": [value for row in weights for value in row],
        "bindposes": [value for matrix in bindposes for value in matrix],
    })
payload = {
    "format": "fish308-skinning-data-v1",
    "coordinate_note": "Skin weights and bind poses preserve Unity source vertex and bone ordering.",
    "renderers": renderers,
}
OUT.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")
print(f"Packaged {len(renderers)} Fish308 renderer skinning maps ({OUT.stat().st_size} bytes).")
for x in renderers:
    print(x["name"], "vertices=", x["vertex_count"], "bones=", x["bone_count"])
