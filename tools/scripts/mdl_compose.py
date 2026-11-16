# Puts the preview renders of one model on a neutral background side by side (view A, view B, grey shape).
#   python -I mdl_compose.py <prefix> <out.jpg> [width]
import os, sys
from PIL import Image

pre, out = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 1800
parts = [p for p in (pre + '_a.png', pre + '_b.png', pre + '_clay.png') if os.path.exists(p)]
tiles = []
for p in parts:
    im = Image.open(p).convert('RGBA')
    bg = Image.new('RGBA', im.size, (196, 198, 202, 255))
    # a soft floor tone under the horizon line keeps the model from floating
    bg.alpha_composite(im)
    tiles.append(bg.convert('RGB'))
tw = W // len(tiles)
th = int(tiles[0].size[1] * tw / tiles[0].size[0])
sh = Image.new('RGB', (tw * len(tiles), th), (196, 198, 202))
for i, t in enumerate(tiles):
    sh.paste(t.resize((tw, th), Image.LANCZOS), (i * tw, 0))
sh.save(out, quality=88)
print(out, sh.size)
