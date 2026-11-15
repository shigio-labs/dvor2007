# Stage 39: draws the retargeted skeleton as stick figures (side and front view) from auto\s39_retarget_<tag>.json, so a
# pose can be judged without opening the editor. Plain python:  python -I s39_sticks.py <tag> <species> [clip substring]
import json
import sys

import cv2
import numpy as np

tag, sp = sys.argv[1], sys.argv[2]
only = sys.argv[3] if len(sys.argv) > 3 else ''
d = json.load(open(r'D:\dvor2007_work\auto\s39_retarget_%s.json' % tag, encoding='utf-8'))
sv = json.load(open(r'D:\dvor2007_work\auto\s39_survey.json', encoding='utf-8'))
parents = {b['name']: b['parent'] for b in sv['species'][sp]['bones']}
ref = {b['name']: b['world'][:3] for b in sv['species'][sp]['bones']}
COL = {'Left': (60, 60, 230), 'Right': (230, 140, 40)}


def draw(img, pose, ox, oy, view, scale=2.0, root=None):
    rx, ry = (root[0], root[1]) if root else (0.0, 0.0)

    def pt(p):
        h = (p[1] - ry) if view == 'side' else (p[0] - rx)
        return int(ox + h * scale), int(oy - p[2] * scale)
    cv2.line(img, (ox - 110, oy), (ox + 110, oy), (150, 150, 150), 1)
    for b, par in parents.items():
        if not par or b not in pose or par not in pose:
            continue
        c = (40, 40, 40)
        for k, v in COL.items():
            if b.startswith(k):
                c = v
        cv2.line(img, pt(pose[par]), pt(pose[b]), c, 2, cv2.LINE_AA)
    for b in pose:
        if b in parents:
            cv2.circle(img, pt(pose[b]), 2, (0, 0, 0), -1, cv2.LINE_AA)


clips = [(p, c) for p, c in sorted(d['species'][sp]['clips'].items()) if only in p]
N = 10
W, H = 240, 470
sheet = np.full((H * (len(clips) * 2 + 1), W * N, 3), 255, np.uint8)
# first row: the reference pose
draw(sheet, ref, W // 2, H - 40, 'side')
draw(sheet, ref, W // 2 + W, H - 40, 'front')
cv2.putText(sheet, '%s reference pose: side (forward to the right), front' % sp, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1, cv2.LINE_AA)
row = 1
for p, c in clips:
    S = c['samples']
    n = len(S) - 1
    # one cycle if the clip holds two (the mannequin loops hold two strides)
    span = n
    for view in ('side', 'front'):
        for k in range(N):
            s = S[min(n, int(round(k * span / N)))]
            pose = {b: s[b] for b in s if b != 't'}
            draw(sheet, pose, W * k + W // 2, H * row + H - 40, view, root=pose.get('Armature'))
            cv2.putText(sheet, 't=%.2f' % s['t'], (W * k + 8, H * row + 44), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 90, 90), 1, cv2.LINE_AA)
        cv2.putText(sheet, '%s  %s (red = left, blue = right)' % (p.split('/')[-1], view), (10, H * row + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1, cv2.LINE_AA)
        row += 1
out = r'D:\dvor2007_work\auto\s39_sticks_%s_%s%s.png' % (tag, sp, ('_' + only) if only else '')
cv2.imwrite(out, sheet)
print(out, sheet.shape)
