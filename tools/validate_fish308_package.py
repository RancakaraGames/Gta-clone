#!/usr/bin/env python3
"""Validate Fish308 geometry, rig links, weights and bind poses before Unity import."""
from pathlib import Path
import json, math, sys

root = Path("work/unity_export/Fish308Rig")
rig_path = root / "rig_hierarchy.json"
skin_path = root / "skinning_data.json"
rig = json.loads(rig_path.read_text(encoding="utf-8"))
skin = json.loads(skin_path.read_text(encoding="utf-8"))
assert rig.get("format") == "fish308-rig-hierarchy-v1"
assert skin.get("format") == "fish308-skinning-data-v1"
transforms = rig["transforms"]
by_id = {x["transform_id"]: x for x in transforms}
gameobjects = {x["gameobject_id"] for x in transforms}
assert len(by_id) == len(transforms), "Duplicate transform IDs"
assert len(gameobjects) == len(transforms), "Duplicate GameObject IDs"
assert len(skin["renderers"]) == 8, f"Expected 8 source renderer instances, got {len(skin['renderers'])}"
seen = set()
for renderer in skin["renderers"]:
    name = renderer["name"]
    assert renderer["gameobject_id"] in gameobjects, f"{name}: GameObject missing"
    assert renderer["root_bone_transform_id"] in by_id, f"{name}: root bone missing"
    bones = renderer["bone_transform_ids"]
    assert len(bones) == renderer["bone_count"]
    assert all(b in by_id for b in bones), f"{name}: unresolved bone"
    assert len(renderer["weights"]) == renderer["vertex_count"] * 8, f"{name}: flattened weight count"
    assert len(renderer["bindposes"]) == renderer["bone_count"] * 16, f"{name}: flattened bind pose count"
    for i in range(renderer["vertex_count"]):
        row = renderer["weights"][i*8:(i+1)*8]
        indices, weights = row[::2], row[1::2]
        assert all(float(x).is_integer() and 0 <= x < renderer["bone_count"] for x in indices), f"{name}: invalid bone index at vertex {i}"
        assert all(math.isfinite(w) and w >= 0 for w in weights), f"{name}: invalid weight at vertex {i}"
        assert abs(sum(weights)-1.0) < 1e-4, f"{name}: weights do not sum to one at vertex {i}"
    assert all(math.isfinite(x) for x in renderer["bindposes"]), f"{name}: non-finite bind pose"
    obj = root / renderer["exported_file"]
    assert obj.is_file(), f"{name}: missing OBJ {obj}"
    vertices = texcoords = normals = faces = 0
    max_indices = [0, 0, 0]
    with obj.open(encoding="utf-8") as stream:
        for line in stream:
            fields = line.strip().split()
            if not fields:
                continue
            kind = fields[0]
            if kind == "v": vertices += 1
            elif kind == "vt": texcoords += 1
            elif kind == "vn": normals += 1
            elif kind == "f":
                faces += 1
                for token in fields[1:]:
                    parts = token.split("/")
                    assert len(parts) == 3 and all(parts), f"{name}: malformed face token {token}"
                    for j, part in enumerate(parts):
                        idx = int(part)
                        assert idx > 0, f"{name}: non-positive OBJ index"
                        max_indices[j] = max(max_indices[j], idx)
    assert vertices == renderer["vertex_count"], f"{name}: OBJ vertices {vertices} != weights {renderer['vertex_count']}"
    assert texcoords == vertices and normals == vertices, f"{name}: OBJ vertex/UV/normal arrays do not align"
    assert max_indices == [vertices]*3, f"{name}: OBJ indices do not span aligned vertex arrays"
    assert faces > 0, f"{name}: no faces"
    seen.add((name, renderer["exported_file"]))
print(f"Fish308 validation passed: {len(transforms)} transforms, {len(skin['renderers'])} renderer instances, {len(seen)} named mesh variants.")
