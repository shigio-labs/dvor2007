# Stage 37b: adds the "Этап 37б" section to the stage report (before "Проверка", after stage 37) and the note under the
# title. Idempotent (markers). Frames: the newest run folder of every scenario (s37r_<name>_*), converted to JPG.
# Test results: D:\dvor2007_work\logs\s37b_regress_final.txt. Sound sources: gen\s37b_audio\out\_credits.json.
import io, re, os, glob, json, html
from PIL import Image

REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'

def newest(name):
    c = sorted(glob.glob(os.path.join(AUTO, 's37r_%s_*' % name)))
    return c[-1] if c else None

missing = []
def frame(scenario, shot, out, crop=None):
    d = newest(scenario)
    src = os.path.join(d, shot + '.png') if d else None
    if not src or not os.path.exists(src):
        missing.append('%s/%s' % (scenario, shot)); return
    im = Image.open(src).convert('RGB')
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if im.size[0] > 1280:
        im = im.resize((1280, int(im.size[1] * 1280 / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(IMG, out + '.jpg'), quality=88)

for sc, shot, out in (
        ('desk', 's37b_d01_desk_from_room', 's37b_desk_room'), ('desk', 's37b_d02_desktop', 's37b_desk_desktop'), ('desk', 's37b_d04_satoshi', 's37b_desk_satoshi'),
        ('desk', 's37b_d05_deleted', 's37b_desk_deleted'), ('desk', 's37b_d06_icq', 's37b_desk_icq'), ('desk', 's37b_d08_chat_done', 's37b_desk_chat'),
        ('pets', 's37b_p01_hood_cat', 's37b_cat_hood'), ('pets', 's37b_p02_stroke_cat', 's37b_cat_stroke'), ('pets', 's37b_p18_trot_a', 's37b_cat_trot'),
        ('pets', 's37b_p09_dog_barks', 's37b_dog_barks'), ('pets', 's37b_p10_dog_close', 's37b_dog_close'), ('pets', 's37b_p11_stroke_dog', 's37b_dog_stroke'),
        ('door', 's37b_t01_inside', 's37b_door_inside'), ('door', 's37b_t02_black', 's37b_door_black'), ('door', 's37b_t03_outside', 's37b_door_outside'),
        ('door', 's37b_t06_shop_doors_open', 's37b_shop_doors'), ('door', 's37b_s01_hall', 's37b_shop_hall'), ('door', 's37b_s02_aisle', 's37b_shop_aisle'),
        ('door', 's37b_s04_shelf_close', 's37b_shop_shelf'), ('door', 's37b_s03_fridges', 's37b_shop_fridges'), ('door', 's37b_s05_freezer', 's37b_shop_freezer'),
        ('door', 's37b_s06_lockers', 's37b_shop_lockers'), ('door', 's37b_s07_promo', 's37b_shop_promo')):
    frame(sc, shot, out)

s = io.open(REPORT, encoding='utf-8').read()
MARK = '<!-- s37b -->'
if MARK in s:
    a = s.index(MARK); b = s.index('<!-- /s37b -->') + len('<!-- /s37b -->')
    s = s[:a] + s[b:]

res = {}
rp = r'D:\dvor2007_work\logs\s37b_regress_final.txt'
if os.path.exists(rp):
    raw = io.open(rp, 'rb').read()
    enc = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8'
    for line in raw.decode(enc, errors='ignore').splitlines():
        m = re.match(r'\s*(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m: res[m.group(1)] = (int(m.group(2)), int(m.group(3)))

def reaches_fight(name):
    logs = sorted(glob.glob('D:/dvor2007_work/logs/auto_s37r_%s_*.log' % name))
    if not logs: return False
    return 'DVOR_STORY fight spawned=4' in io.open(logs[-1], encoding='utf-8', errors='ignore').read()

def cell(name):
    if name not in res:
        return '<td class="bad">не запускался</td>'
    ok, bad = res[name]
    if ok + bad == 0:
        return '<td class="good">доходит до драки, четверо врагов</td>' if reaches_fight(name) else '<td class="bad">не дошёл до драки</td>'
    return '<td class="%s">%d / %d</td>' % ('good' if bad == 0 else 'bad', ok, ok + bad)

def row(title, name):
    return '<tr><td>%s</td>%s</tr>\n' % (title, cell(name))

total_ok = sum(v[0] for v in res.values()); total_bad = sum(v[1] for v in res.values())

def plural(n):
    w = 'проверок'
    if n % 10 == 1 and n % 100 != 11: w = 'проверка'
    elif n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14): w = 'проверки'
    return '%d %s' % (n, w)

def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)

credits = []
cp = r'D:\dvor2007_work\gen\s37b_audio\out\_credits.json'
if os.path.exists(cp):
    credits = json.load(io.open(cp, encoding='utf-8'))
credit_rows = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>CC0 1.0</td><td><a href="%s">страница записи</a></td></tr>\n' % (
    html.escape(c['what']), html.escape(c['author']), html.escape(c['title']), html.escape(c['url'])) for c in credits)

sec = MARK + """
<h2 id="s37b">Этап 37б (14 ноября): правки после вашей игры</h2>
<p>Сделано по вашим замечаниям после первого запуска этапа 37 и по просьбе про компьютер. Всё проверено автотестами в настоящей игре, кадры сняты там же.</p>

<h3>«Звук воды» при ходьбе и настоящая сигнализация</h3>
<ul>
<li><b>Что это было.</b> Шаги во дворе я синтезировал как «мокрый асфальт» — со всплеском на каждом шаге. Отсюда вода при ходьбе. Вторая причина — фон дождя: в нём звенели «капли», как из крана.</li>
<li><b>Что стало.</b> Шаги нарезаны из настоящих записей и различаются по полу: линолеум в квартире, бетон с эхом в подъезде, асфальт во дворе, плитка в магазине — по пять вариантов на каждый. Фон дождя переделан: ровный шум без звонкой капели.</li>
<li><b>Сигнализация</b> теперь настоящая: запись классической шеститональной сирены (вой, «кряканье», «пиу‑пиу» и остальные). Она орёт 17 секунд вместо 12, чтобы успела сменить мелодию, отвечает эхом от домов и глушится двойным «пиком» брелка — тоже записанным.</li>
<li>Заодно записями заменены мяуканье, шипение, лай; добавлены мурчание, скулёж, частое дыхание и обнюхивание собаки.</li>
</ul>
<p>Все записи — с сайта Freesound, лицензия Creative Commons 0: можно использовать в коммерческой игре без указания авторства. Список с авторами и ссылками лежит и в репозитории: <code>tools/audio_sources_s37b.md</code>.</p>
<table><tr><th>Что это в игре</th><th>Автор</th><th>Запись</th><th>Лицензия</th><th>Источник</th></tr>
""" + credit_rows + """</table>
<div class="note"><b>Чего здесь нет.</b> Дождь остался синтезированным: разрешение на скачивание вы давали для сигнализации, шагов, кота и собаки, и настоящий дождь я без спроса не брал. Скажете — заменю и его.</div>

<h3>Коты и собака: скелеты, анимация, можно гладить</h3>
<ul>
<li><b>Почему кот «убегал в машину».</b> Раньше животные были неподвижными моделями, которые скользили по земле к заданной точке. У кота на капоте эта точка лежала за машиной — он ехал сквозь неё.</li>
<li><b>Теперь у котов и собаки есть скелет.</b> Двигаются голова, шея, спина, уши, хвост, у идущего кота — все четыре лапы. Анимация считается в игре, готовых роликов нет.</li>
<li><b>Кот на капоте и кот у шин никуда не убегают.</b> Смотрят на героя, отворачиваются, шевелят ушами, здороваются коротким «мрр». Шипят, если нестись на них бегом.</li>
<li><b>Кот на скамейке</b> уходит своими лапами, только если на него бежать: спрыгивает, идёт шагом или рысью, останавливается и оглядывается. Потом возвращается. Если подойти шагом — остаётся.</li>
<li><b>Гладить — клавиша E.</b> Взгляд наклоняется к животному, рука героя ведёт от головы по спине. Гладит, пока держите E, но не меньше трёх секунд. Кот подставляет голову и мурчит. Серёга: «Мурчит. Хоть кому‑то сегодня хорошо».</li>
<li><b>Собака</b> издалека лает всем телом и гремит цепью. Если подойти спокойно — замолкает, принюхивается, скулит и даёт себя погладить: прижимает уши, метёт хвостом, часто дышит. После этого на героя больше не лает. Серёга: «Хороший пёс. Просто цепь короткая».</li>
</ul>
<div class="shots">
""" + fig('s37b_cat_hood', 'Кот на капоте смотрит на героя; подсказка: E и ладонь') + fig('s37b_cat_stroke', 'Рука героя гладит кота, кот тянется головой к ладони') + \
    fig('s37b_cat_trot', 'Кот со скамейки уходит своими лапами (здесь — рысью вдоль стены)') + fig('s37b_dog_barks', 'Собака лает на чужого') + \
    fig('s37b_dog_close', 'Подошли спокойно: замолчала, смотрит снизу вверх') + fig('s37b_dog_stroke', 'Собаку можно погладить') + """</div>
<div class="note"><b>Честно о качестве.</b> Модели прежние (сгенерированные), скелеты и походку я делал сам. Вблизи видна «колючая» шерсть моделей, походка — расчётная, не снятая с живого кота. Если захотите лучше, нужны новые модели животных с готовой анимацией.</div>

<h3>Дверь подъезда: всегда с загрузкой</h3>
<ul>
<li>Клавиша E на уличной двери подъезда больше не открывает створку. Экран темнеет, крутится знак загрузки, слышны домофон, замок и удар тяжёлой двери — и герой стоит по другую сторону. Работает в обе стороны, занимает две секунды.</li>
<li>Возвращение из магазина и выход во двор после драки ведут в свои сюжетные загрузки, как раньше.</li>
</ul>
<div class="shots">
""" + fig('s37b_door_inside', 'В подъезде у двери: E и значок двери') + fig('s37b_door_black', 'Переход: чёрный экран и знак загрузки') + fig('s37b_door_outside', 'Герой уже во дворе, спиной к двери') + """</div>

<h3>Компьютер: почта, письмо от Сатоси и аська</h3>
<ul>
<li><b>E у компьютера</b> — герой подсаживается к монитору. Мышь двигает указатель по рабочему столу, левая кнопка нажимает. Встать — снова E.</li>
<li><b>Почта.</b> Четыре письма 2007 года: «Однокашники.ру», Толян про долг, «работа на дому» и письмо от Satoshi Nakamoto на ломаном русском — про электронные деньги без банка, которые первым участникам достанутся бесплатно.</li>
<li><b>Серёга не верит:</b> «Деньги без банка, монеты бесплатно… Ага. Нигерийский принц в копии не стоит?» Кнопка «Удалить» подсвечивается, письмо уходит в корзину: «Очередной лохотрон». Ответить и открыть вложение он отказывается.</li>
<li><b>Аська.</b> Через несколько секунд раздаётся «о‑оу» и всплывает окно: Саша спрашивает, жив ли он, зовёт в магазин и уточняет про вечернее кино. Ответы набираются любыми клавишами — буквы появляются по мере нажатий, Enter отправляет. Если не печатать, герой допечатает сам.</li>
<li>В конце Саша убегает к покупателям. Серёга: «Ждёт. Надо же, кто‑то ждёт». Значки рабочего стола тоже отвечают репликами, Winamp включает музыку.</li>
</ul>
<div class="shots">
""" + fig('s37b_desk_room', 'Стол героя: монитор теперь живой') + fig('s37b_desk_desktop', 'Рабочий стол: указатель, значки «Почта» и «Аська»') + \
    fig('s37b_desk_satoshi', 'Письмо от Satoshi Nakamoto') + fig('s37b_desk_deleted', 'Письмо удалено') + fig('s37b_desk_icq', 'Аська: пишет Саша, справа подсказка «печатай»') + \
    fig('s37b_desk_chat', 'Переписка закончена') + """</div>
<div class="note"><b>Мелочи.</b> Звук мессенджера — свой, похожий по настроению: настоящий звук ICQ чужой, брать его нельзя. Письмо Сатоси в 2007 году — допущение: настоящее появилось осенью 2008‑го. Сцена необязательная: её можно пропустить.</div>

<h3>Магазин: супермаркет у дома</h3>
<ul>
<li><b>Двери раздвижные и автоматические.</b> Разъезжаются, когда кто‑то подходит с любой стороны, и закрываются следом. Нажимать ничего не нужно.</li>
<li><b>Поверхности с текстурами:</b> плитка на полу, белый кафель по низу стен, крашеная штукатурка выше, подвесной потолок.</li>
<li><b>Стеллажи</b> стали белыми, с перфорированной задней стенкой. По кромкам полок — ценники, жёлтые с «АКЦИЕЙ».</li>
<li><b>Товары вместо коробок:</b> сахар, гречка, рожки, чипсы «Хруст», печенье «К чаю», чай «Бодрый», шоколад «Сластёна», сок «Сады», кефир. Марки выдуманные. Пустые места на полках заполнены.</li>
<li><b>Новое в зале:</b> два морозильных ларя, камеры хранения, терминал оплаты мобильной связи, паллета лимонада с жёлтым ценником. В холодильниках холодный свет, слышен их гул.</li>
<li><b>Касса с Сашей, её стол и голос не тронуты.</b></li>
</ul>
<div class="shots">
""" + fig('s37b_shop_doors', 'Двери разъехались сами') + fig('s37b_shop_hall', 'Зал от входа') + fig('s37b_shop_aisle', 'Проход между стеллажами, в конце — морозильный ларь') + \
    fig('s37b_shop_shelf', 'Полки с товарами и ценниками') + fig('s37b_shop_fridges', 'Холодильник с молочкой') + fig('s37b_shop_freezer', 'Морозильный ларь') + \
    fig('s37b_shop_lockers', 'Камеры хранения и терминал оплаты') + fig('s37b_shop_promo', 'Паллета с акцией') + """</div>

<h3>Проверка этапа 37б</h3>
<p>Полная регрессия: """ + ('%d сценариев, %s, провалов: %d.' % (len(res), plural(total_ok + total_bad), total_bad)) + """</p>
<table><tr><th>Сценарий</th><th>Проверки</th></tr>
"""
sec += row('Компьютер: почта и аська (новый)', 'desk')
sec += row('Животные: поглаживание, походка, собака (новый)', 'pets')
sec += row('Дверь подъезда, шаги по полам, магазин (новый)', 'door')
sec += row('Пробуждение', 'wake')
sec += row('Мирная глава: квартира, балкон, двор, магазин', 'story')
sec += row('HUD: варианты цели, легенда клавиш', 'hud')
sec += row('HUD в драке, кровь по краям', 'fighthud')
sec += row('HUD в плену', 'captive')
sec += row('Магазин: покупка у Саши', 'shop')
sec += row('Плен: раскачка', 'rock')
sec += row('Плен: падение', 'fall')
sec += row('Кровь и следы', 'gore')
sec += row('Приёмы ближнего боя', 'moves')
sec += row('Добивание ножом', 'takedown')
sec += row('Автомат', 'gun')
sec += row('Розовый мир', 'kawaii')
sec += row('Руки', 'hands')
sec += row('Пиво и «Гармония»', 'vice')
sec += row('Подкат', 'slide')
sec += row('Расчленение', 'dismember')
sec += row('Руки: хват ножки и ножа', 'handsview')
sec += row('Подъезд', 'stairs')
sec += row('Двор с ордой', 'yard')
sec += row('Скользкая кровь', 'slip')
sec += row('Гибель во дворе', 'yarddeath')
sec += """</table>
<!-- /s37b -->
"""
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, sec + anchor)
for old_top in ('<!-- s36top -->', '<!-- s37top -->', '<!-- s37btop -->'):
    if old_top in s:
        a = s.index(old_top); close = old_top.replace('<!-- ', '<!-- /'); b = s.index(close) + len(close)
        s = s[:a] + s[b:]
top_anchor = '<h2>Почему игра казалась «тормознутой»</h2>'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, '<!-- s37btop --><div class="note"><b>Самое новое — этап 37б:</b> <a href="#s37b" style="color:inherit">правки после вашей игры: настоящие звуки, живые коты и собака, загрузка на двери подъезда, компьютер с почтой и аськой, магазин как супермаркет</a>. Перед ним — <a href="#s37" style="color:inherit">этап 37</a>.</div><!-- /s37btop -->' + chr(10) + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'scenarios', len(res), 'total', total_ok, total_bad, 'missing frames', missing)
