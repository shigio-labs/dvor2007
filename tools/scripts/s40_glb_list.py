# Этап 40. Что лежит в наборе движений Quaternius (.glb): список клипов с длительностью, кости скелета.
# Запуск: python -I s40_glb_list.py <файл.glb> [выход.json]
import json, struct, sys


def read_glb(path):
    with open(path, 'rb') as f:
        magic, ver, total = struct.unpack('<4sII', f.read(12))
        assert magic == b'glTF', magic
        ln, kind = struct.unpack('<I4s', f.read(8))
        assert kind == b'JSON', kind
        doc = json.loads(f.read(ln).decode('utf-8'))
        ln2, kind2 = struct.unpack('<I4s', f.read(8))
        assert kind2 == b'BIN\x00', kind2
        blob = f.read(ln2)
    return doc, blob


def accessor_minmax(doc, idx):
    a = doc['accessors'][idx]
    return a.get('min', [None])[0], a.get('max', [None])[0], a['count']


def main():
    path = sys.argv[1]
    doc, blob = read_glb(path)
    nodes = doc.get('nodes', [])
    skins = doc.get('skins', [])
    out = {'file': path, 'clips': [], 'bones': [], 'meshes': [m.get('name') for m in doc.get('meshes', [])]}
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    if skins:
        joints = skins[0]['joints']
        for j in joints:
            n = nodes[j]
            p = parent.get(j)
            out['bones'].append({'name': n.get('name'), 'parent': nodes[p].get('name') if p is not None else None,
                                 't': n.get('translation'), 'r': n.get('rotation'), 's': n.get('scale')})
    for a in doc.get('animations', []):
        tmax = 0.0
        frames = 0
        targets = set()
        for s in a['samplers']:
            lo, hi, cnt = accessor_minmax(doc, s['input'])
            if hi is not None:
                tmax = max(tmax, hi)
            frames = max(frames, cnt)
        for c in a['channels']:
            targets.add(c['target'].get('path'))
        out['clips'].append({'name': a.get('name'), 'sec': round(tmax, 3), 'keys': frames, 'paths': sorted(targets)})
    print('file', path)
    print('scenes', len(doc.get('scenes', [])), 'nodes', len(nodes), 'skins', len(skins), 'meshes', out['meshes'])
    print('bones', len(out['bones']))
    for b in out['bones']:
        t = b['t'] or [0, 0, 0]
        print('  %-22s <- %-22s t=(%.3f %.3f %.3f)' % (b['name'], b['parent'], t[0], t[1], t[2]))
    print('clips', len(out['clips']))
    for c in out['clips']:
        print('  %-40s %6.2f s  %4d keys' % (c['name'], c['sec'], c['keys']))
    if len(sys.argv) > 2:
        with open(sys.argv[2], 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


main()
