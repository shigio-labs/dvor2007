# Contact sheets of game frames (own frames from the autotest `shot` step), to look at many of them at once.
#   python scan2_sheet.py <folder> <out.jpg> <columns> <tile width> <prefix>[,<prefix>...] [<second folder>]
# With a second folder every tile is a pair: the frame of the first folder on the left, of the second on the right.
import os, sys
import numpy as np
import cv2


def tile(path, w, text):
    img = cv2.imread(path)
    if img is None:
        img = np.zeros((9, 16, 3), np.uint8)
    h = int(round(img.shape[0] * w / img.shape[1]))
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    if text:
        cv2.putText(img, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(img, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def main():
    folder, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    pref = tuple(p for p in sys.argv[5].split(',') if p)
    other = sys.argv[6] if len(sys.argv) > 6 else None
    names = sorted(n for n in os.listdir(folder) if n.lower().endswith('.png') and n.startswith(pref))
    tiles = []
    for n in names:
        short = os.path.splitext(n)[0].replace('scan2_', '')
        a = tile(os.path.join(folder, n), w, short)
        if other:
            b = tile(os.path.join(other, n), w, '')
            a = np.hstack([a, np.full((a.shape[0], 4, 3), 255, np.uint8), b])
        tiles.append(a)
    if not tiles:
        print('no frames')
        return
    th, tw = tiles[0].shape[:2]
    rows = []
    for i in range(0, len(tiles), cols):
        row = tiles[i:i + cols]
        while len(row) < cols:
            row.append(np.zeros((th, tw, 3), np.uint8))
        rows.append(np.hstack(row))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(out, len(tiles), 'frames')


if __name__ == '__main__':
    main()
