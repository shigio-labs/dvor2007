# Stage 42: stick figures of the run moved onto the neighbour rigs (side view: forward to the right, up is up).
#   python s42_human_sticks.py  -> D:\dvor2007_work\auto\s42_human_sticks.png   (reads auto\s42_human_post.json)
import json
from PIL import Image, ImageDraw

j = json.load(open(r'D:\dvor2007_work\auto\s42_human_post.json', encoding='utf-8'))
LINKS = [('pelvis', 'spine_03'), ('spine_03', 'head'), ('spine_03', 'upperarm_l'), ('upperarm_l', 'lowerarm_l'), ('lowerarm_l', 'hand_l'),
         ('spine_03', 'upperarm_r'), ('upperarm_r', 'lowerarm_r'), ('lowerarm_r', 'hand_r'),
         ('pelvis', 'thigh_l'), ('thigh_l', 'calf_l'), ('calf_l', 'foot_l'), ('foot_l', 'ball_l'),
         ('pelvis', 'thigh_r'), ('thigh_r', 'calf_r'), ('calf_r', 'foot_r'), ('foot_r', 'ball_r')]
names = [n for n in j['humans'] if j['humans'][n].get('sticks')]
COLS, CELL_W, CELL_H, S = 9, 200, 260, 1.25
img = Image.new('RGB', (COLS * CELL_W, len(names) * CELL_H * 2), (18, 18, 20))
d = ImageDraw.Draw(img)
for r, name in enumerate(names):
    rows = j['humans'][name]['sticks']
    n = len(rows)
    for view in (0, 1):                      # 0 = from the side (y forward), 1 = from the front (x across)
        for c in range(COLS):
            row = rows[int(c * (n - 1) / COLS)]
            ox, oy = c * CELL_W + CELL_W // 2, (r * 2 + view) * CELL_H + CELL_H - 20
            d.line([(c * CELL_W + 8, oy), ((c + 1) * CELL_W - 8, oy)], fill=(70, 70, 70))

            def pt(b):
                p = row[b]
                return (ox + (p[1] if view == 0 else p[0]) * S, oy - p[2] * S)
            for a, b in LINKS:
                left = a.endswith('_l') or b.endswith('_l')
                right = a.endswith('_r') or b.endswith('_r')
                d.line([pt(a), pt(b)], fill=(240, 150, 90) if left else (110, 180, 250) if right else (235, 235, 235), width=3)
            h = pt('head')
            d.ellipse([h[0] - 9, h[1] - 16, h[0] + 9, h[1] + 2], outline=(235, 235, 235))
        d.text((6, (r * 2 + view) * CELL_H + 4), '%s  %s  feet lowest %.1f cm, ground speed %.0f cm/s' % (
            name, 'side' if view == 0 else 'front', j['humans'][name]['after']['ball_min_z'], j['humans'][name]['after']['speed'][0]), fill=(200, 200, 200))
img.save(r'D:\dvor2007_work\auto\s42_human_sticks.png')
print('ok', img.size, names)
