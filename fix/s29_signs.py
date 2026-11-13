from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
out=Path('D:/dvor2007_work/auto/s29/generated')
def sign(name,w,h,lines,bg,fg):
 im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
 for s,size,y in lines:
  f=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size);bb=d.textbbox((0,0),s,font=f);d.text(((w-bb[2])/2,y),s,font=f,fill=fg)
 im.save(out/(name+'.png'))
sign('T_Pharmacy29',2048,256,[('АПТЕКА',193,12)],(222,222,214),(178,19,39))
sign('T_PharmacyHours29',384,512,[('АПТЕКА',44,42),('8:00 — 22:00',44,165),('ЕЖЕДНЕВНО',30,265),('Добро пожаловать',25,405)],(229,228,212),(31,69,45))
sign('T_Tea29',512,96,[('ЧАЙ   18-00',56,14)],(229,220,184),(40,31,26))
