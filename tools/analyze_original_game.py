from pathlib import Path
import os
import csv
import json
import re
from collections import Counter, defaultdict

ROOT = Path("Assets/OriginalExtracted/SourceData")
OUT = ROOT / "reconstruction_discovery_report.md"
TOKENS = {
    "hall/lobby": ["hall", "lobby", "mainview", "main_view"],
    "battle/arena": ["battle", "arena", "fight", "combat"],
    "room/matchmaking": ["room", "seat", "match"],
    "fish/boss": ["fish", "boss", "shark", "whale"],
    "cannon/projectile": ["cannon", "bullet", "projectile", "gun"],
    "login/launcher": ["login", "launcher", "launch"],
    "stage/scene": ["stage", "scene"],
}
def hits(value):
    low = str(value or "").lower()
    return [group for group, words in TOKENS.items() if any(w in low for w in words)]

lines = ["# Fishing Frenzy original-data discovery report", "",
         "Generated from extracted Unity bundle inventories, the preserved runtime log, and PlayerAssets manifests.",
         "This report identifies leads only; a name or log entry is not proof that a complete playable scene was recovered.", ""]

# Rank bundle names using object names and exported asset filenames.
inventory = ROOT / "unity_object_inventory.csv"
bundle_scores = defaultdict(Counter)
bundle_examples = defaultdict(lambda: defaultdict(list))
if inventory.exists():
    with inventory.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            bundle = row.get("bundle", "")
            sample = " ".join([row.get("object_name", ""), Path(row.get("exported_file", "")).name])
            for group in hits(sample):
                bundle_scores[bundle][group] += 1
                if len(bundle_examples[bundle][group]) < 5:
                    bundle_examples[bundle][group].append(row.get("object_name", ""))
lines += ["## Bundle candidates from serialized object names", "",
          "| Bundle | Category signals | Example object names |", "|---|---|---|"]
ranked = sorted(bundle_scores.items(), key=lambda x: sum(x[1].values()), reverse=True)
for bundle, scores in ranked[:50]:
    cats = ", ".join(f"{k}: {v}" for k, v in scores.most_common())
    examples = "; ".join(dict.fromkeys(v for vals in bundle_examples[bundle].values() for v in vals if v))[:220]
    lines.append(f"| `{bundle}` | {cats} | {examples} |")
if not ranked:
    lines.append("| No inventory rows found | | |")

# Summarize serialized hierarchy and renderer/UI density per bundle.
hierarchy_path = ROOT / "unity_hierarchy_inventory.csv"
ui_path = ROOT / "unity_ui_component_inventory.csv"
renderer_path = ROOT / "unity_renderer_inventory.csv"
structure = defaultdict(Counter)
root_names = defaultdict(list)
if hierarchy_path.exists():
    with hierarchy_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            bundle = row.get("bundle", "")
            structure[bundle]["transforms"] += 1
            if not row.get("parent_transform_path_id", ""):
                if len(root_names[bundle]) < 8:
                    root_names[bundle].append(row.get("transform_type", "") + ":" + row.get("gameobject_path_id", ""))
if ui_path.exists():
    with ui_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            structure[row.get("bundle", "")]["ui_components"] += 1
if renderer_path.exists():
    with renderer_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            kind = row.get("renderer_type", "")
            if kind in ("SpriteRenderer", "MeshFilter", "MeshRenderer"):
                structure[row.get("bundle", "")][kind] += 1
lines += ["", "## Serialized hierarchy and visual-component density", "",
          "Counts below indicate serialized structure available for reconstruction; they do not prove a bundle is a complete scene.", "",
          "| Bundle | Transforms | UI components | SpriteRenderer | MeshFilter | MeshRenderer |", "|---|---:|---:|---:|---:|---:|"]
for bundle, counts in sorted(structure.items(), key=lambda item: (item[1]["ui_components"] + item[1]["SpriteRenderer"] + item[1]["MeshRenderer"], item[1]["transforms"]), reverse=True)[:30]:
    lines.append(f"| \`{bundle}\` | {counts['transforms']} | {counts['ui_components']} | {counts['SpriteRenderer']} | {counts['MeshFilter']} | {counts['MeshRenderer']} |")
if not structure:
    lines.append("| No hierarchy/component inventory found | 0 | 0 | 0 | 0 | 0 |")

# Cross-check skinned-renderer bone references against recovered Transform hierarchies.
skinned_path = ROOT / "unity_skinned_mesh_inventory.csv"
mesh_skinning_path = ROOT / "unity_mesh_skinning_inventory.csv"
bone_rows = []
known_transforms = defaultdict(set)
if hierarchy_path.exists():
    with hierarchy_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            known_transforms[row.get("bundle", "")].add(row.get("transform_path_id", ""))
mesh_skinning = {}
if mesh_skinning_path.exists():
    with mesh_skinning_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            mesh_skinning[(row.get("bundle", ""), row.get("mesh_path_id", ""))] = row
if skinned_path.exists():
    with skinned_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            bundle = row.get("bundle", "")
            bone_ids = [x for x in row.get("bone_transform_path_ids", "").split(";") if x]
            available = known_transforms.get(bundle, set())
            resolved = sum(1 for bone_id in bone_ids if bone_id in available)
            mesh_info = mesh_skinning.get((bundle, row.get("mesh_path_id", "")), {})
            bone_rows.append((bundle, row.get("renderer_name", ""), row.get("mesh_path_id", ""),
                              row.get("bone_count", ""), resolved, len(bone_ids),
                              mesh_info.get("bind_pose_count", "unknown"),
                              row.get("root_bone_path_id", "") in available))
lines += ["", "## Skinned fish rig recovery evidence", "",
          "This section checks whether serialized SkinnedMeshRenderer bone Transform references and mesh bind-pose metadata were preserved. A complete rig still requires correct mesh vertex weights, materials, and animation data.", "",
          "| Bundle | Renderer | Mesh ID | Bone refs | Resolved in hierarchy | Bind poses | Root bone found |",
          "|---|---|---:|---:|---:|---:|---|"]
for row in bone_rows[:100]:
    lines.append(f"| `{row[0]}` | {row[1]} | {row[2]} | {row[5]} | {row[4]} | {row[6]} | {'yes' if row[7] else 'no'} |")
if not bone_rows:
    lines.append("| No skinned renderer inventory found | | | 0 | 0 | unknown | no |")
lines += ["", f"Skinned renderer records checked: {len(bone_rows)}.",
          f"Mesh skinning metadata records: {len(mesh_skinning)}.",
          "A matching bone Transform reference is evidence for reconstruction, not proof that the exported OBJ retains skin weights.", ""]

# Search the original log for stage/module transitions and asset-loading hints.
log = ROOT / "fishing_runtime_log.txt"
if log.exists():
    log_lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    selected = []
    # Keep explicit stage transitions and asset-loading evidence. Avoid broad
    # business-module namespace matches, which mostly capture install noise.
    strong_patterns = (
        "hallstage", "battlestage", "loginstage", "launcherstage",
        "assetbundle", "loadasset", "load bundle", "bundle url",
        "roomconnectmodule", "enterroom", "enter room",
        "场景切换", "进入场景", "加载场景", "加载资源", "资源包",
    )
    for i, line in enumerate(log_lines):
        low = line.lower()
        if any(term in low for term in strong_patterns):
            selected.append((i + 1, line.strip()[:400]))
    lines += ["", "## Runtime log leads", "",
              f"Preserved log lines: {len(log_lines)}. Explicit stage/asset matches: {len(selected)}. Showing up to 200.", ""]
    for number, line in selected[:200]:
        lines.append(f"- Line {number}: `{line.replace(chr(96), chr(39))}`")
else:
    lines += ["", "## Runtime log leads", "", "No preserved fishing_runtime_log.txt was found.", ""]

# Summarize manifests and surface asset paths/names containing scene-related terms.
manifest_files = sorted(ROOT.glob("build_*.json")) + ([ROOT / "versions.json"] if (ROOT / "versions.json").exists() else [])
manifest_strings = Counter()
manifest_examples = defaultdict(list)
def walk(value):
    if isinstance(value, dict):
        for k, v in value.items():
            manifest_strings[str(k)] += 1
            walk(v)
    elif isinstance(value, list):
        for v in value:
            walk(v)
    elif isinstance(value, str):
        for group in hits(value):
            manifest_strings[group] += 1
            if len(manifest_examples[group]) < 15:
                manifest_examples[group].append(value[:180])
lines += ["", "## PlayerAssets manifest summary", "",
          f"Manifest files copied: {len(manifest_files)}.", ""]
for path in manifest_files:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        before = manifest_strings.copy()
        walk(data)
        lines.append(f"- `{path.name}`: valid JSON; top-level type: {type(data).__name__}.")
    except Exception as exc:
        lines.append(f"- `{path.name}`: could not parse JSON ({type(exc).__name__}).")
for group, count in manifest_strings.most_common():
    if group in TOKENS:
        examples = "; ".join(manifest_examples[group][:8])
        lines.append(f"- {group}: {count} signals. Examples: {examples}")

lines += ["", "## Interpretation and next step", "",
          "- Prioritize bundle candidates with repeated object-name signals, then inspect their serialized GameObject/Transform/component links and renderer references.",
          "- Use runtime log context to distinguish a stage actually entered at runtime from a module name merely loaded.",
          "- The APK's IL2CPP build does not provide editable original C# source; this report does not claim to recover gameplay code.",
          "- Do not replace the original lobby or battle arena with a generic mock scene. Reconstruct only after the corresponding source hierarchy and assets are identified.", ""]
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines), encoding="utf-8")
Path("work").mkdir(exist_ok=True)
Path("work/reconstruction_discovery_report.md").write_text("\n".join(lines), encoding="utf-8")
summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
if summary_path:
    with Path(summary_path).open("a", encoding="utf-8") as f:
        f.write("\n## Original game discovery report\n\n")
        f.write("\n".join(lines[:80]))
print(f"Discovery report generated: {OUT}")
print(f"Ranked bundle candidates: {len(ranked)}")
print(f"Manifests analyzed: {len(manifest_files)}")

print("\\n".join(lines[:140]))
