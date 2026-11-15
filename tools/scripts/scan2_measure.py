# How much lighter or darker a surface became: the mean colour (in linear light) of the same patch of the same frame in
# two runs, and the ratio. A tint is then moved by about that ratio (the picture is tone-mapped, so it takes two tries).
#   python scan2_measure.py <before folder> <after folder> <frame>:<x0>,<y0>,<x1>,<y1> [...]      (pixels of a 1600x900 frame)
import os, sys
import numpy as np
import cv2


def lin(img):
    v = img.astype(np.float64) / 255.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def patch(folder, frame, box):
    img = cv2.imread(os.path.join(folder, frame + '.png'))
    if img is None:
        return None
    x0, y0, x1, y1 = box
    m = lin(img[y0:y1, x0:x1]).reshape(-1, 3).mean(axis=0)[::-1]      # R, G, B
    return m


def main():
    a, b = sys.argv[1], sys.argv[2]
    for spec in sys.argv[3:]:
        frame, box = spec.split(':')
        box = [int(v) for v in box.split(',')]
        ma, mb = patch(a, frame, box), patch(b, frame, box)
        if ma is None or mb is None:
            print('%-28s no frame' % frame)
            continue
        la, lb = float(ma @ [0.2126, 0.7152, 0.0722]), float(mb @ [0.2126, 0.7152, 0.0722])
        print('%-28s before %.3f %.3f %.3f (Y %.3f)  after %.3f %.3f %.3f (Y %.3f)  before/after %.2f %.2f %.2f (Y %.2f)' % (
            frame.replace('scan2_', ''), ma[0], ma[1], ma[2], la, mb[0], mb[1], mb[2], lb,
            ma[0] / max(mb[0], 1e-4), ma[1] / max(mb[1], 1e-4), ma[2] / max(mb[2], 1e-4), la / max(lb, 1e-4)))


if __name__ == '__main__':
    main()
