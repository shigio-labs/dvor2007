from PIL import Image,ImageDraw,ImageFont
import os,wave,math,struct,json
out='D:/dvor2007_work/auto/s26/generated';os.makedirs(out,exist_ok=True)
font='C:/Windows/Fonts/arial.ttf';bold='C:/Windows/Fonts/arialbd.ttf'
def card(name,size,lines,bg=(235,231,214),fg=(32,32,27),bar=True):
 im=Image.new('RGB',size,bg);d=ImageDraw.Draw(im)
 if bar:d.rectangle((0,0,size[0],int(size[1]*.12)),fill=(142,24,30))
 for text,fs,y in lines:
  f=ImageFont.truetype(bold if fs>26 else font,fs);w=d.textbbox((0,0),text,font=f)[2];d.text(((size[0]-w)/2,y),text,font=f,fill=fg)
 im.save(out+'/'+name+'.png')
card('T_S26_Welcome',(1024,256),[('СИКСЕНОВОЧКА',80,45),('могнем всех!',36,145)],(139,24,29),(245,236,218),False)
card('T_S26_Cashier',(512,256),[('СИКСЕНОВОЧКА',32,40),('НАТАЛЬЯ',60,100),('кассир',27,181)])
card('T_S26_Cash1',(512,256),[('КАССА  1',80,64),('РАБОТАЕТ',36,170)])
card('T_S26_Food',(1024,180),[('БАКАЛЕЯ  •  КОНСЕРВЫ',62,65)])
card('T_S26_Drinks',(1024,180),[('НАПИТКИ  •  МОЛОКО',62,65)])
card('T_S26_Bread',(512,180),[('ХЛЕБ',74,58)])
card('T_S26_Service',(512,192),[('СЛУЖЕБНОЕ',48,46),('ПОМЕЩЕНИЕ',48,104)])
card('T_S26_Hours',(512,640),[('СИКСЕНОВОЧКА',40,110),('8:00 — 22:00',64,220),('БЕЗ ВЫХОДНЫХ',35,330),('Добро пожаловать!',29,460)])
card('T_S26_Notice',(512,640),[('УГОЛОК ПОКУПАТЕЛЯ',31,70),('Книга отзывов — у кассы',27,145),('Пожалуйста, сохраняйте чек',25,215),('Администратор: Наталья',25,285),('Магазин открыт ежедневно',25,355),('Сиксеновочка • 2007',29,510)])
card('T_S26_Register',(512,384),[('СИКСЕНОВОЧКА',27,35),('КАССА 01    СМЕНА 118',23,90),('Товар             Цена',22,140),('Ожидание покупателя',24,205),('F2 ТОВАР    F10 ИТОГ',22,300)],(16,48,58),(164,216,201),False)
products=[('beer','Дворовое 0,5 л','40',4000),('bread','Хлеб пшеничный','14',1400),('milk','Молоко 1 л','25',2500),('fish','Сардины 240 г','35',3500),('apple','Яблоки 500 г','18',1800),('juice','Сок 1 л','30',3000),('soda','Сода пищевая','7',700)]
for id,n,p,k in products:
 card('T_S26_Price_'+id,(512,220),[(n,31,38),(p+' руб.',73,96)])
card('T_S26_Receipt',(256,512),[('СИКСЕНОВОЧКА',22,45),('КАССА 01',20,100),('КАССИР НАТАЛЬЯ',17,145),('КАССОВЫЙ ЧЕК',21,215),('СПАСИБО',28,340),('ЗА ПОКУПКУ!',23,386)],(226,225,207),(35,36,32),False)
with wave.open(out+'/S_Scanner.wav','wb') as f:
 f.setnchannels(1);f.setsampwidth(2);f.setframerate(22050)
 f.writeframes(b''.join(struct.pack('<h',int(5500*math.sin(2*math.pi*1750*i/22050)*min(1,i/150,(2205-i)/300))) for i in range(2205)))
json.dump(products,open(out+'/products.json','w'),ensure_ascii=False)
print('shop signs, price cards, register display and scanner sound written')
