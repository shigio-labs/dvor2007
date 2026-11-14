# Contact sheet: python s37c_sheet.py <out.jpg> <cols> <cell_width> <file> [file...]
import sys, os
from PIL import Image, ImageDraw
out, cols, cw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = sys.argv[4:]
ims = []
for f in files:
    im = Image.open(f).convert('RGB')
    ch = int(im.height * cw / im.width)
    im = im.resize((cw, ch), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    name = os.path.splitext(os.path.basename(f))[0]
    d.rectangle([0, 0, 9 * len(name) + 10, 18], fill=(0, 0, 0))
    d.text((5, 3), name, fill=(255, 255, 0))
    ims.append(im)
rows = (len(ims) + cols - 1) // cols
ch = max(i.height for i in ims)
sheet = Image.new('RGB', (cols * cw, rows * ch), (20, 20, 20))
for n, im in enumerate(ims):
    sheet.paste(im, ((n % cols) * cw, (n // cols) * ch))
sheet.save(out, quality=88)
print(out, sheet.size)
