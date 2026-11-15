# Stage 41: short looping clips "Было | Стало" of the hero's moves for the report, from the frame bursts of
# interact_steps_s41_moves_old.txt (the old picture, the same build) and interact_steps_s41_moves.txt (slowed down, the
# hero's own eyes).
#   python -I s41_clips.py [name,name]  -> reports\stage30_combat\img\s41_clip_<name>.webp and auto\s41_clip_<name>_check.jpg
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AUTO = r'D:\dvor2007_work\auto'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
W = 560


def newest(prefix):
    runs = sorted((d for d in glob.glob(os.path.join(AUTO, prefix + '_*')) if os.path.isdir(d) and os.path.exists(os.path.join(d, 'auto_interact.json'))), key=os.path.getmtime)
    return runs[-1] if runs else None


OLD, NEW = newest('s41_old'), newest('s41_after')
# name: (bursts that make the clip, milliseconds per frame, every n-th frame)
CASES = {
    'legA': (['legA'], 80, 1), 'legB': (['legB'], 80, 1), 'legC': (['legC'], 80, 1), 'legHeavy': (['legHeavy'], 80, 1),
    'combo': (['combo', 'combo_b', 'combo_c'], 90, 1),
    'knifeSlash': (['knifeSlash'], 85, 1), 'knifeStab': (['knifeStab'], 85, 1),
    'rifleTake': (['rifleTake'], 90, 1), 'rifleReload': (['rifleReload'], 110, 1),
}
only = [n for n in (sys.argv[1].split(',') if len(sys.argv) > 1 else []) if n]


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def frames_of(run, bursts, step):
    out = []
    for b in bursts:
        out += sorted(glob.glob(os.path.join(run, 'h41_%s_[0-9][0-9].png' % b)))
    return out[::step]


def panel(path, label):
    im = Image.open(path).convert('RGB')
    im = im.resize((W, int(im.size[1] * W / im.size[0])), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = font(24)
    d.rectangle((0, 0, d.textlength(label, font=f) + 22, 38), fill=(0, 0, 0))
    d.text((11, 4), label, font=f, fill=(255, 255, 255))
    return im


if not OLD or not NEW:
    print('runs missing', OLD, NEW)
    sys.exit(1)
print('old', os.path.basename(OLD), 'new', os.path.basename(NEW))
for name, (bursts, ms, step) in CASES.items():
    if only and name not in only:
        continue
    old, new = frames_of(OLD, bursts, step), frames_of(NEW, bursts, step)
    n = min(len(old), len(new))
    if n < 6:
        print(name, 'frames missing', len(old), len(new))
        continue
    frames = []
    for i in range(n):
        a, b = panel(old[i], 'Было'), panel(new[i], 'Стало')
        fr = Image.new('RGB', (W * 2 + 6, a.size[1]), (255, 255, 255))
        fr.paste(a, (0, 0))
        fr.paste(b, (W + 6, 0))
        frames.append(fr)
    durations = [ms] * (n - 1) + [900]          # the last frame is held a little
    out = os.path.join(IMG, 's41_clip_%s.webp' % name)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=72, method=4)
    pick = [frames[k] for k in range(1, n, max(1, n // 8))][:8]
    strip = Image.new('RGB', (pick[0].size[0], sum(p.size[1] for p in pick)))
    y = 0
    for p in pick:
        strip.paste(p, (0, y))
        y += p.size[1]
    strip.save(os.path.join(AUTO, 's41_clip_%s_check.jpg' % name), quality=80)
    print(name, n, 'frames ->', out, '%d KB' % (os.path.getsize(out) // 1024))
