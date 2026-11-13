"""Build a compact contact sheet and evidence report from actual game captures."""
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
import json
out=Path(r'D:\dvor2007_work\auto\s19')
shots=Path(r'D:\dvor2007_work\auto\s19_verified2_20261110_232804')
names=[('s19_desk.png','Квартира — рабочий стол'),('s19_fridge_open.png','Кухня — рабочий холодильник'),('s19_swing.png','Двор — качели'),('s19_parking.png','Двор — парковка')]
sheet=Image.new('RGB',(1600,960),(22,25,30))
font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',22)
draw=ImageDraw.Draw(sheet)
for i,(filename,title) in enumerate(names):
    x=(i%2)*800;y=(i//2)*480
    draw.text((x+14,y+8),title,font=font,fill=(235,237,240))
    sheet.paste(ImageOps.fit(Image.open(shots/filename).convert('RGB'),(800,450)),(x,y+30))
sheet.save(out/'result.jpg',quality=94)
print(out/'result.jpg')
