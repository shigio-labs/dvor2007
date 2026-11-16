# Rain pass: "was | now" pictures of the same views (interact_steps_rain_old.txt / _new.txt) and looping clips of the bursts.
#   python -I rain_sheet.py sheet <out.jpg> <view>[,<view>...] [tile width]     rows of was | now for a look at them
#   python -I rain_sheet.py clips                                                -> auto\rain_clip_A.webp / _B.webp (was | now)
# The newest finished rain_old_* / rain_new_* runs are used.
import glob, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

AUTO = r'D:\dvor2007_work\auto'


def newest(tag):
    c = sorted(d for d in glob.glob(os.path.join(AUTO, tag + '_2*')) if os.path.isdir(d) and os.path.exists(os.path.join(d, 'auto_interact.json')))
    return c[-1] if c else None


OLD, NEW = newest('rain_old'), newest('rain_new')


def tile(path, w, text):
    img = cv2.imread(path) if path and os.path.exists(path) else None
    if img is None:
        img = np.full((int(w * 9 / 16), w, 3), 30, np.uint8)
    else:
        img = cv2.resize(img, (w, int(w * 9 / 16)), interpolation=cv2.INTER_AREA)
    cv2.putText(img, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def panel(path, label, w):
    im = Image.open(path).convert('RGB')
    im = im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = font(24)
    d.rectangle((0, 0, d.textlength(label, font=f) + 22, 38), fill=(0, 0, 0))
    d.text((11, 4), label, font=f, fill=(255, 255, 255))
    return im


def clip(letter, out, w=640, ms=90):
    a = sorted(glob.glob(os.path.join(OLD, 'rain_clip%s_[0-9][0-9].png' % letter))) if OLD else []
    b = sorted(glob.glob(os.path.join(NEW, 'rain_clip%s_[0-9][0-9].png' % letter))) if NEW else []
    n = min(len(a), len(b)) if a else len(b)
    if not n:
        print('no frames for clip', letter)
        return
    frames = []
    for i in range(n):
        right = panel(b[i], 'Стало', w)
        if a:
            left = panel(a[i], 'Было', w)
            fr = Image.new('RGB', (w * 2 + 4, left.size[1]), (255, 255, 255))
            fr.paste(left, (0, 0))
            fr.paste(right, (w + 4, 0))
        else:
            fr = right
        frames.append(fr)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=ms, loop=0, quality=80, method=4)
    print(out, n, 'frames', round(os.path.getsize(out) / 1048576.0, 2), 'MB')


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'sheet'
    print('old', OLD and os.path.basename(OLD), 'new', NEW and os.path.basename(NEW))
    if mode == 'clips':
        clip('A', os.path.join(AUTO, 'rain_clip_A.webp'))
        clip('B', os.path.join(AUTO, 'rain_clip_B.webp'))
        return
    outp = sys.argv[2]
    views = [v for v in sys.argv[3].split(',') if v]
    w = int(sys.argv[4]) if len(sys.argv) > 4 else 800
    rows = []
    for v in views:
        a = tile(os.path.join(OLD, 'rain_%s.png' % v) if OLD else None, w, v + '  was')
        b = tile(os.path.join(NEW, 'rain_%s.png' % v) if NEW else None, w, 'now')
        rows.append(np.hstack([a, np.full((a.shape[0], 4, 3), 255, np.uint8), b]))
    cv2.imwrite(outp, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(outp, len(rows), 'rows')


if __name__ == '__main__':
    main()
