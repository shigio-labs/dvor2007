# Reads auto\s39_retarget_<tag>.json (plain python): what the retarget produced, numerically.
import json
import math
import sys

sys.stdout.reconfigure(encoding='utf-8')
tag = sys.argv[1] if len(sys.argv) > 1 else 'run'
what = sys.argv[2] if len(sys.argv) > 2 else 'clips'
d = json.load(open(r'D:\dvor2007_work\auto\s39_retarget_%s.json' % tag, encoding='utf-8'))
for e in d['errors']:
    print('ERROR', e['where'])
    print(e['trace'])
if what == 'setup':
    print('manny chains:', d['manny_chains'])
    for sp, s in d['species'].items():
        print('==', sp)
        for k in ('rig', 'mapping', 'pose_offsets', 'root_offset', 'pelvis'):
            print('  ', k, json.dumps(s.get(k), ensure_ascii=False))
        for o in s.get('ops', []):
            print('  op', o['index'], o['name'], o['controller'], o['enabled'])
            if o.get('settings'):
                print('      ', o['settings'][:1800])


def stats(c):
    S = c['samples']
    n = len(S) - 1
    L = c['length']
    dt = L / n
    r0, r1 = S[0]['Armature'], S[-1]['Armature']
    root = (r1[0] - r0[0], r1[1] - r0[1])
    speed = math.hypot(*root) / L
    out = {'len': L, 'root': root, 'speed': speed}
    # planted foot: lowest toe/foot, slide = horizontal world speed of the lower foot
    slide = []
    zmin = {}
    for f, toe in (('LeftFoot', 'LeftToeBase'), ('RightFoot', 'RightToeBase')):
        zmin[f] = (min(s[f][2] for s in S), max(s[f][2] for s in S), min(s[toe][2] for s in S), max(s[toe][2] for s in S))
    for i in range(n):
        lz = min(S[i]['LeftFoot'][2], S[i]['LeftToeBase'][2] + 6)
        rz = min(S[i]['RightFoot'][2], S[i]['RightToeBase'][2] + 6)
        f = 'LeftToeBase' if lz < rz else 'RightToeBase'
        v = math.hypot(S[i + 1][f][0] - S[i][f][0], S[i + 1][f][1] - S[i][f][1]) / dt
        slide.append(v)
    out['slide_mean'] = sum(slide) / len(slide)
    out['z'] = zmin
    out['hips_z'] = (min(s['Hips'][2] for s in S), max(s['Hips'][2] for s in S))
    out['hips_rel'] = (S[0]['Hips'][0] - S[0]['Armature'][0], S[0]['Hips'][1] - S[0]['Armature'][1])
    out['hands'] = (S[0]['LeftHand'], S[0]['RightHand'])
    out['knee_y'] = (min(s['LeftLeg'][1] - s['Hips'][1] for s in S), max(s['LeftLeg'][1] - s['Hips'][1] for s in S))
    return out


if what == 'clips':
    for sp, s in d['species'].items():
        print('==', sp, 'made', len(s.get('made', [])))
        for p, c in sorted(s.get('clips', {}).items()):
            o = stats(c)
            print('%-34s len %5.2f rm=%d root (%7.1f %7.1f) %4.0f cm/s  planted-foot world speed %5.1f  footZ L %5.1f..%5.1f toeZ %5.1f..%5.1f  R %5.1f..%5.1f toe %5.1f..%5.1f  hipsZ %5.1f..%5.1f  knee fwd %5.1f..%5.1f' % (
                p.split('/')[-1], o['len'], c['root_motion'], o['root'][0], o['root'][1], o['speed'], o['slide_mean'],
                o['z']['LeftFoot'][0], o['z']['LeftFoot'][1], o['z']['LeftFoot'][2], o['z']['LeftFoot'][3],
                o['z']['RightFoot'][0], o['z']['RightFoot'][1], o['z']['RightFoot'][2], o['z']['RightFoot'][3],
                o['hips_z'][0], o['hips_z'][1], o['knee_y'][0], o['knee_y'][1]))
