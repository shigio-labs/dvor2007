#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dvor 2007 kit v2 - procedural textures for the FREE-only build (Pillow >= 10).
 1) Panel-house facade tiles, one tile = one wall panel (bay x floor), for the procedural
    panel builder (Content/Python/dvor/panel_blocks.py). Series: 1-515/9, P-44, 1-464.
    RGBA: A = window mask (lit-window emissive, used only by "lit" material instances).
 2) Grocery packaging / labels for the «Шестёрочка» shelves (Content/Python/dvor/grocery.py),
    price-tag strips. ALL brands are FICTIONAL (no real trademarks), prices ~ autumn 2007.
Usage: python gen_free_textures.py [--out ../SourceArt/Textures] [--preview ../previews] [--only panels|grocery]
"""
import argparse, os, sys, zlib
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_textures import F, rng, grime, streaks, text_center, fit_font, save   # noqa: E402

# ============================================================== 1. panel tiles
PW, PH = 640, 512          # 3.6 m x 2.8 m panel  (approx. aspect)
SERIES = {
    # name: base tone, seam colour, cladding ('plain' | 'tile' | 'pebble'), accent for P-44 corner/loggia tiles
    "515": dict(tone=(186, 180, 168), seam=(70, 66, 60), clad="pebble", accent=None, seed=5150),
    "P44": dict(tone=(214, 212, 206), seam=(120, 118, 112), clad="tile", accent=(132, 68, 52), seed=4400),
    "464": dict(tone=(168, 170, 166), seam=(46, 46, 46), clad="tile_small", accent=(120, 140, 160), seed=4640),
}
CURTAINS = [(170, 140, 110), (150, 90, 80), (200, 190, 170), (120, 130, 90), (90, 100, 140), (210, 200, 150), (160, 60, 60)]
GLASS_DARK = [(52, 60, 66), (60, 66, 72), (44, 50, 56), (70, 74, 76)]

def _panel_base(sp, seed):
    r = rng(seed)
    img = Image.new("RGB", (PW, PH), sp["tone"]); d = ImageDraw.Draw(img)
    c = r.randint(-8, 8)
    d.rectangle([0, 0, PW, PH], fill=tuple(max(0, min(255, t + c)) for t in sp["tone"]))
    if sp["clad"] in ("tile", "tile_small"):
        s = 16 if sp["clad"] == "tile" else 11
        for y in range(0, PH, s):
            for x in range(0, PW, s):
                k = r.randint(-9, 9)
                if r.random() < 0.012:
                    k -= 40                     # missing / dirty tile
                d.rectangle([x + 1, y + 1, x + s - 2, y + s - 2], fill=tuple(max(0, min(255, t + c + k)) for t in sp["tone"]))
                d.line([(x, y), (x + s, y)], fill=tuple(max(0, t - 38) for t in sp["tone"]), width=1)
                d.line([(x, y), (x, y + s)], fill=tuple(max(0, t - 38) for t in sp["tone"]), width=1)
    elif sp["clad"] == "pebble":
        for _ in range(9000):
            x, y = r.randint(0, PW), r.randint(0, PH); k = r.randint(-30, 22)
            d.point((x, y), fill=tuple(max(0, min(255, t + k)) for t in sp["tone"]))
    img = grime(img, seed + 3, 0.22, 20, (90, 84, 74))
    return img

def _seams(d, sp, sealed_random):
    # horizontal + vertical joints with sealant (dark mastic, often re-sealed = darker blotches)
    col = sp["seam"]
    d.rectangle([0, 0, PW, 7], fill=col); d.rectangle([0, 0, 7, PH], fill=col)
    d.rectangle([0, PH - 3, PW, PH], fill=col); d.rectangle([PW - 3, 0, PW, PH], fill=col)
    if sealed_random:
        d.rectangle([0, 0, PW, 12], fill=tuple(max(0, c - 25) for c in col))

def _window(d, md, r, box, frame="wood", lit_level=None, sashes=2, curtain=True):
    x0, y0, x1, y1 = box
    glass = r.choice(GLASS_DARK)
    d.rectangle(box, fill=glass)
    # interior depth hint: lighter ceiling band + darker floor
    d.rectangle([x0, y0, x1, y0 + (y1 - y0) * 0.18], fill=tuple(min(255, g + 18) for g in glass))
    mask_v = r.randint(150, 255)
    md.rectangle(box, fill=mask_v)
    if curtain:
        cc = r.choice(CURTAINS); style = r.random()
        w = x1 - x0
        if style < 0.45:                        # two side curtains
            d.rectangle([x0, y0, x0 + w * r.uniform(0.12, 0.3), y1], fill=cc)
            d.rectangle([x1 - w * r.uniform(0.12, 0.3), y0, x1, y1], fill=cc)
        elif style < 0.75:                      # tulle over all (white translucent)
            tl = Image.new("RGBA", (int(x1 - x0), int(y1 - y0)), (225, 225, 215, 120))
            d._image.paste(tl, (int(x0), int(y0)), tl)
        elif style < 0.85:                      # foil / newspaper (2007)
            d.rectangle([x0 + w * 0.5, y0, x1, y1], fill=(190, 192, 196) if r.random() < 0.5 else (200, 196, 180))
            md.rectangle([x0 + w * 0.5, y0, x1, y1], fill=40)
        # else bare window
        # mask is dimmer behind fabric
    fcol = {"wood": (226, 224, 214), "wood_old": (198, 192, 176), "pvc": (244, 244, 242), "brown": (96, 64, 44)}[frame]
    fw = 9 if frame != "pvc" else 11
    d.rectangle(box, outline=fcol, width=fw)
    xs = [x0 + (x1 - x0) * k / sashes for k in range(1, sashes)]
    for xx in xs:
        d.line([(xx, y0), (xx, y1)], fill=fcol, width=fw - 2)
    if frame != "pvc":                          # fortochka (vent pane) top-left
        d.line([(x0, y0 + (y1 - y0) * 0.32), (xs[0] if xs else x1, y0 + (y1 - y0) * 0.32)], fill=fcol, width=fw - 3)
    # sill (otliv) + rust/dirt streak below
    d.rectangle([x0 - 6, y1, x1 + 6, y1 + 10], fill=(150, 150, 150) if r.random() < 0.7 else (200, 200, 200))

def panel_tile(series, variant, idx):
    sp = SERIES[series]; seed = sp["seed"] + zlib.crc32(("%s_%d" % (variant, idx)).encode()) % 997
    r = rng(seed)
    img = _panel_base(sp, seed)
    mask = Image.new("L", (PW, PH), 0)
    d = ImageDraw.Draw(img); md = ImageDraw.Draw(mask)
    _seams(d, sp, r.random() < 0.3)
    frame = r.choices(["wood", "wood_old", "pvc", "brown"], [0.42, 0.25, 0.28, 0.05])[0]   # 2007: ~1/4 already PVC
    if variant == "W1":                         # one 2-sash window (room)
        _window(d, md, r, (PW * 0.30, PH * 0.20, PW * 0.70, PH * 0.70), frame, sashes=2)
    elif variant == "W2":                       # wide 3-sash window
        _window(d, md, r, (PW * 0.18, PH * 0.20, PW * 0.82, PH * 0.70), frame, sashes=3)
    elif variant == "BD":                       # balcony door (left) + window (right)
        _window(d, md, r, (PW * 0.14, PH * 0.12, PW * 0.36, PH * 0.98), frame, sashes=1, curtain=r.random() < 0.6)
        _window(d, md, r, (PW * 0.40, PH * 0.20, PW * 0.84, PH * 0.70), frame, sashes=2)
    elif variant == "ST":                       # stairwell: narrow window offset half a floor
        _window(d, md, r, (PW * 0.36, PH * 0.48, PW * 0.64, PH * 0.92), "wood_old", sashes=2, curtain=False)
        mask = mask.point(lambda v: int(v * 0.5))      # weak bulb in the stairwell
        md = ImageDraw.Draw(mask)
    elif variant == "BL":                       # blank end-wall panel (maybe painted number / patch)
        if r.random() < 0.4:
            d.rectangle([PW * r.uniform(0.1, 0.5), PH * r.uniform(0.1, 0.5), PW * r.uniform(0.6, 0.9), PH * r.uniform(0.6, 0.9)],
                        fill=tuple(max(0, t - 18) for t in sp["tone"]))
    elif variant == "PL":                       # plinth / basement panel with vent
        d.rectangle([0, 0, PW, PH], fill=tuple(max(0, t - 55) for t in sp["tone"]))
        d.rectangle([PW * 0.42, PH * 0.55, PW * 0.58, PH * 0.75], fill=(30, 30, 30))
        for k in range(5):
            y = PH * (0.57 + k * 0.035); d.line([(PW * 0.42, y), (PW * 0.58, y)], fill=(90, 80, 70), width=3)
    if sp["accent"] is not None and variant in ("BD", "W2") and r.random() < 0.5:
        d.rectangle([0, PH * 0.78, PW, PH * 0.82], fill=sp["accent"])            # tiled colour band (P-44 / 1-464)
    img = streaks(img, seed + 5, 26, 38, (70, 64, 56))
    out = img.convert("RGBA"); out.putalpha(mask.filter(ImageFilter.GaussianBlur(1.5)))
    return out

PANEL_VARIANTS = {"W1": 4, "W2": 3, "BD": 3, "ST": 1, "BL": 2, "PL": 1}

def panel_jobs():
    jobs = []
    for s in SERIES:
        for v, n in PANEL_VARIANTS.items():
            for i in range(n):
                jobs.append(("T_Panel_%s_%s_%d" % (s, v, i), lambda s=s, v=v, i=i: panel_tile(s, v, i)))
    return jobs

# ============================================================== 2. grocery (fictional brands, 2007)
WHITE, RED, BLUE, GREEN, YEL, BRN, BLK = (245, 245, 240), (196, 34, 30), (28, 70, 150), (40, 120, 60), (240, 200, 40), (110, 70, 40), (25, 25, 25)

def _label(W, H, bg, title, sub="", fg=WHITE, band=None, seed=0, kind="display"):
    r = rng(seed)
    img = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(img)
    if band:
        d.rectangle([0, H * 0.62, W, H * 0.8], fill=band)
    f = fit_font(d, kind, title, W * 0.86, H * 0.3, 200)
    text_center(d, (0, H * 0.18, W, H * 0.55), title, f, fg)
    if sub:
        f2 = fit_font(d, "sans_bold", sub, W * 0.8, H * 0.12, 80)
        text_center(d, (0, H * 0.62, W, H * 0.8), sub, f2, fg if not band else WHITE)
    return grime(img, seed + 9, 0.08, 30, (60, 50, 40))

def milk_carton():
    img = _label(512, 640, WHITE, "МОЛОКО", "Бурёнкино 3,2%", BLUE, band=BLUE, seed=11)
    d = ImageDraw.Draw(img)
    d.polygon([(0, 640), (120, 520), (260, 590), (400, 500), (512, 560), (512, 640)], fill=(60, 140, 70))   # meadow
    text_center(d, (0, 20, 512, 90), "1 л", F("sans_bold", 54), BLUE)
    return img
def kefir():          return _label(512, 640, (230, 240, 250), "КЕФИР", "«Утро» 2,5%", GREEN, band=GREEN, seed=12)
def ryazhenka():      return _label(512, 640, (240, 220, 190), "РЯЖЕНКА", "4% 0,5 л", BRN, band=BRN, seed=13)
def smetana():        return _label(1024, 256, WHITE, "СМЕТАНА 20%", "ГОСТ", BLUE, band=BLUE, seed=14)
def bread_bag():
    img = Image.new("RGBA", (512, 512), (240, 230, 200, 160)); d = ImageDraw.Draw(img)
    d.rectangle([60, 150, 452, 360], fill=(250, 248, 240, 255), outline=RED, width=6)
    text_center(d, (60, 160, 452, 280), "НАРЕЗНОЙ", F("display", 70), RED)
    text_center(d, (60, 280, 452, 350), "Хлебозавод №3", F("sans_bold", 34), BLK)
    return img
def borodinsky():     return _label(512, 512, (60, 40, 30), "БОРОДИНСКИЙ", "хлеб ржаной", YEL, seed=15)
def pelmeni():
    img = _label(640, 512, (30, 60, 140), "ПЕЛЬМЕНИ", "«Сибирские просторы» 1 кг", WHITE, band=RED, seed=16)
    return img
def grechka():        return _label(512, 640, (150, 90, 40), "ГРЕЧКА", "ядрица 900 г", WHITE, band=(80, 40, 20), seed=17)
def sugar():          return _label(512, 640, WHITE, "САХАР", "песок 1 кг", BLUE, band=BLUE, seed=18)
def makarony():       return _label(512, 640, (240, 200, 60), "МАКАРОНЫ", "рожки 450 г", RED, band=RED, seed=19)
def tea():            return _label(640, 512, (20, 90, 50), "ЧАЙ «ЗАРЯ»", "чёрный байховый 100 пак.", YEL, seed=20)
def coffee():         return _label(1024, 384, (60, 30, 20), "КОФЕ «ВЕЧЕР»", "растворимый 95 г", (230, 190, 120), seed=21)
def sgushenka():      return _label(1024, 384, (90, 150, 210), "МОЛОКО СГУЩЁННОЕ", "цельное с сахаром ГОСТ", WHITE, band=BLUE, seed=22)
def tushonka():       return _label(1024, 384, (200, 190, 160), "ГОВЯДИНА ТУШЁНАЯ", "высший сорт 325 г", RED, band=RED, seed=23, kind="serif_bold")
def shproty():
    img = Image.new("RGB", (512, 320), (180, 140, 50)); d = ImageDraw.Draw(img)
    d.ellipse([10, 10, 502, 310], fill=(200, 160, 60), outline=(120, 90, 30), width=6)
    text_center(d, (0, 60, 512, 200), "ШПРОТЫ", F("serif_bold", 96), (60, 30, 10))
    text_center(d, (0, 200, 512, 270), "в масле", F("sans_bold", 40), (60, 30, 10))
    return img
def beer():           return _label(512, 640, (30, 60, 30), "ПИВО", "«Светлое №1» 0,5 л", (230, 200, 120), band=(200, 160, 60), seed=24)
def lemonade():       return _label(512, 640, (230, 120, 30), "ЛИМОНАД", "«Дюшес» 1,5 л", WHITE, band=(40, 120, 200), seed=25)
def juice():          return _label(512, 640, (240, 140, 40), "СОК", "яблочный 1 л", WHITE, band=GREEN, seed=26)
def chips():          return _label(512, 640, (230, 190, 30), "ЧИПСЫ", "с беконом 80 г", RED, band=RED, seed=27)
def choco():          return _label(1024, 384, (90, 40, 30), "ШОКОЛАД", "молочный «Весна» 100 г", (240, 220, 180), seed=28, kind="serif_bold")
def cookies():        return _label(640, 384, (200, 60, 50), "ПЕЧЕНЬЕ", "«К чаю» 112 г", YEL, seed=29)
def matches():        return _label(512, 320, (40, 90, 160), "СПИЧКИ", "", WHITE, seed=30)
def cigarettes(name, bg, fg, seed):
    W, H = 384, 640
    img = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H * 0.2], fill=fg)
    text_center(d, (0, H * 0.25, W, H * 0.5), name, fit_font(d, "display", name, W * 0.85, H * 0.18, 120), fg)
    # 2007 Russian health warning (black frame on white)
    d.rectangle([20, H * 0.66, W - 20, H * 0.95], fill=WHITE, outline=BLK, width=4)
    fw = F("sans_bold", 26)
    for k, line in enumerate(["МИНЗДРАВСОЦРАЗВИТИЯ", "РОССИИ ПРЕДУПРЕЖДАЕТ:", "КУРЕНИЕ ВРЕДИТ", "ВАШЕМУ ЗДОРОВЬЮ"]):
        text_center(d, (20, H * 0.67 + k * 38, W - 20, H * 0.67 + k * 38 + 38), line, fw, BLK)
    return grime(img, seed, 0.06, 30, (40, 40, 40))
def price_tags():
    """Shelf-edge strip 2048x128: 8 yellow tags with names + prices in roubles (2007)."""
    items = [("Хлеб нарезной", "14-50"), ("Молоко 1 л", "26-90"), ("Кефир 1 л", "28-40"), ("Гречка 900 г", "31-00"),
             ("Сахар 1 кг", "24-60"), ("Пельмени 1 кг", "79-90"), ("Тушёнка 325 г", "42-00"), ("Сигареты", "19-00")]
    img = Image.new("RGB", (2048, 128), (70, 70, 70)); d = ImageDraw.Draw(img)
    for i, (n, p) in enumerate(items):
        x = i * 256
        d.rectangle([x + 6, 8, x + 250, 120], fill=(250, 230, 70), outline=(40, 40, 40), width=2)
        text_center(d, (x + 10, 12, x + 246, 50), n, F("sans_bold", 26), BLK)
        text_center(d, (x + 10, 50, x + 246, 118), p + " р.", F("cond_black", 58), (180, 20, 20))
    return img
def shop_wall_sign():
    img = Image.new("RGB", (2048, 384), (30, 110, 60)); d = ImageDraw.Draw(img)
    for i, t in enumerate(["ХЛЕБ", "МОЛОЧНЫЕ ПРОДУКТЫ", "БАКАЛЕЯ", "КОНСЕРВЫ"]):
        text_center(d, (i * 512, 0, i * 512 + 512, 384), t, fit_font(d, "cond_black", t, 470, 150, 160), WHITE)
    return img

def grocery_jobs():
    j = [("T_Groc_Milk", milk_carton), ("T_Groc_Kefir", kefir), ("T_Groc_Ryazhenka", ryazhenka), ("T_Groc_Smetana", smetana),
         ("T_Groc_BreadBag", bread_bag), ("T_Groc_Borodinsky", borodinsky), ("T_Groc_Pelmeni", pelmeni), ("T_Groc_Grechka", grechka),
         ("T_Groc_Sugar", sugar), ("T_Groc_Makarony", makarony), ("T_Groc_Tea", tea), ("T_Groc_Coffee", coffee),
         ("T_Groc_Sgushenka", sgushenka), ("T_Groc_Tushonka", tushonka), ("T_Groc_Shproty", shproty), ("T_Groc_Beer", beer),
         ("T_Groc_Lemonade", lemonade), ("T_Groc_Juice", juice), ("T_Groc_Chips", chips), ("T_Groc_Choco", choco),
         ("T_Groc_Cookies", cookies), ("T_Groc_Matches", matches),
         ("T_Groc_Cig_Perekur", lambda: cigarettes("ПЕРЕКУР", (200, 30, 30), WHITE, 31)),
         ("T_Groc_Cig_Sever", lambda: cigarettes("СЕВЕРОК", (30, 60, 140), WHITE, 32)),
         ("T_Groc_Cig_Zolotoy", lambda: cigarettes("ЗОЛОТОЙ ЛИСТ", (20, 20, 20), (220, 180, 80), 33)),
         ("T_Groc_Cig_Lite", lambda: cigarettes("ЛАЙТ", (240, 240, 240), (40, 90, 170), 34)),
         ("T_Shop_PriceTags", price_tags), ("T_Shop_WallSigns", shop_wall_sign)]
    return j

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "..", "SourceArt", "Textures"))
    ap.add_argument("--preview", default=os.path.join(HERE, "..", "previews"))
    ap.add_argument("--only", default="", choices=["", "panels", "grocery"])
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    jobs = ([] if a.only == "grocery" else panel_jobs()) + ([] if a.only == "panels" else grocery_jobs())
    rep = []
    for name, fn in jobs:
        img = fn(); save(img, out, name, rep); print("ok %-28s %s %s" % (name, img.size, img.mode))
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for tag, pref in (("panels", "T_Panel_"), ("grocery", ("T_Groc_", "T_Shop_"))):
            names = [n for n, _, _ in rep if n.startswith(pref)]
            if not names:
                continue
            cols = 8 if tag == "panels" else 7; cw, ch = 260, 230
            rows = (len(names) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * cw, rows * ch), (24, 24, 26))
            for i, n in enumerate(names):
                im = Image.open(os.path.join(out, n + ".png")).convert("RGB"); im.thumbnail((cw - 10, ch - 30))
                sheet.paste(im, ((i % cols) * cw + 5, (i // cols) * ch + 4))
                ImageDraw.Draw(sheet).text(((i % cols) * cw + 5, (i // cols) * ch + ch - 22), n.replace("T_", ""), fill=(220, 220, 220), font=F("sans", 14))
            p = os.path.join(a.preview, "free_%s_contact_sheet.jpg" % tag); sheet.save(p, quality=86); print("preview:", p)

if __name__ == "__main__":
    main()
