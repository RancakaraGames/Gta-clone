#!/usr/bin/env python3
"""Recover IL2CPP type/method metadata from an Android Unity APK."""
import json
import subprocess
import sys
from pathlib import Path

if len(sys.argv) != 4:
    raise SystemExit("Usage: recover_il2cpp.py <APK-extracted-input> <Il2CppDumper.dll> <output-dir>")

input_root = Path(sys.argv[1]).resolve()
tool = Path(sys.argv[2]).resolve()
output = Path(sys.argv[3]).resolve()
output.mkdir(parents=True, exist_ok=True)

binaries = sorted(input_root.rglob("libil2cpp.so"))
metadata_files = sorted(input_root.rglob("global-metadata.dat"))

def preferred(paths, token):
    return sorted(paths, key=lambda p: (token not in p.as_posix().lower(), len(p.as_posix())))[0] if paths else None

binary = preferred(binaries, "arm64-v8a")
metadata = preferred(metadata_files, "managed/metadata")

report = {
    "tool": "Perfare Il2CppDumper v6.7.46",
    "status": "missing_inputs",
    "binary_candidates": len(binaries),
    "metadata_candidates": len(metadata_files),
    "binary": str(binary.relative_to(input_root)) if binary else None,
    "metadata": str(metadata.relative_to(input_root)) if metadata else None,
    "return_code": None,
    "output_files": [],
    "dummy_dll_count": 0,
    "note": "IL2CPP metadata restores type/member declarations and method names/offset metadata; it does not restore original C# method bodies."
}

if binary and metadata and tool.is_file():
    command = ["dotnet", str(tool), str(binary), str(metadata), str(output)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=1800)
        report["return_code"] = result.returncode
        report["stdout_tail"] = result.stdout[-20000:]
        report["stderr_tail"] = result.stderr[-20000:]
        files = [p for p in output.rglob("*") if p.is_file()]
        report["output_files"] = [p.relative_to(output).as_posix() for p in files[:500]]
        report["dummy_dll_count"] = sum(1 for p in files if p.parent.name == "DummyDll" and p.suffix.lower() == ".dll")
        if result.returncode == 0 and any(p.name == "dump.cs" for p in files):
            report["status"] = "success"
        else:
            report["status"] = "failed"
    except subprocess.TimeoutExpired as exc:
        report["status"] = "timeout"
        report["stdout_tail"] = (exc.stdout or "")[-20000:] if isinstance(exc.stdout, str) else ""
        report["stderr_tail"] = (exc.stderr or "")[-20000:] if isinstance(exc.stderr, str) else ""
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = f"{type(exc).__name__}: {exc}"
elif not tool.is_file():
    report["status"] = "tool_missing"

report_path = output / "il2cpp_recovery_report.json"
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "status": report["status"],
    "binary": report["binary"],
    "metadata": report["metadata"],
    "dummy_dll_count": report["dummy_dll_count"],
    "report": str(report_path)
}, ensure_ascii=False))
