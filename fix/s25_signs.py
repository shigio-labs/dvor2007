"""Typeset project-owned shop signs; no reference screenshots are used as textures."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import random
out=Path('D:/dvor2007_work/auto/s25/signs');out.mkdir(parents=True,exist_ok=True)
def sign(name,size,bg,lines):
 im=Image.new('RGB',size,bg);d=ImageDraw.Draw(im);rng=random.Random(25)
 for _ in range(14000):
  x=rng.randrange(size[0]);y=rng.randrange(size[1]);v=rng.randrange(-12,13)
  d.point((x,y),tuple(max(0,min(255,c+v)) for c in bg))
 d.rectangle((8,8,size[0]-9,size[1]-9),outline=tuple(int(c*.7) for c in bg),width=5)
 for text,y,fs,font,color in lines:
  f=ImageFont.truetype('C:/Windows/Fonts/'+font,fs)
  d.text((size[0]/2,y),text,font=f,fill=color,anchor='mt',stroke_width=0)
 im.save(out/(name+'.png'))
sign('T_Siksenovochka',(2048,328),(112,30,25),[
 ('Сиксеновочка',40,178,'arialbd.ttf',(234,221,190)),
 ('могнем всех!',239,58,'arial.ttf',(215,197,164))])
sign('T_Pharmacy',(2048,168),(180,181,159),[
 ('АПТЕКА',19,132,'arialbd.ttf',(38,76,41))])
sign('T_PharmacyHours',(512,280),(43,63,45),[
 ('АПТЕКА',25,62,'arialbd.ttf',(211,219,182)),
 ('8:00 — 22:00',130,63,'arial.ttf',(211,219,182)),
 ('без выходных',221,29,'arial.ttf',(205,210,182))])
print(out)
for i,(name,color) in enumerate([('АСПИРИН',(61,100,118)),('ВАТА',(84,113,75)),('БИНТ',(67,87,117)),('АСКОРБИНКА',(153,114,55))]):
 im=Image.new('RGB',(320,400),(218,215,193));d=ImageDraw.Draw(im)
 d.rectangle((0,0,320,65),fill=color);d.rectangle((0,305,320,400),fill=color)
 fs=40 if len(name)<9 else 31;f=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',fs)
 d.text((160,110),name,font=f,fill=(35,40,35),anchor='mt')
 for y in range(190,260,15):d.line((28,y,275 if y%2 else 230,y),fill=(105,107,95),width=2)
 im.save(out/('T_PharmaPack%d.png'%i))
