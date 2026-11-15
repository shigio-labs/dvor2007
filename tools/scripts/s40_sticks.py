# Этап 40: перенесённые клипы на скелете вида как «человечки» (вид сбоку, вперёд = вправо) + замеры кистей.
#   python -I s40_sticks.py <tag> <вид> <клип,клип,...> <выход.png> [кадров]
import json
import sys

import cv2
import numpy as np

tag, sp, names, out = sys.argv[1], sys.argv[2], [n for n in sys.argv[3].split(',') if n], sys.argv[4]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 12
d = json.load(open(r'D:\dvor2007_work\auto\s40_retarget_%s.json' % tag, encoding='utf-8'))
sv = json.load(open(r'D:\dvor2007_work\auto\s39_survey.json', encoding='utf-8'))
parents = {b['name']: b['parent'] for b in sv['species'][sp]['bones']}
clips = d['species'][sp]['clips']
COL = {'Left': (60, 60, 230), 'Right': (230, 140, 40)}
W, H = 190, 230
sheet = np.full((H * len(names) * 2, W * N + 10, 3), 255, np.uint8)
for row, name in enumerate(names):
    if name not in clips:
        print('no clip', name)
        continue
    S = clips[name]['samples']
    n = len(S) - 1
    for view in range(2):
        for k in range(N):
            s = S[min(n, int(round(k * n / (N - 1))))]
            root = s['Armature']
            ox, oy = W * k + W // 2, H * (row * 2 + view) + H - 16

            def pt(p):
                h = (p[1] - root[1]) if view == 0 else -(p[0] - root[0])
                return int(ox + h * 1.05), int(oy - p[2] * 1.05)
            cv2.line(sheet, (ox - 85, oy), (ox + 85, oy), (170, 170, 170), 1)
            for b, par in parents.items():
                if not par or b not in s or par not in s:
                    continue
                c = (40, 40, 40)
                for kk, v in COL.items():
                    if b.startswith(kk):
                        c = v
                cv2.line(sheet, pt(s[par]), pt(s[b]), c, 2, cv2.LINE_AA)
            cv2.putText(sheet, '%.2f' % s['t'], (W * k + 6, H * (row * 2 + view) + 34), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (110, 110, 110), 1, cv2.LINE_AA)
        cv2.putText(sheet, '%s %s %.2fs  %s' % (sp, name, clips[name]['length'], 'side' if view == 0 else 'front'), (6, H * (row * 2 + view) + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    # замеры: кисти относительно корня, вперёд = +Y
    A = {b: np.array([s[b] for s in S], dtype=float) - np.array([s['Armature'] for s in S], dtype=float) for b in ('LeftHand', 'RightHand', 'Hips', 'Head', 'LeftToeBase', 'RightToeBase')}
    ts = np.array([s['t'] for s in S])
    root = np.array([s['Armature'] for s in S], dtype=float)
    txt = '%-24s %.2fs root dY %+6.1f hipsZ %.0f..%.0f end %.0f' % (name, clips[name]['length'], root[-1, 1] - root[0, 1], A['Hips'][:, 2].min(), A['Hips'][:, 2].max(), A['Hips'][-1, 2])
    for h in ('LeftHand', 'RightHand'):
        y = A[h][:, 1]
        i = int(np.argmax(y))
        v = np.linalg.norm(np.diff(A[h], axis=0), axis=1) / np.maximum(1e-4, np.diff(ts))
        j = int(np.argmax(v))
        txt += ' | %s reach %+.0f@%.2f z%.0f v%.0f@%.2f' % (h[0], y[i], ts[i], A[h][i, 2], v[j], ts[j])
    print(txt)
cv2.imwrite(out, sheet)
print(out, sheet.shape)
