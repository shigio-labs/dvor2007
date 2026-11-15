# Этап 40: короткие зацикленные ролики «Было | Стало» для отчёта из кадров interact_steps_s40_clips.txt
# (одна и та же сцена: сначала старые клипы, потом библиотека движений; замедлено).
#   python -I s40_clips.py [имя,имя]   -> reports\stage30_combat\img\s40_clip_<имя>.webp, auto\s40_clip_<имя>.gif и _check.jpg
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AUTO = r'D:\dvor2007_work\auto'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
runs = sorted((d for d in glob.glob(os.path.join(AUTO, 's40_clips_*')) if os.path.isdir(d)), key=os.path.getmtime)
if not runs:
    print('no s40_clips run')
    sys.exit(1)
RUN = runs[-1]
W = 560
# имя: (обрезка кадра x0,y0,x1,y1 в долях, длительность кадра мс)
CASES = {
    'fox_hook': ((0.08, 0.0, 0.88, 0.9), 85), 'fox_jab': ((0.08, 0.0, 0.88, 0.9), 85), 'bear_charged': ((0.1, 0.0, 0.9, 0.9), 85),
    'cat_scratch': ((0.08, 0.0, 0.88, 0.9), 85), 'hare_cross': ((0.08, 0.0, 0.88, 0.9), 85),
    'hit_heavy': ((0.25, 0.0, 0.95, 0.9), 95), 'hit_back': ((0.25, 0.0, 0.95, 0.9), 95), 'hit_head': ((0.25, 0.0, 0.95, 0.9), 95),
    'death_front': ((0.05, 0.05, 0.95, 0.95), 90), 'death_back': ((0.05, 0.05, 0.95, 0.95), 90), 'death_light': ((0.05, 0.05, 0.95, 0.95), 90),
    'sprint_fox': ((0.0, 0.0, 1.0, 1.0), 85), 'sprint_bear': ((0.0, 0.0, 1.0, 1.0), 85),
}
only = [n for n in (sys.argv[1].split(',') if len(sys.argv) > 1 else []) if n]


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def panel(path, label, crop):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im = im.resize((W, int(im.size[1] * W / im.size[0])), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = font(24)
    d.rectangle((0, 0, d.textlength(label, font=f) + 22, 38), fill=(0, 0, 0))
    d.text((11, 4), label, font=f, fill=(255, 255, 255))
    return im


for name, (crop, ms) in CASES.items():
    if only and name not in only:
        continue
    # кадры случая берутся из самого свежего прогона, где он снят (случаи можно переснимать по одному)
    run = next((r for r in reversed(runs) if os.path.exists(os.path.join(r, 'c_%s_1_01.png' % name))), RUN)
    old = sorted(glob.glob(os.path.join(run, 'c_%s_0_[0-9][0-9].png' % name)))
    new = sorted(glob.glob(os.path.join(run, 'c_%s_1_[0-9][0-9].png' % name)))
    n = min(len(old), len(new))
    if n < 8:
        print(name, 'frames missing', len(old), len(new))
        continue
    frames = []
    for i in range(n):
        a, b = panel(old[i], 'Было', crop), panel(new[i], 'Стало', crop)
        fr = Image.new('RGB', (W * 2 + 6, a.size[1]), (255, 255, 255))
        fr.paste(a, (0, 0))
        fr.paste(b, (W + 6, 0))
        frames.append(fr)
    # последний кадр держится подольше
    durations = [ms] * (n - 1) + [900]
    out = os.path.join(IMG, 's40_clip_%s.webp' % name)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=72, method=4)
    gif = os.path.join(AUTO, 's40_clip_%s.gif' % name)
    small = [f.resize((f.size[0] * 3 // 4, f.size[1] * 3 // 4), Image.LANCZOS).convert('P', palette=Image.ADAPTIVE, colors=128) for f in frames]
    small[0].save(gif, save_all=True, append_images=small[1:], duration=durations, loop=0, optimize=True)
    pick = [frames[k] for k in range(1, n, max(1, n // 7))][:7]
    strip = Image.new('RGB', (pick[0].size[0], sum(p.size[1] for p in pick)))
    y = 0
    for p in pick:
        strip.paste(p, (0, y))
        y += p.size[1]
    strip.save(os.path.join(AUTO, 's40_clip_%s_check.jpg' % name), quality=80)
    print(name, n, 'frames ->', out, '%d KB' % (os.path.getsize(out) // 1024), '| gif %d KB' % (os.path.getsize(gif) // 1024))
