# Stage 39: short looping clips "было | стало" for the report, from the frames of interact_steps_s39_clips.txt (a fixed
# camera, one furry passing at the chase speed, old animation then new, 34 frames in slow motion each).
#   python -I s39_clips.py            -> reports\stage30_combat\img\s39_clip_<species>.webp (+ .gif for the chat)
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AUTO = r'D:\dvor2007_work\auto'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
runs = sorted(d for d in glob.glob(os.path.join(AUTO, 's39_clips_*')) if os.path.isdir(d))
if not runs:
    print('no s39_clips run')
    sys.exit(1)
RUN = runs[-1]
W = 560


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def panel(path, label):
    im = Image.open(path).convert('RGB')
    im = im.resize((W, int(im.size[1] * W / im.size[0])), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = font(24)
    d.rectangle((0, 0, d.textlength(label, font=f) + 22, 38), fill=(0, 0, 0))
    d.text((11, 4), label, font=f, fill=(255, 255, 255))
    return im


for sp in ('bear', 'fox', 'cat'):
    old = sorted(glob.glob(os.path.join(RUN, 's39c_%s_0_*.png' % sp)))
    new = sorted(glob.glob(os.path.join(RUN, 's39c_%s_1_*.png' % sp)))
    n = min(len(old), len(new))
    if n < 8:
        print(sp, 'frames missing', len(old), len(new))
        continue
    frames = []
    for i in range(n):
        a, b = panel(old[i], 'Было'), panel(new[i], 'Стало')
        fr = Image.new('RGB', (W * 2 + 6, a.size[1]), (255, 255, 255))
        fr.paste(a, (0, 0))
        fr.paste(b, (W + 6, 0))
        frames.append(fr)
    out = os.path.join(IMG, 's39_clip_%s.webp' % sp)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=85, loop=0, quality=72, method=4)
    gif = os.path.join(AUTO, 's39_clip_%s.gif' % sp)
    small = [f.resize((f.size[0] * 3 // 4, f.size[1] * 3 // 4), Image.LANCZOS).convert('P', palette=Image.ADAPTIVE, colors=128) for f in frames]
    small[0].save(gif, save_all=True, append_images=small[1:], duration=85, loop=0, optimize=True)
    print(sp, n, 'frames ->', out, '%d KB' % (os.path.getsize(out) // 1024), '| gif %d KB' % (os.path.getsize(gif) // 1024))
    # a still strip of the same pass for a quick look
    pick = [frames[k] for k in range(2, n, max(1, n // 5))][:5]
    strip = Image.new('RGB', (pick[0].size[0], sum(p.size[1] for p in pick)))
    y = 0
    for p in pick:
        strip.paste(p, (0, y))
        y += p.size[1]
    strip.save(os.path.join(AUTO, 's39_clip_%s_check.jpg' % sp), quality=80)
