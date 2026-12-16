#!/usr/bin/env python3
"""Create a compact diagnostics package without duplicating the full Unity export."""
import json
import sys
from collections import Counter
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit("Usage: summarize_recovery.py <ExportedProject> <OutputDirectory>")

project = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
meta = project / "Assets" / "Recovered" / "Metadata"

def load(name):
    path = meta / name
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

recovery = load("recovery_report.json")
manifest = load("scene_manifest.json")
diagnostics = load("reference_diagnostics.json")
totals = recovery.get("totals", {})
unresolved = diagnostics.get("unresolved_references", [])
unresolved_counts = Counter(x.get("kind", "unknown") for x in unresolved)
asset_inventory = {}
for folder in ("Meshes", "Textures", "Sprites", "Audio", "Fonts", "Shaders", "Raw", "TextAssets"):
    root = project / "Assets" / "Recovered" / folder
    files = [p for p in root.rglob("*") if p.is_file()] if root.exists() else []
    ext = Counter(p.suffix.lower() for p in files)
    asset_inventory[folder] = {
        "files": len(files),
        "bytes": sum(p.stat().st_size for p in files),
        "extensions": dict(ext),
    }

il2cpp_path = project / "Assets" / "Recovered" / "IL2CPP" / "il2cpp_recovery_report.json"
il2cpp = json.loads(il2cpp_path.read_text(encoding="utf-8")) if il2cpp_path.is_file() else {}

summary = {
    "il2cpp_recovery": {
        "status": il2cpp.get("status", "not_run"),
        "tool": il2cpp.get("tool"),
        "binary": il2cpp.get("binary"),
        "metadata": il2cpp.get("metadata"),
        "binary_info": il2cpp.get("binary_info"),
        "metadata_info": il2cpp.get("metadata_info"),
        "tool_exists": il2cpp.get("tool_exists"),
        "tool_size_bytes": il2cpp.get("tool_size_bytes"),
        "python_version": il2cpp.get("python_version"),
        "platform": il2cpp.get("platform"),
        "dotnet_version": il2cpp.get("dotnet_version"),
        "dotnet_version_return_code": il2cpp.get("dotnet_version_return_code"),
        "dotnet_version_error": il2cpp.get("dotnet_version_error"),
        "command": il2cpp.get("command"),
        "input_warning": il2cpp.get("input_warning"),
        "dummy_dll_count": il2cpp.get("dummy_dll_count", 0),
        "output_file_count": len(il2cpp.get("output_files", [])),
        "note": il2cpp.get("note"),
        "error": il2cpp.get("error"),
        "return_code": il2cpp.get("return_code"),
        "stdout_tail": (il2cpp.get("stdout_tail") or "")[-12000:],
        "stderr_tail": (il2cpp.get("stderr_tail") or "")[-12000:],
        "output_files": il2cpp.get("output_files", [])[:100],
    },
    "recovery_totals": totals,
    "unity_type_counts": recovery.get("type_counts", {}),
    "export_error_counts_by_type": recovery.get("error_counts_by_type", {}),
    "raw_fallback_counts_by_type": recovery.get("raw_fallback_counts_by_type", {}),
    "scene_manifest": {
        "format": manifest.get("format"),
        "object_count": manifest.get("object_count", 0),
        "transform_count": manifest.get("transform_count", 0),
        "decoded_gameobject_count": manifest.get("decoded_gameobject_count", 0),
        "mesh_link_count": manifest.get("mesh_link_count", 0),
        "local_mesh_reference_count": manifest.get("local_mesh_reference_count", 0),
        "local_material_reference_count": manifest.get("local_material_reference_count", 0),
        "resolved_material_metadata_count": manifest.get("resolved_material_metadata_count", 0),
        "serialized_reference_count": len(manifest.get("serialized_references", [])),
    },
    "reference_diagnostics": {
        "component_count": diagnostics.get("component_count", 0),
        "component_candidate_count": diagnostics.get("component_candidate_count", 0),
        "non_scene_asset_record_count": diagnostics.get("non_scene_asset_record_count", 0),
        "unattached_component_count": diagnostics.get("unattached_component_count", 0),
        "unresolved_reference_count": diagnostics.get("unresolved_reference_count", 0),
        "unresolved_counts_by_kind": dict(unresolved_counts),
        "unresolved_sample": unresolved[:50],
        "unattached_component_sample": diagnostics.get("unattached_components", [])[:50],
    },
    "asset_inventory": asset_inventory,
}
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "recovery_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "il2cpp_status": summary["il2cpp_recovery"]["status"],
    "il2cpp_dummy_dlls": summary["il2cpp_recovery"]["dummy_dll_count"],
    "objects": summary["scene_manifest"]["object_count"],
    "mesh_links": summary["scene_manifest"]["mesh_link_count"],
    "material_links": summary["scene_manifest"]["resolved_material_metadata_count"],
    "unresolved_references": summary["reference_diagnostics"]["unresolved_reference_count"],
    "diagnostics_file": str(out_dir / "recovery_summary.json")
}, ensure_ascii=False))
