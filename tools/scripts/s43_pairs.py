# Stage 43: "was - now" pairs from two game runs of the same step file.
#   python -I s43_pairs.py <dir was> <dir new> <out dir> [name ...]
# For every frame name found in both runs: one picture, the old frame on the left, the new one on the right, captioned.
# Also writes contact sheets of the new frames (sheet_N.jpg, 6 per sheet) for a quick look.
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont

was, new, out = sys.argv[1], sys.argv[2], sys.argv[3]
only = sys.argv[4:]
os.makedirs(out, exist_ok=True)
F = ImageFont.truetype(r'C:\Windows\Fonts\segoeuib.ttf', 30)
f2 = ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf', 22)


def frames(d):
    r = {}
    for p in glob.glob(os.path.join(d, '*.png')) + glob.glob(os.path.join(d, '*.jpg')):
        n = os.path.splitext(os.path.basename(p))[0]
        r[n] = p
    return r


A, B = frames(was) if was != '-' else {}, frames(new)
names = [n for n in sorted(B) if (not only or n in only)]
made = []
for n in names:
    b = Image.open(B[n]).convert('RGB')
    if n in A:
        a = Image.open(A[n]).convert('RGB').resize(b.size)
        W, H = b.size
        im = Image.new('RGB', (W * 2 + 12, H + 56), (24, 22, 20))
        im.paste(a, (0, 56)); im.paste(b, (W + 12, 56))
        d = ImageDraw.Draw(im)
        d.text((16, 8), 'было', font=F, fill=(230, 226, 216)); d.text((W + 28, 8), 'стало', font=F, fill=(255, 150, 200))
        d.text((W - 16, 16), n, font=f2, fill=(150, 145, 135), anchor='ra')
    else:
        im = b
    p = os.path.join(out, n + '.jpg')
    im.save(p, quality=90)
    made.append(p)
# contact sheets of the new frames
per = 6
for s in range(0, len(names), per):
    part = names[s:s + per]
    tw, th = 800, 450
    sh = Image.new('RGB', (tw * 2 + 6, (th + 34) * ((len(part) + 1) // 2)), (24, 22, 20))
    d = ImageDraw.Draw(sh)
    for i, n in enumerate(part):
        im = Image.open(B[n]).convert('RGB').resize((tw, th))
        x, y = (i % 2) * (tw + 6), (i // 2) * (th + 34)
        sh.paste(im, (x, y + 34)); d.text((x + 8, y + 4), n, font=f2, fill=(230, 226, 216))
    sh.save(os.path.join(out, 'sheet_%d.jpg' % (s // per + 1)), quality=88)
print('pairs', len(made), 'sheets', (len(names) + per - 1) // per, '->', out)
