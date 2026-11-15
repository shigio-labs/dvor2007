# Stage 41: a burst of frames laid out as a storyboard, to judge a motion at one look.
#   python -I s41_strip.py <run folder> <out.jpg> <move>[:step][,<move>[:step]...] [columns] [tile width] [second run]
# Frames are h41_<move>_NN.png. With a second run each move is shown twice: the first run above, the second below.
import os, sys, glob
import numpy as np
import cv2


def frames(run, move, step):
    names = sorted(glob.glob(os.path.join(run, 'h41_%s_[0-9][0-9].png' % move)))
    return names[::step]


def row_of(names, cols, w, label):
    tiles = []
    for i, n in enumerate(names):
        im = cv2.imread(n)
        h = int(round(im.shape[0] * w / im.shape[1]))
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
        t = os.path.basename(n)[-6:-4]
        cv2.putText(im, t, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(im, t, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(im)
    if not tiles:
        return None
    th = tiles[0].shape[0]
    rows = []
    for i in range(0, len(tiles), cols):
        r = tiles[i:i + cols]
        while len(r) < cols:
            r.append(np.zeros((th, w, 3), np.uint8))
        rows.append(np.hstack(r))
    out = np.vstack(rows)
    bar = np.full((20, out.shape[1], 3), 40, np.uint8)
    cv2.putText(bar, label, (6, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, out])


def main():
    run, outp = sys.argv[1], sys.argv[2]
    cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    w = int(sys.argv[5]) if len(sys.argv) > 5 else 240
    run2 = sys.argv[6] if len(sys.argv) > 6 else None
    parts = []
    for spec in sys.argv[3].split(','):
        move, _, st = spec.partition(':')
        step = int(st) if st else 1
        a = row_of(frames(run, move, step), cols, w, move + ('  (before)' if run2 else ''))
        if a is not None:
            parts.append(a)
        if run2:
            b = row_of(frames(run2, move, step), cols, w, move + '  (after)')
            if b is not None:
                parts.append(b)
    if not parts:
        print('no frames')
        return
    cv2.imwrite(outp, np.vstack(parts), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(outp, parts[0].shape[1], sum(p.shape[0] for p in parts))


if __name__ == '__main__':
    main()
