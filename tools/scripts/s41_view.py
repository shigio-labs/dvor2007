# Stage 41: the recorded motions as the hero's eyes would see them.
#   python -I s41_view.py <out.png> <lib/clip>[,<lib/clip>...]
# Per clip one row: the first-person view (90 degrees wide, 16:9) with the path of the right hand (orange) and of the left
# one (blue), a dot every 0.1 s; then the right hand's forward / right / up distance from the eyes against time and its
# speed. The eye frame: the head bone lifted to the eyes, turned with the root (yaw only) - the body's own twist stays in
# the path, the step forward does not. Prints where the hand is fastest and reaches farthest (the blow).
import json, sys
import numpy as np
import cv2

D = json.load(open(r'D:\dvor2007_work\auto\s41_dump.json', encoding='utf-8'))
EYE_UP, EYE_FWD = 9.0, 8.0


def qrot(q, v):
    x, y, z, w = q
    u = np.array([x, y, z])
    return v + 2.0 * np.cross(u, np.cross(u, v) + w * v)


def frame_axes(lib):
    """Forward / right / up of the character in component space, from the T pose."""
    s = D['clips'][lib + '/A_TPose']['samples'][0]
    r = np.array(s['hand_r'][:3]) - np.array(s['hand_l'][:3])
    r[2] = 0.0
    r /= np.linalg.norm(r)
    u = np.array([0.0, 0.0, 1.0])
    f = np.cross(r, u)
    return f, r, u


def tracks(key):
    """Per sample: time, right and left hand in the eye frame (forward, right, up), the same for the forearms' elbows."""
    lib = key.split('/')[0]
    f0, r0, u0 = frame_axes(lib)
    S = D['clips'][key]['samples']
    root0 = np.array(S[0]['root'][3:7])
    out = {'t': [], 'hand_r': [], 'hand_l': [], 'lower_r': [], 'lower_l': [], 'head': [], 'rq': [], 'lq': []}
    for s in S:
        rq = np.array(s['root'][3:7])
        # yaw of the root against its first sample (the T-pose axes are those of an unturned root)
        fw = qrot(rq, qrot(root0 * np.array([-1, -1, -1, 1]), f0))
        fw[2] = 0.0
        fw /= max(1e-6, np.linalg.norm(fw))
        rt = np.cross(u0, fw)
        eye = np.array(s['head'][:3]) + u0 * EYE_UP + fw * EYE_FWD
        out['t'].append(s['t'])
        for b in ('hand_r', 'hand_l', 'lower_r', 'lower_l'):
            d = np.array(s[b][:3]) - eye
            out[b].append([d @ fw, d @ rt, d @ u0])
        out['head'].append(s['head'][:3])
    return {k: np.array(v) for k, v in out.items()}


def main():
    outp, keys = sys.argv[1], [k for k in sys.argv[2].split(',') if k]
    W, H = 1500, 300
    sheet = np.full((H * len(keys), W, 3), 255, np.uint8)
    for row, key in enumerate(keys):
        if key not in D['clips']:
            print('no clip', key)
            continue
        T = tracks(key)
        t = T['t']
        y0 = H * row
        # ---- first-person panel
        pw, ph = 480, 270
        ox, oy = 10, y0 + 22
        cv2.rectangle(sheet, (ox, oy), (ox + pw, oy + ph), (235, 235, 235), -1)
        cv2.rectangle(sheet, (ox, oy), (ox + pw, oy + ph), (120, 120, 120), 1)
        cv2.line(sheet, (ox + pw // 2 - 6, oy + ph // 2), (ox + pw // 2 + 6, oy + ph // 2), (150, 150, 150), 1)
        cv2.line(sheet, (ox + pw // 2, oy + ph // 2 - 6), (ox + pw // 2, oy + ph // 2 + 6), (150, 150, 150), 1)

        def scr(p):
            x = max(p[0], 4.0)
            return int(ox + pw / 2 + (p[1] / x) * pw / 2), int(oy + ph / 2 - (p[2] / x) * pw / 2)
        for b, col in (('hand_l', (220, 120, 40)), ('hand_r', (30, 110, 235))):
            P = T[b]
            for i in range(1, len(t)):
                a, c = scr(P[i - 1]), scr(P[i])
                cv2.line(sheet, a, c, col, 2, cv2.LINE_AA)
            for k in range(int(t[-1] / 0.1) + 1):
                i = int(np.argmin(np.abs(t - k * 0.1)))
                c = scr(P[i])
                cv2.circle(sheet, c, 4, col, -1, cv2.LINE_AA)
                if b == 'hand_r' and k % 2 == 0:
                    cv2.putText(sheet, '%.1f' % (k * 0.1), (c[0] + 5, c[1] - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
        # ---- graphs of the right hand
        gx, gw, gh = 520, 950, 250
        cv2.rectangle(sheet, (gx, oy), (gx + gw, oy + gh), (120, 120, 120), 1)
        P = T['hand_r']
        v = np.linalg.norm(np.diff(P, axis=0), axis=1) / np.maximum(1e-4, np.diff(t))
        v = np.concatenate([v[:1], v])
        for arr, col, lo, hi in ((P[:, 0], (0, 0, 220), -40, 100), (P[:, 1], (0, 150, 0), -70, 70), (P[:, 2], (220, 0, 0), -90, 50), (v, (130, 130, 130), 0, 800)):
            pts = [(int(gx + gw * (t[i] / max(t[-1], 1e-3))), int(oy + gh - gh * (np.clip(arr[i], lo, hi) - lo) / (hi - lo))) for i in range(len(t))]
            for i in range(1, len(pts)):
                cv2.line(sheet, pts[i - 1], pts[i], col, 1, cv2.LINE_AA)
        for k in range(int(t[-1] / 0.1) + 1):
            x = int(gx + gw * (k * 0.1 / max(t[-1], 1e-3)))
            cv2.line(sheet, (x, oy + gh - 5), (x, oy + gh), (0, 0, 0), 1)
            if k % 2 == 0:
                cv2.putText(sheet, '%.1f' % (k * 0.1), (x - 8, oy + gh + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
        iv, ix = int(np.argmax(v)), int(np.argmax(P[:, 0]))
        Lh = T['hand_l']
        vl = np.linalg.norm(np.diff(Lh, axis=0), axis=1) / np.maximum(1e-4, np.diff(t))
        txt = '%s  %.2fs | R start (%.0f %.0f %.0f) fastest %.0f cm/s @%.2f, farthest fwd %.0f @%.2f (%.0f %.0f %.0f) end (%.0f %.0f %.0f) | L fastest %.0f @%.2f' % (
            key, t[-1], P[0, 0], P[0, 1], P[0, 2], v[iv], t[iv], P[ix, 0], t[ix], P[ix, 0], P[ix, 1], P[ix, 2], P[-1, 0], P[-1, 1], P[-1, 2],
            vl.max() if len(vl) else 0, t[int(np.argmax(vl))] if len(vl) else 0)
        print(txt)
        cv2.putText(sheet, '%s  %.2fs   red fwd  green right  blue up  grey speed' % (key, t[-1]), (10, y0 + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(outp, sheet)
    print(outp, sheet.shape)


if __name__ == '__main__':
    main()
