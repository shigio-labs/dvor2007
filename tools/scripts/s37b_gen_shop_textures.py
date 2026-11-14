# Stage 37b: own textures for the supermarket (numpy / PIL, nothing downloaded):
#   surfaces  - floor tile, wall tile (the lower band), painted plaster, suspended ceiling tile, perforated shelf back
#               (colour with roughness in alpha + a normal map each);
#   the atlas - labels of invented goods of 2007, price rails with yellow tags, a freezer front, lockers, a payment
#               terminal, promo signs (T_S37B_ShopAtlas, 2048x2048; the cells are listed in atlas.json for the mesh script).
# Output: D:\dvor2007_work\gen\s37b_shop\tex\*.png
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = 'D:/dvor2007_work/gen/s37b_shop/tex'
os.makedirs(OUT, exist_ok=True)
RNG = np.random.default_rng(2007)
FB = 'C:/Windows/Fonts/arialbd.ttf'
FR = 'C:/Windows/Fonts/arial.ttf'
FI = 'C:/Windows/Fonts/impact.ttf'


def noise(n, scale, seed):
    """Smooth tileable value noise n x n, feature size ~scale px."""
    r = np.random.default_rng(seed)
    k = max(1, n // scale)
    g = r.random((k, k))
    img = Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
    a = np.asarray(img, dtype=np.float64) / 255.0
    return a


def normal_from_height(h, strength):
    dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    nx, ny, nz = -dx * strength, -dy * strength, np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([(nx / l * 0.5 + 0.5), (ny / l * 0.5 + 0.5), (nz / l * 0.5 + 0.5)], axis=2)


def save_rgba(name, rgb, rough):
    a = np.concatenate([np.clip(rgb, 0, 1), np.clip(rough, 0, 1)[:, :, None]], axis=2)
    Image.fromarray((a * 255).astype(np.uint8), 'RGBA').save('%s/%s.png' % (OUT, name))


def save_rgb(name, rgb):
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), 'RGB').save('%s/%s.png' % (OUT, name))


def tiles(n, count, grout_px, base, vary, seed, speck=0.03, bevel=3.0):
    """count x count tiles on an n x n texture: colour, roughness, height."""
    r = np.random.default_rng(seed)
    step = n // count
    yy, xx = np.mgrid[0:n, 0:n]
    tx, ty = xx // step, yy // step
    tone = 1.0 + (r.random((count, count)) - 0.5) * vary
    col = np.zeros((n, n, 3))
    for c in range(3):
        col[:, :, c] = base[c] * tone[ty, tx]
    col += (r.random((n, n)) - 0.5)[:, :, None] * speck                      # the grain of the glaze
    col *= (0.93 + 0.07 * noise(n, 180, seed + 1))[:, :, None]               # walked-in dirt
    fx, fy = xx % step, yy % step
    edge = np.minimum(np.minimum(fx, step - 1 - fx), np.minimum(fy, step - 1 - fy)).astype(np.float64)
    grout = edge < grout_px
    h = np.clip((edge - grout_px) / bevel, 0, 1)
    col[grout] = np.array([0.33, 0.31, 0.28]) * (0.85 + 0.3 * r.random(int(grout.sum())))[:, None]
    near = np.clip(1.0 - (edge - grout_px) / 14.0, 0, 1) * (~grout)
    col *= (1.0 - 0.1 * near)[:, :, None]                                    # darker along the seams
    return col, grout, h


# ------------------------------------------------------------------ surfaces
def surfaces():
    # the floor: warm grey ceramic, 30 cm tiles (4 x 4 on the texture = 120 cm)
    col, grout, h = tiles(1024, 4, 3, (0.66, 0.62, 0.55), 0.09, 11, 0.045)
    rough = np.where(grout, 0.85, 0.32 + 0.16 * noise(1024, 60, 12))
    scuff = noise(1024, 300, 13)
    rough = np.clip(rough + 0.18 * (scuff > 0.62), 0, 1)
    save_rgba('T_S37B_Floor', col, rough)
    save_rgb('T_S37B_Floor_N', normal_from_height(h + 0.02 * noise(1024, 12, 14), 2.2))
    # the lower band of the walls: glazed tiles 15 cm (4 x 4 = 60 cm), white with a cold tint, a row of blue ones on top
    col, grout, h = tiles(512, 4, 2, (0.86, 0.88, 0.87), 0.05, 21, 0.02, 2.0)
    save_rgba('T_S37B_WallTile', col, np.where(grout, 0.8, 0.16 + 0.1 * noise(512, 40, 22)))
    save_rgb('T_S37B_WallTile_N', normal_from_height(h, 2.6))
    # painted plaster above: a tired cream with roller marks, darker at the top where the dust sits
    n = 1024
    base = np.array([0.80, 0.75, 0.62])
    roll = noise(n, 6, 31) * 0.5 + noise(n, 22, 32) * 0.5
    stain = noise(n, 260, 33)
    col = base[None, None, :] * (0.93 + 0.07 * roll)[:, :, None] * (0.9 + 0.1 * stain)[:, :, None]
    streak = np.asarray(Image.fromarray((RNG.random((1, 64)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), dtype=np.float64) / 255.0
    col *= (0.96 + 0.04 * streak)[:, :, None]                                # vertical runs
    save_rgba('T_S37B_Paint', col, 0.62 + 0.15 * roll)
    save_rgb('T_S37B_Paint_N', normal_from_height(roll, 1.2))
    # the suspended ceiling: one 60 cm tile with pinholes and worm fissures
    n = 512
    img = Image.new('L', (n, n), 218)
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(41)
    for _ in range(1500):
        x, y = r.integers(6, n - 6, 2)
        s = int(r.integers(1, 3))
        d.ellipse([x, y, x + s, y + s], fill=int(r.integers(120, 170)))
    for _ in range(170):
        x, y = r.integers(10, n - 10, 2)
        a = r.uniform(0, 6.283)
        l = r.uniform(4, 13)
        d.line([x, y, x + l * np.cos(a), y + l * np.sin(a)], fill=int(r.integers(110, 160)), width=1)
    d.rectangle([0, 0, n - 1, n - 1], outline=150, width=3)
    a = np.asarray(img, dtype=np.float64) / 255.0
    a *= 0.95 + 0.05 * noise(n, 120, 42)
    col = np.stack([a * 0.98, a * 0.97, a * 0.93], axis=2)
    save_rgba('T_S37B_Ceiling', col, np.full((n, n), 0.9))
    save_rgb('T_S37B_Ceiling_N', normal_from_height(a, 1.6))
    # the back panel of a shelf: white enamel with rows of holes for the brackets
    n = 512
    img = Image.new('L', (n, n), 226)
    d = ImageDraw.Draw(img)
    for y in range(16, n, 32):
        for x in range(16, n, 32):
            d.rounded_rectangle([x - 2, y - 5, x + 2, y + 5], 2, fill=70)
    a = np.asarray(img.filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float64) / 255.0
    a2 = a * (0.94 + 0.06 * noise(n, 90, 51))
    save_rgba('T_S37B_ShelfBack', np.stack([a2, a2, a2 * 0.98], axis=2), 0.45 + 0.2 * noise(n, 40, 52))
    save_rgb('T_S37B_ShelfBack_N', normal_from_height(a, 1.4))


# ------------------------------------------------------------------ the atlas
ATLAS = Image.new('RGB', (2048, 2048), (60, 60, 60))
CELLS = {}


def font(path, size):
    return ImageFont.truetype(path, size)


def text(d, xy, s, f, fill, anchor='mm', stroke=0, stroke_fill=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def gradient(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top)[None, None, :] * (1 - t) + np.array(bottom)[None, None, :] * t
    return Image.fromarray(np.broadcast_to(a, (h, w, 3)).astype(np.uint8), 'RGB')


def cell(name, x, y, w, h, img):
    ATLAS.paste(img.resize((w, h), Image.LANCZOS), (x, y))
    CELLS[name] = [x / 2048.0, y / 2048.0, (x + w) / 2048.0, (y + h) / 2048.0]


def label(w, h, top, bottom, brand, kind, weight, accent, deco, brand_font=FI, ink=(255, 255, 255)):
    """The front of a pack: a gradient, a brand, what it is, the weight, a simple picture."""
    img = gradient(w, h, top, bottom)
    d = ImageDraw.Draw(img)
    if deco == 'sun':
        d.ellipse([w * 0.5 - w * 0.34, h * 0.42, w * 0.5 + w * 0.34, h * 0.42 + w * 0.68], fill=accent)
    elif deco == 'band':
        d.rectangle([0, h * 0.56, w, h * 0.78], fill=accent)
    elif deco == 'oval':
        d.ellipse([w * 0.08, h * 0.2, w * 0.92, h * 0.62], fill=accent, outline=(255, 255, 255), width=max(2, w // 60))
    elif deco == 'stripes':
        for i in range(0, w, w // 6):
            d.rectangle([i, 0, i + w // 12, h], fill=accent)
    elif deco == 'leaf':
        d.pieslice([w * 0.1, h * 0.45, w * 0.9, h * 1.15], 200, 340, fill=accent)
    elif deco == 'grain':
        r = np.random.default_rng(len(brand))
        for _ in range(70):
            x, y = r.uniform(0.1, 0.9) * w, r.uniform(0.5, 0.9) * h
            d.ellipse([x, y, x + w * 0.05, y + w * 0.035], fill=accent)
    def fit(s2, path, size, maxw):
        while size > 10 and d.textlength(s2, font=font(path, size)) + size * 0.3 > maxw:
            size -= 2
        return font(path, size), size
    f, size = fit(brand, brand_font, int(h * 0.17), w * (0.7 if deco == 'oval' else 0.9))
    text(d, (w / 2, h * (0.41 if deco == 'oval' else 0.22)), brand, f, ink, stroke=max(1, size // 14), stroke_fill=(40, 30, 20))
    f, size = fit(kind, FB, int(h * 0.075), w * 0.92)
    text(d, (w / 2, h * (0.72 if deco != 'band' else 0.67)), kind, f, (255, 255, 255), stroke=2, stroke_fill=(40, 30, 20))
    f, size = fit(weight, FB, int(h * 0.055), w * 0.92)
    text(d, (w / 2, h * 0.92), weight, f, (255, 255, 255), stroke=2, stroke_fill=(40, 30, 20))
    return img


def plain(w, h, colour, noise_amt=6):
    a = np.full((h, w, 3), colour, dtype=np.float64) + (np.random.default_rng(w + h).random((h, w, 1)) - 0.5) * noise_amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def goods():
    # name: (front art, side colour); every product takes a 384 x 512 front and a 128 x 512 side strip
    items = [
        ('sugar', label(384, 512, (236, 236, 228), (214, 216, 220), 'САХАР', 'песок белый', '1 кг   ГОСТ 21-94', (60, 110, 190), 'band', FB, (40, 70, 150)), (226, 226, 220)),
        ('grechka', label(384, 512, (190, 140, 70), (120, 78, 36), 'ГРЕЧКА', 'ядрица · высший сорт', '900 г', (236, 200, 120), 'grain'), (150, 100, 46)),
        ('makarony', label(384, 512, (246, 210, 70), (226, 150, 30), 'РОЖКИ', 'макаронные изделия', '450 г', (190, 40, 30), 'band'), (236, 180, 50)),
        ('chips', label(384, 512, (220, 40, 34), (150, 16, 20), 'ХРУСТ', 'чипсы со сметаной', '85 г', (250, 210, 60), 'sun'), (180, 26, 26)),
        ('cookies', label(384, 512, (120, 70, 34), (70, 38, 18), 'К ЧАЮ', 'печенье сахарное', '250 г', (240, 200, 120), 'oval', FB), (96, 54, 26)),
        ('tea', label(384, 512, (30, 110, 60), (14, 70, 40), 'БОДРЫЙ', 'чай чёрный байховый', '100 г · 25 пак.', (240, 190, 60), 'oval', FB, (40, 30, 10)), (20, 90, 50)),
        ('choco', label(384, 512, (90, 40, 110), (50, 20, 70), 'СЛАСТЁНА', 'шоколад молочный', '100 г', (240, 200, 80), 'stripes'), (70, 30, 90)),
        ('juice', label(384, 512, (250, 150, 30), (230, 90, 20), 'САДЫ', 'сок яблочный', '1 л', (120, 190, 50), 'leaf'), (240, 120, 26)),
        ('kefir', label(384, 512, (240, 244, 248), (200, 220, 236), 'КЕФИР', '2,5 %  · Молзавод № 3', '1 л', (40, 140, 90), 'band', FB, (20, 90, 60)), (226, 236, 244)),
        ('pelmeni', label(384, 512, (40, 90, 170), (20, 50, 110), 'СИБИРСКИЕ', 'пельмени', '900 г', (240, 240, 240), 'oval', FB, (20, 40, 100)), (30, 70, 140)),
        ('icecream', label(384, 512, (250, 250, 240), (236, 220, 180), 'ПЛОМБИР', 'мороженое', '48 коп. — как раньше', (80, 150, 220), 'sun', FB, (30, 80, 160)), (236, 230, 210)),
        ('soda', label(384, 512, (40, 160, 70), (16, 100, 40), 'ДЮШЕС', 'лимонад', '1,5 л', (250, 220, 60), 'oval', FB, (20, 70, 30)), (30, 130, 56)),
    ]
    for i, (name, front, side) in enumerate(items):
        x, y = (i % 4) * 512, (i // 4) * 512
        cell(name, x, y, 384, 512, front)
        cell(name + '_side', x + 384, y, 128, 512, plain(128, 512, side))
    # ---- row 4 (y 1536..2047): fixtures
    # price rails: a strip of yellow and white tags, 1024 x 64 (two variants)
    for k in range(2):
        img = Image.new('RGB', (1024, 64), (200, 30, 30) if k == 0 else (236, 236, 232))
        d = ImageDraw.Draw(img)
        r = np.random.default_rng(70 + k)
        x = 8
        while x < 1000:
            wtag = int(r.integers(70, 96))
            promo = r.random() < 0.3
            d.rectangle([x, 6, x + wtag, 58], fill=(252, 220, 30) if promo else (250, 250, 246), outline=(60, 60, 60))
            price = '%d.%02d' % (r.integers(7, 89), r.choice([0, 50, 90, 99]))
            text(d, (x + wtag / 2, 36), price, font(FB, 28), (200, 20, 20) if promo else (20, 20, 20))
            text(d, (x + wtag / 2, 13), 'АКЦИЯ' if promo else 'цена за шт.', font(FR, 10), (20, 20, 20))
            x += wtag + int(r.integers(10, 40))
        cell('rail%d' % k, 0, 1536 + k * 64, 1024, 64, img)
    # the front of a freezer chest: white enamel, a blue band with frost letters
    img = gradient(1024, 256, (240, 242, 244), (214, 218, 222))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 60, 1024, 150], fill=(30, 90, 170))
    text(d, (512, 104), 'МОРОЖЕНОЕ  ·  ПЕЛЬМЕНИ  ·  ЗАМОРОЗКА', font(FB, 44), (255, 255, 255))
    d.rectangle([0, 236, 1024, 256], fill=(60, 62, 66))
    cell('freezer', 0, 1664, 1024, 256, img)
    # what lies under the glass: packs seen from above
    img = Image.new('RGB', (512, 256), (30, 34, 40))
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(81)
    for i in range(40):
        x, y = r.integers(0, 440), r.integers(0, 200)
        c = [(40, 90, 170), (250, 250, 240), (220, 40, 34), (240, 200, 80)][int(r.integers(0, 4))]
        d.rounded_rectangle([x, y, x + 86, y + 60], 6, fill=c, outline=(20, 20, 20))
        text(d, (x + 43, y + 30), ['ПЕЛЬМЕНИ', 'ПЛОМБИР', 'ВАРЕНИКИ', 'ЭСКИМО'][int(r.integers(0, 4))], font(FB, 13), (255, 255, 255) if c[0] < 200 else (30, 60, 140))
    frost = Image.fromarray((np.random.default_rng(82).random((256, 512)) * 60).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
    img = Image.blend(img, Image.merge('RGB', [frost] * 3), 0.25)
    cell('frozen', 1024, 1536, 512, 256, img)
    # storage lockers: 4 x 4 doors with numbers
    img = Image.new('RGB', (512, 512), (120, 130, 138))
    d = ImageDraw.Draw(img)
    for j in range(4):
        for i in range(4):
            x, y = i * 128, j * 128
            d.rectangle([x + 5, y + 5, x + 123, y + 123], fill=(150, 160, 170), outline=(70, 76, 82), width=3)
            d.rectangle([x + 90, y + 54, x + 110, y + 76], fill=(40, 40, 44))
            d.ellipse([x + 96, y + 60, x + 104, y + 68], fill=(200, 190, 120) if (i + j) % 3 else (30, 30, 30))
            text(d, (x + 40, y + 34), str(j * 4 + i + 1), font(FB, 30), (30, 34, 40))
    cell('lockers', 1536, 1536, 512, 512, img)
    # a payment terminal: a screen, a keypad, a slot
    img = gradient(256, 512, (40, 90, 160), (20, 50, 100))
    d = ImageDraw.Draw(img)
    d.rectangle([28, 40, 228, 200], fill=(170, 220, 250), outline=(10, 10, 10), width=4)
    text(d, (128, 84), 'ОПЛАТА', font(FB, 30), (20, 60, 130))
    text(d, (128, 126), 'мобильной связи', font(FB, 20), (20, 60, 130))
    text(d, (128, 166), 'комиссия 5 %', font(FR, 16), (60, 60, 60))
    for j in range(4):
        for i in range(3):
            d.rounded_rectangle([62 + i * 46, 232 + j * 44, 100 + i * 46, 268 + j * 44], 5, fill=(220, 220, 224), outline=(30, 30, 30))
            text(d, (81 + i * 46, 250 + j * 44), '123456789*0#'[j * 3 + i], font(FB, 20), (20, 20, 20))
    d.rectangle([70, 430, 186, 446], fill=(10, 10, 10))
    text(d, (128, 476), 'купюры', font(FR, 16), (220, 220, 220))
    cell('terminal', 1024, 1792, 256, 256, img)
    # promo signs: yellow, the way they shout
    for k, (a, b, c) in enumerate((('АКЦИЯ!', '19.90', 'лимонад «Дюшес» 1,5 л'), ('ЖЁЛТЫЙ ЦЕННИК', '−30 %', 'только до воскресенья'))):
        img = Image.new('RGB', (256, 256), (252, 220, 30))
        d = ImageDraw.Draw(img)
        d.rectangle([4, 4, 251, 251], outline=(200, 20, 20), width=6)
        text(d, (128, 46), a, font(FB, 34 if len(a) < 8 else 24), (200, 20, 20))
        text(d, (128, 132), b, font(FI, 86), (20, 20, 20))
        text(d, (128, 216), c, font(FB, 16), (20, 20, 20))
        cell('promo%d' % k, 1280, 1792 + 0 if k == 0 else 1792, 128, 256, img) if False else None
        ATLAS.paste(img.resize((128, 128), Image.LANCZOS), (1280 + k * 128, 1792))
        CELLS['promo%d' % k] = [(1280 + k * 128) / 2048.0, 1792 / 2048.0, (1408 + k * 128) / 2048.0, 1920 / 2048.0]
    # plain swatches: enamel white, dark plinth, cardboard, pallet wood
    for k, (name, colour) in enumerate((('white', (232, 234, 236)), ('dark', (52, 54, 58)), ('card', (170, 130, 84)), ('wood', (150, 112, 70)))):
        ATLAS.paste(plain(64, 64, colour, 10), (1280 + k * 64, 1920))
        CELLS[name] = [(1280 + k * 64 + 6) / 2048.0, 1926 / 2048.0, (1280 + k * 64 + 58) / 2048.0, 1978 / 2048.0]
    ATLAS.save(OUT + '/T_S37B_ShopAtlas.png')
    json.dump(CELLS, open(OUT + '/atlas.json', 'w'), indent=1)


surfaces()
goods()
print('textures:', sorted(os.listdir(OUT)))
