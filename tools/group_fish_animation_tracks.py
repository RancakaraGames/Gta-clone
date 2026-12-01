#!/usr/bin/env python3
"""Group decoded Fish308 scalar channels by Unity binding without guessing vector tangents."""
import csv
import json
import math
from pathlib import Path

ROOT = Path("work/unity_export")
SOURCE = ROOT / "unity_fish308_animation_curves.csv"
OUTPUT = ROOT / "unity_fish308_animation_tracks.json"
PROPERTY = {1: "m_LocalPosition", 2: "m_LocalRotation", 3: "m_LocalScale", 4: "localEulerAnglesRaw"}


def number(value):
    if value == "":
        return None
    if value == "inf":
        return "inf"
    result = float(value)
    return result if math.isfinite(result) else str(result)


def main():
    grouped = {}
    with SOURCE.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            clip = row["clip_name"]
            binding_index = int(row["binding_index"])
            attribute = int(row["attribute"]) if row["attribute"] else 0
            type_id = int(row["type_id"]) if row["type_id"] else 0
            component = int(row["component_index"])
            key = (binding_index, attribute, type_id)
            tracks = grouped.setdefault(clip, {})
            track = tracks.setdefault(key, {
                "binding_index": binding_index,
                "path": row["binding_hierarchy_path"],
                "path_hash": int(row["binding_path_hash"]),
                "attribute": attribute,
                "property": PROPERTY.get(attribute, "unknown"),
                "type_id": type_id,
                "component_count": int(row["component_count"]),
                "components": {}
            })
            keys = track["components"].setdefault(str(component), [])
            keys.append({
                "time": float(row["time_seconds"]),
                "value": number(row["value"]),
                "in_slope": number(row["in_slope"]),
                "out_slope": number(row["out_slope"]),
                "hermite_c0": number(row["hermite_c0"]),
                "hermite_c1": number(row["hermite_c1"]),
                "storage": row["storage"]
            })

    result = {
        "format": "fish308-scalar-animation-tracks-v1",
        "source": "Unity serialized Fish308 AnimationClip streamed/dense/constant data",
        "clips": []
    }
    total_keys = 0
    for clip_name, tracks in sorted(grouped.items()):
        output_tracks = []
        for _, track in sorted(tracks.items()):
            for component, keys in track["components"].items():
                keys.sort(key=lambda item: item["time"])
                if any(keys[i]["time"] > keys[i + 1]["time"] for i in range(len(keys) - 1)):
                    raise ValueError(f"Unsorted key times in {clip_name}/{track['binding_index']}/{component}")
                if int(component) >= track["component_count"]:
                    raise ValueError(f"Component out of range in {clip_name}/{track['binding_index']}")
                if any(item["value"] is None for item in keys):
                    raise ValueError(f"Missing key value in {clip_name}/{track['binding_index']}/{component}")
                total_keys += len(keys)
            output_tracks.append(track)
        result["clips"].append({"name": clip_name, "tracks": output_tracks})

    OUTPUT.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    print(f"Grouped {total_keys} scalar keys into {sum(len(c['tracks']) for c in result['clips'])} binding tracks")
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
