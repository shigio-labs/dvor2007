# Stage 37: the icon atlas of the text-free HUD (own drawings, Pillow; key letters use Roboto Bold from the engine, Apache 2.0).
#   D:\dvor2007_work\gen\s37_hud\T_DvorHudAtlas.png   2048 x 1024, cells of 128 px, white shapes with alpha (tinted in code),
#                                                    key caps are baked in grey tones
#   E:\dvor2007\Dvor2007\Source\Dvor2007\DvorHudAtlas.h   enum EDvorIcon + cell table (generated, do not edit by hand)
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = r'D:\dvor2007_work\gen\s37_hud'; os.makedirs(OUT, exist_ok=True)
HDR = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorHudAtlas.h'
FONT = r'D:\UE_5.8\Engine\Content\Slate\Fonts\Roboto-Bold.ttf'
CELL, SS = 128, 4
COLS, ROWS = 16, 8
W = (255, 255, 255, 255)

def canvas(wide=1):
    im = Image.new('RGBA', (CELL * SS * wide, CELL * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)
def P(*pts):   # points given in a 0..100 box -> supersampled pixels
    k = CELL * SS / 100.0
    return [(x * k, y * k) for x, y in pts]
def B(x0, y0, x1, y1):
    k = CELL * SS / 100.0
    return (x0 * k, y0 * k, x1 * k, y1 * k)
def S(v): return v * CELL * SS / 100.0
def poly(d, pts, fill=W): d.polygon(P(*pts), fill=fill)
def ell(d, x0, y0, x1, y1, fill=W): d.ellipse(B(x0, y0, x1, y1), fill=fill)
def rrect(d, x0, y0, x1, y1, r, fill=W): d.rounded_rectangle(B(x0, y0, x1, y1), S(r), fill=fill)
def line(d, pts, w, fill=W, joint='curve'):
    d.line(P(*pts), fill=fill, width=int(S(w)), joint=joint)
    r = w / 2.0
    for x, y in (pts[0], pts[-1]): ell(d, x - r, y - r, x + r, y + r, fill)
def arc(d, x0, y0, x1, y1, a0, a1, w, fill=W): d.arc(B(x0, y0, x1, y1), a0, a1, fill=fill, width=int(S(w)))
CLEAR = (0, 0, 0, 0)

ICONS = {}
def icon(name, wide=1):
    def deco(fn):
        im, d = canvas(wide); fn(im, d); ICONS[name] = (im, wide); return fn
    return deco

@icon('Heart')
def _(im, d):
    pts = []
    for i in range(120):
        a = 2 * math.pi * i / 120; s = math.sin(a)
        x = 16 * s * s * s; y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((50 + x * 2.55, 47 + y * 2.55))
    poly(d, pts)
@icon('Paw')
def _(im, d):
    poly(d, [(50, 44), (66, 52), (76, 68), (70, 82), (58, 80), (50, 76), (42, 80), (30, 82), (24, 68), (34, 52)])
    ell(d, 30, 60, 70, 88)
    for cx, cy, rx, ry in ((22, 42, 9, 12), (40, 24, 9, 13), (60, 24, 9, 13), (78, 42, 9, 12)): ell(d, cx - rx, cy - ry, cx + rx, cy + ry)
def bottle_shape():
    return [(44, 6), (56, 6), (56, 12), (55, 12), (55, 30), (58, 38), (66, 48), (68, 56), (68, 90), (64, 95), (36, 95), (32, 90), (32, 56), (34, 48), (42, 38), (45, 30), (45, 12), (44, 12)]
@icon('Bottle')
def _(im, d):
    poly(d, bottle_shape())
    rrect(d, 34, 58, 66, 80, 2, (255, 255, 255, 150))      # the label reads as a lighter band when tinted
    d.polygon(P(*[(34, 58), (66, 58), (66, 80), (34, 80)]), fill=(255, 255, 255, 150))
@icon('BottleEmpty')
def _(im, d):
    pts = bottle_shape(); line(d, pts + [pts[0]], 4.5)
@icon('Mag')
def _(im, d):
    poly(d, [(34, 10), (62, 10), (66, 40), (74, 88), (46, 92), (38, 44)])
    for y in (24, 38, 52, 66): line(d, [(40 + (y - 24) * 0.14, y), (66 + (y - 24) * 0.18, y - 2)], 2.5, CLEAR)
@icon('Flame')
def _(im, d):
    poly(d, [(50, 4), (60, 22), (74, 36), (80, 56), (76, 76), (62, 92), (50, 95), (38, 92), (24, 76), (20, 56), (28, 38), (36, 44), (40, 26)])
    poly(d, [(50, 52), (58, 64), (60, 76), (54, 86), (50, 88), (46, 86), (40, 76), (42, 64)], CLEAR)
@icon('Swirl')
def _(im, d):
    pts = []
    for i in range(140):
        a = i / 139.0 * 2 * math.pi * 2.6; r = 6 + 34 * i / 139.0
        pts.append((50 + r * math.cos(a), 50 + r * math.sin(a)))
    line(d, pts, 7)
@icon('Bubbles')
def _(im, d):
    for cx, cy, r in ((36, 64, 22), (68, 40, 16), (62, 80, 9), (38, 24, 8)):
        ell(d, cx - r, cy - r, cx + r, cy + r); ell(d, cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5, CLEAR)
        ell(d, cx - r * 0.45, cy - r * 0.55, cx - r * 0.1, cy - r * 0.2)
@icon('Hand')
def _(im, d):
    rrect(d, 30, 46, 72, 92, 12)
    for x, y0 in ((30, 26), (41, 14), (52, 12), (63, 22)): rrect(d, x, y0, x + 9.5, 60, 4.7)
    poly(d, [(30, 62), (14, 50), (10, 56), (22, 76), (34, 84)]); ell(d, 8, 46, 20, 60)
@icon('Door')
def _(im, d):
    rrect(d, 20, 6, 80, 96, 3); rrect(d, 27, 13, 73, 96, 1, CLEAR)
    poly(d, [(27, 13), (60, 20), (60, 96), (27, 96)])
    ell(d, 49, 55, 56, 62, CLEAR)
@icon('Bulb')
def _(im, d):
    ell(d, 24, 8, 76, 60); poly(d, [(36, 52), (64, 52), (60, 72), (40, 72)])
    rrect(d, 39, 74, 61, 80, 2); rrect(d, 41, 83, 59, 89, 2); rrect(d, 45, 91, 55, 96, 2)
@icon('Chair')
def _(im, d):
    rrect(d, 24, 8, 34, 60, 3); rrect(d, 24, 50, 76, 62, 3)
    rrect(d, 26, 58, 34, 94, 2); rrect(d, 66, 58, 74, 94, 2)
    rrect(d, 24, 18, 34, 24, 1); line(d, [(30, 76), (70, 76)], 4)
@icon('Car')
def _(im, d):
    poly(d, [(8, 62), (12, 46), (30, 44), (40, 28), (68, 28), (80, 44), (92, 48), (94, 62), (92, 70), (8, 70)])
    poly(d, [(36, 44), (43, 33), (53, 33), (53, 44)], CLEAR); poly(d, [(58, 33), (66, 33), (74, 44), (58, 44)], CLEAR)
    for cx in (28, 72):
        ell(d, cx - 12, 58, cx + 12, 82, CLEAR); ell(d, cx - 9, 61, cx + 9, 79); ell(d, cx - 3, 67, cx + 3, 73, CLEAR)
@icon('Basket')
def _(im, d):
    arc(d, 26, 10, 74, 70, 180, 360, 6)
    poly(d, [(12, 42), (88, 42), (78, 90), (22, 90)])
    for x in (34, 50, 66): line(d, [(x, 50), (x + (x - 50) * -0.12, 84)], 3.5, CLEAR)
    line(d, [(20, 62), (80, 62)], 3.5, CLEAR)
@icon('Coins')
def _(im, d):
    for i, y in enumerate((72, 58, 44)):
        ell(d, 16, y, 66, y + 20); ell(d, 16, y - 6, 66, y + 14); ell(d, 22, y - 3, 60, y + 9, CLEAR) if i == 2 else None
        line(d, [(16, y + 4), (16, y + 10)], 1, W)
    ell(d, 56, 14, 92, 50); ell(d, 62, 20, 86, 44, CLEAR); rrect(d, 71, 24, 77, 40, 1)
@icon('Cigarette')
def _(im, d):
    poly(d, [(10, 70), (70, 54), (73, 64), (13, 80)]); poly(d, [(76, 52.5), (88, 49), (91, 59), (79, 62.5)])
    line(d, [(84, 40), (78, 30), (86, 22), (80, 10)], 4)
@icon('Knife')
def _(im, d):
    poly(d, [(92, 8), (84, 34), (52, 62), (42, 52), (70, 22)])
    poly(d, [(40, 54), (50, 64), (22, 92), (12, 90), (10, 80)]); line(d, [(36, 50), (54, 68)], 5)
@icon('Boot')
def _(im, d):
    poly(d, [(30, 8), (58, 8), (58, 52), (84, 66), (92, 78), (92, 90), (24, 90), (24, 60), (30, 46)])
    rrect(d, 20, 86, 94, 94, 3)
@icon('Shield')
def _(im, d):
    poly(d, [(50, 6), (86, 18), (84, 52), (72, 78), (50, 95), (28, 78), (16, 52), (14, 18)])
    poly(d, [(50, 18), (74, 26), (72, 50), (64, 70), (50, 82)], CLEAR)
@icon('Fist')
def _(im, d):
    rrect(d, 22, 30, 80, 78, 12)
    for x in (22, 37, 52, 67): rrect(d, x, 20, x + 13.5, 46, 6)
    rrect(d, 12, 44, 34, 66, 9); rrect(d, 34, 74, 70, 94, 4)
@icon('Club')
def _(im, d):
    poly(d, [(80, 6), (94, 20), (34, 86), (22, 92), (10, 90), (8, 78), (14, 66)])
    line(d, [(26, 62), (38, 74)], 3.5, CLEAR)
@icon('Rifle')
def _(im, d):
    poly(d, [(4, 44), (40, 40), (44, 34), (62, 34), (66, 40), (96, 42), (96, 47), (70, 49), (66, 52), (58, 54), (64, 78), (54, 80), (46, 56), (40, 56), (36, 70), (26, 70), (30, 54), (22, 54), (6, 60)])
@icon('Eye')
def _(im, d):
    poly(d, [(6, 50), (26, 30), (50, 24), (74, 30), (94, 50), (74, 70), (50, 76), (26, 70)])
    ell(d, 32, 32, 68, 68, CLEAR); ell(d, 39, 39, 61, 61)
@icon('ArrowUp')
def _(im, d):
    poly(d, [(50, 8), (86, 46), (64, 46), (64, 92), (36, 92), (36, 46), (14, 46)])
@icon('Phone')
def _(im, d):
    rrect(d, 30, 6, 70, 94, 8); rrect(d, 35, 14, 65, 44, 2, CLEAR)
    for r in range(3):
        for c in range(3): ell(d, 37 + c * 10.5, 52 + r * 11.5, 43 + c * 10.5, 58 + r * 11.5, CLEAR)
@icon('Fridge')
def _(im, d):
    rrect(d, 24, 4, 76, 96, 6); line(d, [(24, 36), (76, 36)], 4, CLEAR)
    rrect(d, 32, 14, 37, 30, 2, CLEAR); rrect(d, 32, 44, 37, 66, 2, CLEAR)
@icon('Bag')
def _(im, d):
    poly(d, [(18, 34), (82, 34), (90, 94), (10, 94)]); arc(d, 32, 8, 68, 56, 180, 360, 6)
    ell(d, 31, 40, 39, 48, CLEAR); ell(d, 61, 40, 69, 48, CLEAR)
@icon('House')
def _(im, d):
    poly(d, [(50, 6), (94, 46), (82, 46), (82, 94), (18, 94), (18, 46), (6, 46)]); rrect(d, 42, 62, 58, 94, 1, CLEAR)
@icon('Stairs')
def _(im, d):
    poly(d, [(8, 22), (30, 22), (30, 40), (52, 40), (52, 58), (74, 58), (74, 76), (94, 76), (94, 94), (8, 94)])
    poly(d, [(60, 8), (90, 38), (78, 40), (90, 52), (72, 50), (74, 38)], W)
@icon('Bed')
def _(im, d):
    rrect(d, 6, 30, 14, 90, 2); rrect(d, 86, 46, 94, 90, 2); rrect(d, 10, 58, 90, 74, 3)
    rrect(d, 16, 44, 40, 60, 6); poly(d, [(42, 50), (86, 50), (86, 60), (42, 60)])
@icon('Syringe')
def _(im, d):
    poly(d, [(60, 22), (78, 40), (40, 78), (22, 60)]); line(d, [(24, 76), (8, 92)], 3)
    line(d, [(70, 30), (86, 14)], 5); line(d, [(78, 8), (92, 22)], 5); line(d, [(52, 22), (78, 48)], 4)
    for k in range(3): line(d, [(44 + k * 8, 44 + k * 8), (50 + k * 8, 38 + k * 8)], 2.5, CLEAR)
@icon('Chevron')
def _(im, d):
    poly(d, [(50, 10), (88, 84), (50, 66), (12, 84)])
@icon('Slide')
def _(im, d):
    ell(d, 14, 34, 34, 54); poly(d, [(30, 52), (56, 58), (88, 52), (92, 62), (58, 74), (34, 72), (20, 84), (12, 76)])
    line(d, [(60, 86), (94, 86)], 4); line(d, [(46, 94), (78, 94)], 3)
@icon('Shove')
def _(im, d):
    rrect(d, 40, 30, 76, 86, 10)
    for x, y0 in ((40, 12), (49.5, 6), (59, 8), (68, 16)): rrect(d, x, y0, x + 8.5, 44, 4.2)
    for y in (40, 56, 72): line(d, [(8, y), (28, y)], 4)
@icon('Dot')
def _(im, d): ell(d, 30, 30, 70, 70)
@icon('Ring')
def _(im, d): ell(d, 6, 6, 94, 94); ell(d, 16, 16, 84, 84, CLEAR)
@icon('Skullish')
def _(im, d):   # "out cold": a heart with a crack
    pts = []
    for i in range(120):
        a = 2 * math.pi * i / 120; s = math.sin(a)
        x = 16 * s * s * s; y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((50 + x * 2.55, 47 + y * 2.55))
    poly(d, pts); line(d, [(52, 22), (42, 40), (56, 50), (44, 66), (52, 86)], 5, CLEAR, None)
@icon('Tv')
def _(im, d):
    rrect(d, 8, 22, 92, 82, 8); rrect(d, 16, 30, 70, 74, 6, CLEAR); ell(d, 76, 36, 86, 46, CLEAR); ell(d, 76, 54, 86, 64, CLEAR)
    line(d, [(36, 6), (50, 22), (66, 8)], 4); rrect(d, 26, 82, 34, 92, 1); rrect(d, 66, 82, 74, 92, 1)
@icon('Kettle')
def _(im, d):
    poly(d, [(26, 36), (68, 36), (76, 88), (18, 88)]); rrect(d, 34, 26, 60, 38, 3); ell(d, 42, 16, 52, 26)
    poly(d, [(70, 46), (92, 34), (94, 42), (74, 62)]); arc(d, 2, 40, 34, 80, 90, 270, 6)
@icon('Radio')
def _(im, d):
    rrect(d, 8, 34, 92, 88, 6); ell(d, 16, 44, 50, 78, CLEAR); ell(d, 22, 50, 44, 72)
    rrect(d, 58, 46, 84, 58, 2, CLEAR); ell(d, 60, 66, 70, 76, CLEAR); ell(d, 74, 66, 84, 76, CLEAR); line(d, [(70, 34), (90, 8)], 3.5)
@icon('Computer')
def _(im, d):
    rrect(d, 12, 10, 88, 66, 6); rrect(d, 20, 18, 80, 58, 3, CLEAR); poly(d, [(42, 66), (58, 66), (62, 80), (38, 80)]); rrect(d, 24, 80, 76, 90, 3)
@icon('Radiator')
def _(im, d):
    for x in range(5): rrect(d, 14 + x * 15, 18, 25 + x * 15, 86, 5)
    line(d, [(8, 30), (92, 30)], 4); line(d, [(8, 76), (92, 76)], 4)
@icon('Sit')
def _(im, d):
    ell(d, 30, 6, 50, 26); poly(d, [(30, 30), (50, 30), (54, 58), (80, 58), (80, 92), (68, 92), (68, 70), (34, 70)])
    line(d, [(14, 40), (14, 92)], 5); line(d, [(14, 74), (60, 74)], 5); line(d, [(60, 74), (60, 92)], 5)

# ------------------------------------------------------------------ key caps (baked tones)
def keycap(label, wide=1, small=False):
    im, d = canvas(wide)
    w = 100 * wide
    k = CELL * SS / 100.0
    def rr(x0, y0, x1, y1, r, fill): d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), r * k, fill=fill)
    rr(6, 10, w - 6, 96, 14, (30, 30, 34, 255))            # the dark body / lower side
    rr(6, 6, w - 6, 86, 14, (118, 118, 124, 255))          # the side skirt
    rr(11, 9, w - 11, 78, 10, (236, 234, 226, 255))        # the top face
    rr(11, 9, w - 11, 30, 10, (250, 249, 244, 255))        # a soft highlight on the upper edge
    rr(11, 20, w - 11, 78, 10, (236, 234, 226, 255))
    size = int((34 if small else 54) * k)
    f = ImageFont.truetype(FONT, size)
    bb = d.textbbox((0, 0), label, font=f)
    d.text(((w * k - (bb[2] - bb[0])) / 2 - bb[0], (87 * k - (bb[3] - bb[1])) / 2 - bb[1]), label, font=f, fill=(34, 34, 38, 255))
    return im
for ch in 'EFADQBVCRWSGHX1234':
    ICONS['Key' + ch] = (keycap(ch), 1)
for name, label in (('KeyShift', 'Shift'), ('KeyCtrl', 'Ctrl'), ('KeyTab', 'Tab'), ('KeySpace', '')):
    im = keycap(label, 2, True)
    if name == 'KeySpace':
        d = ImageDraw.Draw(im); k = CELL * SS / 100.0
        d.line([(60 * k, 38 * k), (60 * k, 52 * k), (140 * k, 52 * k), (140 * k, 38 * k)], fill=(34, 34, 38, 255), width=int(5 * k))
    ICONS[name] = (im, 2)
def mouse(which):
    im, d = canvas()
    rrect(d, 24, 6, 76, 94, 24, (30, 30, 34, 255)); rrect(d, 28, 10, 72, 90, 21, (236, 234, 226, 255))
    line(d, [(50, 10), (50, 44)], 2.5, (60, 60, 66, 255)); line(d, [(28, 44), (72, 44)], 2.5, (60, 60, 66, 255))
    hi = (255, 150, 60, 255)
    if which == 'L':
        d.pieslice(B(28, 10, 72, 54), 180, 270, fill=hi); d.rectangle(B(28, 32, 49, 43), fill=hi)
    else:
        d.pieslice(B(28, 10, 72, 54), 270, 360, fill=hi); d.rectangle(B(51, 32, 72, 43), fill=hi)
    rrect(d, 46, 18, 54, 34, 4, (60, 60, 66, 255))
    return im
ICONS['MouseL'] = (mouse('L'), 1); ICONS['MouseR'] = (mouse('R'), 1)

# stage 37b: at the computer - "type" (a little keyboard) and Enter. New pictures go to the end: the indices of the old ones stay.
def keyboard():
    im, d = canvas(2)
    k = CELL * SS / 100.0
    def rr(x0, y0, x1, y1, r, fill): d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), r * k, fill=fill)
    rr(8, 20, 192, 86, 10, (30, 30, 34, 255)); rr(11, 22, 189, 80, 8, (118, 118, 124, 255))
    for r in range(2):
        for i in range(10):
            x0 = 16 + i * 17.2 + (3 if r == 1 else 0); y0 = 28 + r * 16
            rr(x0, y0, x0 + 13, y0 + 12, 3, (236, 234, 226, 255))
    rr(52, 60, 148, 72, 3, (236, 234, 226, 255))
    return im
ICONS['Keyboard'] = (keyboard(), 2)
ICONS['KeyEnter'] = (keycap('Enter', 2, True), 2)

# ------------------------------------------------------------------ pack
atlas = Image.new('RGBA', (COLS * CELL, ROWS * CELL), (0, 0, 0, 0))
table = []; col = row = 0
for name, (im, wide) in ICONS.items():
    if col + wide > COLS: col = 0; row += 1
    small = im.resize((CELL * wide, CELL), Image.LANCZOS)
    atlas.paste(small, (col * CELL, row * CELL))
    table.append((name, col, row, wide)); col += wide
assert row < ROWS, 'atlas is full'
atlas.save(os.path.join(OUT, 'T_DvorHudAtlas.png'))
# a contact sheet on a dark background for the report / review
sheet = Image.new('RGBA', atlas.size, (26, 28, 32, 255)); sheet.alpha_composite(atlas); sheet.convert('RGB').save(os.path.join(OUT, 'hud_atlas_preview.png'))

lines = ['// Generated by D:\\dvor2007_work\\scripts\\s37_gen_hud_atlas.py - do not edit by hand.',
         '// Stage 37: cells of /Game/Dvor2007/UI/T_DvorHudAtlas (white shapes tinted by the HUD, key caps baked in grey).',
         '#pragma once', '#include "CoreMinimal.h"', '',
         'namespace DvorHud', '{',
         ' constexpr int32 AtlasCols=%d,AtlasRows=%d;' % (COLS, ROWS),
         ' enum EIcon : int32', ' {']
lines += ['  %s,' % n for n, _, _, _ in table] + ['  IconCount', ' };', ' struct FCell { uint8 Col,Row,Wide; };', ' inline const FCell Cells[IconCount]=', ' {']
lines += ['  {%d,%d,%d},   // %s' % (c, r, w, n) for n, c, r, w in table] + [' };', ' inline const TCHAR* const IconNames[IconCount]=', ' {']
lines += ['  TEXT("%s"),' % n for n, _, _, _ in table] + [' };', '}', '']
open(HDR, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
print('icons', len(table), 'rows used', row + 1, 'header', HDR)
