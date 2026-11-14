# Stage 37c: own generated textures for the two shop fronts of the yard (the pharmacy and «Сиксеновочка»).
#   T_S37C_Plaster / Granite / Panel (+ _N): tiling wall surfaces, roughness in the alpha channel;
#   T_S37C_Blinds: closed vertical blinds behind the pharmacy windows;
#   T_S37C_SignAtlas: every sign and sticker of both fronts on one sheet; atlas.json holds the pixel rectangles.
# Output: D:\dvor2007_work\gen\s37c_facade\tex
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = 'D:/dvor2007_work/gen/s37c_facade/tex'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(37003)
F = 'C:/Windows/Fonts/'

def tnoise(n, scale, seed=0):
    """Tileable smooth noise 0..1: white noise low-passed in the frequency domain."""
    r = np.random.default_rng(seed).standard_normal((n, n))
    f = np.fft.fft2(r)
    ky = np.fft.fftfreq(n)[:, None] * n; kx = np.fft.fftfreq(n)[None, :] * n
    f *= np.exp(-(kx * kx + ky * ky) / (2.0 * (n / (scale * 2 * math.pi)) ** 2))
    o = np.real(np.fft.ifft2(f))
    o = (o - o.min()) / (o.max() - o.min())
    return o.astype(np.float32)

def normal_from_height(h, strength):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nz = np.ones_like(h)
    l = np.sqrt(dx * dx + dy * dy + nz * nz)
    n = np.stack([-dx / l, -dy / l, nz / l], axis=2)        # red = +U, green = +V (down the picture), as the engine reads it
    return ((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)

def save_rgba(col, rough, name):
    a = np.concatenate([np.clip(col, 0, 1) ** (1 / 2.2), np.clip(rough, 0, 1)[..., None]], axis=2)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA').save('%s/%s.png' % (OUT, name))

# ------------------------------------------------------------------ plaster (one tile = 3 m)
N = 1024
big = tnoise(N, 220, 1); mid = tnoise(N, 60, 2); fine = tnoise(N, 6, 3); grain = tnoise(N, 2.2, 4)
base = np.array([0.50, 0.46, 0.39], dtype=np.float32)
col = base[None, None, :] * (0.86 + 0.18 * big[..., None] + 0.10 * (mid[..., None] - 0.5) + 0.07 * (grain[..., None] - 0.5))
stain = np.clip((tnoise(N, 140, 5) - 0.62) * 4.0, 0, 1)
col *= (1.0 - 0.22 * stain[..., None])
col[..., 2] *= 0.97
h = 0.55 * fine + 0.45 * grain
save_rgba(col, 0.8 + 0.12 * (fine - 0.5), 'T_S37C_Plaster')
Image.fromarray(normal_from_height(h, 0.8)).save(OUT + "/T_S37C_Plaster_N.png")

# ------------------------------------------------------------------ granite tiles 60 x 30 cm (one tile of the texture = 120 cm: 2 x 4 slabs, courses shifted)
TW, TH, J = N // 2, N // 4, 5
yy, xx = np.mgrid[0:N, 0:N]
row = yy // TH
xs = (xx + (row % 2) * (TW // 2)) % N
tx = xs % TW; ty = yy % TH
joint = ((tx < J) | (ty < J)).astype(np.float32)
jsoft = np.asarray(Image.fromarray((joint * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), dtype=np.float32) / 255.0
tile_id = (row * 7 + xs // TW * 3) % 11
tone = (0.9 + 0.2 * (np.random.default_rng(9).random(11)[tile_id])).astype(np.float32)
speck = tnoise(N, 1.6, 11); cloud = tnoise(N, 40, 12)
gcol = np.array([0.105, 0.108, 0.115], dtype=np.float32)[None, None, :] * (tone[..., None] * (0.75 + 0.6 * speck[..., None] * speck[..., None] + 0.25 * cloud[..., None]))
gcol = gcol * (1 - jsoft[..., None]) + np.array([0.03, 0.03, 0.032], dtype=np.float32)[None, None, :] * jsoft[..., None]
save_rgba(gcol, 0.34 + 0.25 * speck + 0.4 * jsoft, 'T_S37C_Granite')
Image.fromarray(normal_from_height((1 - jsoft) * 1.0 + 0.04 * speck, 3.0)).save(OUT + '/T_S37C_Granite_N.png')

# ------------------------------------------------------------------ facade cassettes 120 x 60 cm (the texture = 240 x 120 cm: 2 x 2 panels)
PW, PH, PJ = N // 2, N // 2, 6
px_ = xx % PW; py_ = yy % PH
pj = ((px_ < PJ) | (py_ < PJ)).astype(np.float32)
pjs = np.asarray(Image.fromarray((pj * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
pid = ((yy // PH) * 2 + (xx // PW)) % 4
ptone = np.array([1.0, 0.965, 1.03, 0.985], dtype=np.float32)[pid]
streak = np.clip(tnoise(N, 30, 21) - 0.45, 0, 1) * np.clip(1.0 - (py_ / float(PH)) * 1.6, 0, 1)     # dirt runs down from each joint
pc = np.array([0.56, 0.55, 0.52], dtype=np.float32)[None, None, :] * (ptone[..., None] * (0.95 + 0.08 * tnoise(N, 90, 22)[..., None]) * (1.0 - 0.25 * streak[..., None]))
pc = pc * (1 - pjs[..., None]) + np.array([0.035, 0.035, 0.04], dtype=np.float32)[None, None, :] * pjs[..., None]
bevel = np.minimum(np.minimum(px_, PW - px_), np.minimum(py_, PH - py_)).astype(np.float32)
ph_ = np.clip(bevel / 10.0, 0, 1) * (1 - pj)
save_rgba(pc, 0.42 + 0.2 * tnoise(N, 12, 23) + 0.3 * pjs, 'T_S37C_Panel')
Image.fromarray(normal_from_height(ph_, 4.0)).save(OUT + '/T_S37C_Panel_N.png')

# ------------------------------------------------------------------ closed vertical blinds (the texture = 90 cm: ten slats)
B = 512
bx = np.mgrid[0:B, 0:B][1]
u = (bx % (B // 10)) / float(B // 10)
shade = 0.72 + 0.28 * np.sin(u * math.pi) ** 0.6
shade *= (1.0 - 0.35 * np.clip((u - 0.9) * 10, 0, 1))
bc_ = np.array([0.80, 0.76, 0.66], dtype=np.float32)[None, None, :] * shade[..., None] * (0.94 + 0.1 * tnoise(B, 50, 31)[..., None])
vy = np.mgrid[0:B, 0:B][0] / float(B)
bc_ *= (0.8 + 0.2 * np.sin(vy * math.pi))[..., None]
save_rgba(bc_, np.full((B, B), 0.75, dtype=np.float32), 'T_S37C_Blinds')

# ------------------------------------------------------------------ the sign sheet
A = 2048
atlas = Image.new('RGB', (A, A), (20, 20, 22))
d = ImageDraw.Draw(atlas)
rects = {}

def font(name, size, var=None):
    f = ImageFont.truetype(F + name, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

def text_c(dr, xy, s, f, fill, anchor='mm', spacing=0):
    if spacing == 0:
        dr.text(xy, s, font=f, fill=fill, anchor=anchor); return
    w = sum(dr.textlength(ch, font=f) for ch in s) + spacing * (len(s) - 1)
    x = xy[0] - w / 2
    for ch in s:
        dr.text((x, xy[1]), ch, font=f, fill=fill, anchor='lm'); x += dr.textlength(ch, font=f) + spacing

def cross(dr, cx, cy, r, fill, t=0.36):
    dr.rectangle([cx - r * t, cy - r, cx + r * t, cy + r], fill=fill)
    dr.rectangle([cx - r, cy - r * t, cx + r, cy + r * t], fill=fill)

# A. the shop fascia: 1320 x 193 cm
x0, y0, w, h = 0, 0, 2048, 300
rects['shop_sign'] = [x0, y0, w, h]
RED = (176, 22, 30); RED_D = (120, 12, 20); YEL = (255, 212, 80); WHITE = (250, 248, 242)
grad = np.linspace(1.0, 0.86, h)[:, None, None] * np.array(RED, dtype=np.float32)[None, None, :]
atlas.paste(Image.fromarray(np.repeat(grad, w, axis=1).astype(np.uint8)), (x0, y0))
d.rectangle([x0, y0 + h - 30, x0 + w, y0 + h], fill=RED_D)
d.rectangle([x0, y0 + h - 34, x0 + w, y0 + h - 30], fill=YEL)
ex, ey, er = x0 + 190, y0 + 132, 104            # the emblem: a white disc with a red six
d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=WHITE)
d.ellipse([ex - er + 9, ey - er + 9, ex + er - 9, ey + er - 9], outline=RED, width=5)
text_c(d, (ex + 2, ey - 4), '6', font('seguibl.ttf', 150), RED)
fs = font('seguibli.ttf', 168)
text_c(d, (x0 + 1130, y0 + 112), 'Сиксеновочка', fs, WHITE)
fm = font('seguisbi.ttf', 62)
text_c(d, (x0 + 1640, y0 + 222), 'могнем всех!', fm, YEL)

# B. the pharmacy fascia: 420 x 60 cm
x0, y0, w, h = 0, 310, 1400, 200
rects['pharm_sign'] = [x0, y0, w, h]
GREEN = (16, 122, 64); GREEN_D = (9, 84, 44)
d.rectangle([x0, y0, x0 + w, y0 + h], fill=GREEN)
d.rectangle([x0, y0 + h - 14, x0 + w, y0 + h], fill=GREEN_D)
d.rounded_rectangle([x0 + 40, y0 + 28, x0 + 184, y0 + 172], radius=20, fill=WHITE)
cross(d, x0 + 112, y0 + 100, 54, GREEN)
fa = font('bahnschrift.ttf', 150, 'Bold')
text_c(d, (x0 + 790, y0 + 100), 'АПТЕКА', fa, WHITE, spacing=26)

# C. the cross of the blade sign: 50 x 50 cm
x0, y0, w, h = 1424, 310, 512, 512
rects['pharm_cross'] = [x0, y0, w, h]
d.rectangle([x0, y0, x0 + w, y0 + h], fill=(236, 240, 236))
d.rectangle([x0 + 14, y0 + 14, x0 + w - 14, y0 + h - 14], outline=GREEN, width=12)
cross(d, x0 + w // 2, y0 + h // 2, 190, (22, 150, 76))

# D, E. the hours cards: 30 x 40 cm
def card(key, x0, y0, head, head_fill, lines):
    w, h = 300, 400
    rects[key] = [x0, y0, w, h]
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=(240, 238, 230))
    d.rectangle([x0, y0, x0 + w, y0 + 86], fill=head_fill)
    text_c(d, (x0 + w / 2, y0 + 44), head, font('seguibl.ttf', 34 if len(head) > 8 else 44), WHITE)
    yy_ = y0 + 126
    for s, size, bold in lines:
        text_c(d, (x0 + w / 2, yy_), s, font('segoeuib.ttf' if bold else 'seguisb.ttf', size), (30, 32, 36))
        yy_ += size + 16
card('hours_pharm', 0, 530, 'АПТЕКА', GREEN, [('Режим работы', 26, False), ('пн – пт', 26, False), ('8:00 – 21:00', 38, True), ('сб – вс', 26, False), ('9:00 – 20:00', 38, True)])
cross(d, 150, 530 + 372, 14, GREEN)
card('hours_shop', 320, 530, 'Сиксеновочка', RED, [('Режим работы', 26, False), ('круглосуточно', 34, True), ('без выходных', 26, False), ('и перерывов', 26, False), ('24 часа', 38, True)])

# F. entrance sticker 100 x 30 cm
x0, y0, w, h = 640, 530, 400, 120
rects['vhod'] = [x0, y0, w, h]
d.rectangle([x0, y0, x0 + w, y0 + h], fill=(20, 20, 22))
d.rounded_rectangle([x0 + 4, y0 + 4, x0 + w - 4, y0 + h - 4], radius=30, fill=RED)
text_c(d, (x0 + w / 2, y0 + h / 2 - 4), 'ВХОД', font('seguibl.ttf', 78), WHITE, spacing=10)

# G. the pharmacy window sticker 60 x 60 cm: frosted disc with a cross
x0, y0, w, h = 1060, 530, 340, 340
rects['pharm_sticker'] = [x0, y0, w, h]
d.rectangle([x0, y0, x0 + w, y0 + h], fill=(232, 238, 234))
d.ellipse([x0 + 20, y0 + 20, x0 + w - 20, y0 + h - 20], outline=GREEN, width=10)
cross(d, x0 + w // 2, y0 + h // 2, 96, GREEN)

# H. a strip along the bottom of the shop window (repeats sideways): 256 px = 80 cm, 25 cm high
x0, y0, w, h = 0, 950, 1024, 80
rects['shop_strip'] = [x0, y0, w, h]
d.rectangle([x0, y0, x0 + w, y0 + h], fill=RED)
for i in range(8):
    cx = x0 + 64 + i * 128
    d.ellipse([cx - 26, y0 + 14, cx + 26, y0 + 66], fill=WHITE)
    text_c(d, (cx + 1, y0 + 38), '6', font('seguibl.ttf', 44), RED)
d.rectangle([x0, y0 + h - 8, x0 + w, y0 + h], fill=YEL)

# I. plain swatches for small lit parts (lamps) and a house-number plate 40 x 25 cm
x0, y0, w, h = 1060, 880, 320, 200
rects['plate'] = [x0, y0, w, h]
d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=22, fill=(18, 52, 120))
d.rounded_rectangle([x0 + 8, y0 + 8, x0 + w - 8, y0 + h - 8], radius=16, outline=WHITE, width=5)
text_c(d, (x0 + w / 2, y0 + h / 2 - 6), '14', font('bahnschrift.ttf', 130, 'Bold'), WHITE)

atlas.save(OUT + '/T_S37C_SignAtlas.png')
json.dump({'size': A, 'rects': rects}, open(OUT + '/atlas.json', 'w'), indent=1)
atlas.resize((1024, 1024)).save(OUT + '/atlas_preview.jpg', quality=88)
# a look at the wall surfaces
sheet = Image.new('RGB', (2048, 512))
for i, n in enumerate(('T_S37C_Plaster', 'T_S37C_Granite', 'T_S37C_Panel', 'T_S37C_Blinds')):
    sheet.paste(Image.open('%s/%s.png' % (OUT, n)).convert('RGB').resize((512, 512)), (i * 512, 0))
sheet.save(OUT + '/walls_preview.jpg', quality=88)
print('facade textures ok', rects)
