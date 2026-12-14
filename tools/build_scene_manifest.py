#!/usr/bin/env python3
"""Build a normalized scene reconstruction manifest from UnityPy metadata."""
import json, re
from pathlib import Path

ROOT = Path("output/ExportedProject/Assets/Recovered")
META = ROOT / "Metadata" / "Objects"
OUT = ROOT / "Metadata" / "scene_manifest.json"
def clean(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(s or "unnamed"))
def refs(value):
    if isinstance(value, dict):
        if "m_PathID" in value:
            try:
                yield int(value["m_PathID"])
            except Exception:
                pass
        for v in value.values():
            yield from refs(v)
    elif isinstance(value, list):
        for v in value:
            yield from refs(v)
def vec(v, default):
    if not isinstance(v, dict): return default
    return [float(v.get(k, default[i])) for i,k in enumerate(("x","y","z"))]
def quat(v):
    if not isinstance(v, dict): return [0,0,0,1]
    return [float(v.get(k,d)) for k,d in zip(("x","y","z","w"),(0,0,0,1))]

records = []
by_key = {}
for f in META.glob("*.json"):
    try: d = json.loads(f.read_text(encoding="utf-8"))
    except Exception: continue
    if not all(k in d for k in ("source","path_id","type","data")): continue
    rec = {"source":d["source"],"path_id":int(d["path_id"]),"type":d["type"],
           "name":d.get("name") or d["type"],"data":d["data"],"file":f.name}
    records.append(rec)
    by_key[(rec["source"],rec["path_id"])] = rec
by_type = {}
for r in records: by_type.setdefault((r["source"],r["type"]),[]).append(r)

def resolve(source, pid, kind=None):
    r = by_key.get((source,pid))
    if r and (kind is None or r["type"] == kind): return r
    return None

mesh_files = {}
for p in (ROOT/"Meshes").glob("*.obj"):
    # filename format: sourceTag__meshName__pathid.obj
    m = re.search(r"__(\-?\d+)\.obj$", p.name)
    if m: mesh_files[int(m.group(1))] = str(p.relative_to(ROOT.parent.parent)).replace("\\","/")

objects = []
for go in [r for r in records if r["type"] == "GameObject"]:
    data = go["data"] if isinstance(go["data"],dict) else {}
    comp_ids = list(dict.fromkeys(refs(data.get("m_Component", []))))
    tr = next((resolve(go["source"],pid) for pid in comp_ids
               if resolve(go["source"],pid) and resolve(go["source"],pid)["type"] in ("Transform","RectTransform")),None)
    td = tr["data"] if tr and isinstance(tr["data"],dict) else {}
    pos = vec(td.get("m_LocalPosition"),[0,0,0])
    scale = vec(td.get("m_LocalScale"),[1,1,1])
    rot = quat(td.get("m_LocalRotation"))
    parent_ids = list(refs(td.get("m_Father",{})))
    parent = parent_ids[0] if parent_ids else 0
    mesh_path = None
    renderer = None
    for pid in comp_ids:
        c = resolve(go["source"],pid)
        if not c: continue
        if c["type"] == "MeshFilter":
            md = c["data"] if isinstance(c["data"],dict) else {}
            mids = list(refs(md.get("m_Mesh",{})))
            if mids and mids[0] in mesh_files: mesh_path = mesh_files[mids[0]]
        if c["type"] in ("MeshRenderer","SkinnedMeshRenderer"): renderer = c["type"]
    objects.append({
        "source":go["source"],"path_id":go["path_id"],"name":go["name"],
        "active":bool(data.get("m_IsActive",1)),"layer":int(data.get("m_Layer",0)),
        "transform_id":tr["path_id"] if tr else 0,"parent_transform_id":parent,
        "position":pos,"rotation":rot,"scale":scale,"mesh":mesh_path,
        "renderer":renderer
    })
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps({"format":1,"object_count":len(objects),"objects":objects},indent=2),encoding="utf-8")
print(f"SCENE MANIFEST: {len(objects)} GameObjects; {sum(1 for o in objects if o['mesh'])} mesh links")
if not objects: raise SystemExit("Manifest kosong: metadata GameObject tidak ditemukan.")
