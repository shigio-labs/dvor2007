# Stage 37c: the year leaves the pictures on the walls (the game is no longer tied to 2007).
#   posters (three used in the flat): the copyright line with the year goes; "... PC DVD-ROM . 2007" and
#   "тур «Громче стен» 2007" lose the year and the rest of the line is centred again;
#   the wall calendar: no year, the month takes the header.
# Sources: D:\asset\decals\posters, SourceArt\Textures\T_Calendar_2007_Oct.png.  Output: D:\dvor2007_work\gen\s37c_tex
import os
import numpy as np
from PIL import Image, ImageFilter

SRC = 'D:/asset/decals/posters'
OUT = 'D:/dvor2007_work/gen/s37c_tex'
os.makedirs(OUT, exist_ok=True)

def opened(im, size):   # removes light details thinner than size
    return im.filter(ImageFilter.MinFilter(size)).filter(ImageFilter.MaxFilter(size))
def closed(im, size):   # removes dark details thinner than size
    return im.filter(ImageFilter.MaxFilter(size)).filter(ImageFilter.MinFilter(size))

def lift_light_text(im, box, size=21):
    """Light text on a dark ground inside box: returns (background without the text, alpha of the text, colour of the text)."""
    reg = im.crop(box)
    bg = opened(reg, size).filter(ImageFilter.GaussianBlur(1.2))
    a = np.asarray(reg, dtype=np.float32); b = np.asarray(bg, dtype=np.float32)
    d = (a - b).max(axis=2)
    col = a[d > 90].mean(axis=0) if (d > 90).any() else np.array([235., 230., 215.])
    alpha = np.clip(d / np.maximum((col - b).max(axis=2), 1.0), 0.0, 1.0)
    alpha[d < 10] = 0.0
    return bg, alpha, col

def lift_dark_text(im, box, size=25, keep_cols=()):
    reg = im.crop(box)
    bg = closed(reg, size).filter(ImageFilter.GaussianBlur(1.5))
    a = np.asarray(reg, dtype=np.float32); b = np.asarray(bg, dtype=np.float32)
    lum = lambda x: x @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
    d = lum(b) - lum(a)
    alpha = np.clip(d / 150.0, 0.0, 1.0)
    alpha[d < 12] = 0.0
    for c0, c1 in keep_cols: alpha[:, c0 - box[0]:c1 - box[0]] = 0.0
    return bg, alpha

def put(base, bg, alpha, col, box, shift, keep_cols=()):
    """Background without the text goes back into box, then the text is drawn again moved by shift pixels to the right."""
    arr = np.asarray(base, dtype=np.float32).copy()
    x0, y0, x1, y1 = box
    old = arr[y0:y1, x0:x1].copy()
    new = np.asarray(bg, dtype=np.float32).copy()
    for c0, c1 in keep_cols: new[:, c0 - x0:c1 - x0] = old[:, c0 - x0:c1 - x0]
    arr[y0:y1, x0:x1] = new
    h, w = alpha.shape
    sh = int(round(shift))
    tgt = arr[y0:y1, x0 + sh:x0 + sh + w]
    aw = alpha[:, :tgt.shape[1]][..., None]
    c = col if col is not None else None
    if c is None:      # dark text keeps its own pixels
        src = old[:, :tgt.shape[1]]
        tgt[:] = tgt * (1 - aw) + src * aw
    else:
        tgt[:] = tgt * (1 - aw) + np.asarray(c, dtype=np.float32) * aw
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def text_span(alpha, thr=0.5):
    cols = np.nonzero((alpha > thr).sum(axis=0) > 0)[0]
    return int(cols.min()), int(cols.max())

def copyright_off(im):
    box = (30, 1990, 940, 2024)
    bg, alpha, col = lift_light_text(im, box, 13)
    return put(im, bg, alpha * 0.0, col, box, 0)

# ---- poster 11: the game
im = Image.open(SRC + '/poster_11_game6.png').convert('RGB')
im = copyright_off(im)
box = (60, 1912, 1476, 1996)
bg, alpha, col = lift_light_text(im, box, 23)
a0, a1 = text_span(alpha)
# the last word block (" . 2007") starts after "DVD-ROM": the widest gap in the right third is before the bullet
colsum = (alpha > 0.5).sum(axis=0)
right = np.nonzero(colsum[: a1 + 1] > 0)[0]
# gaps between words and bullets are wide (letters stand closer than 20 px); the last two of them surround the last bullet
wide = [int(right[i]) for i in range(len(right) - 1) if right[i + 1] - right[i] >= 20]
cut = wide[-2] + 4
alpha[:, cut:] = 0.0
k0, k1 = text_span(alpha)
shift = (768 - box[0]) - (k0 + k1) / 2.0
im = put(im, bg, alpha, col, box, shift)
im.save(OUT + '/poster_11_game6.png')
print('poster_11: kept', k0 + box[0], k1 + box[0], 'shift', round(shift, 1))

# ---- poster 14: only the copyright line
im = Image.open(SRC + '/poster_14_rap3.png').convert('RGB')
copyright_off(im).save(OUT + '/poster_14_rap3.png')

# ---- poster 15: the tour without the year
im = Image.open(SRC + '/poster_15_band4.png').convert('RGB')
im = copyright_off(im)
box = (330, 286, 1210, 410)
fold = [(762, 775)]
x0, y0, x1, y1 = box
arr = np.asarray(im, dtype=np.float32).copy()
old = arr[y0:y1, x0:x1].copy()
est = np.asarray(opened(closed(im.crop(box), 31), 31).filter(ImageFilter.GaussianBlur(2.0)), dtype=np.float32)
m = np.clip((np.abs(old - est).max(axis=2) - 10.0) / 40.0, 0.0, 1.0)       # the letters with their white rim
for c0, c1 in fold: m[:, c0 - x0:c1 - x0] = 0.0
ink = np.clip((est @ np.array([0.3, 0.59, 0.11], dtype=np.float32) - old @ np.array([0.3, 0.59, 0.11], dtype=np.float32) - 40.0) / 60.0, 0.0, 1.0)
cols = np.nonzero((ink > 0.5).sum(axis=0) > 0)[0]
wide = [int(cols[i]) for i in range(len(cols) - 1) if cols[i + 1] - cols[i] >= 22]
cut = wide[-1] + 8            # the gap before "2007"
k0, k1 = int(cols.min()), cut - 8
shift = (768 - x0) - (k0 + k1) / 2.0
# clean paper of the same rows, taken to the left of the line, mirrored and tiled
paper = arr[y0:y1, 120:326]
tile = np.concatenate([paper[:, ::-1], paper], axis=1)
fill = np.concatenate([tile] * ((x1 - x0) // tile.shape[1] + 2), axis=1)[:, :x1 - x0].copy()
soft = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), dtype=np.float32)[..., None] / 255.0
res = old * (1 - soft) + fill * soft                                         # only where the old line was
for c0, c1 in fold: res[:, c0 - x0:c1 - x0] = old[:, c0 - x0:c1 - x0]
m_keep = m.copy(); m_keep[:, cut:] = 0.0
sh = int(round(shift)); w = m.shape[1]
out = res.copy()
tw = w - sh
aw = m_keep[:, :tw][..., None]
out[:, sh:] = res[:, sh:] * (1 - aw) + old[:, :tw] * aw
arr[y0:y1, x0:x1] = out
Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(OUT + '/poster_15_band4.png')
print('poster_15: kept', k0 + x0, k1 + x0, 'cut', cut + x0, 'shift', round(shift, 1))

# ---- the calendar: no year, the month is the header
cal = Image.open('E:/dvor2007/Dvor2007/SourceArt/Textures/T_Calendar_2007_Oct.png').convert('RGB')
a = np.asarray(cal, dtype=np.float32).copy()
H, W = a.shape[:2]
py0, py1 = 118, 610
month_alpha = np.clip((185.0 - (a[418:585, 380:1160] @ np.array([0.3, 0.59, 0.11], dtype=np.float32))) / 110.0, 0.0, 1.0)
# the whole header band is laid again from the clean paper of its left margin (mirrored tiles: no seams, no ghost of the digits)
paper = a[py0:py1, 24:372].copy()
tile = np.concatenate([paper, paper[:, ::-1]], axis=1)
band = np.concatenate([tile] * ((W - 48) // tile.shape[1] + 2), axis=1)[:, :W - 48]
a[py0:py1, 24:W - 24] = band
base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
ys = np.nonzero(month_alpha.sum(axis=1) > 3)[0]; xs = np.nonzero(month_alpha.sum(axis=0) > 3)[0]
mcrop = Image.fromarray((month_alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
k = 1.42
mbig = mcrop.resize((int(mcrop.width * k), int(mcrop.height * k)), Image.LANCZOS)
ink = Image.new('RGB', mbig.size, (164, 34, 30))
base.paste(ink, (W // 2 - mbig.width // 2, 352 - mbig.height // 2), mbig)
base.save(OUT + '/T_S37C_Calendar.png')
print('calendar: month', mbig.size)

# ---- look
prev = Image.new('RGB', (1536, 3 * 170 + 200 + 620), (50, 50, 50))
for i, n in enumerate(('poster_11_game6', 'poster_14_rap3', 'poster_15_band4')):
    prev.paste(Image.open('%s/%s.png' % (OUT, n)).crop((0, 1880, 1536, 2048)), (0, i * 170))
prev.paste(Image.open(OUT + '/poster_15_band4.png').crop((0, 250, 1536, 450)), (0, 510))
prev.paste(Image.open(OUT + '/T_S37C_Calendar.png').crop((0, 0, 1536, 620)), (0, 710))
prev.save(OUT + '/prev/patched.jpg', quality=90)
print('done')
