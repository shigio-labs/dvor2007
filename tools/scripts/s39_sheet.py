# Stage 39: contact sheet of game frames.  python -I s39_sheet.py <folder> <out.jpg> <pattern> [cols] [crop: x0,y0,x1,y1 in 0..1] [cell width]
import glob
import os
import sys

import cv2
import numpy as np

folder, out, pat = sys.argv[1], sys.argv[2], sys.argv[3]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 3
crop = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else [0, 0, 1, 1]
cw = int(sys.argv[6]) if len(sys.argv) > 6 else 520
files = sorted(glob.glob(os.path.join(folder, pat)))
cells = []
for f in files:
    im = cv2.imread(f)
    if im is None:
        continue
    h, w = im.shape[:2]
    im = im[int(crop[1] * h):int(crop[3] * h), int(crop[0] * w):int(crop[2] * w)]
    ch = int(im.shape[0] * cw / im.shape[1])
    im = cv2.resize(im, (cw, ch), interpolation=cv2.INTER_AREA)
    name = os.path.splitext(os.path.basename(f))[0]
    cv2.putText(im, name, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, name, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    cells.append(im)
if not cells:
    print('no files', pat)
    sys.exit(1)
ch = cells[0].shape[0]
rows = (len(cells) + cols - 1) // cols
sheet = np.zeros((rows * ch, cols * cw, 3), np.uint8)
for i, c in enumerate(cells):
    r, k = divmod(i, cols)
    sheet[r * ch:r * ch + c.shape[0], k * cw:(k + 1) * cw] = c[:ch]
cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(out, sheet.shape, len(cells))
