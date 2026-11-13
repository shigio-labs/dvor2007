# Stage 35: bottle wraps for the three fictional beer brands (1024x512, U around the bottle, V along it).
# The glass colour fills the texture, a paper label band sits in the middle and repeats twice around the bottle.
from PIL import Image, ImageDraw, ImageFont
import os
OUT = r'D:\dvor2007_work\gen\beer'
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 512
def font(size, bold=True):
    for name in (('impact.ttf',) if bold else ()) + ('arialbd.ttf', 'arial.ttf'):
        p = os.path.join(r'C:\Windows\Fonts', name)
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()
def centered(d, cx, y, text, f, fill):
    b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (b[2] - b[0]) / 2 - b[0], y), text, font=f, fill=fill)

def volga():
    im = Image.new('RGB', (W, H), (22, 70, 34)); d = ImageDraw.Draw(im)
    for k in range(2):
        x0 = k * 512 + 26; x1 = x0 + 460
        d.rounded_rectangle((x0, 120, x1, 400), 26, fill=(238, 232, 212), outline=(30, 70, 130), width=6)
        for i in range(3):   # river waves
            y = 300 + i * 26
            pts = [(x0 + 20 + t * 14, y + (8 if t % 2 else -8)) for t in range(31)]
            d.line(pts, fill=(40, 100, 170), width=6)
        centered(d, (x0 + x1) / 2, 136, 'ВОЛЖСКОЕ', font(92), (24, 62, 128))
        centered(d, (x0 + x1) / 2, 236, 'светлое  ·  4,5%', font(40, False), (30, 70, 130))
    im.save(os.path.join(OUT, 'T_BeerLabel_Volga.png'))

def nine():
    im = Image.new('RGB', (W, H), (70, 34, 12)); d = ImageDraw.Draw(im)
    for k in range(2):
        x0 = k * 512 + 26; x1 = x0 + 460; cx = (x0 + x1) / 2
        d.rounded_rectangle((x0, 110, x1, 410), 20, fill=(168, 22, 20), outline=(20, 16, 14), width=8)
        d.ellipse((cx - 86, 124, cx + 86, 296), fill=(245, 240, 230), outline=(20, 16, 14), width=8)
        centered(d, cx, 118, '9', font(170), (168, 22, 20))
        centered(d, cx, 300, 'ДЕВЯТКА', font(64), (245, 240, 230))
        centered(d, cx, 364, 'крепкое  ·  9%', font(34, False), (255, 214, 120))
    im.save(os.path.join(OUT, 'T_BeerLabel_Nine.png'))

def miner():
    im = Image.new('RGB', (W, H), (16, 13, 11)); d = ImageDraw.Draw(im)
    for k in range(2):
        x0 = k * 512 + 26; x1 = x0 + 460; cx = (x0 + x1) / 2
        d.rounded_rectangle((x0, 120, x1, 400), 12, fill=(24, 22, 20), outline=(226, 176, 30), width=8)
        for i in range(-8, 30):   # hazard stripe along the bottom of the label
            d.polygon([(x0 + 8 + i * 32, 392), (x0 + 24 + i * 32, 392), (x0 + 40 + i * 32, 360), (x0 + 24 + i * 32, 360)], fill=(226, 176, 30))
        d.rectangle((x0 + 4, 352, x1 - 4, 360), fill=(24, 22, 20))
        centered(d, cx, 140, 'ШАХТЁР', font(104), (226, 176, 30))
        centered(d, cx, 262, 'тёмное  ·  6%', font(40, False), (226, 200, 140))
        d.rectangle((0, 0, 0, 0))
    # the stripes may spill past the label edges: repaint the glass outside the two label rectangles
    mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
    for k in range(2): md.rounded_rectangle((k * 512 + 26, 120, k * 512 + 486, 400), 12, fill=255)
    glass = Image.new('RGB', (W, H), (16, 13, 11))
    im = Image.composite(im, glass, mask)
    im.save(os.path.join(OUT, 'T_BeerLabel_Miner.png'))

volga(); nine(); miner()
print('labels', os.listdir(OUT))
