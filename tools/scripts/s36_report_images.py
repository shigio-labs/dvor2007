# Stage 36: report images. Usage: python s36_report_images.py  (edit PICK below; sources are test screenshots)
import glob, os, sys
from PIL import Image
OUT = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'


def latest(tag):
    d = sorted(glob.glob(os.path.join(AUTO, tag + '_2*')))
    return d[-1] if d else None


def conv(tag, frame, name, crop=None, width=1280):
    d = latest(tag)
    if not d:
        print('MISSING run', tag); return
    p = os.path.join(d, frame + '.png')
    if not os.path.exists(p):
        print('MISSING', p); return
    im = Image.open(p).convert('RGB')
    if crop:
        im = im.crop(crop)
    h = round(im.height * width / im.width)
    im.resize((width, h), Image.LANCZOS).save(os.path.join(OUT, name + '.jpg'), quality=86)
    print('ok', name, im.size)


PICK = [x.split() for x in sys.argv[1:]]
for t in PICK:
    crop = tuple(int(v) for v in t[3].split(',')) if len(t) > 3 else None
    conv(t[0], t[1], t[2], crop)
