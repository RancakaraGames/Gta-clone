from pathlib import Path
import csv
import json
import re

ROOT = Path("assets/original")
BUNDLE = "3d62f0b3be29a2a2b3e40caa72dcfb35.unity3d"
HIERARCHY_FILE = ROOT / "unity_hierarchy_inventory.csv"
COMPONENT_FILE = ROOT / "unity_component_links.csv"
UI_FILE = ROOT / "ui_asset_mapping.csv"
OUTPUT = Path("scenes/original_battle_ui_prefabs.tscn")

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def vec(value, fallback=(0.0, 0.0)):
    try:
        parts = [float(x.strip()) for x in value.split(",")]
        return tuple((parts + list(fallback))[:2])
    except (ValueError, AttributeError):
        return fallback

def safe_name(value):
    value = re.sub(r"[^A-Za-z0-9_]+", "_", value or "Object").strip("_")
    if not value or value[0].isdigit():
        value = "N_" + value
    return value[:48]

if not all(path.exists() for path in (HIERARCHY_FILE, COMPONENT_FILE, UI_FILE)):
    raise SystemExit("Original Unity hierarchy/UI inventories are missing")

hierarchy = [r for r in read_csv(HIERARCHY_FILE) if r["bundle"] == BUNDLE]
components = [r for r in read_csv(COMPONENT_FILE) if r["bundle"] == BUNDLE]
ui_rows = [r for r in read_csv(UI_FILE) if r["bundle"] == BUNDLE]

go_names = {r["gameobject_path_id"]: r["gameobject_name"] for r in components}
transform_by_go = {r["gameobject_path_id"]: r for r in hierarchy}
transform_by_id = {r["transform_path_id"]: r for r in hierarchy}

# Keep the UI hierarchy and every ancestor, preserving the original parent relationships.
used = set()
for row in ui_rows:
    go_id = row["gameobject_path_id"]
    current = transform_by_go.get(go_id)
    while current and current["transform_path_id"] not in used:
        used.add(current["transform_path_id"])
        current = transform_by_id.get(current["parent_transform_path_id"])

nodes = []
for transform_id in used:
    row = transform_by_id[transform_id]
    go_id = row["gameobject_path_id"]
    name = go_names.get(go_id, "UnityObject")
    parent = transform_by_id.get(row["parent_transform_path_id"])
    parent_go = parent["gameobject_path_id"] if parent else ""
    nodes.append({
        "transform": transform_id,
        "go": go_id,
        "name": name,
        "parent_go": parent_go,
        "row": row,
    })

# Parent-first ordering ensures every Godot parent exists before its children.
node_by_go = {n["go"]: n for n in nodes}
ordered = []
pending = list(nodes)
while pending:
    progressed = False
    for node in pending[:]:
        if not node["parent_go"] or node["parent_go"] not in node_by_go or node["parent_go"] in {x["go"] for x in ordered}:
            ordered.append(node)
            pending.remove(node)
            progressed = True
    if not progressed:
        ordered.extend(pending)
        break

names = {}
for node in ordered:
    names[node["go"]] = safe_name(node["name"]) + "_" + re.sub(r"[^0-9]", "", node["go"])[-8:]

ui_by_go = {}
for row in ui_rows:
    ui_by_go.setdefault(row["gameobject_path_id"], []).append(row)

# Collect textures and build stable external-resource IDs.
textures = {}
for rows in ui_by_go.values():
    for row in rows:
        path = row.get("godot_sprite_file", "")
        if path and path not in textures and Path(path).exists():
            textures[path] = "tex" + str(len(textures) + 1)

lines = ['[gd_scene load_steps=' + str(1 + len(textures)) + ' format=3]', '']
for path, resource_id in textures.items():
    lines.append('[ext_resource type="Texture2D" path="' + path.replace('"', '') + '" id="' + resource_id + '"]')
lines.append('')
lines.append('[node name="OriginalBattleUIPrefabs" type="Control"]')
lines.append('layout_mode = 3')
lines.append('anchors_preset = 15')
lines.append('anchor_right = 1.0')
lines.append('anchor_bottom = 1.0')
lines.append('grow_horizontal = 2')
lines.append('grow_vertical = 2')
lines.append('mouse_filter = 2')
lines.append('')

for node in ordered:
    parent_go = node["parent_go"]
    parent_path = "." if not parent_go or parent_go not in names else "." + "/" + names[parent_go]
    node_name = names[node["go"]]
    row = node["row"]
    pos_x, pos_y = vec(row.get("anchored_position", ""))
    size_x, size_y = vec(row.get("size_delta", ""), (0.0, 0.0))
    pivot_x, pivot_y = vec(row.get("pivot", ""), (0.5, 0.5))
    left = pos_x - pivot_x * size_x
    top = -pos_y - pivot_y * size_y
    right = left + size_x
    bottom = top + size_y
    anchor_min_x, anchor_min_y = vec(row.get("anchor_min", ""))
    anchor_max_x, anchor_max_y = vec(row.get("anchor_max", ""))
    lines.append('[node name="' + node_name + '" type="Control" parent="' + parent_path + '"]')
    lines.append('layout_mode = 0')
    lines.append('anchor_left = ' + str(anchor_min_x))
    lines.append('anchor_top = ' + str(1.0 - anchor_max_y))
    lines.append('anchor_right = ' + str(anchor_max_x))
    lines.append('anchor_bottom = ' + str(1.0 - anchor_min_y))
    lines.append('offset_left = ' + str(left))
    lines.append('offset_top = ' + str(top))
    lines.append('offset_right = ' + str(right))
    lines.append('offset_bottom = ' + str(bottom))
    lines.append('mouse_filter = 2')
    lines.append('')

    for index, ui in enumerate(ui_by_go.get(node["go"], [])):
        cls = ui.get("component_class", "")
        text_value = ui.get("text_content", "")
        sprite_path = ui.get("godot_sprite_file", "")
        child_name = safe_name(cls or "Component") + "_" + str(index + 1)
        child_path = parent_path + "/" + node_name
        if cls in ("Image", "RawImage") and sprite_path and sprite_path in textures:
            lines.append('[node name="' + child_name + '" type="TextureRect" parent="' + child_path + '"]')
            lines.append('layout_mode = 1')
            lines.append('anchors_preset = 15')
            lines.append('anchor_right = 1.0')
            lines.append('anchor_bottom = 1.0')
            lines.append('grow_horizontal = 2')
            lines.append('grow_vertical = 2')
            lines.append('texture = ExtResource("' + textures[sprite_path] + '")')
            lines.append('expand_mode = 1')
            lines.append('stretch_mode = 5')
            lines.append('mouse_filter = 2')
            lines.append('')
        elif cls == "Text" and text_value:
            lines.append('[node name="' + child_name + '" type="Label" parent="' + child_path + '"]')
            lines.append('layout_mode = 1')
            lines.append('anchors_preset = 15')
            lines.append('anchor_right = 1.0')
            lines.append('anchor_bottom = 1.0')
            lines.append('grow_horizontal = 2')
            lines.append('grow_vertical = 2')
            lines.append('text = ' + json.dumps(text_value, ensure_ascii=False))
            try:
                size = float(ui.get("font_size") or 0)
                if size > 0:
                    lines.append('theme_override_font_sizes/font_size = ' + str(max(8, min(64, round(size * 0.75)))))
            except ValueError:
                pass
            lines.append('horizontal_alignment = 1')
            lines.append('vertical_alignment = 1')
            lines.append('mouse_filter = 2')
            lines.append('')

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Built {OUTPUT} from {len(ordered)} original Unity battle-UI prefab hierarchy nodes and {len(ui_rows)} component records")
