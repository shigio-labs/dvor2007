#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dvor 2007 - procedural texture generator (Pillow >= 10).
Generates ORIGINAL sign / prop / surface textures used by the Unreal scene scripts.
All text, logos and pictures here are fictional (no real brands / people).

Usage:  python gen_textures.py [--out ../SourceArt/Textures] [--fonts DIR] [--preview]
On Windows (adm) any Python 3.10+ with Pillow works; fonts: put PTSans-Bold.ttf etc.
into Tools/fonts (they are bundled in the kit, SIL OFL) - falls back to system fonts.
"""
import argparse, calendar, datetime, math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.path.join(HERE, "fonts"),
             "/usr/share/fonts/truetype/sand-box/google",
             "/usr/share/fonts/truetype", "C:/Windows/Fonts"]
FONT_FILES = {
    "sans_bold": ["PTSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "sans": ["PTSans-Regular.ttf", "DejaVuSans.ttf", "arial.ttf"],
    "cond_black": ["FiraSansExtraCondensed-Black.ttf", "FiraSansExtraCondensed-Bold.ttf", "DejaVuSansCondensed-Bold.ttf", "arialbd.ttf"],
    "cond_bold": ["FiraSansExtraCondensed-Bold.ttf", "FiraSansExtraCondensed-SemiBold.ttf", "DejaVuSansCondensed-Bold.ttf", "arialbd.ttf"],
    "display": ["RussoOne-Regular.ttf", "PTSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "hand": ["Neucha-Regular.ttf", "PTSans-Regular.ttf", "DejaVuSans.ttf"],
    "serif_bold": ["PTSerif-Bold.ttf", "DejaVuSerif-Bold.ttf", "timesbd.ttf"],
}
_font_cache = {}

def find_font_file(name):
    for d in FONT_DIRS:
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            if name in files:
                return os.path.join(root, name)
    return None

def F(kind, size):
    key = (kind, size)
    if key in _font_cache:
        return _font_cache[key]
    for fn in FONT_FILES[kind]:
        p = find_font_file(fn)
        if p:
            f = ImageFont.truetype(p, size)
            _font_cache[key] = f
            return f
    raise RuntimeError("No font for %s - put a Cyrillic TTF into Tools/fonts" % kind)

def rng(seed):
    return random.Random(seed)

# ---------------------------------------------------------------- helpers
def noise_layer(w, h, scale, seed, blur=None):
    r = rng(seed)
    sw, sh = max(2, w // scale), max(2, h // scale)
    small = Image.new("L", (sw, sh))
    small.putdata([r.randint(0, 255) for _ in range(sw * sh)])
    img = small.resize((w, h), Image.BICUBIC)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return img

def grime(img, seed, strength=0.25, scale=24, dark=(40, 35, 30)):
    """multiply-ish dirt overlay."""
    w, h = img.size
    n = ImageChops.multiply(noise_layer(w, h, scale, seed), noise_layer(w, h, max(2, scale // 4), seed + 1))
    n = ImageOps.autocontrast(n)
    mask = n.point(lambda v: int(max(0, 255 - v) * strength))
    dirt = Image.new("RGB", (w, h), dark)
    out = img.convert("RGB").copy()
    out.paste(dirt, (0, 0), mask)
    return out

def streaks(img, seed, n=60, alpha=40, color=(50, 45, 40)):
    """vertical rain streaks / water stains from top."""
    w, h = img.size
    r = rng(seed)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x = r.randint(0, w)
        ln = r.randint(h // 8, h // 2)
        y0 = r.randint(0, h // 5)
        d.line([(x, y0), (x + r.randint(-3, 3), y0 + ln)], fill=color + (r.randint(alpha // 3, alpha),), width=r.randint(1, max(2, w // 300)))
    lay = lay.filter(ImageFilter.GaussianBlur(max(1, w // 700)))
    out = img.convert("RGBA")
    out.alpha_composite(lay)
    return out.convert("RGB")

def text_center(d, box, txt, font, fill, spacing=0):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((x0 + (x1 - x0 - tw) / 2 - bb[0], y0 + (y1 - y0 - th) / 2 - bb[1]), txt, font=font, fill=fill)

def fit_font(d, kind, txt, max_w, max_h, start=400):
    s = start
    while s > 8:
        f = F(kind, s)
        bb = d.textbbox((0, 0), txt, font=f)
        if bb[2] - bb[0] <= max_w and bb[3] - bb[1] <= max_h:
            return f
        s = int(s * 0.94)
    return F(kind, 8)

def save(img, out, name, report):
    p = os.path.join(out, name + ".png")
    img.save(p, optimize=True)
    report.append((name, img.size, img.mode))
    return p

# ---------------------------------------------------------------- signs
def sign_shesterochka(W=4096, H=1024):
    img = Image.new("RGB", (W, H), (122, 22, 20))
    d = ImageDraw.Draw(img)
    # metal frame
    d.rectangle([0, 0, W - 1, H - 1], outline=(70, 70, 72), width=36)
    d.rectangle([40, 40, W - 41, H - 41], outline=(160, 40, 34), width=10)
    f = fit_font(d, "sans_bold", "Шестёрочка", int(W * 0.84), int(H * 0.52))
    text_center(d, (0, int(H * 0.06), W, int(H * 0.68)), "Шестёрочка", f, (236, 222, 196))
    f2 = fit_font(d, "sans", "сеть магазинов «Шестёрочка»", int(W * 0.5), int(H * 0.13))
    text_center(d, (0, int(H * 0.68), W, int(H * 0.88)), "сеть магазинов «Шестёрочка»", f2, (230, 214, 188))
    img = grime(img, 11, 0.35, 32)
    img = streaks(img, 12, 140, 55)
    return img

def poster_hleb(W=1024, H=1280):
    img = Image.new("RGB", (W, H), (226, 214, 186))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(120, 40, 30), width=22)
    lines = ["ХЛЕБ", "МОЛОКО", "БАКАЛЕЯ"]
    f = fit_font(d, "sans_bold", "БАКАЛЕЯ", int(W * 0.82), int(H * 0.22))
    for i, t in enumerate(lines):
        text_center(d, (0, int(H * (0.08 + i * 0.29)), W, int(H * (0.08 + i * 0.29 + 0.26))), t, f, (150, 30, 24))
    img = grime(img, 21, 0.3, 20)
    return streaks(img, 22, 40, 45)

def poster_akciya(W=1024, H=1536):
    img = Image.new("RGB", (W, H), (232, 226, 210))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, int(H * 0.2)], fill=(176, 26, 22))
    f = fit_font(d, "sans_bold", "АКЦИЯ!", int(W * 0.86), int(H * 0.15))
    text_center(d, (0, 0, W, int(H * 0.2)), "АКЦИЯ!", f, (245, 236, 220))
    fb = fit_font(d, "sans_bold", "САХАР", int(W * 0.7), int(H * 0.14))
    fp = fit_font(d, "hand", "25-90", int(W * 0.7), int(H * 0.15))
    rows = [("САХАР", "25-90"), ("МАСЛО", "39-90")]
    for i, (a, b) in enumerate(rows):
        y = H * (0.24 + i * 0.38)
        text_center(d, (0, int(y), W, int(y + H * 0.16)), a, fb, (30, 30, 34))
        text_center(d, (0, int(y + H * 0.16), W, int(y + H * 0.34)), b, fp, (170, 24, 20))
    d.rectangle([0, 0, W - 1, H - 1], outline=(90, 90, 90), width=14)
    img = grime(img, 31, 0.28, 18)
    return streaks(img, 32, 30, 40)

def sign_schedule(W=1024, H=768):
    img = Image.new("RGB", (W, H), (28, 70, 150))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, W - 19, H - 19], radius=40, outline=(235, 238, 245), width=16)
    big = F("sans_bold", int(H * 0.40)); sup = F("sans_bold", int(H * 0.19))
    # 8^00 – 22^00
    x = int(W * 0.08); y = int(H * 0.08); white = (240, 242, 248)
    def draw_time(x, h, m):
        d.text((x, y), h, font=big, fill=white)
        bw = d.textbbox((0, 0), h, font=big)[2]
        d.text((x + bw + 6, y + 8), m, font=sup, fill=white)
        d.line([(x + bw + 6, y + int(H * 0.22)), (x + bw + 6 + d.textbbox((0, 0), m, font=sup)[2], y + int(H * 0.22))], fill=white, width=8)
        return x + bw + 6 + d.textbbox((0, 0), m, font=sup)[2]
    x = draw_time(x, "8", "00")
    d.text((x + 20, y), "–", font=big, fill=white)
    x = x + 20 + d.textbbox((0, 0), "–", font=big)[2] + 20
    draw_time(x, "22", "00")
    f2 = fit_font(d, "sans", "без выходных", int(W * 0.8), int(H * 0.22))
    text_center(d, (0, int(H * 0.62), W, int(H * 0.9)), "без выходных", f2, white)
    return grime(img, 41, 0.25, 16)

def sign_street(W=2048, H=512, txt="ул. Космонавтов"):
    img = Image.new("RGB", (W, H), (22, 62, 140))
    d = ImageDraw.Draw(img)
    d.rectangle([14, 14, W - 15, H - 15], outline=(236, 240, 246), width=18)
    f = fit_font(d, "sans_bold", txt, int(W * 0.88), int(H * 0.6))
    text_center(d, (0, 0, W, H), txt, f, (240, 244, 250))
    img = grime(img, 51, 0.3, 14)
    return streaks(img, 52, 25, 40)

def bus_pictogram(d, box, color):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rounded_rectangle([x0, y0 + h * 0.15, x1, y0 + h * 0.8], radius=int(h * 0.12), fill=color)
    for i in range(4):
        wx = x0 + w * (0.08 + i * 0.22)
        d.rectangle([wx, y0 + h * 0.25, wx + w * 0.16, y0 + h * 0.48], fill=(255, 255, 255))
    for cx in (x0 + w * 0.22, x0 + w * 0.78):
        d.ellipse([cx - h * 0.14, y0 + h * 0.66, cx + h * 0.14, y0 + h * 0.94], fill=color, outline=(255, 255, 255), width=int(h * 0.04))

def sign_busstop(W=1024, H=1536):
    img = Image.new("RGB", (W, H), (24, 72, 160))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, W - 13, H - 13], outline=(240, 240, 245), width=14)
    f = fit_font(d, "sans_bold", "ОСТАНОВКА", int(W * 0.84), int(H * 0.11))
    text_center(d, (0, int(H * 0.05), W, int(H * 0.17)), "АВТОБУСНАЯ", f, (245, 245, 250))
    text_center(d, (0, int(H * 0.17), W, int(H * 0.29)), "ОСТАНОВКА", f, (245, 245, 250))
    d.rectangle([int(W * 0.1), int(H * 0.34), int(W * 0.9), int(H * 0.92)], fill=(246, 246, 246))
    bus_pictogram(d, (int(W * 0.17), int(H * 0.48), int(W * 0.83), int(H * 0.78)), (20, 20, 24))
    return grime(img, 61, 0.25, 14)

def sign_pamyatka(W=1536, H=1024):
    img = Image.new("RGB", (W, H), (214, 226, 234))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(40, 60, 90), width=20)
    f = fit_font(d, "sans_bold", "ПАМЯТКА", int(W * 0.6), int(H * 0.2))
    text_center(d, (0, int(H * 0.05), W, int(H * 0.27)), "ПАМЯТКА", f, (26, 70, 140))
    text_center(d, (0, int(H * 0.27), W, int(H * 0.49)), "ПАССАЖИРА", f, (26, 70, 140))
    r = rng(71); fs = F("sans", int(H * 0.035))
    rules = ["1. Ожидайте автобус на посадочной площадке.", "2. Не выходите на проезжую часть.",
             "3. Оплачивайте проезд при входе.", "4. Уступайте места пожилым и пассажирам с детьми.",
             "5. Не отвлекайте водителя во время движения."]
    for i, t in enumerate(rules):
        d.text((int(W * 0.06), int(H * (0.55 + i * 0.075))), t, font=fs, fill=(40, 46, 56))
    # pictogram: walking people (abstract)
    px, py = int(W * 0.8), int(H * 0.62)
    for k in range(2):
        cx = px + k * 90
        d.ellipse([cx - 18, py - 80, cx + 18, py - 44], fill=(26, 40, 70))
        d.line([(cx, py - 44), (cx, py + 20)], fill=(26, 40, 70), width=18)
        d.line([(cx, py + 20), (cx - 30, py + 90)], fill=(26, 40, 70), width=16)
        d.line([(cx, py + 20), (cx + 30, py + 90)], fill=(26, 40, 70), width=16)
        d.line([(cx, py - 30), (cx + 40, py + 10)], fill=(26, 40, 70), width=14)
    img = grime(img, 72, 0.32, 18)
    return streaks(img, 73, 60, 50)

def sign_raspisanie(W=1024, H=1280):
    img = Image.new("RGB", (W, H), (230, 230, 226))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(60, 60, 64), width=18)
    f = fit_font(d, "sans_bold", "РАСПИСАНИЕ", int(W * 0.84), int(H * 0.1))
    text_center(d, (0, int(H * 0.04), W, int(H * 0.15)), "РАСПИСАНИЕ", f, (30, 30, 34))
    d.rectangle([int(W * 0.08), int(H * 0.19), int(W * 0.92), int(H * 0.26)], fill=(40, 80, 150))
    rows = [("52", "6.20-22.10"), ("17", "6.30-22.00"), ("24", "6.40-21.50")]
    fr = F("sans_bold", int(H * 0.07))
    for i, (n, t) in enumerate(rows):
        y = int(H * (0.31 + i * 0.16))
        d.line([(int(W * 0.08), y - 14), (int(W * 0.92), y - 14)], fill=(90, 90, 96), width=4)
        d.text((int(W * 0.1), y), n, font=fr, fill=(24, 24, 28))
        d.line([(int(W * 0.27), y - 14), (int(W * 0.27), y + int(H * 0.12))], fill=(90, 90, 96), width=4)
        d.text((int(W * 0.32), y), t, font=fr, fill=(24, 24, 28))
    img = grime(img, 81, 0.3, 16)
    return streaks(img, 82, 40, 45)

def bus_route_sign(W=2048, H=384):
    img = Image.new("RGB", (W, H), (18, 18, 20))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 30, int(H * 1.1), H - 30], fill=(235, 235, 230))
    f = fit_font(d, "cond_black", "52", int(H * 1.0), int(H * 0.7))
    text_center(d, (20, 30, int(H * 1.1), H - 30), "52", f, (16, 16, 18))
    f2 = fit_font(d, "cond_bold", "ВОКЗАЛ – ЗАРЕЧЬЕ", int(W - H * 1.3), int(H * 0.62))
    text_center(d, (int(H * 1.2), 0, W, H), "ВОКЗАЛ – ЗАРЕЧЬЕ", f2, (250, 214, 120))
    return img

def plate(txt="А 327 АО", reg="52", W=1040, H=224):
    img = Image.new("RGB", (W, H), (236, 236, 232))
    d = ImageDraw.Draw(img)
    d.rectangle([4, 4, W - 5, H - 5], outline=(20, 20, 20), width=8)
    d.line([(int(W * 0.76), 8), (int(W * 0.76), H - 8)], fill=(20, 20, 20), width=6)
    f = fit_font(d, "cond_bold", txt, int(W * 0.7), int(H * 0.8))
    text_center(d, (0, 0, int(W * 0.76), H), txt, f, (16, 16, 16))
    f2 = fit_font(d, "cond_bold", reg, int(W * 0.2), int(H * 0.5))
    text_center(d, (int(W * 0.76), 0, W, int(H * 0.68)), reg, f2, (16, 16, 16))
    f3 = F("sans_bold", int(H * 0.18))
    text_center(d, (int(W * 0.76), int(H * 0.66), W, H - 10), "RUS", f3, (16, 16, 16))
    return grime(img, hash(txt) & 0xffff, 0.3, 10)

# ---------------------------------------------------------------- flat props
def calendar_2007(W=1536, H=2048, month=10):
    img = Image.new("RGB", (W, H), (238, 234, 222))
    d = ImageDraw.Draw(img)
    # spiral strip
    d.rectangle([0, 0, W, int(H * 0.035)], fill=(60, 60, 64))
    for x in range(40, W, 60):
        d.ellipse([x, int(H * 0.012), x + 26, int(H * 0.05)], outline=(150, 150, 150), width=6)
    f = fit_font(d, "serif_bold", "2007", int(W * 0.5), int(H * 0.12))
    text_center(d, (0, int(H * 0.06), W, int(H * 0.19)), "2007", f, (178, 30, 26))
    months = ["ЯНВАРЬ", "ФЕВРАЛЬ", "МАРТ", "АПРЕЛЬ", "МАЙ", "ИЮНЬ", "ИЮЛЬ", "АВГУСТ", "СЕНТЯБРЬ", "ОКТЯБРЬ", "НОЯБРЬ", "ДЕКАБРЬ"]
    fm = fit_font(d, "sans_bold", months[month - 1], int(W * 0.6), int(H * 0.06))
    text_center(d, (0, int(H * 0.2), W, int(H * 0.27)), months[month - 1], fm, (40, 40, 44))
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    gx0, gx1, gy0 = int(W * 0.06), int(W * 0.94), int(H * 0.3)
    cw = (gx1 - gx0) / 7.0; ch = (H * 0.92 - gy0) / 7.0
    fh = F("sans_bold", int(ch * 0.34)); fd = F("sans_bold", int(ch * 0.5))
    for i, t in enumerate(days):
        text_center(d, (gx0 + i * cw, gy0, gx0 + (i + 1) * cw, gy0 + ch * 0.8), t, fh, (178, 30, 26) if i >= 5 else (50, 50, 54))
    weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(2007, month)
    for r_, wk in enumerate(weeks):
        for c, day in enumerate(wk):
            x0 = gx0 + c * cw; y0 = gy0 + ch * (r_ + 1)
            d.rectangle([x0, y0, x0 + cw, y0 + ch], outline=(150, 146, 136), width=3)
            if day:
                text_center(d, (x0, y0, x0 + cw, y0 + ch), str(day), fd, (178, 30, 26) if c >= 5 else (30, 30, 34))
    # pen circle on 27th (story hook: "магазин")
    for r_, wk in enumerate(weeks):
        if 27 in wk:
            c = wk.index(27); x0 = gx0 + c * cw; y0 = gy0 + ch * (r_ + 1)
            d.ellipse([x0 + 8, y0 + 8, x0 + cw - 8, y0 + ch - 8], outline=(30, 50, 140), width=7)
    img = grime(img, 91, 0.18, 30, (90, 80, 60))
    return img

def poster_band(W=1024, H=1400):
    """Fictional rock band poster - abstract silhouettes, no real people."""
    r = rng(101)
    img = Image.new("RGB", (W, H), (24, 22, 26))
    d = ImageDraw.Draw(img)
    # red sunset band
    for y in range(int(H * 0.25), int(H * 0.75)):
        t = (y - H * 0.25) / (H * 0.5)
        d.line([(0, y), (W, y)], fill=(int(150 - 90 * t), int(40 - 20 * t), int(30 + 10 * t)))
    d.ellipse([int(W * 0.3), int(H * 0.3), int(W * 0.7), int(H * 0.58)], fill=(210, 120, 60))
    # three abstract figures (silhouettes)
    for k, cx in enumerate([0.3, 0.5, 0.7]):
        x = int(W * cx); base = int(H * 0.78); hh = int(H * (0.32 + 0.03 * (k == 1)))
        d.ellipse([x - 38, base - hh, x + 38, base - hh + 84], fill=(12, 12, 14))
        d.polygon([(x - 80, base), (x - 50, base - hh + 80), (x + 50, base - hh + 80), (x + 80, base)], fill=(12, 12, 14))
    d.rectangle([0, int(H * 0.78), W, H], fill=(16, 16, 18))
    f = fit_font(d, "display", "ПОЛЮС", int(W * 0.86), int(H * 0.15))
    text_center(d, (0, int(H * 0.04), W, int(H * 0.2)), "ПОЛЮС", f, (232, 220, 196))
    f2 = fit_font(d, "sans_bold", "КОНЦЕРТНЫЙ ТУР 2007", int(W * 0.82), int(H * 0.05))
    text_center(d, (0, int(H * 0.81), W, int(H * 0.88)), "КОНЦЕРТНЫЙ ТУР 2007", f2, (220, 200, 170))
    f3 = F("sans", int(H * 0.03))
    text_center(d, (0, int(H * 0.89), W, int(H * 0.95)), "ДК «Октябрь» · 17 ноября · 19:00", f3, (180, 170, 150))
    img = grime(img, 102, 0.3, 20, (200, 190, 170))
    # paper wear / folds
    d = ImageDraw.Draw(img)
    d.line([(W // 2, 0), (W // 2, H)], fill=(60, 58, 60), width=3)
    d.line([(0, H // 2), (W, H // 2)], fill=(60, 58, 60), width=3)
    return img

def screen_xp_like(W=2048, H=1536):
    """Original 'early-2000s OS' desktop: green hill + blue sky. No real logos."""
    r = rng(111)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(40 + 60 * t), int(100 + 70 * t), int(205 + 30 * t)))
    # clouds
    cl = Image.new("L", (W, H), 0); cd = ImageDraw.Draw(cl)
    for _ in range(26):
        cx, cy = r.randint(0, W), r.randint(int(H * 0.05), int(H * 0.45))
        for _ in range(7):
            rx, ry = r.randint(60, 200), r.randint(30, 80)
            ox, oy = r.randint(-160, 160), r.randint(-40, 40)
            cd.ellipse([cx + ox - rx, cy + oy - ry, cx + ox + rx, cy + oy + ry], fill=r.randint(150, 235))
    cl = cl.filter(ImageFilter.GaussianBlur(24))
    img.paste(Image.new("RGB", (W, H), (250, 252, 255)), (0, 0), cl)
    # hill
    hill = Image.new("L", (W, H), 0); hd = ImageDraw.Draw(hill)
    pts = [(0, H)] + [(x, int(H * 0.58 - 0.12 * H * math.sin(math.pi * x / W) - 0.04 * H * math.sin(2.7 * x / W + 1))) for x in range(0, W + 1, 16)] + [(W, H)]
    hd.polygon(pts, fill=255)
    grass = Image.new("RGB", (W, H))
    gd = ImageDraw.Draw(grass)
    for y in range(H):
        t = max(0.0, (y - H * 0.45) / (H * 0.55))
        gd.line([(0, y), (W, y)], fill=(int(70 + 40 * (1 - t)), int(150 + 40 * (1 - t)), int(30 + 10 * t)))
    gn = noise_layer(W, H, 6, 112)
    grass = Image.composite(grass, ImageChops.multiply(grass, Image.merge("RGB", [gn.point(lambda v: 200 + v // 5)] * 3)), gn.point(lambda v: 128))
    img.paste(grass, (0, 0), hill)
    # taskbar
    tb = int(H * 0.055)
    for y in range(H - tb, H):
        t = (y - (H - tb)) / tb
        d.line([(0, y), (W, y)], fill=(int(36 + 30 * (1 - abs(t - 0.3))), int(90 + 40 * (1 - abs(t - 0.3))), int(210 + 20 * (1 - t))))
    d.rounded_rectangle([0, H - tb, int(W * 0.13), H], radius=tb // 2, fill=(60, 150, 60))
    fs = F("sans_bold", int(tb * 0.58))
    d.text((int(W * 0.03), H - tb + int(tb * 0.15)), "пуск", font=fs, fill=(255, 255, 255))
    d.rectangle([int(W * 0.9), H - tb, W, H], fill=(20, 130, 220))
    d.text((int(W * 0.925), H - tb + int(tb * 0.18)), "18:47", font=F("sans", int(tb * 0.5)), fill=(255, 255, 255))
    # generic icons
    names = ["Мои документы", "Компьютер", "Сеть", "Корзина", "Игры", "Музыка"]
    fi = F("sans", int(H * 0.022))
    for i, n in enumerate(names):
        x, y = int(W * 0.02), int(H * (0.03 + i * 0.12))
        col = [(240, 200, 80), (180, 200, 230), (90, 160, 90), (200, 210, 220), (200, 80, 80), (160, 120, 200)][i]
        d.rounded_rectangle([x + 30, y, x + 110, y + 80], radius=10, fill=col, outline=(30, 30, 40), width=3)
        d.text((x, y + 88), n, font=fi, fill=(255, 255, 255))
    # winamp-ish small player window (original)
    wx, wy = int(W * 0.62), int(H * 0.1)
    d.rectangle([wx, wy, wx + 560, wy + 150], fill=(30, 34, 48), outline=(120, 130, 150), width=3)
    d.text((wx + 20, wy + 20), "ПОЛЮС — Осень (03:41)", font=F("sans", 30), fill=(120, 240, 120))
    for k in range(40):
        hgt = int(abs(math.sin(k * 0.7)) * 60) + 6
        d.rectangle([wx + 20 + k * 13, wy + 130 - hgt, wx + 30 + k * 13, wy + 130], fill=(80, 200, 90))
    return img

def wallpaper_floral(W=2048, H=2048, seed=121, base=(196, 170, 132), petal=(150, 74, 70), leaf=(110, 112, 70)):
    """Tileable damask-like floral wallpaper (vertical repeating stripes of roses)."""
    r = rng(seed)
    img = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(img)
    # vertical faint stripes
    for x in range(0, W, W // 16):
        d.rectangle([x, 0, x + W // 64, H], fill=tuple(max(0, c - 10) for c in base))
    motif = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    md = ImageDraw.Draw(motif)
    mw, mh = motif.size
    # stem
    md.line([(mw // 2, mh * 0.05), (mw // 2 + 10, mh * 0.95)], fill=leaf + (255,), width=6)
    for k in range(5):
        y = mh * (0.15 + k * 0.17); s = 1 if k % 2 else -1
        md.ellipse([mw // 2 + s * 10 - 40, y - 14, mw // 2 + s * 10 + 40, y + 14], fill=leaf + (230,))
    for (cx, cy, rr) in [(mw * 0.5, mh * 0.28, 56), (mw * 0.36, mh * 0.62, 40), (mw * 0.64, mh * 0.8, 46)]:
        for k in range(8):
            a = k * math.pi / 4
            md.ellipse([cx + math.cos(a) * rr * 0.45 - rr * 0.5, cy + math.sin(a) * rr * 0.45 - rr * 0.5,
                        cx + math.cos(a) * rr * 0.45 + rr * 0.5, cy + math.sin(a) * rr * 0.45 + rr * 0.5], fill=petal + (220,))
        md.ellipse([cx - rr * 0.35, cy - rr * 0.35, cx + rr * 0.35, cy + rr * 0.35], fill=tuple(max(0, c - 40) for c in petal) + (255,))
    motif = motif.filter(ImageFilter.GaussianBlur(1.2))
    for gy in range(0, H, mh):
        for gx in range(0, W, mw):
            off = (mh // 2) if (gx // mw) % 2 else 0
            for yy in (gy + off - H, gy + off):
                img.paste(motif, (gx, yy % H - (0 if yy >= 0 else 0)), motif)
                if (yy % H) + mh > H:
                    img.paste(motif, (gx, (yy % H) - H), motif)
    img = grime(img, seed + 1, 0.18, 48, (110, 90, 60))
    return img

def wood_parquet(W=1024, H=1024, seed=131):
    r = rng(seed)
    img = Image.new("RGB", (W, H), (110, 70, 40))
    d = ImageDraw.Draw(img)
    bw, bh = W // 8, H // 2
    for i in range(8):
        for j in range(2):
            c = r.randint(-18, 18)
            d.rectangle([i * bw, j * bh + (i % 2) * bh // 2, (i + 1) * bw - 3, j * bh + bh + (i % 2) * bh // 2 - 3], fill=(120 + c, 76 + c // 2, 42 + c // 3))
    g = noise_layer(W, H, 3, seed + 2).resize((W // 8, H)).resize((W, H))
    img = ImageChops.multiply(img, Image.merge("RGB", [g.point(lambda v: 205 + v // 5)] * 3))
    # tile seam rows wrap
    return grime(img, seed + 3, 0.2, 40)

def facade_panel(W=2048, H=2304, bays=8, floors=9, seed=141, tone=(196, 182, 156), lit_ratio=0.32):
    """Beige 9-storey panel facade atlas: bays x floors, RGBA: A = lit-window emissive mask."""
    r = rng(seed)
    img = Image.new("RGB", (W, H), tone)
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img); md = ImageDraw.Draw(mask)
    bw, fh = W / bays, H / floors
    for f in range(floors):
        for b in range(bays):
            x0, y0 = b * bw, f * fh
            c = r.randint(-10, 10)
            d.rectangle([x0, y0, x0 + bw, y0 + fh], fill=tuple(max(0, min(255, t + c)) for t in tone))
            d.line([(x0, y0), (x0 + bw, y0)], fill=(120, 112, 98), width=5)
            d.line([(x0, y0), (x0, y0 + fh)], fill=(120, 112, 98), width=5)
            balcony = (b % 4 in (1, 2)) and f < floors - 0
            wx0, wy0 = x0 + bw * 0.22, y0 + fh * 0.22
            wx1, wy1 = x0 + bw * 0.78, y0 + fh * 0.74
            lit = r.random() < lit_ratio
            if balcony:
                # glazed balcony: lower slab panel + glazing strip
                d.rectangle([x0 + bw * 0.06, y0 + fh * 0.12, x0 + bw * 0.94, y0 + fh * 0.96], fill=(170, 162, 146))
                gcol = (96, 104, 110) if not lit else (226, 180, 110)
                d.rectangle([x0 + bw * 0.08, y0 + fh * 0.14, x0 + bw * 0.92, y0 + fh * 0.52], fill=gcol)
                for k in range(1, 6):
                    xx = x0 + bw * (0.08 + 0.84 * k / 6)
                    d.line([(xx, y0 + fh * 0.14), (xx, y0 + fh * 0.52)], fill=(200, 200, 196), width=4)
                d.rectangle([x0 + bw * 0.08, y0 + fh * 0.52, x0 + bw * 0.92, y0 + fh * 0.94], fill=tuple(max(0, t - 30 + off) for t, off in zip((180, 170, 150), [r.randint(-12, 12)] * 3)))
                if lit:
                    md.rectangle([x0 + bw * 0.08, y0 + fh * 0.14, x0 + bw * 0.92, y0 + fh * 0.52], fill=r.randint(140, 230))
                if r.random() < 0.25:  # laundry / junk silhouettes
                    for k in range(r.randint(2, 5)):
                        xx = x0 + bw * r.uniform(0.15, 0.8)
                        d.rectangle([xx, y0 + fh * 0.16, xx + bw * 0.07, y0 + fh * 0.32], fill=r.choice([(60, 70, 110), (140, 50, 50), (200, 200, 190), (70, 90, 60)]))
            else:
                if lit:
                    col = r.choice([(232, 186, 112), (240, 210, 150), (210, 160, 100), (190, 200, 210)])
                    md.rectangle([wx0, wy0, wx1, wy1], fill=r.randint(150, 255))
                else:
                    col = (r.randint(55, 85), r.randint(62, 90), r.randint(70, 96))
                d.rectangle([wx0, wy0, wx1, wy1], fill=col)
                # curtains
                if r.random() < 0.6:
                    cc = r.choice([(170, 140, 110), (150, 90, 80), (200, 190, 170)])
                    d.rectangle([wx0, wy0, wx0 + (wx1 - wx0) * r.uniform(0.15, 0.35), wy1], fill=tuple(int(v * (1.0 if lit else 0.5)) for v in cc))
                d.rectangle([wx0, wy0, wx1, wy1], outline=(228, 226, 218), width=7)
                d.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], fill=(228, 226, 218), width=6)
                d.line([(wx0, wy0 + (wy1 - wy0) * 0.3), (wx1, wy0 + (wy1 - wy0) * 0.3)], fill=(228, 226, 218), width=5)
    img = grime(img, seed + 1, 0.3, 40, (90, 80, 66))
    img = streaks(img, seed + 2, 220, 45, (80, 72, 60))
    out = img.convert("RGBA"); out.putalpha(mask.filter(ImageFilter.GaussianBlur(2)))
    return out

def tiles_shop(W=1024, H=1024, n=16, seed=151):
    r = rng(seed)
    img = Image.new("RGB", (W, H), (150, 146, 136))
    d = ImageDraw.Draw(img)
    s = W // n
    for i in range(n):
        for j in range(n):
            c = r.randint(-14, 14)
            base = r.choice([(214, 208, 192), (206, 200, 186), (198, 194, 182)])
            d.rectangle([i * s + 3, j * s + 3, (i + 1) * s - 3, (j + 1) * s - 3], fill=tuple(v + c for v in base))
            if r.random() < 0.04:
                d.line([(i * s + r.randint(4, s - 4), j * s + 4), (i * s + r.randint(4, s - 4), (j + 1) * s - 4)], fill=(120, 116, 106), width=2)
    img = grime(img, seed + 1, 0.3, 30)
    return streaks(img, seed + 2, 80, 40)

def graffiti_fence(W=2048, H=512, seed=161):
    """Concrete slab fence with abstract (meaningless) graffiti scribbles."""
    r = rng(seed)
    img = Image.new("RGB", (W, H), (138, 136, 130))
    n = noise_layer(W, H, 4, seed)
    img = ImageChops.multiply(img.convert("RGB"), Image.merge("RGB", [n.point(lambda v: 190 + v // 4)] * 3))
    d = ImageDraw.Draw(img)
    for k in range(1, 4):
        d.line([(W * k / 4, 0), (W * k / 4, H)], fill=(90, 88, 84), width=8)
    for _ in range(9):
        col = r.choice([(30, 30, 34), (40, 60, 120), (150, 40, 40), (230, 230, 230), (60, 110, 60)])
        x, y = r.randint(0, W - 300), r.randint(int(H * 0.2), int(H * 0.7))
        pts = []
        for i in range(r.randint(8, 16)):
            pts.append((x + i * r.randint(15, 30), y + r.randint(-70, 70)))
        d.line(pts, fill=col, width=r.randint(10, 22), joint="curve")
        if r.random() < 0.5:
            d.ellipse([x - 20, y - 60, x + 120, y + 60], outline=col, width=12)
    img = grime(img, seed + 1, 0.35, 20)
    return streaks(img, seed + 2, 120, 60)

def shop_window_interior(W=2048, H=1024, seed=171):
    """Blurred 'inside the shop' backplate for vitrines: shelves with varied products."""
    r = rng(seed)
    img = Image.new("RGB", (W, H), (120, 96, 66))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(190 - 80 * t), int(160 - 70 * t), int(110 - 50 * t)))
    for s in range(5):
        y = int(H * (0.12 + s * 0.18))
        d.rectangle([0, y + int(H * 0.14), W, y + int(H * 0.155)], fill=(90, 70, 50))
        x = 10
        while x < W:
            w = r.randint(18, 60); h = r.randint(40, int(H * 0.13))
            col = r.choice([(200, 40, 40), (230, 200, 60), (40, 90, 160), (240, 240, 230), (60, 130, 60), (180, 120, 60), (120, 60, 120), (220, 120, 40)])
            d.rectangle([x, y + int(H * 0.14) - h, x + w, y + int(H * 0.14)], fill=col)
            x += w + r.randint(2, 8)
    # ceiling lamps
    for k in range(6):
        d.rectangle([int(W * (0.05 + k * 0.16)), 4, int(W * (0.13 + k * 0.16)), 22], fill=(255, 250, 230))
    return img.filter(ImageFilter.GaussianBlur(5))

# ---------------------------------------------------------------- leaves / puddles / LUT
def maple_leaf_polygon(cx, cy, size, rot, n=220):
    """Maple-like leaf: 5 pointed lobes (3 big upper, 2 small lower) with serrated teeth."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n            # 0 = up
        a = (t + math.pi) % (2 * math.pi) - math.pi   # -pi..pi, 0 = up
        lob = abs(math.cos(2.5 * a)) ** 1.5          # 5 lobes
        side = 1.0 - 0.55 * max(0.0, (abs(a) - 1.9) / (math.pi - 1.9))  # smaller lower lobes
        rr = (0.30 + 0.70 * lob) * side
        rr += 0.05 * abs(math.sin(17 * a)) * lob      # teeth
        if abs(a) > 2.85:                              # notch where the stem attaches
            rr *= 0.35
        ang = a - math.pi / 2 + math.radians(rot)
        pts.append((cx + math.cos(ang) * size * rr, cy + math.sin(ang) * size * rr))
    return pts

LEAF_COLS = [(214, 156, 40), (196, 120, 30), (170, 84, 26), (226, 182, 60), (150, 96, 40), (120, 70, 30), (200, 140, 52)]

def leaf_single(seed, W=512):
    r = rng(seed)
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = r.choice(LEAF_COLS)
    d.polygon(maple_leaf_polygon(W / 2, W / 2 + W * 0.05, W * 0.44, r.uniform(-8, 8)), fill=col + (255,))
    d.line([(W / 2, W * 0.95), (W / 2, W * 0.55)], fill=(90, 60, 30, 255), width=6)
    for a in (-50, 0, 50):
        ang = math.radians(a - 90)
        d.line([(W / 2, W * 0.55), (W / 2 + math.cos(ang) * W * 0.36, W * 0.55 + math.sin(ang) * W * 0.36)], fill=tuple(int(c * 0.75) for c in col) + (255,), width=4)
    n = noise_layer(W, W, 8, seed + 1)
    rgb = ImageChops.multiply(img.convert("RGB"), Image.merge("RGB", [n.point(lambda v: 170 + v // 3)] * 3))
    rgb.putalpha(img.getchannel("A"))
    return rgb

def leaf_cluster(seed, W=1024, count=40, wet=True):
    r = rng(seed)
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    for i in range(count):
        s = r.randint(int(W * 0.09), int(W * 0.17))
        lf = leaf_single(seed * 100 + i, 256).resize((s, s), Image.LANCZOS).rotate(r.uniform(0, 360), expand=True, resample=Image.BICUBIC)
        if wet:
            lf = Image.merge("RGBA", [*(ch.point(lambda v: int(v * 0.8)) for ch in lf.split()[:3]), lf.getchannel("A")])
        # keep away from edges (decal fade)
        x = int(r.gauss(W / 2, W * 0.2) - lf.size[0] / 2); y = int(r.gauss(W / 2, W * 0.2) - lf.size[1] / 2)
        x = max(0, min(W - lf.size[0], x)); y = max(0, min(W - lf.size[1], y))
        img.alpha_composite(lf, (x, y))
    return img

def puddle_mask(seed, W=1024):
    n = noise_layer(W, W, 64, seed, blur=W // 40)
    # radial falloff so puddle stays inside the quad
    rad = Image.radial_gradient("L").resize((W, W))
    m = ImageChops.subtract(n, rad.point(lambda v: int(v * 0.9)))
    m = ImageOps.autocontrast(m).point(lambda v: 255 if v > 120 else int(max(0, (v - 90) * 8)))
    return m.filter(ImageFilter.GaussianBlur(3))

def lut_strip(grade=None):
    """256x16 UE LUT (16 slices of 16x16). grade(rgb 0..1) -> rgb 0..1"""
    img = Image.new("RGB", (256, 16))
    px = img.load()
    for b in range(16):
        for g in range(16):
            for rr in range(16):
                c = (rr / 15.0, g / 15.0, b / 15.0)
                if grade:
                    c = grade(c)
                px[b * 16 + rr, g] = tuple(int(max(0, min(1, v)) * 255 + 0.5) for v in c)
    return img

def grade_muted(c):
    r, g, b = c
    l = 0.2126 * r + 0.7152 * g + 0.0722 * b
    s = 0.72  # desaturate
    r, g, b = [l + (v - l) * s for v in (r, g, b)]
    # lift blacks, soft shoulder
    r, g, b = [0.035 + v * 0.93 for v in (r, g, b)]
    # teal-ish shadows, warm highlights (subtle)
    sh = max(0.0, 1 - l * 2.2); hi = max(0.0, l - 0.55) * 2
    r += -0.015 * sh + 0.025 * hi; g += 0.008 * sh + 0.01 * hi; b += 0.02 * sh - 0.025 * hi
    return (r, g, b)

def solid(color, W=64, mode="RGB"):
    return Image.new(mode, (W, W), color)

# ---------------------------------------------------------------- main
def debug_uv(W=1024, H=768):
    """Orientation test for signs: must read normally in CAM_Debug_UV (else set _sign_uv_fix)."""
    img = Image.new("RGB", (W, H), (40, 40, 44)); d = ImageDraw.Draw(img)
    for i in range(0, W, 64):
        d.line([(i, 0), (i, H)], fill=(70, 70, 80))
    for j in range(0, H, 64):
        d.line([(0, j), (W, j)], fill=(70, 70, 80))
    d.rectangle([0, 0, W - 1, 40], fill=(200, 40, 40)); d.text((60, 4), "ВЕРХ  (V=0)", fill=(255, 255, 255), font=F("sans_bold", 30))
    d.rectangle([0, 0, 40, H - 1], fill=(40, 160, 60))
    d.text((W // 2, H // 2 - 60), "<< ЛЕВО      ПРАВО >>", fill=(255, 255, 255), font=F("sans_bold", 54), anchor="mm")
    d.text((W // 2, H // 2 + 40), "АБВ 123  ДВОР 2007", fill=(255, 220, 80), font=F("sans_bold", 64), anchor="mm")
    d.text((50, H - 60), "U=0: зелёная полоса слева, красная сверху", fill=(220, 220, 220), font=F("sans", 30))
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "..", "SourceArt", "Textures"))
    ap.add_argument("--preview", default=os.path.join(HERE, "..", "previews"))
    ap.add_argument("--only", default="", help="comma list of texture names")
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    rep = []
    jobs = [
        ("T_Sign_Shesterochka", sign_shesterochka),
        ("T_Poster_HlebMolokoBakaleya", poster_hleb),
        ("T_Poster_Akciya", poster_akciya),
        ("T_Sign_Schedule_8_22", sign_schedule),
        ("T_Sign_UlKosmonavtov", sign_street),
        ("T_Sign_BusStop", sign_busstop),
        ("T_Sign_PamyatkaPassazhira", sign_pamyatka),
        ("T_Sign_Raspisanie", sign_raspisanie),
        ("T_Bus_RouteSign_52", bus_route_sign),
        ("T_Plate_Bus", lambda: plate("А 327 АО", "52")),
        ("T_Plate_Car_A", lambda: plate("В 214 КМ", "52")),
        ("T_Plate_Car_B", lambda: plate("Н 508 ТО", "52")),
        ("T_Plate_Car_C", lambda: plate("Е 931 АР", "52")),
        ("T_Calendar_2007_Oct", calendar_2007),
        ("T_Poster_Band_Polyus", poster_band),
        ("T_Screen_Desktop2007", screen_xp_like),
        ("T_Wallpaper_Floral", wallpaper_floral),
        ("T_Curtain_Floral", lambda: wallpaper_floral(1024, 1024, 125, (92, 40, 44), (176, 120, 110), (70, 80, 50))),
        ("T_Floor_Parquet", wood_parquet),
        ("T_Facade_Panel_A", lambda: facade_panel(seed=141)),
        ("T_Facade_Panel_B", lambda: facade_panel(seed=241, tone=(188, 178, 160), lit_ratio=0.26)),
        ("T_Facade_Panel_C", lambda: facade_panel(seed=341, tone=(176, 172, 164), lit_ratio=0.4)),
        ("T_Tiles_Shop", tiles_shop),
        ("T_Fence_Graffiti", graffiti_fence),
        ("T_ShopWindow_Interior", shop_window_interior),
        ("T_LUT_Neutral", lambda: lut_strip(None)),
        ("T_LUT_Dvor_Muted", lambda: lut_strip(grade_muted)),
        ("T_Default_White", lambda: solid((255, 255, 255))),
        ("T_Default_MaskWhite", lambda: solid((255, 255, 255))),
        ("T_Debug_UV", debug_uv),
    ]
    for i in range(4):
        jobs.append(("T_Leaf_Maple_%s" % "ABCD"[i], lambda i=i: leaf_single(500 + i)))
    for i in range(3):
        jobs.append(("T_LeafDecal_Cluster_%s" % "ABC"[i], lambda i=i: leaf_cluster(600 + i, count=70 + 25 * i)))
    for i in range(4):
        jobs.append(("T_PuddleMask_%s" % "ABCD"[i], lambda i=i: puddle_mask(700 + i)))
    if a.only:
        keep = set(a.only.split(","))
        jobs = [j for j in jobs if j[0] in keep]
        a.preview = None
    for name, fn in jobs:
        img = fn()
        save(img, out, name, rep)
        print("ok %-32s %s %s" % (name, img.size, img.mode))
    # contact sheet
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        thumbs = []
        for name, _, _ in rep:
            im = Image.open(os.path.join(out, name + ".png"))
            if im.mode == "RGBA" and "Facade" in name:
                im = im.convert("RGB")
            elif im.mode == "RGBA":
                chk = Image.new("RGB", im.size, (90, 90, 90))
                chk.paste(im.convert("RGB"), (0, 0), im.getchannel("A") if im.mode == "RGBA" else None)
                im = chk
            im = im.convert("RGB"); im.thumbnail((360, 300))
            cell = Image.new("RGB", (380, 340), (32, 32, 36)); cell.paste(im, ((380 - im.size[0]) // 2, 6))
            ImageDraw.Draw(cell).text((6, 314), name, fill=(220, 220, 220), font=F("sans", 16))
            thumbs.append(cell)
        cols = 6; rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 380, rows * 340), (20, 20, 22))
        for i, t in enumerate(thumbs):
            sheet.paste(t, ((i % cols) * 380, (i // cols) * 340))
        sheet.save(os.path.join(a.preview, "textures_contact_sheet.jpg"), quality=88)
        print("preview:", os.path.join(a.preview, "textures_contact_sheet.jpg"))

if __name__ == "__main__":
    main()
