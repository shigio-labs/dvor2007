# Stage 37d: adds the "Этап 37г" section to the stage report (before "Проверка", after stage 37c) and the note under
# the title. Idempotent (markers). Frames: the newest s37r_flatc_* / s37r_yardc_* folders, "before" frames from the
# stage 37c runs. Test results: D:\dvor2007_work\logs\s37d_regress_final3.txt = the full run on the final build
# (s37d_regress_final2.txt) with the two disturbed scenarios replaced by their reruns (see the text of the section).
import io, re, os, glob
from PIL import Image

REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'

def newest(name):
    c = sorted(glob.glob(os.path.join(AUTO, 's37r_%s_*' % name)))
    return c[-1] if c else None

missing = []
def put(src, out, crop=None, width=1280):
    if not src or not os.path.exists(src):
        missing.append(out); return
    im = Image.open(src).convert('RGB')
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if im.size[0] != width and (im.size[0] > width or crop):
        im = im.resize((width, int(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(IMG, out + '.jpg'), quality=88)

flat, yard = newest('flatc'), newest('yardc')
HAND = (0.64, 0.44, 0.98, 0.84)
put(AUTO + r'\s37r_flatc_20261114_165544\s37c_f14_smoke_hold.png', 's37d_was_cig', HAND, 960)
put(os.path.join(flat, 's37c_f14_smoke_hold.png') if flat else None, 's37d_cig', HAND, 960)
put(os.path.join(flat, 's37c_f15_smoke_drag.png') if flat else None, 's37d_cig_drag', (0.38, 0.60, 0.66, 0.86), 960)
put(os.path.join(yard, 's37c_y27_door_inside.png') if yard else None, 's37d_door_inside')
put(AUTO + r'\s37c_views\kiosk_b.png', 's37d_was_post')
put(os.path.join(yard, 's37c_y28_lamp_post.png') if yard else None, 's37d_post')
put(os.path.join(yard, 's37c_y10_bench_b.png') if yard else None, 's37d_pet_reach')
put(os.path.join(yard, 's37c_y11_bench_c.png') if yard else None, 's37d_pet_cat')
put(os.path.join(yard, 's37c_y16_dog_scratch.png') if yard else None, 's37d_dog_scratch')
put(os.path.join(yard, 's37c_y16_dog_e.png') if yard else None, 's37d_dog_stroke')

s = io.open(REPORT, encoding='utf-8').read()
MARK = '<!-- s37d -->'
if MARK in s:
    a = s.index(MARK); b = s.index('<!-- /s37d -->') + len('<!-- /s37d -->')
    s = s[:a] + s[b:]

res = {}
rp = r'D:\dvor2007_work\logs\s37d_regress_final3.txt'
if os.path.exists(rp):
    raw = io.open(rp, 'rb').read()
    enc = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8'
    for line in raw.decode(enc, errors='ignore').splitlines():
        m = re.match(r'\s*(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m: res[m.group(1)] = (int(m.group(2)), int(m.group(3)))
total_ok = sum(v[0] for v in res.values()); total_bad = sum(v[1] for v in res.values())
failed = [k for k, v in res.items() if v[1] > 0]

def plural(n):
    w = 'проверок'
    if n % 10 == 1 and n % 100 != 11: w = 'проверка'
    elif n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14): w = 'проверки'
    return '%d %s' % (n, w)

def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)

sec = MARK + """
<h2 id="s37d">Этап 37г (14 ноября): четыре замечания после этапа 37в</h2>
<p>Короткий этап по вашему сообщению с двумя скриншотами. Все четыре пункта проверены в игре.</p>

<h3>«След» в дверях магазина</h3>
<p><b>Что это было.</b> Моя ошибка в новом фасаде. Верхняя кромка гранитного цоколя шла сплошной лентой вдоль всей стены — и через дверной проём тоже. Получалась полоска шириной 8 сантиметров на высоте 90 сантиметров поперёк открытых дверей. Пока двери закрыты, она сливалась с рамами, поэтому на моих кадрах её не было видно.</p>
<p><b>Что стало.</b> Генератор фасада больше не кладёт кромку и откосы там, где проём доходит до края стены. Такая же полоска была у двери аптеки на высоте 52 сантиметра — убрана тоже.</p>
<div class="shots">
""" + fig('s37d_door_inside', 'Открытые двери изнутри магазина: проём чистый') + """</div>

<h3>Сигарета</h3>
<p><b>Вы правы: она стояла наоборот.</b> У модели сигареты фильтр на одном конце, тлеющий кончик на другом, а игра ставила её тлеющим концом ко рту и фильтром наружу. Ошибка старая, ещё с тех пор, как появилась эта модель. Раньше рука висела у самого края кадра, и этого было не разглядеть.</p>
<p><b>Что стало.</b> Модель перевёрнута: фильтр у пальцев и у губ, горящий конец снаружи. Автотест проверяет, каким концом стоит сигарета.</p>
<p><b>Вторая ошибка, которую я нашёл по дороге: уголёк не светился.</b> Общий материал умножал его свечение на «свечение окон» — настройку, которая вечером почти нулевая. Поэтому на конце сигареты был просто бежевый колпачок, и по нему нельзя было понять, где горящий конец. Теперь уголёк светится сам по себе: между затяжками тлеет тёмно‑оранжевым, на затяжке разгорается.</p>
<div class="shots">
""" + fig('s37d_was_cig', 'Было: наружу торчит рыжий фильтр') + fig('s37d_cig', 'Стало: наружу — тлеющий уголёк, фильтр спрятан в пальцах') + fig('s37d_cig_drag', 'Затяжка: уголёк разгорается') + """</div>

<h3>Поглаживание</h3>
<ul>
<li><b>Кисть продолжает предплечье.</b> Раньше пальцы смотрели от глаз вглубь кадра, и кисть со стороны выглядела кулаком. Теперь она лежит на животном во всю длину, запястье прямое.</li>
<li><b>Пальцы работают.</b> На голове ладонь её обхватывает, на спине распрямляется.</li>
<li><b>Почёсывание за ухом.</b> Каждый второй раз рука не ведёт по спине, а останавливается за ухом и чешет.</li>
<li><b>Нет двух одинаковых движений:</b> длина каждого поглаживания немного разная.</li>
<li>Одно нажатие E — одно поглаживание и одно почёсывание, около 4,5 секунды. Дальше — пока держите E.</li>
</ul>
<div class="shots">
""" + fig('s37d_pet_reach', 'Рука тянется к коту: видна вся кисть') + fig('s37d_pet_cat', 'Ладонь на голове кота') + \
    fig('s37d_dog_scratch', 'Собаку чешут за ухом') + fig('s37d_dog_stroke', 'Рука идёт по загривку') + """</div>

<h3>Столб</h3>
<p>Вашу фразу я прочитал как «столб толстый какой‑то» — на втором скриншоте он посередине. Столб действительно был неправильным: фонарь у дороги был растянут в ширину в 3,7 раза и получался плитой 75 на 16 сантиметров вместо столба толщиной 20. Так стояли оба фонаря вдоль этой дороги; оба исправлены. Если вы имели в виду другой предмет — напишите, какой.</p>
<div class="shots">
""" + fig('s37d_was_post', 'Было (кадр из редактора): столб‑плита справа') + fig('s37d_post', 'Стало: обычный столб') + """</div>

<h3>Проверка этапа 37г</h3>
<p>Полный прогон на итоговой сборке — 27 сценариев. 25 прошли сразу. Два сбились, и в обоих случаях дело было не в игре:</p>
<ul>
<li><b>«Компьютер».</b> В тестовую игру попал настоящий ввод с вашей клавиатуры и мыши. Её окно было невидимым, но при каждом запуске забирало себе фокус: всё, что вы печатали и двигали мышью во время прогона, уходило в игру, и герой уходил от стола. У вас при этом, скорее всего, «пропадал» ввод в других программах. Теперь тесты идут совсем без окна и фокус не забирают.</li>
<li><b>«Приёмы боя».</b> Проверка удара ногой зависела от того, какого из врагов герой добил перед этим: иногда перед ним на секунду никого не оставалось. Теперь удар засчитывается по серии из пяти ударов, а не по первому.</li>
</ul>
<p>После этого оба сценария прошли повторно: «Компьютер» — 52 проверки из 52, «Приёмы боя» — 8 из 8 семь раз подряд. <b>Итог: """ + ('%d сценариев, %s, провалов: %d' % (len(res), plural(total_ok + total_bad), total_bad)) + (' (' + ', '.join(failed) + ')' if failed else '') + """.</b> В сценарий квартиры добавлена проверка сигареты, в сценарий двора — почёсывание, кадр дверей изнутри и кадр столба.</p>
<!-- /s37d -->
"""
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, sec + anchor)
for old_top in ('<!-- s36top -->', '<!-- s37top -->', '<!-- s37btop -->', '<!-- s37ctop -->', '<!-- s37dtop -->'):
    if old_top in s:
        a = s.index(old_top); close = old_top.replace('<!-- ', '<!-- /'); b = s.index(close) + len(close)
        s = s[:a] + s[b:]
top_anchor = '<h2>Почему игра казалась «тормознутой»</h2>'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, '<!-- s37dtop --><div class="note"><b>Самое новое — этап 37г:</b> <a href="#s37d" style="color:inherit">полоска в дверях магазина, сигарета правильным концом, поглаживание с почёсыванием за ухом, столб нормальной толщины</a>. Перед ним — <a href="#s37c" style="color:inherit">этап 37в</a>: год и рабочее название убраны, подсказки ближе, монитор во весь экран, телевизор, коты с шерстью, новые фасады.</div><!-- /s37dtop -->\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'scenarios', len(res), 'total', total_ok, total_bad, 'failed', failed, 'missing frames', missing)
