# Two pictures to send to the author with the answer (2026-11-16):
#   models_now_vs_downloaded.jpg - what stands in the game now beside the downloaded model (my render + the grey shape)
#   models_cars_candidates.jpg   - the car candidates (the authors' previews, for choosing; this file is not committed)
#   python -I mdl_show.py
import io, json, os, sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
REP = r'E:\dvor2007\reports\models'
IMG = os.path.join(REP, 'img')
THB = os.path.join(REP, 'thumbs')
RND = r'D:\dvor2007_work\models\render'
F = ImageFont.truetype('arial.ttf', 22)
FB = ImageFont.truetype('arialbd.ttf', 24)
FS = ImageFont.truetype('arial.ttf', 18)
BG = (196, 198, 202)


def fit(im, w, h):
    im = im.convert('RGB')
    r = max(w / im.size[0], h / im.size[1])
    im = im.resize((int(im.size[0] * r + 0.5), int(im.size[1] * r + 0.5)), Image.LANCZOS)
    x, y = (im.size[0] - w) // 2, (im.size[1] - h) // 2
    return im.crop((x, y, x + w, y + h))


def tile_rgba(p, w, h):
    im = Image.open(p).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return fit(bg, w, h)


ROWS = [
    ('Горящая машина', 'now_car_moskvich', 'ms/industrial_junkyard_vehicle_chassis_burned_01', 'сейчас: целая машина; при вспышке — она же в копоти', 'скан Megascans: обгоревший кузов, 40 тыс. треугольников'),
    ('Заграждение кордона', 'now_cordon', 'ms/concrete_barrier', 'сейчас: козлы из кубов', 'скан Megascans: бетонный блок с краской'),
    ('Прожекторы', 'now_floods', 'ph/flood_lights', 'сейчас: тренога из цилиндров', 'Poly Haven: набор прожекторов на треногах'),
    ('Письменный стол', 'now_desk', 'ms/urban_office_equipment_desk_wood_large_01', 'сейчас: три куба', 'скан Megascans: старый стол с ящиками'),
    ('Скамейка', 'now_bench_cubes', 'ms/urban_japanese_street_bench_wood_worn_01', 'сейчас: семь кубов', 'скан Megascans: облупленная скамейка'),
    ('Ящики и коробки', 'now_crates', 'ms/plastic_crate', 'сейчас: розовые кубы', 'скан Megascans: пластиковый ящик'),
]
W, H, CAP = 560, 420, 64
rows = []
for title, now, rnd, c1, c2 in ROWS:
    pn = os.path.join(IMG, now + '.jpg')
    view = 'b' if rnd.endswith('concrete_barrier') else 'a'   # the painted side of the barrier is on the second view
    pa, pc = os.path.join(RND, rnd.replace('/', os.sep) + '_' + view + '.png'), os.path.join(RND, rnd.replace('/', os.sep) + '_clay.png')
    if not (os.path.exists(pn) and os.path.exists(pa) and os.path.exists(pc)):
        print('skip', title, os.path.exists(pn), os.path.exists(pa), os.path.exists(pc))
        continue
    row = Image.new('RGB', (W * 3, H + CAP), (28, 28, 30))
    row.paste(fit(Image.open(pn), W, H), (0, CAP))
    row.paste(tile_rgba(pa, W, H), (W, CAP))
    row.paste(tile_rgba(pc, W, H), (W * 2, CAP))
    d = ImageDraw.Draw(row)
    d.text((12, 6), title, font=FB, fill=(255, 255, 255))
    d.text((12, 36), c1, font=FS, fill=(255, 170, 150))
    d.text((W + 12, 36), c2, font=FS, fill=(160, 230, 190))
    d.text((W * 2 + 12, 36), 'та же модель без картинок: одна форма', font=FS, fill=(200, 200, 200))
    rows.append(row)
if rows:
    sh = Image.new('RGB', (W * 3, sum(r.size[1] for r in rows)))
    y = 0
    for r in rows:
        sh.paste(r, (0, y))
        y += r.size[1]
    sh.save(os.path.join(IMG, 'models_now_vs_downloaded.jpg'), quality=86)
    print('A', sh.size)

# cars: the authors' previews with names
P = json.load(io.open(r'D:\dvor2007_work\scripts\mdl_picks.json', encoding='utf-8'))
import glob
SF = {}
for f in glob.glob(r'D:\dvor2007_work\models\api\sf\*.json'):
    for r in json.load(io.open(f, encoding='utf-8')):
        SF.setdefault(r['uid'], r)


def find_sf(name, uid=None):
    if uid and uid in SF:
        return SF[uid]
    low = name.lower()
    for test in (lambda n: n == low, lambda n: n.startswith(low), lambda n: low in n):
        m = [r for r in SF.values() if test((r['name'] or '').lower())]
        if m:
            return sorted(m, key=lambda r: -r['likes'])[0]
    return None


cars = [g for g in P['groups'] if g['id'] == 'cars'][0]
cells = []
for it in cars['items']:
    for c in it['c']:
        if c[0] != 'sf':
            continue
        r = find_sf(c[1], c[2] if len(c) > 2 else None)
        if not r:
            continue
        p = os.path.join(THB, 'sf_%s.jpg' % r['uid'])
        if os.path.exists(p):
            cells.append((it['what'], r, p))
            break
TW, TH2, TC = 480, 320, 70
cols = 3
n = len(cells)
if n:
    sh = Image.new('RGB', (TW * cols, (TH2 + TC) * ((n + cols - 1) // cols)), (28, 28, 30))
    d = ImageDraw.Draw(sh)
    for i, (what, r, p) in enumerate(cells):
        x, y = (i % cols) * TW, (i // cols) * (TH2 + TC)
        sh.paste(fit(Image.open(p), TW, TH2), (x, y))
        d.text((x + 10, y + TH2 + 4), what[:40], font=FB, fill=(255, 255, 255))
        d.text((x + 10, y + TH2 + 36), ('%s — %s, CC-BY' % (r['name'], r['author']))[:52], font=FS, fill=(170, 200, 240))
    sh.save(os.path.join(THB, 'models_cars_candidates.jpg'), quality=86)
    print('B', sh.size, n)
