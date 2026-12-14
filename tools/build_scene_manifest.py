#!/usr/bin/env python3
"""Build a scene manifest from UnityPy metadata exported by recover_unity_assets.py."""
import json, re, sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: build_scene_manifest.py <ExportedProject>")
PROJECT = Path(sys.argv[1]).resolve()
ROOT = PROJECT / "Assets" / "Recovered"
META = ROOT / "Metadata" / "Objects"
OUT = ROOT / "Metadata" / "scene_manifest.json"

def refs(value):
    if isinstance(value, dict):
        if "m_PathID" in value:
            try: yield int(value["m_PathID"])
            except Exception: pass
        for v in value.values(): yield from refs(v)
    elif isinstance(value, list):
        for v in value: yield from refs(v)
def vec(v, default):
    if not isinstance(v, dict): return default
    return [float(v.get(k, default[i])) for i,k in enumerate(("x","y","z"))]
def quat(v):
    if not isinstance(v, dict): return [0.0,0.0,0.0,1.0]
    return [float(v.get(k,d)) for k,d in zip(("x","y","z","w"),(0,0,0,1))]

records=[]; lookup={}
for f in META.glob("*.json"):
    try: d=json.loads(f.read_text(encoding="utf-8"))
    except Exception: continue
    if not all(k in d for k in ("source","path_id","type","data")): continue
    r={"source":d["source"],"path_id":int(d["path_id"]),"type":d["type"],
       "name":d.get("name") or d["type"],"data":d["data"]}
    records.append(r); lookup[(r["source"],r["path_id"])]=r

mesh_files={}
for p in (ROOT/"Meshes").glob("*.obj"):
    m=re.search(r"__(-?\\d+)\\.obj$",p.name)
    if m: mesh_files[int(m.group(1))]="Assets/Recovered/Meshes/"+p.name

objects=[]
for go in (r for r in records if r["type"]=="GameObject"):
    d=go["data"] if isinstance(go["data"],dict) else {}
    comp_ids=list(dict.fromkeys(refs(d.get("m_Component",[]))))
    comps=[lookup.get((go["source"],pid)) for pid in comp_ids]
    comps=[c for c in comps if c]
    tr=next((c for c in comps if c["type"] in ("Transform","RectTransform")),None)
    td=tr["data"] if tr and isinstance(tr["data"],dict) else {}
    parent_ids=list(refs(td.get("m_Father",{})))
    mesh=None; renderer=None
    for c in comps:
        if c["type"]=="MeshFilter":
            ids=list(refs(c["data"].get("m_Mesh",{})))
            if ids and ids[0] in mesh_files: mesh=mesh_files[ids[0]]
        elif c["type"] in ("MeshRenderer","SkinnedMeshRenderer"): renderer=c["type"]
    objects.append({
      "source":go["source"],"path_id":go["path_id"],"name":go["name"],
      "active":bool(d.get("m_IsActive",1)),"layer":int(d.get("m_Layer",0)),
      "transform_id":tr["path_id"] if tr else 0,
      "parent_transform_id":parent_ids[0] if parent_ids else 0,
      "position":vec(td.get("m_LocalPosition"),[0,0,0]),
      "rotation":quat(td.get("m_LocalRotation")),
      "scale":vec(td.get("m_LocalScale"),[1,1,1]),
      "mesh":mesh,"renderer":renderer
    })
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps({"format":1,"object_count":len(objects),"objects":objects},indent=2),encoding="utf-8")
linked=sum(bool(o["mesh"]) for o in objects)
print(f"SCENE MANIFEST: {len(objects)} GameObjects; {linked} mesh links")
if not objects: raise SystemExit("Manifest kosong: metadata GameObject tidak ditemukan.")
