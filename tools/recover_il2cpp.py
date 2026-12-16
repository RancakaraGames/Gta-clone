#!/usr/bin/env python3
"""Recover IL2CPP type/method metadata and record actionable input diagnostics."""
import json
import platform
import struct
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

def file_info(path, kind):
    if not path or not path.is_file():
        return None
    info = {"size_bytes": path.stat().st_size}
    with path.open("rb") as stream:
        head = stream.read(64)
    info["first_16_bytes_hex"] = head[:16].hex()
    if kind == "elf":
        info["is_elf"] = head.startswith(bytes.fromhex("7f454c46"))
        if info["is_elf"] and len(head) >= 20:
            elf_class = head[4]
            endian = "<" if head[5] == 1 else ">" if head[5] == 2 else None
            info["elf_class"] = {1: "32-bit", 2: "64-bit"}.get(elf_class, "unknown")
            if endian:
                machine = struct.unpack(endian + "H", head[18:20])[0]
                info["elf_machine"] = machine
                info["elf_architecture"] = {183: "AArch64", 40: "ARM", 3: "x86", 62: "x86_64"}.get(machine, "unknown")
    else:
        info["has_il2cpp_metadata_magic"] = len(head) >= 8 and head[:4] == bytes.fromhex("af1bb1fa")
        if info["has_il2cpp_metadata_magic"]:
            info["metadata_version"] = struct.unpack("<I", head[4:8])[0]
    return info

binary = preferred(binaries, "arm64-v8a")
metadata = preferred(metadata_files, "managed/metadata")
report = {
    "tool": "Perfare Il2CppDumper v6.7.46",
    "status": "missing_inputs",
    "binary_candidates": len(binaries),
    "metadata_candidates": len(metadata_files),
    "binary": str(binary.relative_to(input_root)) if binary else None,
    "metadata": str(metadata.relative_to(input_root)) if metadata else None,
    "binary_info": file_info(binary, "elf"),
    "metadata_info": file_info(metadata, "metadata"),
    "tool_exists": tool.is_file(),
    "tool_size_bytes": tool.stat().st_size if tool.is_file() else None,
    "python_version": platform.python_version(),
    "platform": platform.platform(),
    "dotnet_version": None,
    "return_code": None,
    "command": None,
    "output_files": [],
    "dummy_dll_count": 0,
    "note": "IL2CPP metadata restores type/member declarations and method names/offset metadata; it does not restore original C# method bodies."
}

if binary and metadata and tool.is_file():
    try:
        runtime = subprocess.run(["dotnet", "--version"], capture_output=True, text=True, timeout=30)
        report["dotnet_version"] = runtime.stdout.strip() or runtime.stderr.strip()
        report["dotnet_version_return_code"] = runtime.returncode
    except Exception as exc:
        report["dotnet_version_error"] = f"{type(exc).__name__}: {exc}"

    command = ["dotnet", str(tool), str(binary), str(metadata), str(output)]
    report["command"] = ["dotnet", "<Il2CppDumper.dll>", "<libil2cpp.so>", "<global-metadata.dat>", "<output-dir>"]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=1800)
        report["return_code"] = result.returncode
        report["stdout_tail"] = result.stdout[-20000:]
        report["stderr_tail"] = result.stderr[-20000:]
        files = [p for p in output.rglob("*") if p.is_file() and p.name != "il2cpp_recovery_report.json"]
        report["output_files"] = [p.relative_to(output).as_posix() for p in files[:500]]
        report["dummy_dll_count"] = sum(1 for p in files if p.parent.name == "DummyDll" and p.suffix.lower() == ".dll")
        if result.returncode == 0 and any(p.name == "dump.cs" for p in files):
            report["status"] = "success"
        else:
            report["status"] = "failed"
            if report["binary_info"] and not report["binary_info"].get("is_elf"):
                report["input_warning"] = "libil2cpp.so candidate does not have an ELF signature"
            if report["metadata_info"] and not report["metadata_info"].get("has_il2cpp_metadata_magic"):
                report["input_warning"] = "global-metadata.dat candidate does not have the expected IL2CPP metadata magic"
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
    "binary_info": report["binary_info"],
    "metadata": report["metadata"],
    "metadata_info": report["metadata_info"],
    "dotnet_version": report["dotnet_version"],
    "dummy_dll_count": report["dummy_dll_count"],
    "report": str(report_path)
}, ensure_ascii=False))
