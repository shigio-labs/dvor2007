# Realism trial: the colour cast and the brightness of the fog and of the ground in the frames of a run of look_steps.py
# ("var" file: frames look_<view>_<variant>.png; "old" / "new" files: frames look_<view>.png), next to the same numbers
# of the author's target pictures. Colour as red/green and blue/green (1.00 = neutral grey), brightness in linear light.
#   python -I look_measure.py [<run dir>] [<variant letters>]
import os, sys
import numpy as np
import cv2

AUTO = r'D:\dvor2007_work\auto'
REFS = r'D:\dvor2007_work\refs\realism_2026-11-15'
BOXES = {'v1_entrance': {'fog': (900, 30, 960, 200), 'ground': (500, 640, 900, 860)},
         'v2_yard_along': {'fog': (600, 60, 760, 300), 'ground': (100, 500, 500, 620)},
         'v8_yard_long': {'fog': (700, 60, 1000, 200), 'ground': (300, 650, 800, 760)},
         'v5_bus': {'fog': (100, 100, 500, 400), 'ground': (100, 700, 500, 880)}}
# the same kind of patches in the author's pictures (as shares of the frame)
TARGETS = {'23 entrance': ('23.webp', {'fog': (0.80, 0.05, 0.98, 0.30), 'ground': (0.55, 0.70, 0.95, 0.95)}),
           '13 yard': ('13.webp', {'fog': (0.42, 0.10, 0.62, 0.40), 'ground': (0.35, 0.72, 0.62, 0.92)}),
           '15 bus stop': ('15.webp', {'fog': (0.62, 0.20, 0.72, 0.42), 'ground': (0.55, 0.80, 0.90, 0.97)}),
           '14 shop': ('14.webp', {'fog': (0.10, 0.20, 0.30, 0.50), 'ground': (0.30, 0.75, 0.65, 0.95)})}
Y = np.array([0.2126, 0.7152, 0.0722])


def lin(a):
    v = a.astype(np.float64) / 255.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def stats(im, boxes, rel=False):
    h, w = im.shape[:2]
    L = lin(im[:, :, ::-1])
    out = {'whole': float(L.reshape(-1, 3).mean(axis=0) @ Y)}
    for name, (x0, y0, x1, y1) in boxes.items():
        if rel:
            x0, y0, x1, y1 = int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)
        m = L[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)
        out[name] = (float(m @ Y), m[0] / m[1], m[2] / m[1])
    return out


def line(tag, s):
    f, g = s['fog'], s['ground']
    return '%-16s fog %.3f (r/g %.2f b/g %.2f)   ground %.3f (r/g %.2f b/g %.2f)   fog:ground %4.1f   whole %.3f' % (
        tag, f[0], f[1], f[2], g[0], g[1], g[2], f[0] / max(g[0], 1e-6), s['whole'])


def main():
    run = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else sorted(os.path.join(AUTO, d) for d in os.listdir(AUTO) if d.startswith('look_var_2'))[-1]
    letters = sys.argv[2] if len(sys.argv) > 2 else 'abcdefghijkl'
    print('targets')
    for tag, (f, boxes) in TARGETS.items():
        im = cv2.imread(os.path.join(REFS, f))
        if im is not None:
            print('  ' + line(tag, stats(im, boxes, True)))
    print(run)
    for view, boxes in BOXES.items():
        print(view)
        plain = os.path.join(run, 'look_%s.png' % view)
        if os.path.exists(plain):
            print('  ' + line('-', stats(cv2.imread(plain), boxes)))
        for c in letters:
            p = os.path.join(run, 'look_%s_%s.png' % (view, c))
            if os.path.exists(p):
                print('  ' + line(c, stats(cv2.imread(p), boxes)))


if __name__ == '__main__':
    main()
