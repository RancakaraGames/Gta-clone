#!/usr/bin/env python3
"""Group decoded Fish308 scalar channels into Unity-importable JSON tracks."""
import csv, json, math
from pathlib import Path
ROOT=Path("work/unity_export")
SOURCE=ROOT/"unity_fish308_animation_curves.csv"
OUTPUT=ROOT/"unity_fish308_animation_tracks.json"
PROPERTY={1:"m_LocalPosition",2:"m_LocalRotation",3:"m_LocalScale"}
def finite_number(value):
    if value=="" or value=="inf": return None
    result=float(value)
    return result if math.isfinite(result) else None
def main():
    grouped={}
    with SOURCE.open(newline="",encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            clip=row["clip_name"]; bi=int(row["binding_index"])
            attr=int(row["attribute"]) if row["attribute"] else 0
            tid=int(row["type_id"]) if row["type_id"] else 0
            ci=int(row["component_index"]); key=(bi,attr,tid)
            tracks=grouped.setdefault(clip,{})
            track=tracks.setdefault(key,{"bindingIndex":bi,"path":row["binding_hierarchy_path"],
                "pathHash":int(row["binding_path_hash"]),"attribute":attr,
                "property":PROPERTY.get(attr,"unsupported"),"typeId":tid,
                "componentCount":int(row["component_count"]),"components":{}})
            keys=track["components"].setdefault(ci,[])
            stepped=(row["storage"]=="streamed" and row["hermite_c0"]=="0.0" and
                     row["hermite_c1"]=="0.0" and row["out_slope"]=="0.0")
            keys.append({"time":float(row["time_seconds"]),"value":float(row["value"]),
                "inSlope":finite_number(row["in_slope"]),"outSlope":finite_number(row["out_slope"]),
                "hasTangents":row["storage"]=="streamed","stepped":stepped,"storage":row["storage"]})
    result={"format":"fish308-unity-animation-import-v1","clips":[]}; total=0
    for clip,tracks in sorted(grouped.items()):
        out=[]
        for _,track in sorted(tracks.items()):
            components=[]
            for ci,keys in sorted(track["components"].items()):
                keys.sort(key=lambda k:k["time"])
                if int(ci)>=track["componentCount"]: raise ValueError("Component index out of range")
                if any(keys[i]["time"]>keys[i+1]["time"] for i in range(len(keys)-1)): raise ValueError("Unsorted key times")
                if len({k["time"] for k in keys})!=len(keys): raise ValueError("Duplicate key times")
                components.append({"index":int(ci),"keys":keys}); total+=len(keys)
            out.append({k:track[k] for k in ("bindingIndex","path","pathHash","attribute","property","typeId","componentCount")} | {"components":components})
        result["clips"].append({"name":clip,"tracks":out})
    OUTPUT.write_text(json.dumps(result,separators=(",",":"),allow_nan=False),encoding="utf-8")
    print(f"Grouped {total} scalar keys into {sum(len(c['tracks']) for c in result['clips'])} binding tracks")
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes)")
if __name__=="__main__": main()
