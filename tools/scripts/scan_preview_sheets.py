# Scan trial: sheets of the editor previews (auto\scan_preview) for a quick look.   python -I scan_preview_sheets.py [suffix]
import os, sys
import cv2
import numpy as np

R = r'D:\dvor2007_work\auto\scan_preview'
SUF = sys.argv[1] if len(sys.argv) > 1 else ''


def sheet(names, out, tw=640, cols=3):
    tiles = []
    for n in names:
        p = os.path.join(R, n + '.png')
        im = cv2.imread(p) if os.path.exists(p) else None
        if im is None:
            im = np.zeros((360, tw, 3), np.uint8)
        im = cv2.resize(im, (tw, int(im.shape[0] * tw / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.putText(im, n, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
        cv2.putText(im, n, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        tiles.append(im)
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(os.path.join(R, out), np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 86])


sheet(['f_room_u', 'f_wall_u', 'f_floor_u', 'f_room_l', 'f_wall_l', 'f_floor_l'], '_sheet_flat%s.jpg' % SUF)
sheet(['s_landing_u', 's_dado_u', 's_floor_u', 's_down_u', 's_landing_l', 's_dado_l', 's_floor_l', 's_down_l'], '_sheet_stairs%s.jpg' % SUF, cols=4, tw=480)
sheet(['y_door_u', 'y_walk_u', 'y_road_u', 'y_low_u', 'y_door_l', 'y_walk_l', 'y_road_l', 'y_low_l'], '_sheet_yard%s.jpg' % SUF, cols=4, tw=480)
print('sheets ok')
