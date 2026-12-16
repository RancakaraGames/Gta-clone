#!/usr/bin/env python3
"""Build a source-aware Unity object graph and report unresolved PPtr links."""
import json
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: build_scene_manifest.py <ExportedProject>")

PROJECT = Path(sys.argv[1]).resolve()
ROOT = PROJECT / "Assets" / "Recovered"
META = ROOT / "Metadata" / "Objects"
OUT = ROOT / "Metadata" / "scene_manifest.json"
DIAGNOSTICS = ROOT / "Metadata" / "reference_diagnostics.json"

def safe_name(value):
    return (re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", str(value or "unnamed")).strip(" ._") or "unnamed")[:100]

def pptrs(value, trail="$"):
    """Return every serialized PPtr, retaining fileID as well as pathID."""
    found = []
    if isinstance(value, dict):
        if "m_PathID" in value:
            try:
                found.append({"file_id": int(value.get("m_FileID", 0) or 0),
                              "path_id": int(value.get("m_PathID", 0) or 0),
                              "field": trail})
            except (TypeError, ValueError):
                pass
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                found.extend(pptrs(child, f"{trail}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(pptrs(child, f"{trail}[{index}]"))
    return found

def first_local_ref(value):
    for ref in pptrs(value):
        if ref["file_id"] == 0 and ref["path_id"]:
            return ref["path_id"]
    return 0

def vec(value, default):
    if not isinstance(value, dict):
        return default
    result = []
    for i, key in enumerate(("x", "y", "z")):
        try:
            result.append(float(value.get(key, default[i])))
        except (TypeError, ValueError):
            result.append(default[i])
    return result

def component_summary(record, mesh_files=None):
    """Flatten common built-in component properties for Editor-side reconstruction."""
    d = record.get("data", {})
    def number(key, default=0.0):
        try: return float(d.get(key, default))
        except (TypeError, ValueError): return default
    def boolean(key, default=True):
        return bool(d.get(key, default))
    mesh_refs = pptrs(d.get("m_Mesh", {}))
    mesh_ref = next((x for x in mesh_refs if x["path_id"]), None)
    mesh_asset = None
    if mesh_ref and mesh_ref["file_id"] == 0 and mesh_files:
        mesh_asset = mesh_files.get((record["source"], mesh_ref["path_id"]))
    return {
        "source": record["source"], "path_id": record["path_id"],
        "type": record["type"], "name": record.get("name", ""),
        "enabled": boolean("m_Enabled", True),
        "is_trigger": boolean("m_IsTrigger", False),
        "center": vec(d.get("m_Center"), [0.0, 0.0, 0.0]),
        "size": vec(d.get("m_Size"), [1.0, 1.0, 1.0]),
        "radius": number("m_Radius", 0.5),
        "height": number("m_Height", 2.0),
        "suspension_distance": number("m_SuspensionDistance", 0.2),
        "slope_limit": number("m_SlopeLimit", 45.0),
        "step_offset": number("m_StepOffset", 0.3),
        "skin_width": number("m_SkinWidth", 0.08),
        "convex": boolean("m_Convex", False),
        "mesh_asset": mesh_asset,
        "volume": number("m_Volume", 1.0),
        "pitch": number("m_Pitch", 1.0),
        "loop": boolean("Loop", False),
        "play_on_awake": boolean("m_PlayOnAwake", True),
        "spatial_blend": number("m_SpatialBlend", 0.0),
        "alpha": number("m_Alpha", 1.0),
        "interactable": boolean("m_Interactable", True),
        "blocks_raycasts": boolean("m_BlocksRaycasts", True),
        "ignore_parent_groups": boolean("m_IgnoreParentGroups", False),
        "render_mode": int(number("m_RenderMode", 0)),
        "plane_distance": number("m_PlaneDistance", 100.0),
        "pixel_perfect": boolean("m_PixelPerfect", False),
        "sorting_order": int(number("m_SortingOrder", 0)),
        "target_display": int(number("m_TargetDisplay", 0)),
        "apply_root_motion": boolean("m_ApplyRootMotion", False),
        "direction": int(number("m_Direction", 1)),
        "mass": number("m_Mass", 1.0),
        "use_gravity": boolean("m_UseGravity", True),
        "is_kinematic": boolean("m_IsKinematic", False),
        "intensity": number("m_Intensity", 1.0),
        "range": number("m_Range", 10.0),
        "light_type": int(number("m_Type", 2)),
        "field_of_view": number("field of view", number("m_FieldOfView", 60.0)),
        "near_clip": number("near clip plane", number("m_NearClipPlane", 0.3)),
        "far_clip": number("far clip plane", number("m_FarClipPlane", 1000.0)),
    }

def material_summary(record, texture_files):
    data = record.get("data", {})
    color = [1.0, 1.0, 1.0, 1.0]
    metallic = 0.0
    smoothness = 0.5
    main_texture = None
    refs = pptrs(data)

    def walk(value):
        nonlocal color, metallic, smoothness, main_texture
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "m_Colors" and isinstance(child, list):
                    for pair in child:
                        if not isinstance(pair, dict):
                            continue
                        first = pair.get("first", {})
                        name = first.get("name", "") if isinstance(first, dict) else str(first)
                        rgba = pair.get("second", {})
                        if name in ("_Color", "_BaseColor") and isinstance(rgba, dict):
                            color = [float(rgba.get(k, d)) for k, d in zip(("r", "g", "b", "a"), (1, 1, 1, 1))]
                elif key == "m_Floats" and isinstance(child, list):
                    for pair in child:
                        if not isinstance(pair, dict):
                            continue
                        first = pair.get("first", {})
                        name = first.get("name", "") if isinstance(first, dict) else str(first)
                        try:
                            value = float(pair.get("second", 0.0))
                        except (TypeError, ValueError):
                            continue
                        if name in ("_Metallic", "_MetallicGlossMap"):
                            metallic = max(0.0, min(1.0, value))
                        elif name in ("_Glossiness", "_Smoothness"):
                            smoothness = max(0.0, min(1.0, value))
                elif key == "m_TexEnvs" and isinstance(child, list):
                    for pair in child:
                        if not isinstance(pair, dict):
                            continue
                        first = pair.get("first", {})
                        name = first.get("name", "") if isinstance(first, dict) else str(first)
                        if name not in ("_MainTex", "_BaseMap"):
                            continue
                        second = pair.get("second", {})
                        tex = second.get("m_Texture", {}) if isinstance(second, dict) else {}
                        tex_ref = next((x for x in pptrs(tex) if x["path_id"]), None)
                        if tex_ref and tex_ref["file_id"] == 0:
                            main_texture = texture_files.get((record["source"], tex_ref["path_id"]))
                if isinstance(child, (dict, list)):
                    walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return {"source": record["source"], "path_id": record["path_id"],
            "name": record["name"], "color": color, "metallic": metallic,
            "smoothness": smoothness, "main_texture": main_texture,
            "references": refs}

def vec2(value, default):
    if not isinstance(value, dict):
        return default
    result = []
    for i, key in enumerate(("x", "y")):
        try:
            result.append(float(value.get(key, default[i])))
        except (TypeError, ValueError):
            result.append(default[i])
    return result

def quat(value):
    if not isinstance(value, dict):
        return [0.0, 0.0, 0.0, 1.0]
    result = []
    for key, default in zip(("x", "y", "z", "w"), (0.0, 0.0, 0.0, 1.0)):
        try:
            result.append(float(value.get(key, default)))
        except (TypeError, ValueError):
            result.append(default)
    return result

records = []
lookup = {}
for path in META.glob("*.json"):
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        continue
    if not all(k in item for k in ("source", "path_id", "type", "data")):
        continue
    try:
        row = {"source": str(item["source"]), "path_id": int(item["path_id"]),
               "type": str(item["type"]), "name": str(item.get("name") or item["type"]),
               "data": item["data"] if isinstance(item["data"], dict) else {}}
    except (TypeError, ValueError):
        continue
    records.append(row)
    lookup[(row["source"], row["path_id"])] = row

# Match exported OBJ files to their original source and Unity path ID.
sources = {r["source"] for r in records}
source_prefixes = {}
for source in sources:
    legacy = safe_name(Path(source).name)
    tagged = legacy + "_" + hashlib.sha1(source.encode("utf-8")).hexdigest()[:8]
    source_prefixes[tagged] = source
    source_prefixes.setdefault(legacy, source)
texture_files = {}
for path in (ROOT / "Textures").rglob("*.png"):
    match = re.search(r"__(-?\d+)\.png$", path.name)
    if not match:
        continue
    prefix = path.name.split("__", 1)[0]
    source = source_prefixes.get(prefix)
    if source:
        texture_files[(source, int(match.group(1)))] = "Assets/Recovered/Textures/" + path.relative_to(ROOT / "Textures").as_posix()

mesh_files = {}
mesh_json_files = {}
raw_mesh_files = {}
for path in (ROOT / "Meshes").rglob("*"):
    if not path.is_file():
        continue
    match = re.search(r"__(-?\d+)\.obj$", path.name)
    kind = "obj"
    if not match:
        match = re.search(r"__(-?\d+)\.mesh\.json$", path.name)
        kind = "mesh_json"
    if not match:
        continue
    path_id = int(match.group(1))
    prefix = path.name.split("__", 1)[0]
    source = source_prefixes.get(prefix)
    if source:
        target = mesh_files if kind == "obj" else mesh_json_files
        target[(source, path_id)] = "Assets/Recovered/Meshes/" + path.relative_to(ROOT / "Meshes").as_posix()

for path in (ROOT / "Raw").rglob("*__mesh.bin"):
    match = re.search(r"__(-?\d+)__mesh\.bin$", path.name)
    if not match:
        continue
    prefix = path.name.split("__", 1)[0]
    source = source_prefixes.get(prefix)
    if source:
        raw_mesh_files[(source, int(match.group(1)))] = "Assets/Recovered/Raw/" + path.relative_to(ROOT / "Raw").as_posix()

gameobjects = {(r["source"], r["path_id"]): r for r in records if r["type"] == "GameObject"}
materials = {(r["source"], r["path_id"]): r for r in records if r["type"] == "Material"}
transforms = [r for r in records if r["type"] in ("Transform", "RectTransform")]
components_by_go = {}
unattached_components = []
non_scene_records = 0
component_candidates = 0
for record in records:
    if record["type"] in ("GameObject", "Transform", "RectTransform"):
        continue
    if "m_GameObject" not in record["data"]:
        non_scene_records += 1
        continue
    component_candidates += 1
    refs = pptrs(record["data"].get("m_GameObject", {}))
    local = next((x for x in refs if x["file_id"] == 0 and x["path_id"]), None)
    if local and (record["source"], local["path_id"]) in gameobjects:
        components_by_go.setdefault((record["source"], local["path_id"]), []).append(record)
    else:
        unattached_components.append({"source": record["source"], "path_id": record["path_id"],
                                       "type": record["type"], "gameobject_refs": refs,
                                       "reason": "missing_or_unresolved_gameobject_pointer"})

objects = []
represented = set()
relation_counts = Counter()
unresolved = []
for transform in transforms:
    data = transform["data"]
    go_id = first_local_ref(data.get("m_GameObject", {}))
    if not go_id:
        unresolved.append({"kind": "transform_gameobject", "source": transform["source"],
                           "path_id": transform["path_id"],
                           "refs": pptrs(data.get("m_GameObject", {}))})
        continue
    key = (transform["source"], go_id)
    go = gameobjects.get(key)
    go_data = go["data"] if go else {}
    components = components_by_go.get(key, [])
    mesh = None
    mesh_ref = None
    renderer_types = []
    material_refs = []
    material_records = []
    component_rows = []
    for component in components:
        cdata = component["data"]
        ctype = component["type"]
        component_rows.append(component_summary(component, mesh_files))
        if ctype in ("MeshFilter", "SkinnedMeshRenderer"):
            refs = pptrs(cdata.get("m_Mesh", {}))
            mesh_ref = next((x for x in refs if x["path_id"]), None)
            if mesh_ref and mesh_ref["file_id"] == 0:
                resolved_mesh = mesh_files.get((transform["source"], mesh_ref["path_id"]))
                if resolved_mesh:
                    mesh = resolved_mesh
                relation_counts["mesh_reference_local"] += 1
                if not resolved_mesh:
                    if (transform["source"], mesh_ref["path_id"]) in mesh_json_files:
                        missing_kind = "mesh_json_export_not_importable_obj"
                    elif (transform["source"], mesh_ref["path_id"]) in raw_mesh_files:
                        missing_kind = "mesh_raw_fallback_only"
                    else:
                        missing_kind = "mesh_asset_not_exported"
                    unresolved.append({"kind": missing_kind, "source": transform["source"],
                                       "owner_path_id": component["path_id"], "owner_type": ctype,
                                       "target": mesh_ref,
                                       "alternate_export": mesh_json_files.get((transform["source"], mesh_ref["path_id"])) or raw_mesh_files.get((transform["source"], mesh_ref["path_id"]))})
            elif mesh_ref:
                unresolved.append({"kind": "mesh_cross_file", "source": transform["source"],
                                   "owner_path_id": component["path_id"], "owner_type": ctype,
                                   "target": mesh_ref})
        if ctype in ("MeshRenderer", "SkinnedMeshRenderer"):
            renderer_types.append(ctype)
            for ref in pptrs(cdata.get("m_Materials", {})):
                material_refs.append(ref)
                if ref["file_id"] == 0 and ref["path_id"]:
                    relation_counts["material_reference_local"] += 1
                    material = materials.get((transform["source"], ref["path_id"]))
                    if material:
                        material_records.append({
                            "source": material["source"], "path_id": material["path_id"],
                            "name": material["name"], "data": material["data"],
                            "references": pptrs(material["data"]),
                            **material_summary(material, texture_files)
                        })
                        relation_counts["material_metadata_resolved"] += 1
                    else:
                        unresolved.append({"kind": "material_metadata_missing", "source": transform["source"],
                                           "owner_path_id": component["path_id"], "target": ref})
                elif ref["path_id"]:
                    unresolved.append({"kind": "material_cross_file", "source": transform["source"],
                                       "owner_path_id": component["path_id"], "target": ref})
    parent_ref = pptrs(data.get("m_Father", {}))
    parent = next((x for x in parent_ref if x["file_id"] == 0 and x["path_id"]), None)
    if parent:
        relation_counts["parent_transform_local"] += 1
    elif parent_ref and any(x["path_id"] for x in parent_ref):
        unresolved.append({"kind": "parent_transform_cross_file", "source": transform["source"],
                           "owner_path_id": transform["path_id"], "targets": parent_ref})
    name = go_data.get("m_Name") or (go["name"] if go else "") or f"Recovered_{go_id}"
    objects.append({
        "source": transform["source"], "path_id": go_id, "name": str(name),
        "active": bool(go_data.get("m_IsActive", True)),
        "layer": int(go_data.get("m_Layer", 0) or 0),
        "transform_id": transform["path_id"],
        "is_rect_transform": transform["type"] == "RectTransform",
        "anchor_min": vec2(data.get("m_AnchorMin"), [0.0, 0.0]),
        "anchor_max": vec2(data.get("m_AnchorMax"), [1.0, 1.0]),
        "anchored_position": vec2(data.get("m_AnchoredPosition"), [0.0, 0.0]),
        "size_delta": vec2(data.get("m_SizeDelta"), [0.0, 0.0]),
        "pivot": vec2(data.get("m_Pivot"), [0.5, 0.5]),
        "offset_min": vec2(data.get("m_OffsetMin"), [0.0, 0.0]),
        "offset_max": vec2(data.get("m_OffsetMax"), [0.0, 0.0]),
        "parent_transform_id": parent["path_id"] if parent else 0,
        "position": vec(data.get("m_LocalPosition"), [0.0, 0.0, 0.0]),
        "rotation": quat(data.get("m_LocalRotation")),
        "scale": vec(data.get("m_LocalScale"), [1.0, 1.0, 1.0]),
        "mesh": mesh, "mesh_ref": mesh_ref,
        "renderer": renderer_types[0] if renderer_types else None,
        "material_refs": material_refs, "material_records": material_records,
        "components": sorted({c["type"] for c in components}),
        "component_records": component_rows,
    })
    represented.add(key)

for key, go in gameobjects.items():
    if key in represented:
        continue
    data = go["data"]
    components = components_by_go.get(key, [])
    objects.append({
        "source": go["source"], "path_id": go["path_id"],
        "name": str(data.get("m_Name") or go["name"]),
        "active": bool(data.get("m_IsActive", True)),
        "layer": int(data.get("m_Layer", 0) or 0),
        "transform_id": 0, "is_rect_transform": False,
        "anchor_min": [0.0, 0.0], "anchor_max": [1.0, 1.0],
        "anchored_position": [0.0, 0.0], "size_delta": [0.0, 0.0],
        "pivot": [0.5, 0.5], "offset_min": [0.0, 0.0], "offset_max": [0.0, 0.0],
        "parent_transform_id": 0,
        "position": [0.0, 0.0, 0.0], "rotation": [0.0, 0.0, 0.0, 1.0],
        "scale": [1.0, 1.0, 1.0], "mesh": None, "mesh_ref": None,
        "renderer": None, "material_refs": [], "material_records": [],
        "components": sorted({c["type"] for c in components}),
        "component_records": [component_summary(c, mesh_files) for c in components],
    })

# Preserve all PPtrs from serialized records so later passes can resolve references
# that require Unity's external-file table or assets not exported as standalone files.
all_references = []
for record in records:
    for ref in pptrs(record["data"]):
        if ref["path_id"]:
            all_references.append({"source": record["source"], "owner_path_id": record["path_id"],
                                   "owner_type": record["type"], **ref})

OUT.parent.mkdir(parents=True, exist_ok=True)
manifest = {
    "format": 3, "object_count": len(objects), "transform_count": len(transforms),
    "decoded_gameobject_count": len(gameobjects),
    "mesh_link_count": sum(bool(x["mesh"]) for x in objects),
    "local_mesh_reference_count": relation_counts["mesh_reference_local"],
    "local_material_reference_count": relation_counts["material_reference_local"],
    "resolved_material_metadata_count": relation_counts["material_metadata_resolved"],
    "objects": objects,
    "serialized_references": all_references,
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
diagnostics = {
    "record_count": len(records), "gameobject_count": len(gameobjects),
    "transform_count": len(transforms), "reconstructed_object_count": len(objects),
    "component_count": sum(len(v) for v in components_by_go.values()),
    "component_candidate_count": component_candidates,
    "non_scene_asset_record_count": non_scene_records,
    "unattached_component_count": len(unattached_components),
    "relation_counts": dict(relation_counts),
    "mesh_export_inventory": {
        "obj_files": len(mesh_files),
        "mesh_json_files": len(mesh_json_files),
        "raw_mesh_fallback_files": len(raw_mesh_files),
        "local_mesh_references_json_only": sum(1 for x in unresolved if x.get("kind") == "mesh_json_export_not_importable_obj"),
        "local_mesh_references_raw_only": sum(1 for x in unresolved if x.get("kind") == "mesh_raw_fallback_only"),
        "local_mesh_references_without_export": sum(1 for x in unresolved if x.get("kind") == "mesh_asset_not_exported"),
    },
    "unresolved_reference_count": len(unresolved),
    "unresolved_references": unresolved,
    "unattached_components": unattached_components,
    "note": "Only records carrying m_GameObject are counted as scene-component candidates. file_id=0 references are resolved within the owning serialized source. Nonzero file_id references are retained but not guessed because Unity external-file tables are not yet decoded."
}
DIAGNOSTICS.write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2), encoding="utf-8")
print("SCENE MANIFEST:", len(objects), "objects;", len(transforms), "transforms;",
      len(gameobjects), "decoded GameObjects;", manifest["mesh_link_count"], "exported mesh links")
print("REFERENCES:", len(all_references), "serialized;", dict(relation_counts),
      "| unresolved:", len(unresolved), "| unattached scene components:", len(unattached_components),
      "| non-scene asset records:", non_scene_records)
if not objects:
    raise SystemExit("Manifest kosong: tidak ditemukan Transform/GameObject metadata.")
