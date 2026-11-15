# Scan trial: contact sheets of a run's frames, to look at many at once.
#   python -I scan_sheet.py <run folder> [tile width]
import os, sys
import cv2
import numpy as np

run = sys.argv[1]
tw = int(sys.argv[2]) if len(sys.argv) > 2 else 640
groups = {'f': [], 's': [], 'y': []}
for n in sorted(os.listdir(run)):
    if n.startswith('scan_') and n.endswith('.png'):
        groups[n[5]].append(n)
for g, names in groups.items():
    tiles = []
    for n in names:
        im = cv2.imread(os.path.join(run, n))
        th = int(im.shape[0] * tw / im.shape[1])
        im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        label = n[5:-4]
        cv2.putText(im, label, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
        cv2.putText(im, label, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        tiles.append(im)
    cols = 3
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(os.path.join(run, '_sheet_%s.jpg' % g), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
print('sheets ok', {g: len(v) for g, v in groups.items()})
