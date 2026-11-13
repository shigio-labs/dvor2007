# Stage 7 notice / mailbox-number textures (original, fictional text). Grok Bot 2026-11-08
import os, sys
sys.path.insert(0, r"E:\dvor2007\Dvor2007\Kit\Tools")
import gen_textures as G
from PIL import Image, ImageDraw
OUT = r"D:\dvor2007_work\s7_tex"; os.makedirs(OUT, exist_ok=True)
def paper(w, h, seed, tint=(236, 232, 218)):
    img = Image.new("RGB", (w, h), tint)
    return G.grime(img, seed, strength=0.12, scale=40, dark=(150, 140, 115))
def notice(name, title, lines, seed, w=620, h=880, tint=(236, 232, 218)):
    img = paper(w, h, seed, tint); d = ImageDraw.Draw(img)
    G.text_center(d, (20, 30, w - 20, 130), title, G.F("sans_bold", 64), (25, 25, 30))
    y = 170
    for ln in lines:
        d.text((44, y), ln, font=G.F("sans", 34), fill=(35, 35, 40)); y += 52
    for k in range(3):     # tape corners
        pass
    img.save(os.path.join(OUT, name + ".png"))
notice("T_S7_Notice_Voda", "ОБЪЯВЛЕНИЕ", ["Уважаемые жильцы!", "12 ноября с 9:00 до 17:00", "будет отключена", "горячая вода", "в связи с ремонтом", "теплотрассы.", "", "                ЖЭУ-4"], 11)
notice("T_S7_Notice_Sobranie", "СОБРАНИЕ", ["жильцов подъезда №2", "в воскресенье в 18:00", "у 1-го подъезда.", "Повестка:", " - замена почтовых", "   ящиков", " - уборка лестниц", "        Старший по дому"], 12, tint=(240, 236, 205))
notice("T_S7_Notice_Hand", "Пропал кот!", ["рыжий, отзывается", "на Барсик.", "Нашедшему", "вознаграждение.", "", "тел. 52-17-08"], 13, h=700, tint=(244, 244, 238))
W, H = 6 * 128, 3 * 64
img = Image.new("RGB", (W, H), (226, 222, 205)); d = ImageDraw.Draw(img)
for r in range(3):
    for c in range(6):
        n = r * 6 + c + 1 + 36
        G.text_center(d, (c * 128 + 6, r * 64 + 4, c * 128 + 122, r * 64 + 60), str(n), G.F("sans_bold", 46), (20, 20, 22))
        d.rectangle([c * 128 + 2, r * 64 + 2, c * 128 + 125, r * 64 + 61], outline=(90, 90, 85), width=3)
img.save(os.path.join(OUT, "T_S7_MailNumbers.png"))
print("ok", os.listdir(OUT))
