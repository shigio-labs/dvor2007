# Stage 37: contact sheet of pictures (for reviewing many captures at once).
#   python s37_sheet.py <out.jpg> <cols> <cell_w> <glob or files...>
import glob, os, sys
from PIL import Image, ImageDraw
out, cols, cw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = []
for a in sys.argv[4:]:
    files += sorted(glob.glob(a)) if any(ch in a for ch in '*?') else [a]
ims = [Image.open(f).convert('RGB') for f in files]
ch = int(cw * ims[0].height / ims[0].width)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * cw, rows * (ch + 18)), (20, 20, 22))
d = ImageDraw.Draw(sheet)
for i, (im, f) in enumerate(zip(ims, files)):
    x, y = (i % cols) * cw, (i // cols) * (ch + 18)
    sheet.paste(im.resize((cw, ch), Image.LANCZOS), (x, y))
    d.text((x + 4, y + ch + 2), os.path.basename(f)[:60], fill=(230, 230, 200))
sheet.save(out, quality=88)
print(out, sheet.size, len(ims))
