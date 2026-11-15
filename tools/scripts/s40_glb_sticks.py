# Этап 40. Схемы «человечков» по кадрам прямо из набора Quaternius (.glb), без редактора: вид сбоку и спереди,
# плюс замеры (куда и когда дальше всего уходит кисть, высота таза, путь корня).
# Запуск: python -I s40_glb_sticks.py <файл.glb> <выход.png> <выход.json> [клип,клип,...] [кадров]
import json, struct, sys
import numpy as np
from PIL import Image, ImageDraw

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NUM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read_glb(path):
    with open(path, 'rb') as f:
        f.read(12)
        ln, _ = struct.unpack('<I4s', f.read(8))
        doc = json.loads(f.read(ln).decode('utf-8'))
        ln2, _ = struct.unpack('<I4s', f.read(8))
        blob = f.read(ln2)
    return doc, blob


def accessor(doc, blob, idx):
    a = doc['accessors'][idx]
    bv = doc['bufferViews'][a['bufferView']]
    fmt, size = COMP[a['componentType']]
    n = NUM[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', 0) or size * n
    if stride == size * n:
        arr = np.frombuffer(blob, dtype=np.dtype('<' + fmt), count=a['count'] * n, offset=off).reshape(a['count'], n)
    else:
        arr = np.stack([np.frombuffer(blob, dtype=np.dtype('<' + fmt), count=n, offset=off + i * stride) for i in range(a['count'])])
    arr = arr.astype(np.float64)
    if a.get('normalized'):
        arr /= {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}[a['componentType']]
    return arr


def quat_mat(q):
    x, y, z, w = q
    n = x * x + y * y + z * z + w * w
    s = 2.0 / n if n > 0 else 0.0
    return np.array([[1 - s * (y * y + z * z), s * (x * y - z * w), s * (x * z + y * w)],
                     [s * (x * y + z * w), 1 - s * (x * x + z * z), s * (y * z - x * w)],
                     [s * (x * z - y * w), s * (y * z + x * w), 1 - s * (x * x + y * y)]])


def trs(t, r, s):
    m = np.eye(4)
    m[:3, :3] = quat_mat(r) * np.array(s)[None, :]
    m[:3, 3] = t
    return m


def lerp_track(times, vals, t, rot):
    if t <= times[0]:
        return vals[0]
    if t >= times[-1]:
        return vals[-1]
    i = int(np.searchsorted(times, t)) - 1
    u = (t - times[i]) / max(1e-9, times[i + 1] - times[i])
    a, b = vals[i], vals[i + 1]
    if rot:
        if np.dot(a, b) < 0:
            b = -b
        q = a * (1 - u) + b * u
        return q / np.linalg.norm(q)
    return a * (1 - u) + b * u


class Rig:
    def __init__(self, doc, blob):
        self.doc, self.blob = doc, blob
        self.nodes = doc['nodes']
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get('children', []):
                self.parent[c] = i
        self.name = {n.get('name'): i for i, n in enumerate(self.nodes)}
        self.order = []
        seen = set()

        def visit(i):
            if i in seen:
                return
            p = self.parent.get(i)
            if p is not None:
                visit(p)
            seen.add(i)
            self.order.append(i)
        for i in range(len(self.nodes)):
            visit(i)
        self.clips = {a.get('name'): a for a in doc.get('animations', [])}

    def tracks(self, clip):
        a = self.clips[clip]
        out = {}
        tmax = 0.0
        for c in a['channels']:
            s = a['samplers'][c['sampler']]
            times = accessor(self.doc, self.blob, s['input'])[:, 0]
            vals = accessor(self.doc, self.blob, s['output'])
            if s.get('interpolation') == 'CUBICSPLINE':
                vals = vals[1::3]
            out[(c['target']['node'], c['target']['path'])] = (times, vals)
            tmax = max(tmax, float(times[-1]))
        return out, tmax

    def pose(self, tr, t):
        world = {}
        for i in self.order:
            n = self.nodes[i]
            tt = np.array(n.get('translation', [0, 0, 0]), dtype=float)
            rr = np.array(n.get('rotation', [0, 0, 0, 1]), dtype=float)
            ss = np.array(n.get('scale', [1, 1, 1]), dtype=float)
            k = tr.get((i, 'translation'))
            if k:
                tt = lerp_track(k[0], k[1], t, False)
            k = tr.get((i, 'rotation'))
            if k:
                rr = lerp_track(k[0], k[1], t, True)
            k = tr.get((i, 'scale'))
            if k:
                ss = lerp_track(k[0], k[1], t, False)
            m = trs(tt, rr, ss)
            p = self.parent.get(i)
            world[i] = world[p] @ m if p is not None else m
        return world


LINKS = [('pelvis', 'spine_01'), ('spine_01', 'spine_02'), ('spine_02', 'spine_03'), ('spine_03', 'neck_01'), ('neck_01', 'Head'),
         ('spine_03', 'clavicle_l'), ('clavicle_l', 'upperarm_l'), ('upperarm_l', 'lowerarm_l'), ('lowerarm_l', 'hand_l'),
         ('spine_03', 'clavicle_r'), ('clavicle_r', 'upperarm_r'), ('upperarm_r', 'lowerarm_r'), ('lowerarm_r', 'hand_r'),
         ('pelvis', 'thigh_l'), ('thigh_l', 'calf_l'), ('calf_l', 'foot_l'), ('foot_l', 'ball_l'),
         ('pelvis', 'thigh_r'), ('thigh_r', 'calf_r'), ('calf_r', 'foot_r'), ('foot_r', 'ball_r')]


def colour(a, b):
    if a.endswith('_l') or b.endswith('_l'):
        return (200, 40, 40)
    if a.endswith('_r') or b.endswith('_r'):
        return (40, 80, 210)
    return (20, 20, 20)


def main():
    path, out_png, out_json = sys.argv[1], sys.argv[2], sys.argv[3]
    want = [c for c in (sys.argv[4].split(',') if len(sys.argv) > 4 else []) if c]
    cols = int(sys.argv[5]) if len(sys.argv) > 5 else 10
    doc, blob = read_glb(path)
    rig = Rig(doc, blob)
    names = want or sorted(rig.clips)
    cell_w, cell_h = 150, 210
    img = Image.new('RGB', (cols * cell_w * 2 + 180, len(names) * cell_h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    facts = {}
    for row, clip in enumerate(names):
        if clip not in rig.clips:
            print('no clip', clip)
            continue
        tr, tmax = rig.tracks(clip)
        n = 48
        ts = [tmax * i / n for i in range(n + 1)]
        rec = {k: [] for k in ('root', 'pelvis', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'Head')}
        for t in ts:
            w = rig.pose(tr, t)
            for k in rec:
                rec[k].append(w[rig.name[k]][:3, 3].copy())
        rec = {k: np.array(v) for k, v in rec.items()}
        # gltf: Y вверх, персонаж смотрит по +Z; x = влево от персонажа
        pel = rec['pelvis']
        f = {'sec': round(tmax, 3),
             'root_travel_m': [round(float(rec['root'][-1][i] - rec['root'][0][i]), 3) for i in (0, 2)],
             'root_path_m': round(float(np.sum(np.linalg.norm(np.diff(rec['root'][:, [0, 2]], axis=0), axis=1))), 3),
             'pelvis_y_min_max': [round(float(pel[:, 1].min()), 3), round(float(pel[:, 1].max()), 3)],
             'pelvis_y_end': round(float(pel[-1, 1]), 3),
             'head_y_min': round(float(rec['Head'][:, 1].min()), 3)}
        for h in ('hand_l', 'hand_r'):
            rel = rec[h] - rec['root']
            fwd = rel[:, 2]
            i = int(np.argmax(fwd))
            sp = np.linalg.norm(np.diff(rec[h] - rec['root'], axis=0), axis=1) / (tmax / n)
            j = int(np.argmax(sp))
            f[h] = {'reach_fwd_m': round(float(fwd[i]), 3), 'reach_t': round(ts[i], 3), 'reach_h_m': round(float(rec[h][i, 1]), 3),
                    'reach_side_m': round(float(rel[i, 0]), 3), 'top_speed_mps': round(float(sp[j]), 2), 'top_speed_t': round(ts[j], 3),
                    'fwd_start_m': round(float(fwd[0]), 3)}
        facts[clip] = f
        d.text((4, row * cell_h + 4), '%s\n%.2f s' % (clip, tmax), fill=(0, 0, 0))
        for view in range(2):
            for c in range(cols):
                t = tmax * c / max(1, cols - 1)
                w = rig.pose(tr, t)
                root = w[rig.name['root']][:3, 3]
                ox = 180 + view * cols * cell_w + c * cell_w + cell_w // 2
                oy = row * cell_h + cell_h - 14
                sc = 95.0

                def pt(nm):
                    p = w[rig.name[nm]][:3, 3] - np.array([root[0], 0, root[2]])
                    return (ox + (p[2] if view == 0 else -p[0]) * sc, oy - p[1] * sc)
                d.line([(ox - cell_w // 2 + 6, oy), (ox + cell_w // 2 - 6, oy)], fill=(190, 190, 190))
                for a, b in LINKS:
                    d.line([pt(a), pt(b)], fill=colour(a, b), width=2)
                hx, hy = pt('Head')
                d.ellipse([hx - 6, hy - 14, hx + 6, hy - 2], outline=(20, 20, 20))
                d.text((ox - cell_w // 2 + 4, row * cell_h + 4 if c else row * cell_h + 34), '%.2f' % t, fill=(120, 120, 120))
        d.line([(0, (row + 1) * cell_h - 1), (img.width, (row + 1) * cell_h - 1)], fill=(220, 220, 220))
    img.save(out_png)
    with open(out_json, 'w', encoding='utf-8') as fh:
        json.dump(facts, fh, ensure_ascii=False, indent=1)
    for k, v in facts.items():
        print('%-22s %5.2fs root %+.2f,%+.2f path %.2f pelvisY %.2f..%.2f end %.2f | L reach %+.2f@%.2f h%.2f v%.1f@%.2f | R reach %+.2f@%.2f h%.2f v%.1f@%.2f' % (
            k, v['sec'], v['root_travel_m'][0], v['root_travel_m'][1], v['root_path_m'], v['pelvis_y_min_max'][0], v['pelvis_y_min_max'][1], v['pelvis_y_end'],
            v['hand_l']['reach_fwd_m'], v['hand_l']['reach_t'], v['hand_l']['reach_h_m'], v['hand_l']['top_speed_mps'], v['hand_l']['top_speed_t'],
            v['hand_r']['reach_fwd_m'], v['hand_r']['reach_t'], v['hand_r']['reach_h_m'], v['hand_r']['top_speed_mps'], v['hand_r']['top_speed_t']))


main()
