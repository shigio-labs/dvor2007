# Realism trial: rows of "as built | the new look | the author's target picture" for the views of look_steps.py.
#   python -I look_sheet.py <old run> <new run> <out.jpg> <view>[,<view>...] [tile width]
# A view name is the part after "look_" (v1_entrance, v1_entrance_torch ...). The target picture is shown where one fits.
import os, sys
import numpy as np
import cv2

REFS = r'D:\dvor2007_work\refs\realism_2026-11-15'
REF = {'v1_entrance': '23.webp', 'v2_yard_along': '13.webp', 'v3_facade': '13.webp', 'v8_yard_long': '13.webp', 'v4_shop': '14.webp', 'v5_bus': '15.webp',
       'v6_lobby': '16.webp', 'v7_window': '17.webp'}


def tile(path, w, text):
    img = cv2.imread(path) if path and os.path.exists(path) else None
    if img is None:
        img = np.full((int(w * 9 / 16), w, 3), 30, np.uint8)
    else:
        img = cv2.resize(img, (w, int(w * 9 / 16)), interpolation=cv2.INTER_AREA)
    cv2.putText(img, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def main():
    old, new, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    views = [v for v in sys.argv[4].split(',') if v]
    w = int(sys.argv[5]) if len(sys.argv) > 5 else 640
    rows = []
    for v in views:
        base = v.replace('_torch_down', '').replace('_torch', '')
        a = tile(os.path.join(old, 'look_%s.png' % v), w, v + '  as built')
        b = tile(os.path.join(new, 'look_%s.png' % v), w, 'new look')
        r = REF.get(base)
        c = tile(os.path.join(REFS, r) if r else None, w, 'target' if r else '')
        gap = np.full((a.shape[0], 4, 3), 255, np.uint8)
        rows.append(np.hstack([a, gap, b, gap, c]))
    cv2.imwrite(outp, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 86])
    print(outp, len(rows), 'rows')


if __name__ == '__main__':
    main()
