# The author's rain reference (2026-11-16, four short clips he found): what is in them.
# Reads D:\dvor2007_work\refs\rain_2026-11-16\rain_ref_<n>.mp4 (copies of his downloads; data only), prints size, length
# and frame rate, writes a contact sheet per clip (frames spread over its length) and a few full frames into
# D:\dvor2007_work\refs\rain_2026-11-16_frames.
#   python -I rain_ref_frames.py [frames per sheet, default 8]
import os, sys
import numpy as np
import cv2

SRC = r'D:\dvor2007_work\refs\rain_2026-11-16'
OUT = r'D:\dvor2007_work\refs\rain_2026-11-16_frames'
os.makedirs(OUT, exist_ok=True)
n_tiles = int(sys.argv[1]) if len(sys.argv) > 1 else 8

for name in sorted(os.listdir(SRC)):
    if not name.lower().endswith('.mp4'):
        continue
    cap = cv2.VideoCapture(os.path.join(SRC, name))
    if not cap.isOpened():
        print(name, 'cannot open')
        continue
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    n = len(frames)
    print('%s  %dx%d  %.1f fps  %d frames  %.1f s' % (name, w, h, fps, n, n / fps if fps else 0.0))
    if not n:
        continue
    base = os.path.splitext(name)[0]
    idx = [int(round(i * (n - 1) / max(n_tiles - 1, 1))) for i in range(n_tiles)]
    tw = 640 if w >= h else 360
    th = int(tw * h / w)
    tiles = []
    for i in idx:
        t = cv2.resize(frames[i], (tw, th), interpolation=cv2.INTER_AREA)
        cv2.putText(t, '%.1fs' % (i / fps if fps else 0), (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(t, '%.1fs' % (i / fps if fps else 0), (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(t)
    cols = 4 if w >= h else min(n_tiles, 8)
    rows = [np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)]
    if len(rows) > 1 and rows[-1].shape[1] != rows[0].shape[1]:
        pad = np.zeros((rows[-1].shape[0], rows[0].shape[1] - rows[-1].shape[1], 3), np.uint8)
        rows[-1] = np.hstack([rows[-1], pad])
    cv2.imwrite(os.path.join(OUT, base + '_sheet.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    for tag, i in (('a', n // 4), ('b', n // 2), ('c', (3 * n) // 4)):
        cv2.imwrite(os.path.join(OUT, '%s_%s.jpg' % (base, tag)), frames[i], [cv2.IMWRITE_JPEG_QUALITY, 92])
    # how much the picture changes from frame to frame (a still camera with rain = small numbers, a walk = large)
    d = [float(np.abs(frames[i].astype(np.int16) - frames[i - 1].astype(np.int16)).mean()) for i in range(1, n, max(1, n // 40))]
    print('   mean frame-to-frame change (0..255): %.1f   mean brightness: %.1f' % (sum(d) / len(d), float(np.mean([f.mean() for f in frames[::max(1, n // 20)]]))))
