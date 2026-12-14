#!/usr/bin/env python3
"""Fast synthetic regression test for the recovered Unity scene manifest builder."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BUILDER = REPO / "tools" / "build_scene_manifest.py"

def pptr(path_id, file_id=0):
    return {"m_FileID": file_id, "m_PathID": path_id}

def write_record(folder, source, path_id, kind, name, data):
    payload = {"source": source, "path_id": path_id, "type": kind, "name": name, "data": data}
    (folder / f"{kind}_{path_id}.json").write_text(json.dumps(payload), encoding="utf-8")

with tempfile.TemporaryDirectory() as tmp:
    project = Path(tmp) / "Project"
    recovered = project / "Assets" / "Recovered"
    meta = recovered / "Metadata" / "Objects"
    meshes = recovered / "Meshes"
    textures = recovered / "Textures"
    for folder in (meta, meshes, textures):
        folder.mkdir(parents=True)

    source = "data.unity3d"
    write_record(meta, source, 1, "GameObject", "Car", {"m_Name": "Car", "m_IsActive": 1, "m_Layer": 0})
    write_record(meta, source, 2, "Transform", "CarTransform", {
        "m_GameObject": pptr(1), "m_Father": pptr(0),
        "m_LocalPosition": {"x": 1, "y": 2, "z": 3},
        "m_LocalRotation": {"x": 0, "y": 0, "z": 0, "w": 1},
        "m_LocalScale": {"x": 1, "y": 1, "z": 1}
    })
    write_record(meta, source, 3, "MeshFilter", "CarMeshFilter", {"m_GameObject": pptr(1), "m_Mesh": pptr(101)})
    write_record(meta, source, 4, "MeshRenderer", "CarRenderer", {"m_GameObject": pptr(1), "m_Materials": [pptr(201)]})
    write_record(meta, source, 5, "BoxCollider", "CarCollider", {
        "m_GameObject": pptr(1), "m_Enabled": 1, "m_IsTrigger": 0,
        "m_Center": {"x": 0, "y": 0, "z": 0}, "m_Size": {"x": 2, "y": 1, "z": 4}
    })
    write_record(meta, source, 101, "Mesh", "CarMesh", {"m_Name": "CarMesh"})
    write_record(meta, source, 201, "Material", "CarPaint", {
        "m_SavedProperties": {
            "m_Colors": [{"first": {"name": "_Color"}, "second": {"r": 0.2, "g": 0.4, "b": 0.8, "a": 1.0}}],
            "m_Floats": [{"first": {"name": "_Metallic"}, "second": 0.7}],
            "m_TexEnvs": [{"first": {"name": "_MainTex"}, "second": {"m_Texture": pptr(301)}}]
        }
    })
    write_record(meta, source, 301, "Texture2D", "CarPaintTexture", {"m_Name": "CarPaintTexture"})
    write_record(meta, source, 999, "MonoScript", "ScriptOnly", {"m_ClassName": "Example"})
    write_record(meta, source, 10, "GameObject", "NoTransform", {"m_Name": "NoTransform", "m_IsActive": 1, "m_Layer": 0})

    (meshes / "data.unity3d__CarMesh__101.obj").write_text("# synthetic mesh\n", encoding="utf-8")
    (textures / "data.unity3d__CarPaintTexture__301.png").write_bytes(b"synthetic")

    subprocess.run([sys.executable, str(BUILDER), str(project)], capture_output=True, text=True, check=True)
    manifest = json.loads((recovered / "Metadata" / "scene_manifest.json").read_text(encoding="utf-8"))
    diagnostics = json.loads((recovered / "Metadata" / "reference_diagnostics.json").read_text(encoding="utf-8"))

    assert manifest["object_count"] == 2, manifest["object_count"]
    assert manifest["mesh_link_count"] == 1, manifest["mesh_link_count"]
    assert manifest["local_material_reference_count"] == 1, manifest["local_material_reference_count"]
    assert manifest["resolved_material_metadata_count"] == 1, manifest["resolved_material_metadata_count"]
    assert diagnostics["component_count"] == 3, diagnostics["component_count"]
    assert diagnostics["unattached_component_count"] == 0, diagnostics["unattached_component_count"]
    assert diagnostics["non_scene_asset_record_count"] == 4, diagnostics["non_scene_asset_record_count"]
    car = next(x for x in manifest["objects"] if x["name"] == "Car")
    assert car["material_records"][0]["color"] == [0.2, 0.4, 0.8, 1.0]
    assert car["material_records"][0]["metallic"] == 0.7
    assert car["material_records"][0]["main_texture"].endswith("data.unity3d__CarPaintTexture__301.png")
    assert len(car["component_records"]) == 3

print("PASS: scene objects, components, mesh, material, texture, and asset-only records.")
