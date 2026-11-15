# Stage 39: planted-foot check of retargeted clips from auto\s39_retarget_<tag>.json (plain python).
# A foot counts as planted while its toe bone is within 2 cm of the lowest height it reaches in the clip; the slide is the
# horizontal speed of that toe in the clip's own space (root motion included), so 0 = the foot stands still on the ground.
import json
import math
import sys

sys.stdout.reconfigure(encoding='utf-8')
tag = sys.argv[1]
only = sys.argv[2] if len(sys.argv) > 2 else ''
d = json.load(open(r'D:\dvor2007_work\auto\s39_retarget_%s.json' % tag, encoding='utf-8'))
sv = json.load(open(r'D:\dvor2007_work\auto\s39_survey.json', encoding='utf-8'))
for sp, s in d['species'].items():
    ref = {b['name']: b['world'][:3] for b in sv['species'][sp]['bones']}
    leg = math.dist(ref['LeftUpLeg'], ref['LeftLeg']) + math.dist(ref['LeftLeg'], ref['LeftFoot'])
    print('== %s  leg %.1f  ref toe z %.1f foot z %.1f' % (sp, leg, ref['LeftToeBase'][2], ref['LeftFoot'][2]))
    for p, c in sorted(s.get('clips', {}).items()):
        if only not in p:
            continue
        S = c['samples']
        n = len(S) - 1
        dt = c['length'] / n
        r0, r1 = S[0]['Armature'], S[-1]['Armature']
        speed = math.hypot(r1[0] - r0[0], r1[1] - r0[1]) / c['length']
        out = []
        for toe, up, foot in (('LeftToeBase', 'LeftUpLeg', 'LeftFoot'), ('RightToeBase', 'RightUpLeg', 'RightFoot')):
            zmin = min(x[toe][2] for x in S)
            v = []
            for i in range(n):
                if S[i][toe][2] < zmin + 2.0 and S[i + 1][toe][2] < zmin + 2.0:
                    v.append(math.hypot(S[i + 1][toe][0] - S[i][toe][0], S[i + 1][toe][1] - S[i][toe][1]) / dt)
            ext = max(math.dist(x[up], x[foot]) for x in S) / leg if up in S[0] else 0
            out.append((zmin, len(v) / n, sum(v) / len(v) if v else -1, ext))
        print('  %-30s %4.0f cm/s   L toe min %5.1f planted %3.0f%% slide %5.1f cm/s reach %.2f   R toe min %5.1f planted %3.0f%% slide %5.1f cm/s reach %.2f' % (
            p.split('/')[-1], speed, out[0][0], out[0][1] * 100, out[0][2], out[0][3], out[1][0], out[1][1] * 100, out[1][2], out[1][3]))
