# Stage 40: why the sprint loop fails the game's own measure - the same maths on the sampled retarget (in place).
import json, sys
import numpy as np
d = json.load(open(r'D:/dvor2007_work/auto/s40_retarget_all.json', encoding='utf-8'))
for sp in ('fox', 'bear_v1'):
    for clip in ('Sprint_Loop', 'Jog_Fwd_Loop'):
        c = d['species'][sp]['clips'][clip]
        S = c['samples']
        root = np.array([s['Armature'] for s in S], float)
        out = []
        for toe in ('LeftToeBase', 'RightToeBase'):
            p = np.array([s[toe] for s in S], float) - root
            z = np.sort(p[:, 2])
            low = z[len(z) // 7]
            thr = low + 2.5
            dt = c['length'] / (len(S) - 1)
            v = [(p[i + 1] - p[i]) / dt for i in range(len(S) - 1) if p[i, 2] < thr and p[i + 1, 2] < thr]
            out.append((round(float(low), 1), len(v), [round(float(x), 0) for x in (np.median(np.array(v), axis=0) if v else [0, 0, 0])], round(float(p[:, 2].min()), 1), round(float(p[:, 2].max()), 1)))
        print(sp, clip, 'len %.2f' % c['length'], 'rootY %.0f' % (root[-1, 1] - root[0, 1]), out)
