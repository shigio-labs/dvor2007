# Stage 38b: adds the "Этап 38б" section (two fixes after the author played stage 38) right after the stage 38 section.
# Idempotent (markers). Frames: the newest s37r_syringe_* and s37r_takedown_* runs; the "before" frame of the syringe is a
# crop of the stage 38 run s37r_tied_20261115_033633. Test results: D:\dvor2007_work\logs\s38b_regress_final.txt.
import io, re, os, glob
from PIL import Image

REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
RESULTS = r'D:\dvor2007_work\logs\s38b_regress_final.txt'

def newest(pattern, need):
    for d in sorted(glob.glob(os.path.join(AUTO, pattern)), reverse=True):
        if os.path.exists(os.path.join(d, need + '.png')):
            return d
    return None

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
    im.save(os.path.join(IMG, out + '.jpg'), quality=86)

for stale in glob.glob(os.path.join(IMG, 's38b_*.jpg')):
    os.remove(stale)

syr = newest('s37r_syringe_*', 's38y_12_at_neck_side')
tak = newest('s37r_takedown_*', 's35t_00_before')
def y(n): return os.path.join(syr, n + '.png') if syr else None
def t(n): return os.path.join(tak, n + '.png') if tak else None

put(AUTO + r'\s37r_tied_20261115_033633\s38c_06_fall.png', 's38b_was_syringe', (0.06, 0.40, 0.66, 1.0), 960)
for n in ('01_draw_hero', '03_show_hero', '04_show_front', '05_show_right', '07_carry_hero', '09_needle_hero', '11_at_neck_hero', '12_at_neck_side'):
    put(y('s38y_' + n), 's38b_y' + n, None, 960)
put(t('s35t_00_healthy_no_f'), 's38b_fin_no', None, 960)
put(t('s35t_00_before'), 's38b_fin_yes', None, 960)
put(t('s35t_06_neck'), 's38b_fin_neck', None, 960)

def checks(folder):
    p = os.path.join(folder, 'auto_interact.json') if folder else None
    if not p or not os.path.exists(p): return {}
    out = {}
    for m in re.finditer(r'([\w:]+)=(-?[\d.]+) expected', io.open(p, encoding='utf-8', errors='ignore').read()):
        out[m.group(1)] = m.group(2)
    return out
def ru(d, key, digits=1):
    v = d.get(key)
    return '?' if v is None else (('%.' + str(digits) + 'f') % float(v)).replace('.', ',')
cy = checks(syr)

res = {}
if os.path.exists(RESULTS):
    raw = io.open(RESULTS, 'rb').read()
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

def fig(name, cap, cls=''):
    return '<figure><img src="img/%s.jpg" alt="" loading="lazy"><figcaption%s>%s</figcaption></figure>\n' % (name, (' class="%s"' % cls) if cls else '', cap)

s = io.open(REPORT, encoding='utf-8').read()
MARK = '<!-- s38b -->'
if MARK in s:
    a = s.index(MARK); b = s.index('<!-- /s38b -->') + len('<!-- /s38b -->')
    s = s[:a] + s[b:]
    s = s.replace('<!-- /s38 -->\n\n', '<!-- /s38 -->\n')

sec = MARK + """
<h2 id="s38b">Этап 38б (15 ноября): две правки после вашей игры</h2>
<p>Вы написали: «он укол держит очень криво» и «добивание ножом только когда у него уже нету большой части хп». Обе правки проверены в игре.</p>

<h3>Шприц в лапе енота</h3>
<p><b>Что было.</b> Шприц и флакон не лежали в лапах, а висели на постоянном расстоянии от сустава запястья: 12 сантиметров вперёд и 7 вверх, что бы лапа ни делала. Поэтому шприц парил рядом с лапой и торчал под случайным углом.</p>
<p><b>Что стало.</b></p>
<ul>
<li><b>Шприц лежит в лапе</b> — вдоль ладони, между подушечками пальцев, игла выходит за их кончики — и поворачивается вместе с лапой.</li>
<li><b>Он стал крупнее в 1,4 раза:</b> шприц обычного размера в лапе костюма выглядел зубочисткой.</li>
<li><b>Оговорка.</b> У костюмов нет костей пальцев, сомкнуть их вокруг шприца нельзя: он прижат к ладони и стоит между пальцами. Сомкнуть их получится, только если у моделей костюмов появятся кости пальцев, — это отдельная работа над моделями.</li>
<li><b>Пока показывает</b> — игла вверх. <b>Когда подходит</b> — несёт перед собой иглой вверх и вперёд. <b>Когда колет</b> — игла идёт снизу, из‑под подбородка.</li>
<li><b>Енот дотягивается.</b> Раньше рука не доставала до шеи примерно на 30 сантиметров. Теперь он подходит ближе (72 см от стула вместо 95) и наклоняется над вами. За 0,7 секунды до укола остриё в """ + ru(cy, 's38_needle_neck', 0) + """ см от шеи и продолжает сближаться.</li>
<li><b>Флакон</b> стоит на левой ладони, пока енот набирает шприц, потом он убирает его в карман. Раньше флакон висел у бедра рядом с запястьем.</li>
</ul>
<div class="grid">
""" + fig('s38b_was_syringe', 'Было: шприц висит рядом с лапой', 'bad') + fig('s38b_y03_show_hero', 'Стало, вашими глазами: енот показывает шприц', 'good') + \
    fig('s38b_y04_show_front', 'Крупно спереди: шприц зажат между пальцами') + fig('s38b_y05_show_right', 'Крупно сбоку') + \
    fig('s38b_y01_draw_hero', 'Набирает шприц: флакон стоит на левой ладони') + fig('s38b_y07_carry_hero', 'Идёт с иглой') + \
    fig('s38b_y09_needle_hero', 'Игла поднимается к шее') + fig('s38b_y11_at_neck_hero', 'За секунду до укола, вашими глазами') + \
    fig('s38b_y12_at_neck_side', 'За секунду до укола, вид сбоку: игла у шеи') + """</div>

<h3>Добивание ножом — только по ослабленному</h3>
<p><b>Что было.</b> Клавиша F предлагалась почти всегда: при половине здоровья врага, в течение 0,9 секунды после любого удара, после толчка, пинка или парирования и когда враг стоял к вам боком. В драке одно из этих условий выполняется почти постоянно, поэтому любой бой сводился к «ткнул — F».</p>
<p><b>Что стало.</b></p>
<ul>
<li><b>F открывается, когда у врага осталось 40% здоровья или меньше.</b> Ножкой стула это два обычных удара или один с размаха, ножом — три пореза.</li>
<li>Парирование, толчок и пинок сами по себе добивание больше не открывают: они дают время на удары.</li>
<li><b>Оставлено одно исключение:</b> врага, который вас вообще не заметил, по‑прежнему можно зарезать со спины. Если хотите убрать и это — скажите.</li>
<li>Порог меняется без пересборки: консольная команда <code>dvor.kit.finishhp 0.4</code>.</li>
</ul>
<div class="grid">
""" + fig('s38b_fin_no', 'Враг оглушён парированием, но здоров: клавиши F нет, нажатие ничего не делает', 'bad') + \
    fig('s38b_fin_yes', 'У того же врага 30% здоровья: F появилась', 'good') + fig('s38b_fin_neck', 'Добивание') + """</div>

<h3>Проверка этапа 38б</h3>
""" + (("""<p>Новый сценарий «Шприц» снимает лапу крупным планом в четырёх фазах и проверяет, что шприц лежит на лапе и что за 0,7 секунды до укола остриё не дальше 12 см от шеи. Сценарий добивания теперь проверяет и отказ: по здоровому врагу F не предлагается и не срабатывает.</p>
<p><b>Полный прогон на итоговой сборке: """ + ('%d сценариев, %s, провалов: %d' % (len(res), plural(total_ok + total_bad), total_bad)) + (' (' + ', '.join(failed) + ')' if failed else '') + """.</b></p>""") if res else
"""<p class="bad"><b>Полный прогон на итоговой сборке ещё не выполнен.</b></p>""") + """
<!-- /s38b -->
"""
anchor = '<!-- /s38 -->\n'
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + sec)
for old_top in ('<!-- s38top -->', '<!-- s38btop -->'):
    if old_top in s:
        a = s.index(old_top); close = old_top.replace('<!-- ', '<!-- /'); b = s.index(close) + len(close)
        s = s[:a] + s[b:]
top_anchor = '<h2>Почему игра казалась «тормознутой»</h2>'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, '<!-- s38btop --><div class="note"><b>Самое новое — этап 38б:</b> <a href="#s38b" style="color:inherit">шприц лежит в лапе енота, добивание ножом только по ослабленному врагу</a>. Перед ним — <a href="#s38" style="color:inherit">этап 38</a>: герой связан верёвками и сидит лицом к фурри, новый разговор из 22 реплик, ножка стула в голову зайцу на лестнице.</div><!-- /s38btop -->\n' + top_anchor)
# every run of a stage script used to leave one more empty line where the old note stood: keep one
s = re.sub(r'\n{2,}(<!-- s38btop -->)', r'\n\n\1', s)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'scenarios', len(res), 'total', total_ok, total_bad, 'failed', failed, 'missing frames', missing)
print('syringe', syr, 'takedown', tak)
