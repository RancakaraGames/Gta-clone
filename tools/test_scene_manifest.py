#!/usr/bin/env python3
"""Fast synthetic regression test for the recovered Unity scene manifest builder."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BUILDER = REPO / "tools" / "build_scene_manifest.py"
SUMMARIZER = REPO / "tools" / "summarize_recovery.py"
IL2CPP_RUNNER = REPO / "tools" / "recover_il2cpp.py"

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
    write_record(meta, source, 6, "MeshCollider", "CarMeshCollider", {
        "m_GameObject": pptr(1), "m_Enabled": 1, "m_IsTrigger": 0,
        "m_Convex": 1, "m_Mesh": pptr(101)
    })
    write_record(meta, source, 7, "CharacterController", "DriverController", {
        "m_GameObject": pptr(1), "m_Enabled": 1, "m_Center": {"x": 0, "y": 1, "z": 0},
        "m_Radius": 0.5, "m_Height": 2.0, "m_SlopeLimit": 60.0,
        "m_StepOffset": 0.4, "m_SkinWidth": 0.08
    })
    write_record(meta, source, 24, "MeshFilter", "JsonOnlyFilter", {"m_GameObject": pptr(1), "m_Mesh": pptr(102)})
    write_record(meta, source, 25, "MeshFilter", "RawOnlyFilter", {"m_GameObject": pptr(1), "m_Mesh": pptr(103)})
    write_record(meta, source, 8, "AudioSource", "EngineAudio", {
        "m_GameObject": pptr(1), "m_Enabled": 1, "m_Volume": 0.5,
        "m_Pitch": 1.2, "Loop": 1, "m_PlayOnAwake": 0, "m_SpatialBlend": 0.8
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
    write_record(meta, source, 20, "GameObject", "HUD", {"m_Name": "HUD", "m_IsActive": 1, "m_Layer": 5})
    write_record(meta, source, 21, "RectTransform", "HUDRect", {
        "m_GameObject": pptr(20), "m_Father": pptr(0),
        "m_LocalPosition": {"x": 0, "y": 0, "z": 0},
        "m_LocalRotation": {"x": 0, "y": 0, "z": 0, "w": 1},
        "m_LocalScale": {"x": 1, "y": 1, "z": 1},
        "m_AnchorMin": {"x": 0.1, "y": 0.2}, "m_AnchorMax": {"x": 0.9, "y": 0.8},
        "m_AnchoredPosition": {"x": 12, "y": -8},
        "m_SizeDelta": {"x": 300, "y": 100}, "m_Pivot": {"x": 0.5, "y": 0.5},
        "m_OffsetMin": {"x": -100, "y": -50}, "m_OffsetMax": {"x": 100, "y": 50}
    })
    write_record(meta, source, 22, "Canvas", "HUDCanvas", {
        "m_GameObject": pptr(20), "m_Enabled": 1, "m_RenderMode": 0,
        "m_PlaneDistance": 100, "m_PixelPerfect": 1, "m_SortingOrder": 3
    })
    write_record(meta, source, 23, "CanvasGroup", "HUDGroup", {
        "m_GameObject": pptr(20), "m_Enabled": 1, "m_Alpha": 0.8,
        "m_Interactable": 1, "m_BlocksRaycasts": 1, "m_IgnoreParentGroups": 0
    })

    source_tag = Path(source).name
    (meshes / f"{source_tag}__CarMesh__101.obj").write_text("# synthetic mesh\\n", encoding="utf-8")
    (meshes / f"{source_tag}__JsonOnlyMesh__102.mesh.json").write_text(json.dumps({"vertices": []}), encoding="utf-8")
    raw_dir = recovered / "Raw"
    raw_dir.mkdir(parents=True)
    (raw_dir / f"{source_tag}__RawOnlyMesh__103__mesh.bin").write_bytes(b"raw-mesh")
    (textures / f"{source_tag}__CarPaintTexture__301.png").write_bytes(b"synthetic")

    subprocess.run([sys.executable, str(BUILDER), str(project)], capture_output=True, text=True, check=True)
    manifest = json.loads((recovered / "Metadata" / "scene_manifest.json").read_text(encoding="utf-8"))
    diagnostics = json.loads((recovered / "Metadata" / "reference_diagnostics.json").read_text(encoding="utf-8"))

    assert manifest["object_count"] == 3, manifest["object_count"]
    assert manifest["mesh_link_count"] == 1, manifest["mesh_link_count"]
    assert manifest["local_material_reference_count"] == 1, manifest["local_material_reference_count"]
    assert manifest["resolved_material_metadata_count"] == 1, manifest["resolved_material_metadata_count"]
    assert diagnostics["component_count"] == 10, diagnostics["component_count"]
    assert diagnostics["mesh_export_inventory"]["mesh_json_files"] == 1
    assert diagnostics["mesh_export_inventory"]["raw_mesh_fallback_files"] == 1
    assert diagnostics["mesh_export_inventory"]["local_mesh_references_json_only"] == 1
    assert diagnostics["mesh_export_inventory"]["local_mesh_references_raw_only"] == 1
    assert diagnostics["mesh_export_inventory"]["local_mesh_references_without_export"] == 0
    assert diagnostics["unattached_component_count"] == 0, diagnostics["unattached_component_count"]
    assert diagnostics["non_scene_asset_record_count"] == 4, diagnostics["non_scene_asset_record_count"]
    car = next(x for x in manifest["objects"] if x["name"] == "Car")
    assert car["material_records"][0]["color"] == [0.2, 0.4, 0.8, 1.0]
    assert car["material_records"][0]["metallic"] == 0.7
    assert car["material_records"][0]["main_texture"].endswith(source_tag + "__CarPaintTexture__301.png")
    assert len(car["component_records"]) == 8
    hud = next(x for x in manifest["objects"] if x["name"] == "HUD")
    assert hud["is_rect_transform"] is True
    assert hud["anchor_min"] == [0.1, 0.2] and hud["anchor_max"] == [0.9, 0.8]
    canvas = next(x for x in hud["component_records"] if x["type"] == "Canvas")
    assert canvas["render_mode"] == 0 and canvas["sorting_order"] == 3
    canvas_group = next(x for x in hud["component_records"] if x["type"] == "CanvasGroup")
    assert canvas_group["alpha"] == 0.8 and canvas_group["interactable"] is True
    mesh_collider = next(x for x in car["component_records"] if x["type"] == "MeshCollider")
    assert mesh_collider["convex"] is True and mesh_collider["mesh_asset"].endswith(source_tag + "__CarMesh__101.obj")
    character = next(x for x in car["component_records"] if x["type"] == "CharacterController")
    assert character["slope_limit"] == 60.0 and character["step_offset"] == 0.4
    audio = next(x for x in car["component_records"] if x["type"] == "AudioSource")
    assert audio["volume"] == 0.5 and audio["pitch"] == 1.2 and audio["spatial_blend"] == 0.8

    (recovered / "Metadata" / "recovery_report.json").write_text(json.dumps({
        "totals": {"objects_seen": 10, "files_exported": 2},
        "type_counts": {"GameObject": 2, "Mesh": 1},
        "error_counts_by_type": {}, "raw_fallback_counts_by_type": {}
    }), encoding="utf-8")
    il2cpp_dir = recovered / "IL2CPP"
    il2cpp_dir.mkdir(parents=True)
    (il2cpp_dir / "il2cpp_recovery_report.json").write_text(json.dumps({
        "status": "success", "tool": "synthetic", "dummy_dll_count": 2,
        "output_files": ["dump.cs", "DummyDll/Assembly-CSharp.dll"],
        "note": "Synthetic metadata-only test"
    }), encoding="utf-8")
    diagnostics_dir = Path(tmp) / "Diagnostics"
    subprocess.run([sys.executable, str(SUMMARIZER), str(project), str(diagnostics_dir)],
                   capture_output=True, text=True, check=True)
    summary = json.loads((diagnostics_dir / "recovery_summary.json").read_text(encoding="utf-8"))
    assert summary["il2cpp_recovery"]["status"] == "success"
    assert summary["il2cpp_recovery"]["dummy_dll_count"] == 2
    assert summary["scene_manifest"]["mesh_link_count"] == 1
    assert summary["reference_diagnostics"]["component_count"] == 10
    assert summary["asset_inventory"]["Meshes"]["files"] == 2

with tempfile.TemporaryDirectory() as empty_tmp:
    empty_input = Path(empty_tmp) / "EmptyApk"
    empty_input.mkdir()
    fake_tool = Path(empty_tmp) / "Il2CppDumper.dll"
    fake_tool.write_bytes(b"test placeholder")
    il2cpp_output = Path(empty_tmp) / "NoIl2Cpp"
    subprocess.run([sys.executable, str(IL2CPP_RUNNER), str(empty_input), str(fake_tool), str(il2cpp_output)],
                   capture_output=True, text=True, check=True)
    il2cpp_report = json.loads((il2cpp_output / "il2cpp_recovery_report.json").read_text(encoding="utf-8"))
    assert il2cpp_report["status"] == "missing_inputs"
    assert il2cpp_report["binary_candidates"] == 0 and il2cpp_report["metadata_candidates"] == 0


with tempfile.TemporaryDirectory() as valid_tmp:
    root = Path(valid_tmp)
    apk_input = root / "apk"
    arm64_dir = apk_input / "lib" / "arm64-v8a"
    metadata_dir = apk_input / "assets" / "bin" / "Data" / "Managed" / "Metadata"
    arm64_dir.mkdir(parents=True)
    metadata_dir.mkdir(parents=True)
    # Minimal ELF64/AArch64 header sufficient to test signature and architecture parsing.
    elf = bytearray(64)
    elf[:4] = bytes.fromhex("7f454c46")
    elf[4] = 2
    elf[5] = 1
    elf[18:20] = (183).to_bytes(2, "little")
    (arm64_dir / "libil2cpp.so").write_bytes(elf)
    # IL2CPP metadata magic followed by a synthetic version number.
    (metadata_dir / "global-metadata.dat").write_bytes(bytes.fromhex("af1bb1fa") + (29).to_bytes(4, "little") + b"synthetic")
    dumper = root / "Il2CppDumper.dll"
    dumper.write_bytes(b"synthetic test placeholder")
    fake_bin = root / "fake-bin"
    fake_bin.mkdir()
    fake_dotnet = fake_bin / "dotnet"
    fake_dotnet.write_text(
        "#!/usr/bin/env python3\\n"
        "import pathlib, sys\\n"
        "if len(sys.argv) == 2 and sys.argv[1] == '--version':\\n"
        " print('6.0.999-test'); raise SystemExit(0)\\n"
        "out = pathlib.Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True)\\n"
        "(out / 'dump.cs').write_text('// synthetic dump')\\n"
        "print('synthetic dumper success')\\n",
        encoding="utf-8"
    )
    fake_dotnet.chmod(0o755)
    il2cpp_output = root / "output"
    import os
    env = os.environ.copy()
    env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")
    subprocess.run(
        [sys.executable, str(IL2CPP_RUNNER), str(apk_input), str(dumper), str(il2cpp_output)],
        capture_output=True, text=True, check=True, env=env
    )
    report = json.loads((il2cpp_output / "il2cpp_recovery_report.json").read_text(encoding="utf-8"))
    assert report["status"] == "success", report
    assert report["binary_info"]["is_elf"] is True, report["binary_info"]
    assert report["binary_info"]["elf_architecture"] == "AArch64", report["binary_info"]
    assert report["metadata_info"]["has_il2cpp_metadata_magic"] is True, report["metadata_info"]
    assert report["metadata_info"]["metadata_version"] == 29, report["metadata_info"]
    assert report["dotnet_version"] == "6.0.999-test", report["dotnet_version"]
    assert report["dummy_dll_count"] == 0
    assert "dump.cs" in report["output_files"]

print("PASS: scene graph, materials, diagnostics, IL2CPP missing-input handling, ELF/metadata parsing, and mocked Dumper execution.")
