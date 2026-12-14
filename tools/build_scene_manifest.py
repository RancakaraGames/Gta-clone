#!/usr/bin/env python3
"""Build a best-effort scene manifest, using Transform records even when GameObject
metadata could not be decoded by UnityPy."""
import json
import re
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: build_scene_manifest.py <ExportedProject>")

PROJECT = Path(sys.argv[1]).resolve()
ROOT = PROJECT / "Assets" / "Recovered"
META = ROOT / "Metadata" / "Objects"
OUT = ROOT / "Metadata" / "scene_manifest.json"

def refs(value):
    """Yield PPtr path IDs from UnityPy's parsed dictionaries."""
    if isinstance(value, dict):
        if "m_PathID" in value:
            try:
                yield int(value["m_PathID"])
            except (TypeError, ValueError):
                pass
        else:
            for child in value.values():
                yield from refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from refs(child)

def first_ref(value):
    return next(refs(value), 0)

def vec(value, default):
    if not isinstance(value, dict):
        return default
    return [float(value.get(k, default[i])) for i, k in enumerate(("x", "y", "z"))]

def quat(value):
    if not isinstance(value, dict):
        return [0.0, 0.0, 0.0, 1.0]
    return [float(value.get(k, d)) for k, d in zip(("x", "y", "z", "w"), (0, 0, 0, 1))]

def safe_name(value):
    return re.sub(r'[\\/:*?"<>|\\x00-\\x1f]+', "_", str(value or "unnamed")).strip(" ._") or "unnamed"

records = []
lookup = {}
for path in META.glob("*.json"):
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        continue
    if not all(key in item for key in ("source", "path_id", "type", "data")):
        continue
    record = {
        "source": str(item["source"]),
        "path_id": int(item["path_id"]),
        "type": str(item["type"]),
        "name": str(item.get("name") or item["type"]),
        "data": item["data"] if isinstance(item["data"], dict) else {},
    }
    records.append(record)
    lookup[(record["source"], record["path_id"])] = record

# The extractor prefixes OBJ files with the source file's sanitized basename.
mesh_files = {}
for path in (ROOT / "Meshes").rglob("*.obj"):
    match = re.search(r"__(-?\d+)\.obj$", path.name)
    if not match:
        continue
    path_id = int(match.group(1))
    prefix = path.name.split("__", 1)[0]
    for source in {record["source"] for record in records}:
        if safe_name(Path(source).name) == prefix:
            mesh_files[(source, path_id)] = "Assets/Recovered/Meshes/" + path.name

gameobjects = {
    (record["source"], record["path_id"]): record
    for record in records if record["type"] == "GameObject"
}
transforms = [
    record for record in records
    if record["type"] in ("Transform", "RectTransform")
]

# Components are linked through their m_GameObject pointer. This works even when
# the corresponding GameObject's own type tree was not exported.
components_by_go = {}
for record in records:
    if record["type"] in ("GameObject", "Transform", "RectTransform"):
        continue
    go_id = first_ref(record["data"].get("m_GameObject", {}))
    if go_id:
        components_by_go.setdefault((record["source"], go_id), []).append(record)

objects = []
represented = set()
for transform in transforms:
    data = transform["data"]
    go_id = first_ref(data.get("m_GameObject", {}))
    if not go_id:
        continue
    key = (transform["source"], go_id)
    go = gameobjects.get(key)
    go_data = go["data"] if go else {}
    components = components_by_go.get(key, [])
    mesh = None
    renderer = None
    component_types = []
    for component in components:
        component_types.append(component["type"])
        if component["type"] == "MeshFilter":
            mesh_id = first_ref(component["data"].get("m_Mesh", {}))
            mesh = mesh_files.get((transform["source"], mesh_id), mesh)
        elif component["type"] in ("MeshRenderer", "SkinnedMeshRenderer"):
            renderer = component["type"]
    name = go_data.get("m_Name") or (go["name"] if go else "") or f"Recovered_{go_id}"
    objects.append({
        "source": transform["source"],
        "path_id": go_id,
        "name": str(name),
        "active": bool(go_data.get("m_IsActive", True)),
        "layer": int(go_data.get("m_Layer", 0) or 0),
        "transform_id": transform["path_id"],
        "parent_transform_id": first_ref(data.get("m_Father", {})),
        "position": vec(data.get("m_LocalPosition"), [0.0, 0.0, 0.0]),
        "rotation": quat(data.get("m_LocalRotation")),
        "scale": vec(data.get("m_LocalScale"), [1.0, 1.0, 1.0]),
        "mesh": mesh,
        "renderer": renderer,
        "components": sorted(set(component_types)),
        "component_records": [
            {"source": component["source"], "path_id": component["path_id"],
             "type": component["type"], "data": component["data"]}
            for component in components
        ],
    })
    represented.add(key)

# Preserve GameObjects that have no Transform record, if any were decoded.
for key, go in gameobjects.items():
    if key in represented:
        continue
    data = go["data"]
    objects.append({
        "source": go["source"], "path_id": go["path_id"],
        "name": str(data.get("m_Name") or go["name"]),
        "active": bool(data.get("m_IsActive", True)),
        "layer": int(data.get("m_Layer", 0) or 0),
        "transform_id": 0, "parent_transform_id": 0,
        "position": [0.0, 0.0, 0.0], "rotation": [0.0, 0.0, 0.0, 1.0],
        "scale": [1.0, 1.0, 1.0], "mesh": None, "renderer": None,
        "components": sorted(set(c["type"] for c in components_by_go.get(key, []))),
        "component_records": [
            {"source": c["source"], "path_id": c["path_id"],
             "type": c["type"], "data": c["data"]}
            for c in components_by_go.get(key, [])
        ],
    })

OUT.parent.mkdir(parents=True, exist_ok=True)
manifest = {
    "format": 2,
    "object_count": len(objects),
    "transform_count": len(transforms),
    "decoded_gameobject_count": len(gameobjects),
    "mesh_link_count": sum(bool(item["mesh"]) for item in objects),
    "objects": objects,
}
OUT.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(
    f"SCENE MANIFEST: {len(objects)} objects from {len(transforms)} transforms; "
    f"{len(gameobjects)} decoded GameObjects; "
    f"{manifest['mesh_link_count']} mesh links"
)
if not objects:
    raise SystemExit("Manifest kosong: tidak ditemukan Transform/GameObject metadata.")
