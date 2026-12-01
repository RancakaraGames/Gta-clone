from pathlib import Path
import csv
import re
import struct
import UnityPy

SOURCE = Path("work/extracted/com.weile.bygame/files/Bundles")
OUT = Path("work/unity_export")
OUT.mkdir(parents=True, exist_ok=True)

def safe_name(value, fallback):
    value = str(value or fallback)
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return (value[:100] or fallback)

def field(data, *names):
    for name in names:
        value = getattr(data, name, None)
        if value not in (None, ""):
            return value
    return ""

def member(value, *names, default=None):
    """Read a UnityPy object member or a serialized type-tree dictionary member."""
    for name in names:
        if isinstance(value, dict) and name in value:
            return value[name]
        item = getattr(value, name, None)
        if item is not None:
            return item
    return default

def pointer_id(value):
    return getattr(value, "path_id", "") if value else ""

def pointer_list(values):
    result = []
    for value in values or []:
        ptr = getattr(value, "component", None)
        if ptr is None and isinstance(value, dict):
            ptr = value.get("component", value.get("m_Component"))
        pid = pointer_id(ptr if ptr is not None else value)
        if pid != "":
            result.append(str(pid))
    return ";".join(result)

def vector_text(value):
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return ",".join(str(x) for x in value)
    parts = []
    for key in ("x", "y", "z", "w"):
        item = getattr(value, key, None)
        if item is not None:
            parts.append(str(item))
    return ",".join(parts) if parts else str(value)

rows = []
errors = []
script_rows = []
hierarchy_rows = []
component_rows = []
skinned_rows = []
mesh_skinning_rows = []
mesh_skin_weight_rows = []
mesh_bind_pose_rows = []
mesh_bone_hash_rows = []
mesh_vertex_stream_rows = []
mesh_schema_rows = []
animation_rows = []
animation_detail_rows = []
animator_rows = []
animator_controller_rows = []

def inspect_animation_value(bundle_name, clip_path_id, clip_name, value, path="root", depth=0):
    """Record nested AnimationClip typetree shapes without dumping huge payloads."""
    if depth > 10:
        return
    if isinstance(value, dict):
        keys = list(value.keys())
        sample = "keys=" + repr([str(k) for k in keys[:24]])
        animation_detail_rows.append((
            bundle_name, clip_path_id, clip_name, path, "dict", len(keys), sample[:1800]
        ))
        for key, child in value.items():
            inspect_animation_value(
                bundle_name, clip_path_id, clip_name, child,
                f"{path}.{key}", depth + 1
            )
    elif isinstance(value, (list, tuple)):
        sample = repr(value[:8])[:1800]
        animation_detail_rows.append((
            bundle_name, clip_path_id, clip_name, path, type(value).__name__, len(value), sample
        ))
        # Traverse only a few representative entries; retain full list length above.
        if value and isinstance(value[0], (dict, list, tuple)):
            for index, child in enumerate(value[:3]):
                inspect_animation_value(
                    bundle_name, clip_path_id, clip_name, child,
                    f"{path}[{index}]", depth + 1
                )
    elif isinstance(value, (bytes, bytearray)):
        animation_detail_rows.append((
            bundle_name, clip_path_id, clip_name, path, type(value).__name__,
            len(value), "hex=" + bytes(value[:48]).hex()
        ))
    else:
        animation_detail_rows.append((
            bundle_name, clip_path_id, clip_name, path, type(value).__name__,
            1, repr(value)[:1800]
        ))
ui_rows = []
renderer_rows = []
counts = {}
referenced_sprite_cache = {}

def export_sprite_reference(pointer, bundle_stem):
    if not pointer or not pointer_id(pointer):
        return ""
    key = (bundle_stem, str(pointer_id(pointer)))
    if key in referenced_sprite_cache:
        return referenced_sprite_cache[key]
    try:
        sprite_data = pointer.read()
        image = getattr(sprite_data, "image", None)
        if image is None:
            return ""
        target_dir = OUT / "ReferencedSprite"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{bundle_stem}_{pointer_id(pointer)}_referenced.png"
        image.save(target)
        referenced_sprite_cache[key] = str(target)
        return str(target)
    except Exception:
        return ""

bundle_files = sorted(p for p in SOURCE.rglob("*") if p.is_file())
for bundle in bundle_files:
    try:
        env = UnityPy.load(str(bundle))
    except Exception as exc:
        errors.append((str(bundle), "BUNDLE_LOAD", repr(exc)))
        continue

    for obj in env.objects:
        typ = getattr(obj.type, "name", str(obj.type))
        try:
            data = obj.read()
            obj_name = getattr(data, "name", "") or f"{typ}_{obj.path_id}"
            display_name = field(data, "m_Name", "name") or obj_name

            if typ == "AnimationClip":
                try:
                    animation_tree = obj.read_typetree()
                except Exception:
                    animation_tree = {}
                if not isinstance(animation_tree, dict):
                    animation_tree = {}
                # Keep complete serialized Mecanim payloads for decoding; CSV is only a compact inventory.
                def animation_json_safe(value):
                    if isinstance(value, dict):
                        return {str(k): animation_json_safe(v) for k, v in value.items()}
                    if isinstance(value, (list, tuple)):
                        return [animation_json_safe(v) for v in value]
                    if isinstance(value, (bytes, bytearray)):
                        return {"__bytes_hex__": bytes(value).hex()}
                    if value is None or isinstance(value, (str, int, float, bool)):
                        return value
                    try:
                        return float(value)
                    except (TypeError, ValueError):
                        return str(value)
                animation_dir = OUT / "AnimationClipData"
                animation_dir.mkdir(parents=True, exist_ok=True)
                animation_file = animation_dir / f"{bundle.stem}_{obj.path_id}_{safe_name(display_name, 'clip')}.json"
                with animation_file.open("w", encoding="utf-8") as animation_handle:
                    import json
                    json.dump(animation_json_safe(animation_tree), animation_handle, separators=(",", ":"))
                animation_keys = sorted(str(key) for key in animation_tree.keys())
                inspect_animation_value(
                    bundle.name, obj.path_id, str(display_name), animation_tree
                )
                animation_summaries = []
                for key, value in animation_tree.items():
                    key_lower = str(key).lower()
                    if any(token in key_lower for token in ("curve", "event", "binding", "muscle", "clipsetting")):
                        if isinstance(value, dict):
                            detail = f"dict:{len(value)}:{repr(list(value.keys())[:12])[:300]}"
                        elif isinstance(value, (list, tuple)):
                            detail = f"{type(value).__name__}:{len(value)}:{repr(value[:1])[:300]}"
                        else:
                            detail = f"{type(value).__name__}:{repr(value)[:180]}"
                        animation_summaries.append(f"{key}={detail}")
                animation_rows.append((
                    bundle.name, obj.path_id, str(display_name),
                    ";".join(animation_keys), " || ".join(animation_summaries)
                ))
            name = safe_name(obj_name, f"{typ}_{obj.path_id}")
            base = OUT / typ
            base.mkdir(parents=True, exist_ok=True)
            prefix = f"{bundle.stem}_{obj.path_id}_{name}"
            exported = ""

            if typ in ("Texture2D", "Sprite"):
                image = getattr(data, "image", None)
                if image is not None:
                    target = base / f"{prefix}.png"
                    image.save(target)
                    exported = str(target)
            elif typ == "AudioClip":
                samples = getattr(data, "samples", {}) or {}
                for sample_name, sample in samples.items():
                    sample_file = safe_name(sample_name, f"{prefix}.audio")
                    target = base / f"{prefix}_{sample_file}"
                    if hasattr(sample, "save"):
                        sample.save(str(target))
                    elif isinstance(sample, (bytes, bytearray)):
                        target.write_bytes(sample)
                    else:
                        continue
                    exported = str(target)
            elif typ == "TextAsset":
                raw = getattr(data, "script", b"")
                if isinstance(raw, str):
                    raw = raw.encode("utf-8", errors="replace")
                if raw:
                    target = base / f"{prefix}.txt"
                    target.write_bytes(raw)
                    exported = str(target)
            elif typ == "Mesh":
                try:
                    # Capture the actual UnityPy object/type-tree schema even when
                    # skinning fields are absent or exposed under different names.
                    try:
                        attr_names = sorted(x for x in dir(data) if not x.startswith("_"))
                    except Exception:
                        attr_names = []
                    try:
                        tree = obj.read_typetree()
                        tree_keys = sorted(str(x) for x in tree.keys()) if isinstance(tree, dict) else []
                    except Exception:
                        tree_keys = []
                    interesting = sorted(set(
                        x for x in attr_names + tree_keys
                        if any(token in x.lower() for token in ("skin", "bone", "bind", "vertex", "weight", "index"))
                    ))
                    # Record values and shapes from the serialized type tree. UnityPy
                    # exposes some Mesh members as lazy properties that can appear in
                    # dir(data) but return empty values through getattr().
                    def summarize_mesh_value(value):
                        if value is None:
                            return "None", 0, ""
                        if isinstance(value, (str, bytes, bytearray)):
                            return type(value).__name__, len(value), repr(value[:48])
                        try:
                            count = len(value)
                        except Exception:
                            count = 1
                        if isinstance(value, dict):
                            sample = repr(list(value.items())[:2])[:240]
                        elif isinstance(value, (list, tuple)):
                            sample = repr(value[:2])[:240]
                        else:
                            sample = repr(value)[:240]
                        return type(value).__name__, count, sample
                    tree_value_summaries = []
                    if isinstance(tree, dict):
                        for key in ("m_BindPose", "m_BoneNameHashes", "m_BonesAABB",
                                    "m_RootBoneNameHash", "m_Skin", "m_VariableBoneCountWeights",
                                    "m_VertexData", "m_StreamData", "m_CompressedMesh"):
                            if key in tree:
                                value = tree[key]
                                value_type, value_count, value_sample = summarize_mesh_value(value)
                                if key == "m_VertexData" and isinstance(value, dict):
                                    channels = value.get("m_Channels", [])
                                    streams = value.get("m_Streams", [])
                                    stream = value.get("m_DataSize", b"")
                                    value_sample = (
                                        f"vertex_count={value.get('m_VertexCount', '')}; "
                                        f"data_size_bytes={len(stream) if isinstance(stream, (bytes, bytearray)) else 0}; "
                                        f"streams={repr(streams)[:3000]}; channels={repr(channels)[:3000]}"
                                    )
                                elif key == "m_CompressedMesh" and isinstance(value, dict):
                                    nested = []
                                    for nested_key, nested_value in value.items():
                                        nested_type, nested_count, nested_sample = summarize_mesh_value(nested_value)
                                        nested.append(f"{nested_key}:{nested_type}:{nested_count}:{nested_sample[:180]}")
                                    value_sample = " || ".join(nested)[:4000]
                                elif key == "m_StreamData" and isinstance(value, dict):
                                    value_sample = repr(value)[:1200]
                                elif isinstance(value, list):
                                    value_sample = repr(value[:2])[:1200]
                                tree_value_summaries.append(
                                    f"{key}:{value_type}:{value_count}:{value_sample}"
                                )
                    mesh_schema_rows.append((
                        bundle.name, obj.path_id, str(display_name),
                        type(data).__name__, ";".join(attr_names),
                        ";".join(tree_keys), ";".join(interesting),
                        " || ".join(tree_value_summaries)
                    ))
                    # Prefer serialized type-tree values: several Mesh skinning
                    # properties are present in the file but UnityPy exposes empty lazy attributes.
                    tree = tree if isinstance(tree, dict) else {}
                    bind_poses = tree.get("m_BindPose", getattr(data, "m_BindPose", [])) or []
                    bone_hashes = tree.get("m_BoneNameHashes", getattr(data, "m_BoneNameHashes", [])) or []
                    bones_aabb = tree.get("m_BonesAABB", getattr(data, "m_BonesAABB", [])) or []
                    variable_weights = tree.get("m_VariableBoneCountWeights", getattr(data, "m_VariableBoneCountWeights", [])) or []
                    root_hash = tree.get("m_RootBoneNameHash", getattr(data, "m_RootBoneNameHash", ""))
                    skin = tree.get("m_Skin", getattr(data, "m_Skin", [])) or []
                    vertex_data = tree.get("m_VertexData", getattr(data, "m_VertexData", None))
                    vertex_count = int(
                        tree.get("m_VertexCount", 0) or
                        member(vertex_data, "m_VertexCount", default=0) or 0
                    )
                    for bind_pose_index, bind_pose in enumerate(bind_poses):
                        mesh_bind_pose_rows.append((
                            bundle.name, obj.path_id, str(display_name),
                            bind_pose_index, repr(bind_pose)
                        ))
                    for bone_hash_index, bone_hash in enumerate(bone_hashes):
                        mesh_bone_hash_rows.append((
                            bundle.name, obj.path_id, str(display_name),
                            bone_hash_index, str(bone_hash)
                        ))
                    bind_pose_count = len(bind_poses)
                    bone_hash_count = len(bone_hashes)
                    aabb_count = len(bones_aabb)
                    variable_weight_count = len(variable_weights)
                    active_weight_count = 0
                    for vertex_index, bone_weight in enumerate(skin):
                        weights = list(member(bone_weight, "weight", "m_Weight", "weights", default=[]) or [])
                        indices = list(member(bone_weight, "boneIndex", "m_BoneIndex", "bone_indices", default=[]) or [])
                        active_weight_count += sum(1 for weight in weights if float(weight or 0) > 0)
                        padded_weights = (weights + [0.0] * 4)[:4]
                        padded_indices = (indices + [0] * 4)[:4]
                        if any(float(weight or 0) > 0 for weight in padded_weights):
                            mesh_skin_weight_rows.append((
                                bundle.name, obj.path_id, str(display_name), vertex_index,
                                padded_indices[0], padded_weights[0],
                                padded_indices[1], padded_weights[1],
                                padded_indices[2], padded_weights[2],
                                padded_indices[3], padded_weights[3]
                            ))

                    # Unity 2022 stores some skinned mesh weights in vertex streams
                    # rather than the legacy m_Skin or m_CompressedMesh arrays.
                    skin_weight_vertex_count = len(skin)
                    if active_weight_count == 0:
                        channels = member(vertex_data, "m_Channels", default=[]) or []
                        streams = member(vertex_data, "m_Streams", default=[]) or []
                        raw_vertex_bytes = member(vertex_data, "m_DataSize", default=b"") or b""
                        if isinstance(raw_vertex_bytes, bytearray):
                            raw_vertex_bytes = bytes(raw_vertex_bytes)
                        stream_rows = []
                        for stream_index, stream_info in enumerate(streams):
                            stream_offset = int(member(stream_info, "offset", "m_Offset", default=0) or 0)
                            stream_stride = int(member(stream_info, "stride", "m_Stride", default=0) or 0)
                            stream_rows.append((stream_index, stream_offset, stream_stride))
                            mesh_vertex_stream_rows.append((
                                bundle.name, obj.path_id, str(display_name),
                                stream_index, stream_offset, stream_stride,
                                len(raw_vertex_bytes) if isinstance(raw_vertex_bytes, bytes) else 0
                            ))
                        # Some Unity serialized Mesh versions omit m_Streams even though
                        # m_DataSize contains all vertex streams. Rebuild stream offsets
                        # from channel declarations (16-byte aligned stream starts).
                        if not stream_rows and isinstance(raw_vertex_bytes, bytes) and channels:
                            format_sizes = {0: 4, 1: 2, 2: 1, 3: 1, 4: 2, 5: 2,
                                            6: 1, 7: 1, 8: 2, 9: 2, 10: 4, 11: 4}
                            stream_layout = {}
                            for channel in channels:
                                if not isinstance(channel, dict):
                                    continue
                                stream_id = int(channel.get("stream", -1))
                                fmt = int(channel.get("format", -1))
                                dim = int(channel.get("dimension", 0) or 0)
                                offset = int(channel.get("offset", 0) or 0)
                                if stream_id < 0 or dim <= 0 or fmt not in format_sizes:
                                    continue
                                end = offset + dim * format_sizes[fmt]
                                stream_layout[stream_id] = max(stream_layout.get(stream_id, 0), end)
                            cursor = 0
                            for stream_id in sorted(stream_layout):
                                cursor = (cursor + 15) // 16 * 16
                                stride = stream_layout[stream_id]
                                stream_rows.append((stream_id, cursor, stride))
                                mesh_vertex_stream_rows.append((
                                    bundle.name, obj.path_id, str(display_name),
                                    stream_id, cursor, stride, len(raw_vertex_bytes)
                                ))
                                cursor += vertex_count * stride
                        weight_channel = channels[12] if len(channels) > 12 else None
                        index_channel = channels[13] if len(channels) > 13 else None
                        if (isinstance(raw_vertex_bytes, bytes) and vertex_count > 0 and
                                isinstance(weight_channel, dict) and isinstance(index_channel, dict)):
                            weight_stream = int(weight_channel.get("stream", -1))
                            index_stream = int(index_channel.get("stream", -1))
                            if weight_stream == index_stream and 0 <= weight_stream < len(stream_rows):
                                _, stream_base, stride = stream_rows[weight_stream]
                                weight_offset = int(weight_channel.get("offset", 0) or 0)
                                index_offset = int(index_channel.get("offset", 0) or 0)
                                weight_format = int(weight_channel.get("format", -1))
                                index_format = int(index_channel.get("format", -1))
                                weight_dim = int(weight_channel.get("dimension", 0) or 0)
                                index_dim = int(index_channel.get("dimension", 0) or 0)
                                if (stride > 0 and weight_format == 0 and index_format == 10 and
                                        weight_dim >= 4 and index_dim >= 4):
                                    decoded_vertices = 0
                                    decoded_active = 0
                                    for vertex_index in range(vertex_count):
                                        base_offset = stream_base + vertex_index * stride
                                        try:
                                            weights = struct.unpack_from("<4f", raw_vertex_bytes, base_offset + weight_offset)
                                            indices = struct.unpack_from("<4I", raw_vertex_bytes, base_offset + index_offset)
                                        except (struct.error, ValueError):
                                            break
                                        if any(weight > 0.000001 for weight in weights):
                                            mesh_skin_weight_rows.append((
                                                bundle.name, obj.path_id, str(display_name), vertex_index,
                                                indices[0], weights[0], indices[1], weights[1],
                                                indices[2], weights[2], indices[3], weights[3]
                                            ))
                                            decoded_active += sum(1 for weight in weights if weight > 0.000001)
                                        decoded_vertices += 1
                                    if decoded_vertices:
                                        active_weight_count = decoded_active
                                        skin_weight_vertex_count = decoded_vertices

                    if (bind_pose_count or bone_hash_count or root_hash or aabb_count or
                            variable_weight_count or skin or vertex_count):
                        mesh_skinning_rows.append((
                            bundle.name, obj.path_id, str(display_name), bind_pose_count,
                            bone_hash_count, str(root_hash), aabb_count, variable_weight_count,
                            vertex_count, skin_weight_vertex_count, active_weight_count
                        ))
                    mesh_text = data.export()
                    if isinstance(mesh_text, str) and mesh_text.strip():
                        target = base / f"{prefix}.obj"
                        target.write_text(mesh_text, encoding="utf-8")
                        exported = str(target)
                except Exception as exc:
                    # Do not silently discard mesh failures: the previous handler hid
                    # why fish vertex streams and skin weights were missing.
                    errors.append((bundle.name, f"MESH:{obj.path_id}:{display_name}", repr(exc)))
            elif typ == "SkinnedMeshRenderer":
                try:
                    mesh_ref = getattr(data, "m_Mesh", None)
                    mesh_data = mesh_ref.read() if mesh_ref else None
                    mesh_text = mesh_data.export() if mesh_data else ""
                    if isinstance(mesh_text, str) and mesh_text.strip():
                        mesh_dir = OUT / "SkinnedMeshRenderer"
                        mesh_dir.mkdir(parents=True, exist_ok=True)
                        target = mesh_dir / f"{prefix}.obj"
                        mesh_text = mesh_text.replace("\\r\\n", "\\n")
                        target.write_text(mesh_text, encoding="utf-8")
                        exported = str(target)
                except Exception as exc:
                    errors.append((bundle.name, f"SKINNED_MESH:{obj.path_id}", repr(exc)))

            rows.append((bundle.name, typ, obj.path_id, str(display_name), exported))
            counts[typ] = counts.get(typ, 0) + 1

            if typ == "Animator":
                animator_rows.append((
                    bundle.name, obj.path_id,
                    pointer_id(getattr(data, "m_GameObject", None)),
                    pointer_id(getattr(data, "m_Controller", None)),
                    pointer_id(getattr(data, "m_Avatar", None)),
                    str(field(data, "m_HasTransformHierarchy")),
                    str(field(data, "m_ApplyRootMotion")),
                    str(field(data, "m_UpdateMode")),
                    str(field(data, "m_CullingMode")),
                ))
            elif typ == "AnimatorController":
                animator_controller_rows.append((
                    bundle.name, obj.path_id, str(display_name),
                    ";".join(str(pointer_id(x)) for x in (getattr(data, "m_AnimationClips", []) or [])),
                ))

            if typ in ("SpriteRenderer", "MeshRenderer", "MeshFilter", "Animator"):
                sprite_ref = getattr(data, "m_Sprite", None)
                sprite_export = export_sprite_reference(sprite_ref, bundle.stem) if typ == "SpriteRenderer" else ""
                renderer_rows.append((
                    bundle.name, typ, obj.path_id, str(display_name),
                    pointer_id(getattr(data, "m_GameObject", None)),
                    pointer_id(getattr(data, "m_Sprite", None)),
                    pointer_id(getattr(data, "m_Mesh", None)),
                    ";".join(str(pointer_id(x)) for x in (getattr(data, "m_Materials", []) or [])),
                    pointer_id(getattr(data, "m_Controller", None)),
                    pointer_id(getattr(data, "m_Avatar", None)),
                    str(field(data, "m_Enabled", "enabled")),
                    str(field(data, "m_SortingOrder")),
                    str(field(data, "m_FlipX")),
                    str(field(data, "m_FlipY")),
                    vector_text(getattr(data, "m_Color", None)),
                    sprite_export,
                ))

            if typ == "SkinnedMeshRenderer":
                mesh_ref = getattr(data, "m_Mesh", None)
                root_bone_ref = getattr(data, "m_RootBone", None)
                bones = getattr(data, "m_Bones", []) or []
                materials = getattr(data, "m_Materials", []) or []
                skinned_rows.append((
                    bundle.name, obj.path_id, str(display_name),
                    pointer_id(getattr(data, "m_GameObject", None)),
                    pointer_id(mesh_ref), pointer_id(root_bone_ref),
                    len(bones), len(materials), exported,
                    ";".join(str(pointer_id(x)) for x in bones)
                ))

            if typ == "MonoScript":
                script_rows.append((
                    bundle.name, obj.path_id,
                    str(field(data, "name", "m_Name")),
                    str(field(data, "class_name", "m_ClassName")),
                    str(field(data, "namespace", "m_Namespace")),
                    str(field(data, "assembly_name", "m_AssemblyName")),
                    str(field(data, "execution_order", "m_ExecutionOrder")),
                ))
            elif typ == "MonoBehaviour":
                script_ref = getattr(data, "m_Script", None)
                game_object_ref = getattr(data, "m_GameObject", None)
                script_rows.append((
                    bundle.name, obj.path_id, str(display_name),
                    "", "", "",
                    f"script_path_id={pointer_id(script_ref)}; gameobject_path_id={pointer_id(game_object_ref)}",
                ))
                sprite_ref = getattr(data, "m_Sprite", None)
                sprite_export = export_sprite_reference(sprite_ref, bundle.stem)
                ui_rows.append((
                    bundle.name, obj.path_id, str(display_name),
                    pointer_id(script_ref), pointer_id(game_object_ref),
                    pointer_id(sprite_ref),
                    sprite_export,
                    pointer_id(getattr(data, "m_Font", None)),
                    pointer_id(getattr(data, "m_Material", None)),
                    pointer_id(getattr(data, "m_TargetGraphic", None)),
                    str(field(data, "m_Text")),
                    str(field(data, "m_FontSize")),
                    vector_text(getattr(data, "m_Color", None)),
                    str(field(data, "m_Type")),
                    str(field(data, "m_RaycastTarget")),
                    str(field(data, "m_Interactable")),
                    str(field(data, "m_Enabled")),
                ))

            if typ in ("Transform", "RectTransform"):
                game_object_ref = getattr(data, "m_GameObject", None)
                parent_ref = getattr(data, "m_Father", None)
                children = getattr(data, "m_Children", []) or []
                hierarchy_rows.append((
                    bundle.name, typ, obj.path_id,
                    pointer_id(game_object_ref), pointer_id(parent_ref),
                    pointer_list(children),
                    vector_text(getattr(data, "m_LocalPosition", None)),
                    vector_text(getattr(data, "m_LocalRotation", None)),
                    vector_text(getattr(data, "m_LocalScale", None)),
                    vector_text(getattr(data, "m_AnchoredPosition", None)),
                    vector_text(getattr(data, "m_SizeDelta", None)),
                    vector_text(getattr(data, "m_AnchorMin", None)),
                    vector_text(getattr(data, "m_AnchorMax", None)),
                    vector_text(getattr(data, "m_Pivot", None)),
                ))
            elif typ == "GameObject":
                components = pointer_list(getattr(data, "m_Component", []))
                component_rows.append((bundle.name, obj.path_id, str(display_name), components))
        except Exception as exc:
            errors.append((bundle.name, f"{typ}:{obj.path_id}", repr(exc)))

with (OUT / "unity_object_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "type", "path_id", "object_name", "exported_file"])
    w.writerows(rows)

with (OUT / "unity_script_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "path_id", "object_name", "class_name", "namespace", "assembly_name", "references_or_execution_order"])
    w.writerows(script_rows)

with (OUT / "unity_hierarchy_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "transform_type", "transform_path_id", "gameobject_path_id", "parent_transform_path_id", "child_transform_path_ids", "local_position", "local_rotation", "local_scale", "anchored_position", "size_delta", "anchor_min", "anchor_max", "pivot"])
    w.writerows(hierarchy_rows)

with (OUT / "unity_component_links.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "gameobject_path_id", "gameobject_name", "component_path_ids"])
    w.writerows(component_rows)

with (OUT / "unity_animator_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "animator_path_id", "gameobject_path_id", "controller_path_id", "avatar_path_id", "has_transform_hierarchy", "apply_root_motion", "update_mode", "culling_mode"])
    w.writerows(animator_rows)

with (OUT / "unity_animator_controller_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "controller_path_id", "controller_name", "animation_clip_path_ids"])
    w.writerows(animator_controller_rows)

# Correlate each Animator root with skinned renderers whose root bones sit below it.
# This produces an evidence-based rig/controller map without guessing by object names.
transform_lookup = {}
for row in hierarchy_rows:
    transform_lookup[(row[0], str(row[2]))] = {
        "gameobject": str(row[3]),
        "parent": str(row[4]),
    }
gameobject_names = {(row[0], str(row[1])): str(row[2]) for row in component_rows}
controller_lookup = {
    (row[0], str(row[1])): (str(row[2]), str(row[3]))
    for row in animator_controller_rows
}
fish_animator_link_rows = []
for animator in animator_rows:
    bundle, animator_id, animator_go, controller_id, avatar_id = map(str, animator[:5])
    animator_transforms = [
        tid for (b, tid), info in transform_lookup.items()
        if b == bundle and info["gameobject"] == animator_go
    ]
    controller_name, clip_ids = controller_lookup.get((bundle, controller_id), ("", ""))
    for skin in skinned_rows:
        if skin[0] != bundle:
            continue
        renderer_id, renderer_name = str(skin[1]), str(skin[2])
        renderer_go, mesh_id = str(skin[3]), str(skin[4])
        root_bone = str(skin[5])
        bone_count = str(skin[6])
        matched_animator_transform = ""
        is_descendant = False
        for animator_transform in animator_transforms:
            current = root_bone
            visited = set()
            while current and current not in visited:
                if current == animator_transform:
                    matched_animator_transform = animator_transform
                    is_descendant = True
                    break
                visited.add(current)
                current = transform_lookup.get((bundle, current), {}).get("parent", "")
            if is_descendant:
                break
        if is_descendant:
            fish_animator_link_rows.append((
                bundle, animator_id, gameobject_names.get((bundle, animator_go), ""),
                animator_transforms[0] if animator_transforms else "",
                controller_id, controller_name, clip_ids, avatar_id,
                renderer_id, renderer_name, renderer_go,
                gameobject_names.get((bundle, renderer_go), ""),
                mesh_id, root_bone, bone_count, matched_animator_transform, "True",
            ))

with (OUT / "unity_fish_animator_link_report.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "bundle", "animator_path_id", "animator_gameobject_name",
        "animator_transform_path_id", "controller_path_id", "controller_name",
        "animation_clip_path_ids", "avatar_path_id", "skinned_renderer_path_id",
        "skinned_renderer_name", "renderer_gameobject_path_id",
        "renderer_gameobject_name", "mesh_path_id", "root_bone_transform_path_id",
        "bone_count", "matched_animator_transform_path_id", "root_bone_is_descendant",
    ])
    w.writerows(fish_animator_link_rows)

with (OUT / "unity_renderer_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "renderer_type", "path_id", "object_name", "gameobject_path_id", "sprite_path_id", "mesh_path_id", "material_path_ids", "controller_path_id", "avatar_path_id", "enabled", "sorting_order", "flip_x", "flip_y", "color", "sprite_export_file"])
    w.writerows(renderer_rows)

with (OUT / "unity_skinned_mesh_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "renderer_path_id", "renderer_name", "gameobject_path_id", "mesh_path_id", "root_bone_path_id", "bone_count", "material_count", "exported_file", "bone_transform_path_ids"])
    w.writerows(skinned_rows)

with (OUT / "unity_mesh_skinning_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "mesh_path_id", "mesh_name", "bind_pose_count", "bone_name_hash_count", "root_bone_name_hash", "bones_aabb_count", "variable_bone_weight_count", "vertex_count", "skin_weight_vertex_count", "active_weight_count"])
    w.writerows(mesh_skinning_rows)

with (OUT / "unity_mesh_skin_weights.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "mesh_path_id", "mesh_name", "vertex_index", "bone_index_0", "weight_0", "bone_index_1", "weight_1", "bone_index_2", "weight_2", "bone_index_3", "weight_3"])
    w.writerows(mesh_skin_weight_rows)

with (OUT / "unity_mesh_bind_poses.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "mesh_path_id", "mesh_name", "bind_pose_index", "matrix"])
    w.writerows(mesh_bind_pose_rows)

with (OUT / "unity_mesh_bone_hashes.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "mesh_path_id", "mesh_name", "bone_hash_index", "bone_name_hash"])
    w.writerows(mesh_bone_hash_rows)

with (OUT / "unity_mesh_vertex_stream_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "mesh_path_id", "mesh_name", "stream_index", "stream_offset", "stream_stride", "vertex_data_bytes"])
    w.writerows(mesh_vertex_stream_rows)

with (OUT / "unity_animation_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "animation_clip_path_id", "clip_name", "top_level_keys", "curve_event_binding_summaries"])
    w.writerows(animation_rows)

with (OUT / "unity_animation_detail.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "animation_clip_path_id", "clip_name", "field_path", "value_type", "item_count", "sample"])
    w.writerows(animation_detail_rows)

with (OUT / "unity_mesh_schema_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "mesh_path_id", "mesh_name", "python_type", "available_attributes", "typetree_top_level_keys", "skinning_related_keys", "typetree_value_summaries"])
    w.writerows(mesh_schema_rows)

with (OUT / "unity_ui_component_inventory.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "component_path_id", "object_name", "script_path_id", "gameobject_path_id", "sprite_path_id", "sprite_export_file", "font_path_id", "material_path_id", "target_graphic_path_id", "text_content", "font_size", "color", "image_type", "raycast_target", "interactable", "enabled"])
    w.writerows(ui_rows)

with (OUT / "extraction_errors.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bundle", "object", "error"])
    w.writerows(errors)

with (OUT / "type_summary.txt").open("w", encoding="utf-8") as f:
    f.write(f"Bundles scanned: {len(bundle_files)}\n")
    f.write(f"Objects inventoried: {len(rows)}\n")
    f.write(f"Script records: {len(script_rows)}\n")
    f.write(f"Hierarchy records: {len(hierarchy_rows)}\n")
    f.write(f"GameObject component records: {len(component_rows)}\n")
    f.write(f"Skinned mesh records: {len(skinned_rows)}\n")
    f.write(f"Mesh skinning metadata records: {len(mesh_skinning_rows)}\n")
    f.write(f"Mesh skin-weight vertex records: {len(mesh_skin_weight_rows)}\n")
    f.write(f"Export errors: {len(errors)}\n\n")
    for typ, count in sorted(counts.items()):
        f.write(f"{typ}: {count}\n")

print(f"Bundles scanned: {len(bundle_files)}")
print(f"Objects inventoried: {len(rows)}")
print(f"Script records: {len(script_rows)}")
print(f"Hierarchy records: {len(hierarchy_rows)}")
print(f"GameObject component records: {len(component_rows)}")
print(f"Skinned mesh records: {len(skinned_rows)}")
print(f"Mesh schema records: {len(mesh_schema_rows)}")
print(f"UI component records: {len(ui_rows)}")
print(f"Renderer records: {len(renderer_rows)}")
print(f"Export errors: {len(errors)}")
for typ, count in sorted(counts.items()):
    print(f"{typ}: {count}")
