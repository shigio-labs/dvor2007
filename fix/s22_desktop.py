from pathlib import Path
import base64,html
from PIL import Image,ImageDraw,ImageFont
# A code-rendered prop UI: period desktop, no interactive OS or external account.
p=Path('E:/dvor2007/fix/s22_generated')
im=Image.open(p/'bliss.jpg').convert('RGB').resize((1024,768));d=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/tahoma.ttf',15);bold=ImageFont.truetype('C:/Windows/Fonts/tahomabd.ttf',19)
labels=['Мой компьютер','Мои документы','Корзина','Internet Explorer','Winamp','S.T.A.L.K.E.R.','Counter-Strike 1.6','Фотографии']
for i,label in enumerate(labels):
 x=34+(i//6)*120;y=24+(i%6)*112
 if i in [1,7]:
  d.rectangle((x,y+9,x+42,y+38),fill='#f4cf60',outline='#987b2a',width=2);d.rectangle((x+2,y+3,x+22,y+13),fill='#e4b643')
 elif i==2:
  d.polygon([(x+5,y+5),(x+35,y+5),(x+30,y+40),(x+10,y+40)],fill='#dae3e8',outline='#637c8c');d.line((x+5,y+8,x+35,y+8),fill='white',width=4)
 elif i==3:
  d.ellipse((x,y,x+40,y+40),fill='#0476db',outline='#b5e5ff',width=3);d.text((x+10,y+1),'e',font=bold,fill='white')
 elif i>=4:
  d.rounded_rectangle((x,y,x+40,y+40),4,fill=['#272d37','#d29f41','#536236'][min(i-4,2)],outline='#e7e1cf',width=2);d.text((x+6,y+8),['W','S','CS'][min(i-4,2)],font=bold,fill='white')
 else:
  d.rectangle((x,y,x+40,y+29),fill='#dedbd3',outline='white',width=2);d.rectangle((x+4,y+4,x+36,y+24),fill='#2e77a8');d.rectangle((x+9,y+32,x+31,y+36),fill='#e8e8dc')
 # Drop shadow keeps icons readable against sky and grass.
 box=d.textbbox((0,0),label,font=font);tx=x+20-(box[2]-box[0])/2
 d.text((tx+1,y+49),label,font=font,fill='#182d23');d.text((tx,y+48),label,font=font,fill='white')
for y in range(736,768):d.line((0,y,1024,y),fill=(28,77+int((768-y)*1.2),209))
d.rounded_rectangle((0,736,103,770),11,fill='#33852d');d.text((30,741),'пуск',font=bold,fill='white')
for x,y,c in [(8,744,'#df4332'),(19,744,'#59bb4a'),(8,755,'#3a8fe5'),(19,755,'#f6d446')]:d.rectangle((x,y,x+8,y+9),fill=c)
d.rectangle((108,741,281,765),fill='#3d82e7',outline='#85b5ff');d.text((123,744),'Winamp',font=font,fill='white')
d.rectangle((914,736,1024,768),fill='#159de2');d.text((927,744),'RU   19:47',font=font,fill='white')
im.save(p/'T_DesktopXP.png')
(p/'DesktopXP_sources.txt').write_text('Bliss photograph: Charles O\'Rear / Microsoft. Source: https://ia601007.us.archive.org/13/items/theoriginalfilesofsomewindowswallpapers/bliss%20600dpi.jpg\nDesktop icons/taskbar composed locally for the requested monitor prop.\n',encoding='utf-8')
