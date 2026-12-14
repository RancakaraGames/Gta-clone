#!/usr/bin/env python3
"""Recover importable Unity assets and structured object data from APK files."""
import csv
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
seen = set()
metadata_types = {
    "GameObject", "Transform", "RectTransform", "MeshFilter", "MeshRenderer",
    "SkinnedMeshRenderer", "Material", "MonoBehaviour", "Animator", "Animation",
    "AnimationClip", "Avatar", "Rigidbody", "BoxCollider", "SphereCollider",
    "CapsuleCollider", "Terrain", "TerrainData", "Camera", "Light", "SceneAsset",
    "PrefabInstance", "AssetBundle", "LODGroup", "WheelCollider", "ParticleSystem",
}
raw_types = {"VideoClip", "ComputeShader", "ComputeProgram", "NavMeshData", "OcclusionCullingData"}

for source in files:
    print(f"MEMBACA: {source} ({source.stat().st_size} bytes)", flush=True)
    try:
        env = UnityPy.load(str(source))
        objects = list(env.objects)
        version = ""
        for obj in objects[:20]:
            version = getattr(obj.assets_file, "unity_version", "") or ""
            if version:
                break
        if version:
            unity_versions[version] += 1
        file_rows.append({"file": str(source.relative_to(SRC)), "bytes": source.stat().st_size,
                          "objects": len(objects), "unity_version": version})
        totals["files_read"] += 1
        totals["objects_seen"] += len(objects)
    except Exception as exc:
        errors.append({"file": str(source), "error": str(exc)})
        print(f"GAGAL MEMBACA {source}: {exc}", flush=True)
        continue

    source_tag = safe(source.name)
    for obj in objects:
        kind = getattr(obj.type, "name", str(obj.type))
        type_counts[kind] += 1
        key = (str(source), int(obj.path_id))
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
                if getattr(data, "m_Width", 0):
                    data.image.save(DIRS[kind] / f"{stem}.png")
                    totals["files_exported"] += 1
            elif kind == "Sprite":
                data = obj.read()
                data.image.save(DIRS[kind] / f"{stem}.png")
                totals["files_exported"] += 1
            elif kind == "Mesh":
                data = obj.read()
                mesh_text = data.export()
                if mesh_text:
                    (DIRS[kind] / f"{stem}.obj").write_text(mesh_text, encoding="utf-8", newline="")
                    totals["files_exported"] += 1
            elif kind == "AudioClip":
                data = obj.read()
                for sample_name, sample_data in data.samples.items():
                    (DIRS[kind] / f"{stem}__{safe(sample_name)}.wav").write_bytes(sample_data)
                    totals["files_exported"] += 1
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
                    dump_json(DIRS["Metadata"] / f"{stem}.json",
                              {"source": str(source.relative_to(SRC)), "path_id": int(obj.path_id),
                               "type": kind, "name": name, "data": data})
                    totals["metadata_exported"] += 1
            elif kind in raw_types:
                raw = obj.get_raw_data()
                if raw:
                    (DIRS["Raw"] / f"{stem}.bin").write_bytes(raw)
                    totals["files_exported"] += 1
        except Exception as exc:
            totals["object_errors"] += 1
            if len(errors) < 300:
                errors.append({"file": str(source), "path_id": int(obj.path_id),
                               "type": kind, "name": name, "error": str(exc)})
    print(f"  objek: {len(objects)}", flush=True)

report = {"totals": dict(totals), "unity_versions": dict(unity_versions),
          "type_counts": dict(type_counts), "source_files": file_rows, "errors": errors[:300]}
(ASSETS / "Metadata").mkdir(parents=True, exist_ok=True)
(ASSETS / "Metadata" / "recovery_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
with (ASSETS / "Metadata" / "object_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["type", "count"])
    writer.writerows(sorted(type_counts.items(), key=lambda x: (-x[1], x[0])))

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
    "metadata are stored under Assets/Recovered.\n\n"
    "APK extraction cannot restore the original Unity Editor project, original C# source code, "
    "or guarantee original scene/prefab serialization. GameObject, Transform, renderer, "
    "material, and component data are preserved as JSON for reconstruction. Exported OBJ, "
    "PNG, and audio files are importable Unity assets.\n", encoding="utf-8")
print("RINGKASAN:", json.dumps(report["totals"], ensure_ascii=False), flush=True)
if totals["objects_seen"] == 0 or totals["files_exported"] == 0:
    raise SystemExit("Validasi gagal: tidak ada objek/aset yang berhasil diekspor.")
