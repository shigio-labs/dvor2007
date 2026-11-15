# Realism trial: a grid of one tuning run of look_steps.py ("var" file): rows = views, columns = variants (+ the target picture).
#   python -I look_var_sheet.py <run dir> <out.jpg> <view>[,<view>...] <variant letters, e.g. abcde> [tile width] [target: 1|0]
import os, sys
import numpy as np
import cv2

REFS = r'D:\dvor2007_work\refs\realism_2026-11-15'
REF = {'v1_entrance': '23.webp', 'v2_yard_along': '13.webp', 'v3_facade': '13.webp', 'v8_yard_long': '13.webp', 'v9_island': '13.webp', 'v4_shop': '14.webp',
       'v5_bus': '15.webp', 'v6_lobby': '16.webp', 'v7_window': '17.webp'}


def tile(path, w, text):
    img = cv2.imread(path) if path and os.path.exists(path) else None
    if img is None:
        img = np.full((int(w * 9 / 16), w, 3), 30, np.uint8)
    else:
        img = cv2.resize(img, (w, int(w * 9 / 16)), interpolation=cv2.INTER_AREA)
    cv2.putText(img, text, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, text, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def main():
    run, outp = sys.argv[1], sys.argv[2]
    views = [v for v in sys.argv[3].split(',') if v]
    letters = sys.argv[4]
    w = int(sys.argv[5]) if len(sys.argv) > 5 else 400
    target = (sys.argv[6] if len(sys.argv) > 6 else '1') == '1'
    rows = []
    for v in views:
        tiles = [tile(os.path.join(run, 'look_%s_%s.png' % (v, c)), w, '%s  %s' % (v, c)) for c in letters]
        if target:
            tiles.append(tile(os.path.join(REFS, REF[v]) if v in REF else None, w, 'target'))
        gap = np.full((tiles[0].shape[0], 3, 3), 255, np.uint8)
        row = []
        for t in tiles:
            row += [t, gap]
        rows.append(np.hstack(row[:-1]))
    cv2.imwrite(outp, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(outp, len(rows), 'rows')


if __name__ == '__main__':
    main()
