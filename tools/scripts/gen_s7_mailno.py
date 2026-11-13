import os, sys
sys.path.insert(0, r"E:\dvor2007\Dvor2007\Kit\Tools")
import gen_textures as G
from PIL import Image, ImageDraw
OUT = r"D:\dvor2007_work\s7_tex"
for n in range(37, 55):
    img = Image.new("RGB", (128, 80), (226, 222, 205)); d = ImageDraw.Draw(img)
    d.rectangle([2, 2, 125, 77], outline=(70, 70, 66), width=4)
    G.text_center(d, (6, 4, 122, 76), str(n), G.F("sans_bold", 56), (18, 18, 20))
    img.save(os.path.join(OUT, "T_S7_MailNo_%d.png" % n))
os.remove(os.path.join(OUT, "T_S7_MailNumbers.png"))
print(len(os.listdir(OUT)))
