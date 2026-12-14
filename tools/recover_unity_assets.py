#!/usr/bin/env python3
"""Recover importable Unity assets and structured object data from APK files."""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
import UnityPy

SRC = Path(sys.argv[1])
PROJECT = Path(sys.argv[2])
ASSETS = PROJECT / "Assets" / "Recovered"
DIRS = {
    "Texture2D": ASSETS / "Textures", "Sprite": ASSETS / "Sprites",
    "Mesh": ASSETS / "Meshes", "AudioClip": ASSETS / "Audio",
    "TextAsset": ASSETS / "TextAssets", "Font": ASSETS / "Fonts",
    "Shader": ASSETS / "Shaders", "Metadata": ASSETS / "Metadata" / "Objects",
    "Raw": ASSETS / "Raw",
}
for p in DIRS.values():
    p.mkdir(parents=True, exist_ok=True)
(PROJECT / "ProjectSettings").mkdir(parents=True, exist_ok=True)
(PROJECT / "Packages").mkdir(parents=True, exist_ok=True)

def safe(s):
    s = str(s or "unnamed")
    s = re.sub(r'[\\/:*?"<>|\\x00-\\x1f]+', "_", s).strip(" ._")
    return (s or "unnamed")[:100]

def json_default(value):
    try:
        return str(value)
    except Exception:
        return repr(value)

def dump_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=json_default), encoding="utf-8")

def parsed(obj):
    try:
        return obj.parse_as_dict()
    except Exception:
        try:
            return obj.read_typetree()
        except Exception:
            return None

files = []
for pattern in ("*.assets", "*.bundle", "*.unity3d", "globalgamemanagers", "*.resource"):
    files.extend(SRC.rglob(pattern))
files = sorted(set(p for p in files if p.is_file()))
if not files:
    raise SystemExit("Tidak menemukan file Unity .assets/.bundle/.unity3d/.resource.")

for p in DIRS.values():
    p.mkdir(parents=True, exist_ok=True)
totals = Counter()
type_counts = Counter()
unity_versions = Counter()
file_rows = []
errors = []
error_counts_by_type = Counter()
raw_fallback_counts_by_type = Counter()
seen = set()

def record_raw_fallback(kind):
    totals["raw_fallbacks"] += 1
    raw_fallback_counts_by_type[kind] += 1
metadata_types = {
    "GameObject", "Transform", "RectTransform", "MeshFilter", "MeshRenderer",
    "SkinnedMeshRenderer", "Mesh", "Material", "MonoBehaviour", "MonoScript",
    "Animator", "AnimatorController", "Animation", "AnimationClip", "Avatar",
    "Rigidbody", "BoxCollider", "SphereCollider", "CapsuleCollider", "MeshCollider", "CharacterController", "Terrain",
    "TerrainData", "Camera", "Light", "SceneAsset", "PrefabInstance", "AssetBundle",
    "LODGroup", "WheelCollider", "ParticleSystem", "Canvas", "CanvasRenderer",
    "CanvasGroup", "SpriteRenderer", "VideoPlayer", "AudioSource", "AudioListener",
    "AudioMixer", "AudioMixerController", "AudioMixerGroupController",
    "AudioMixerSnapshotController", "EventSystem", "GraphicRaycaster",
    "RectMask2D", "CanvasScaler", "LayoutElement", "ContentSizeFitter",
    "HorizontalLayoutGroup", "VerticalLayoutGroup", "GridLayoutGroup",
    "ScrollRect", "Mask", "Selectable", "Button", "Toggle", "Slider",
    "Scrollbar", "Dropdown", "InputField", "Text", "Image", "RawImage",
    "TextMeshProUGUI", "TextMeshPro", "TMP_Text", "EventTrigger",
}
raw_types = {"VideoClip", "ComputeShader", "ComputeProgram", "NavMeshData", "OcclusionCullingData"}

# Load the discovered Unity files together so external .resource data can be
# resolved while parsing Mesh, Texture and other streamed assets.
print("MEMUAT SEMUA FILE UNITY BERSAMAAN...", flush=True)
try:
    env = UnityPy.load(*[str(path) for path in files])
    objects = list(env.objects)
except Exception as exc:
    raise SystemExit(f"Gagal memuat kumpulan file Unity: {exc}")

def source_for(obj):
    asset_file = getattr(obj, "assets_file", None)
    # UnityPy's name may be an internal CAB/container name, not the APK path.
    # Prefer the physical source path; only fall back to the internal name.
    raw = getattr(asset_file, "path", "") or getattr(asset_file, "name", "")
    raw = str(raw).replace("\\\\", "/").strip()
    if raw:
        root_text = str(SRC.resolve()).replace("\\\\", "/").rstrip("/") + "/"
        if raw.startswith(root_text):
            return raw[len(root_text):]
        normalized = raw.lstrip("./")
        for candidate in files:
            relative = candidate.relative_to(SRC).as_posix()
            if normalized == relative or normalized.endswith("/" + relative):
                return relative
        matches = [p for p in files if p.name == Path(raw).name]
        if len(matches) == 1:
            return matches[0].relative_to(SRC).as_posix()
        return Path(raw).name
    return "unknown-unity-source"

source_by_object = {id(obj): source_for(obj) for obj in objects}
counts_by_source = Counter(source_by_object.values())
versions_by_source = {}
for obj in objects:
    source_name = source_by_object[id(obj)]
    version = getattr(getattr(obj, "assets_file", None), "unity_version", "") or ""
    if version:
        versions_by_source[source_name] = version
        unity_versions[version] += 1

for source in files:
    relative = source.relative_to(SRC).as_posix()
    file_rows.append({
        "file": relative,
        "bytes": source.stat().st_size,
        "objects": counts_by_source.get(relative, 0),
        "unity_version": versions_by_source.get(relative, ""),
    })
    print(f"FILE UNITY: {relative} | {counts_by_source.get(relative, 0)} objek", flush=True)

totals["files_read"] = len(files)
totals["objects_seen"] = len(objects)

for obj in objects:
    source_name = source_by_object[id(obj)]
    source_tag = safe(Path(source_name).name) + "_" + hashlib.sha1(source_name.encode("utf-8")).hexdigest()[:8]
    kind = getattr(obj.type, "name", str(obj.type))
    type_counts[kind] += 1
    key = (source_name, int(obj.path_id))
    if key in seen:
        continue
    seen.add(key)
    try:
        name = safe(obj.peek_name())
    except Exception:
        name = kind
    stem = f"{source_tag}__{name}__{obj.path_id}"
    try:
        if kind == "Texture2D":
            data = obj.read()
            image = getattr(data, "image", None)
            if getattr(data, "m_Width", 0) and image is not None:
                image.save(DIRS[kind] / f"{stem}.png")
                totals["files_exported"] += 1
            else:
                raw = obj.get_raw_data()
                if raw:
                    (DIRS["Raw"] / f"{stem}__texture.bin").write_bytes(raw)
                    totals["files_exported"] += 1
                    totals["raw_fallbacks"] += 1
        elif kind == "Sprite":
            data = obj.read()
            image = getattr(data, "image", None)
            if image is not None:
                image.save(DIRS[kind] / f"{stem}.png")
                totals["files_exported"] += 1
            else:
                raw = obj.get_raw_data()
                if raw:
                    (DIRS["Raw"] / f"{stem}__sprite.bin").write_bytes(raw)
                    totals["files_exported"] += 1
                    totals["raw_fallbacks"] += 1
        elif kind == "Mesh":
            data = obj.read()
            exported = False
            try:
                mesh_text = data.export()
                if isinstance(mesh_text, str) and mesh_text.strip():
                    (DIRS[kind] / f"{stem}.obj").write_text(mesh_text, encoding="utf-8", newline="")
                    totals["files_exported"] += 1
                    exported = True
                elif isinstance(mesh_text, dict):
                    dump_json(DIRS[kind] / f"{stem}.mesh.json", mesh_text)
                    totals["files_exported"] += 1
                    exported = True
            except Exception as mesh_exc:
                error_counts_by_type[kind] += 1
                errors.append({"file": source_name, "path_id": int(obj.path_id),
                               "type": kind, "name": name, "stage": "mesh_export",
                               "error_type": type(mesh_exc).__name__, "error": str(mesh_exc)})
            mesh_data = parsed(obj)
            if mesh_data is not None:
                dump_json(DIRS["Metadata"] / f"{stem}.json",
                          {"source": source_name, "path_id": int(obj.path_id),
                           "type": kind, "name": name, "data": mesh_data})
                totals["metadata_exported"] += 1
            if not exported:
                raw = obj.get_raw_data()
                if raw:
                    (DIRS["Raw"] / f"{stem}__mesh.bin").write_bytes(raw)
                    totals["files_exported"] += 1
                    totals["raw_fallbacks"] += 1
        elif kind in ("MeshRenderer", "SkinnedMeshRenderer"):
            # Renderer export can resolve a mesh plus its linked materials/textures.
            # Keep this as a fallback for streamed meshes that do not export directly.
            data = obj.read()
            export_dir = DIRS["Mesh"] / stem
            export_dir.mkdir(parents=True, exist_ok=True)
            data.export(str(export_dir))
            exported_files = [p for p in export_dir.rglob("*") if p.is_file()]
            totals["files_exported"] += len(exported_files)
            # Renderer components carry the material array and other scene links.
            # Preserve their typetree as well as the optional renderer export.
            renderer_meta = parsed(obj)
            if renderer_meta is not None:
                dump_json(DIRS["Metadata"] / f"{stem}.json",
                          {"source": source_name, "path_id": int(obj.path_id),
                           "type": kind, "name": name, "data": renderer_meta})
                totals["metadata_exported"] += 1
        elif kind == "AudioClip":
            data = obj.read()
            samples = getattr(data, "samples", {}) or {}
            for sample_name, sample_data in samples.items():
                (DIRS[kind] / f"{stem}__{safe(sample_name)}.wav").write_bytes(sample_data)
                totals["files_exported"] += 1
            if not samples:
                raw = obj.get_raw_data()
                if raw:
                    (DIRS["Raw"] / f"{stem}__audio.bin").write_bytes(raw)
                    totals["files_exported"] += 1
                    totals["raw_fallbacks"] += 1
            audio_meta = parsed(obj)
            if audio_meta is not None:
                dump_json(DIRS["Metadata"] / f"{stem}.json",
                          {"source": source_name, "path_id": int(obj.path_id),
                           "type": kind, "name": name, "data": audio_meta})
                totals["metadata_exported"] += 1
        elif kind == "TextAsset":
            data = obj.read()
            raw = data.m_Script.encode("utf-8", "surrogateescape")
            (DIRS[kind] / f"{stem}.txt").write_bytes(raw)
            totals["files_exported"] += 1
        elif kind == "Font":
            data = obj.read()
            raw = bytes(data.m_FontData or b"")
            if raw:
                ext = ".otf" if raw[:4] == b"OTTO" else ".ttf"
                (DIRS[kind] / f"{stem}{ext}").write_bytes(raw)
                totals["files_exported"] += 1
        elif kind == "Shader":
            data = obj.read()
            shader_text = data.export()
            if shader_text:
                (DIRS[kind] / f"{stem}.shader.txt").write_text(shader_text, encoding="utf-8")
                totals["files_exported"] += 1
        elif kind in metadata_types:
            data = parsed(obj)
            if data is not None:
                if kind == "GameObject" and isinstance(data, dict):
                    name = safe(data.get("m_Name") or name)
                dump_json(DIRS["Metadata"] / f"{stem}.json",
                          {"source": source_name, "path_id": int(obj.path_id),
                           "type": kind, "name": name, "data": data})
                totals["metadata_exported"] += 1
            elif kind in {"GameObject", "MonoScript", "MonoBehaviour", "Canvas",
                          "CanvasRenderer", "RectTransform", "Transform"}:
                raw = obj.get_raw_data()
                if raw:
                    (DIRS["Raw"] / f"{stem}__{safe(kind)}.bin").write_bytes(raw)
                    totals["files_exported"] += 1
                    totals["raw_fallbacks"] += 1
        elif kind in raw_types:
            raw = obj.get_raw_data()
            if raw:
                (DIRS["Raw"] / f"{stem}.bin").write_bytes(raw)
                totals["files_exported"] += 1
                record_raw_fallback(kind)
    except Exception as exc:
        totals["object_errors"] += 1
        error_counts_by_type[kind] += 1
        errors.append({"file": source_name, "path_id": int(obj.path_id),
                       "type": kind, "name": name, "stage": "object_export",
                       "error_type": type(exc).__name__, "error": str(exc)})

report = {"totals": dict(totals), "unity_versions": dict(unity_versions),
          "type_counts": dict(type_counts), "error_counts_by_type": dict(error_counts_by_type),
          "raw_fallback_counts_by_type": dict(raw_fallback_counts_by_type),
          "source_files": file_rows, "errors": errors}
(ASSETS / "Metadata").mkdir(parents=True, exist_ok=True)
(ASSETS / "Metadata" / "recovery_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
with (ASSETS / "Metadata" / "object_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["type", "count"])
    writer.writerows(sorted(type_counts.items(), key=lambda x: (-x[1], x[0])))


# Build a normalized reconstruction manifest from exported metadata.
# This keeps original PPtr file/path identifiers so a Unity Editor builder can
# reconnect GameObjects, transforms, renderers, meshes and materials later.
meta_dir = DIRS["Metadata"]
manifest_types = {"GameObject", "Transform", "RectTransform", "MeshFilter",
                  "MeshRenderer", "SkinnedMeshRenderer", "Mesh", "Material", "MonoBehaviour",
                  "MonoScript", "Canvas", "CanvasRenderer", "CanvasGroup", "SpriteRenderer",
                  "Animator", "AnimatorController", "Animation", "Rigidbody", "BoxCollider",
                  "SphereCollider", "CapsuleCollider", "MeshCollider", "CharacterController", "Terrain", "TerrainData", "Camera",
                  "Light", "LODGroup", "WheelCollider", "ParticleSystem", "AudioSource",
                  "AudioListener", "VideoPlayer", "CanvasScaler", "GraphicRaycaster",
                  "RectMask2D", "LayoutElement", "ContentSizeFitter", "HorizontalLayoutGroup",
                  "VerticalLayoutGroup", "GridLayoutGroup", "ScrollRect", "Mask", "Selectable",
                  "Button", "Toggle", "Slider", "Scrollbar", "Dropdown", "InputField",
                  "Text", "Image", "RawImage", "TextMeshProUGUI", "TextMeshPro", "TMP_Text",
                  "EventSystem", "EventTrigger"}
manifest_objects = []
by_key = {}
for meta_path in meta_dir.glob("*.json"):
    if meta_path.name in {"recovery_report.json", "scene_manifest.json",
                          "reconstruction_summary.json"}:
        continue
    try:
        item = json.loads(meta_path.read_text(encoding="utf-8"))
        if item.get("type") not in manifest_types:
            continue
        row = {"source": item.get("source", ""), "path_id": item.get("path_id"),
               "type": item.get("type", ""), "name": item.get("name", ""),
               "data": item.get("data", {})}
        manifest_objects.append(row)
        by_key[(row["source"], int(row["path_id"]))] = row
    except Exception as exc:
        errors.append({"file": str(meta_path), "error": "manifest: " + str(exc)})

def pptrs(value):
    found = []
    if isinstance(value, dict):
        if "m_PathID" in value:
            try:
                found.append({"file_id": int(value.get("m_FileID", 0) or 0),
                              "path_id": int(value.get("m_PathID", 0) or 0)})
            except Exception:
                pass
        for child in value.values():
            found.extend(pptrs(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(pptrs(child))
    return found

gameobjects = [x for x in manifest_objects if x["type"] == "GameObject"]
transforms = [x for x in manifest_objects if x["type"] in {"Transform", "RectTransform"}]
component_types = Counter(x["type"] for x in manifest_objects)
scene_manifest = {
    "format": 1,
    "description": "Recovered runtime object graph; references retain source file and Unity path IDs.",
    "objects": manifest_objects
}
dump_json(meta_dir / "scene_manifest.json", scene_manifest)
summary = {
    "gameobjects": len(gameobjects),
    "transforms": len(transforms),
    "manifest_objects": len(manifest_objects),
    "component_types": dict(component_types),
    "gameobjects_with_components": sum(
        1 for x in gameobjects if bool(x.get("data", {}).get("m_Component"))),
    "transforms_with_parent": sum(
        1 for x in transforms if bool(x.get("data", {}).get("m_Father"))),
    "transforms_with_children": sum(
        1 for x in transforms if bool(x.get("data", {}).get("m_Children"))),
    "note": "This manifest is the input for an Editor-side reconstruction pass; it is not an original Unity scene."
}
dump_json(meta_dir / "reconstruction_summary.json", summary)

# Resolve MonoBehaviour script pointers into readable class/namespace/assembly names.
script_catalog = []
script_lookup = {}
for row in manifest_objects:
    if row["type"] != "MonoScript":
        continue
    data = row.get("data", {}) if isinstance(row.get("data"), dict) else {}
    script = {
        "source": row["source"], "path_id": row["path_id"],
        "name": row.get("name", ""),
        "class_name": data.get("m_ClassName", ""),
        "namespace": data.get("m_Namespace", ""),
        "assembly": data.get("m_AssemblyName", ""),
    }
    script_catalog.append(script)
    script_lookup[(script["source"], int(script["path_id"]))] = script
dump_json(meta_dir / "script_catalog.json", {
    "count": len(script_catalog), "scripts": script_catalog,
    "note": "This is recovered MonoScript metadata, not original C# source code."
})

# Build a UI-focused index from Canvas/RectTransform and script-bearing components.
def first_pptr(value):
    if isinstance(value, dict):
        if "m_PathID" in value:
            try: return int(value.get("m_PathID", 0) or 0)
            except Exception: return 0
        for child in value.values():
            found = first_pptr(child)
            if found: return found
    elif isinstance(value, list):
        for child in value:
            found = first_pptr(child)
            if found: return found
    return 0

ui_components = []
for row in manifest_objects:
    typ = row["type"]
    if typ not in {"Canvas", "CanvasRenderer", "CanvasGroup", "RectTransform",
                   "MonoBehaviour", "GraphicRaycaster", "CanvasScaler", "ScrollRect",
                   "Button", "Toggle", "Slider", "Scrollbar", "Dropdown", "InputField",
                   "Text", "Image", "RawImage", "TextMeshProUGUI", "TextMeshPro",
                   "TMP_Text", "EventSystem"}:
        continue
    data = row.get("data", {}) if isinstance(row.get("data"), dict) else {}
    script_id = first_pptr(data.get("m_Script", {}))
    script = script_lookup.get((row["source"], script_id), {})
    ui_components.append({
        "source": row["source"], "path_id": row["path_id"], "type": typ,
        "gameobject_path_id": first_pptr(data.get("m_GameObject", {})),
        "script": script.get("class_name") or script.get("name") or "",
        "namespace": script.get("namespace", ""),
        "assembly": script.get("assembly", ""),
        "name": row.get("name", ""),
        "data": data if typ in {"RectTransform", "Canvas", "MonoBehaviour"} else {}
    })
dump_json(meta_dir / "ui_hierarchy.json", {
    "component_count": len(ui_components),
    "canvas_count": sum(1 for x in ui_components if x["type"] == "Canvas"),
    "rect_transform_count": sum(1 for x in ui_components if x["type"] == "RectTransform"),
    "scripted_component_count": sum(1 for x in ui_components if x["type"] == "MonoBehaviour"),
    "components": ui_components,
    "note": "UI component index derived from recovered serialized objects; exact visual layout may need Unity Editor validation."
})
print("SCRIPT CATALOG:", len(script_catalog), "| UI COMPONENTS:", len(ui_components), flush=True)
print("REKONSTRUKSI MANIFEST:", json.dumps(summary, ensure_ascii=False), flush=True)

version = next(iter(unity_versions), "2021.3.0f1")
(PROJECT / "ProjectSettings" / "ProjectVersion.txt").write_text(
    f"m_EditorVersion: {version}\nm_EditorVersionWithRevision: {version} (recovered-from-apk)\n",
    encoding="utf-8")
(PROJECT / "Packages" / "manifest.json").write_text(
    json.dumps({"dependencies": {"com.unity.modules.audio": "1.0.0",
                                 "com.unity.modules.physics": "1.0.0",
                                 "com.unity.modules.ui": "1.0.0"}}, indent=2), encoding="utf-8")
(PROJECT / "README-RECOVERY.md").write_text(
    "# Recovered Unity project assets\n\n"
    "Assets were extracted from the supplied Android APK using UnityPy. Textures, sprites, "
    "meshes (OBJ), audio clips, fonts, text assets, shaders, and structured Unity object "
    "metadata are stored under Assets/Recovered. IL2CPP type/method metadata, dump.cs, and "
    "DummyDll outputs (when the APK contains a readable libil2cpp.so and global-metadata.dat) "
    "are stored under Assets/Recovered/IL2CPP.\n\n"
    "APK extraction cannot restore the original Unity Editor project, original C# source code, "
    "or guarantee original scene/prefab serialization. IL2CPP dump output restores metadata, not original method bodies. " 
    "GameObject, Transform, renderer, "
    "material, and component data are preserved as JSON for reconstruction. Exported OBJ, "
    "PNG, and audio files are importable Unity assets.\n\n"
    "## Build the recovered scene\n\n"
    "Open this folder in the Unity Editor version listed in ProjectSettings/ProjectVersion.txt. "
    "After Unity finishes importing assets, choose Recovered APK > Build Scene From Manifest. "
    "The generated scene is saved to Assets/Recovered/Scenes/Reconstructed.unity.\n\n"
    "The builder restores supported built-in components and recovered material color/texture bindings. " 
    "This is a best-effort reconstruction: missing type metadata, meshes, materials, colliders, "
    "and original gameplay scripts may require manual repair.\n", encoding="utf-8")
print("RINGKASAN:", json.dumps(report["totals"], ensure_ascii=False), flush=True)
if totals["objects_seen"] == 0 or totals["files_exported"] == 0:
    raise SystemExit("Validasi gagal: tidak ada objek/aset yang berhasil diekspor.")
