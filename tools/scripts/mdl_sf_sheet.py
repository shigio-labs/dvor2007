# Contact sheets of candidates from the catalogues (for choosing by eye; the pictures are the authors' own previews and
# stay in the work folder on D:, they do not go into the repository).
#   python -I mdl_sf_sheet.py <out_name> <src>:<key> [<src>:<key> ...]     src = sf | fab | ms (a saved Megascans pick list)
#   -> D:\dvor2007_work\models\api\sheets\<out_name>.jpg ; items are numbered per block: "<key> 7"
import io, json, os, sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
API = r'D:\dvor2007_work\models\api'
OUT = os.path.join(API, 'sheets')
os.makedirs(OUT, exist_ok=True)
try:
    F = ImageFont.truetype('arial.ttf', 14)
    FB = ImageFont.truetype('arialbd.ttf', 18)
except Exception:
    F = FB = ImageFont.load_default()
W, H, COLS, CAP, HEAD = 300, 200, 6, 36, 26
MAXN = int(os.environ.get('SHEET_MAX', '18'))


def block(src, key):
    p = os.path.join(API, src, key + '.json')
    if not os.path.exists(p):
        return None
    res = json.load(io.open(p, encoding='utf-8'))[:MAXN]
    if not res:
        return None
    rows = (len(res) + COLS - 1) // COLS
    sh = Image.new('RGB', (W * COLS, HEAD + (H + CAP) * rows), (24, 24, 24))
    d = ImageDraw.Draw(sh)
    d.rectangle([0, 0, W * COLS, HEAD], fill=(70, 50, 20))
    d.text((6, 3), '%s : %s  (%d)' % (src, key, len(res)), font=FB, fill=(255, 255, 255))
    for i, r in enumerate(res):
        x, y = (i % COLS) * W, HEAD + (i // COLS) * (H + CAP)
        tp = os.path.join(API, ('sf_thumbs' if src == 'sf' else 'fab_thumbs'), r['uid'] + '.jpg')
        if os.path.exists(tp):
            try:
                im = Image.open(tp).convert('RGB')
                im.thumbnail((W - 2, H - 2), Image.LANCZOS)
                sh.paste(im, (x + (W - im.size[0]) // 2, y + (H - im.size[1]) // 2))
            except Exception:
                pass
        d.text((x + 4, y + H + 1), '%d. %s' % (i + 1, (r['name'] or '')[:36]), font=F, fill=(255, 255, 255))
        if src == 'sf':
            s = '%s %dk tri %dpx %dMB ♥%d' % (r['license'], r['faces'] // 1000, r['tex_px'], r['size_mb'], r['likes'])
        else:
            g = r.get('formats') or {}
            mb = max([v[1] for v in g.values()] + [0])
            s = '%s | %s | %dMB' % ((r.get('author') or '')[:16], (r.get('license') or '')[:14], mb)
        d.text((x + 4, y + H + 18), s, font=F, fill=(160, 200, 160))
    return sh


name = sys.argv[1]
blocks = []
for a in sys.argv[2:]:
    src, key = a.split(':', 1)
    b = block(src, key)
    if b is None:
        print(a, 'no data')
    else:
        blocks.append(b)
if blocks:
    sh = Image.new('RGB', (W * COLS, sum(b.size[1] for b in blocks)), (0, 0, 0))
    y = 0
    for b in blocks:
        sh.paste(b, (0, y))
        y += b.size[1]
    sh.save(os.path.join(OUT, name + '.jpg'), quality=82)
    print(name, sh.size)
