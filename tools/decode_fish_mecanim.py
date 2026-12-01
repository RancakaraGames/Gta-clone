#!/usr/bin/env python3
"""Decode Fish308 Mecanim clip channels into CSV keyframes.

Consumes serialized AnimationClip JSON and inventories produced by
extract_unity_assets.py. Keeps Unity binding hashes and resolved hierarchy paths.
"""
import csv, json, struct, zlib
from pathlib import Path

ROOT = Path('work/unity_export')
ANIM_DIR = ROOT / 'AnimationClipData'
OUT = ROOT / 'unity_fish308_animation_curves.csv'
SUMMARY = ROOT / 'unity_fish308_animation_decode_summary.csv'
TARGETS = ('idle', 'stand_by_1', 'stand_by_2')
BUNDLE = '25f18528e85b4768f986e02b37caa959.unity3d'


def read_csv(path):
    with path.open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def streamed_frames(words):
    raw = struct.pack('<%dI' % len(words), *words)
    pos, frames = 0, []
    while pos < len(raw):
        if len(raw) - pos < 8:
            raise ValueError('truncated streamed frame header')
        time, count = struct.unpack_from('<fi', raw, pos)
        pos += 8
        if count < 0 or pos + count * 20 > len(raw):
            raise ValueError('invalid streamed frame key count')
        keys = []
        for _ in range(count):
            index = struct.unpack_from('<i', raw, pos)[0]
            coeff = struct.unpack_from('<4f', raw, pos + 4)
            pos += 20
            keys.append((index, coeff))
        frames.append((time, keys))
    return frames


def scalar_binding_map(bindings):
    result, total = {}, 0
    for binding_index, binding in enumerate(bindings):
        attribute = int(binding.get('attribute', 0))
        type_id = int(binding.get('typeID', 0))
        width = ({1: 3, 2: 4, 3: 3, 4: 3}.get(attribute, 1)
                 if type_id == 4 else 1)
        for component in range(width):
            result[total + component] = (binding_index, component, width)
        total += width
    return result, total


def resolve_hierarchy_paths():
    hierarchy = read_csv(ROOT / 'unity_hierarchy_inventory.csv')
    gameobjects = read_csv(ROOT / 'unity_component_links.csv')
    links = read_csv(ROOT / 'unity_fish_animator_link_report.csv')
    names = {(r['bundle'], r['gameobject_path_id']): r['gameobject_name']
             for r in gameobjects}
    transforms = {(r['bundle'], r['transform_path_id']): r for r in hierarchy}
    roots = {(r['bundle'], r['animator_transform_path_id']) for r in links
             if r['bundle'] == BUNDLE and r['animator_gameobject_name'] == 'Fish308'}
    paths = {}
    for bundle, root_id in roots:
        def walk(transform_id, parent_path, visited):
            if transform_id in visited:
                return
            visited.add(transform_id)
            row = transforms.get((bundle, transform_id))
            if not row:
                return
            children = [x for x in row['child_transform_path_ids'].split(';') if x]
            for child_id in children:
                child = transforms.get((bundle, child_id))
                if not child:
                    continue
                name = names.get((bundle, child['gameobject_path_id']), '')
                path = name if not parent_path else parent_path + '/' + name
                crc = zlib.crc32(path.encode('utf-8')) & 0xffffffff
                paths.setdefault((bundle, crc), path)
                walk(child_id, path, visited)
        walk(root_id, '', set())
    return paths


def incoming_slope(previous, current):
    dx = max(current[0] - previous[0], 0.0001)
    coeff = previous[1]
    if coeff[0] == 0.0 and coeff[1] == 0.0 and coeff[2] == 0.0:
        return 'inf'
    dy = current[1][3] - coeff[3]
    length = 1.0 / (dx * dx)
    d1 = coeff[2] * dx
    return (dy + dy + dy - d1 - d1 - coeff[1] / length) / dx


def main():
    paths = resolve_hierarchy_paths()
    files = [p for p in ANIM_DIR.glob('*.json')
             if p.name.startswith(BUNDLE[:-8]) and any(p.stem.endswith('_' + x) for x in TARGETS)]
    if not files:
        raise SystemExit('No Fish308 target AnimationClip JSON files found')
    rows, summary = [], []
    for path in sorted(files):
        clip_name = next(x for x in TARGETS if path.stem.endswith('_' + x))
        doc = json.loads(path.read_text(encoding='utf-8'))
        muscle = doc['m_MuscleClip']
        clip = muscle['m_Clip']['data']
        bindings = doc['m_ClipBindingConstant']['genericBindings']
        scalar_map, total_scalar = scalar_binding_map(bindings)
        streamed = clip['m_StreamedClip']
        stream_count = int(streamed['curveCount'])
        dense = clip['m_DenseClip']
        dense_count = int(dense['m_CurveCount'])
        constant = clip['m_ConstantClip']['data']
        if stream_count + dense_count + len(constant) != total_scalar:
            raise ValueError(f'{path.name}: scalar binding count mismatch')
        if len(dense['m_SampleArray']) != int(dense['m_FrameCount']) * dense_count:
            raise ValueError(f'{path.name}: dense sample count mismatch')
        frames = streamed_frames(streamed['data'])
        previous, decoded_stream = {}, 0
        clip_rows = []

        def add_row(storage, time, curve_index, value, in_slope='', out_slope='', c0='', c1=''):
            if curve_index not in scalar_map:
                raise ValueError(f'{path.name}: scalar curve index {curve_index} has no binding')
            bi, component, width = scalar_map[curve_index]
            binding = bindings[bi]
            path_hash = int(binding.get('path', 0))
            clip_rows.append((path.name, clip_name, storage, time, curve_index,
                bi, path_hash, paths.get((BUNDLE, path_hash), ''),
                binding.get('attribute', ''), binding.get('typeID', ''),
                component, width, value, in_slope, out_slope, c0, c1))

        for frame_index, (time, keys) in enumerate(frames):
            if frame_index == 0 or frame_index == len(frames) - 1:
                continue
            for curve_index, coeff in keys:
                if curve_index >= stream_count:
                    raise ValueError(f'{path.name}: streamed index beyond stream curve count')
                prev = previous.get(curve_index)
                slope = incoming_slope(prev, (time, coeff)) if prev else ''
                add_row('streamed', time, curve_index, coeff[3], slope, coeff[2], coeff[0], coeff[1])
                previous[curve_index] = (time, coeff)
                decoded_stream += 1

        for frame in range(int(dense['m_FrameCount'])):
            time = float(dense['m_BeginTime']) + frame / float(dense['m_SampleRate'])
            offset = frame * dense_count
            for ci in range(dense_count):
                add_row('dense', time, stream_count + ci, dense['m_SampleArray'][offset + ci])

        stop_time = float(muscle.get('m_StopTime', 0.0))
        for ci, value in enumerate(constant):
            index = stream_count + dense_count + ci
            add_row('constant', 0.0, index, value)
            add_row('constant', stop_time, index, value)

        rows.extend(clip_rows)
        resolved = sum(1 for r in clip_rows if r[7])
        summary.append((path.name, clip_name, len(bindings), total_scalar,
            stream_count, len(frames), decoded_stream, dense_count,
            len(dense['m_SampleArray']), len(constant), resolved,
            len(clip_rows), len(clip_rows) - resolved))

    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['source_file','clip_name','storage','time_seconds','scalar_curve_index',
            'binding_index','binding_path_hash','binding_hierarchy_path','attribute','type_id',
            'component_index','component_count','value','in_slope','out_slope','hermite_c0','hermite_c1'])
        w.writerows(rows)
    with SUMMARY.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['source_file','clip_name','binding_count','scalar_binding_count',
            'stream_curve_count','stream_frame_count','decoded_stream_key_count',
            'dense_curve_count','dense_sample_count','constant_scalar_count',
            'rows_with_resolved_hierarchy_path','output_row_count','unresolved_path_rows'])
        w.writerows(summary)
    for item in summary:
        print(' | '.join(map(str, item)))
    print(f'Decoded {len(rows)} scalar keyframe rows into {OUT}')


if __name__ == '__main__':
    main()
