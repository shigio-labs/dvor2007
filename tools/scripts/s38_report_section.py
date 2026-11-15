# Stage 38: adds the "Этап 38" section to the stage report (before "Проверка", after stage 37d) and the note under the
# title. Idempotent (markers). Frames: the newest runs of the two new scenarios (the regression folders s37r_tied_* /
# s37r_stake_* if they exist, the working runs s38c_* / s38s_* otherwise); the "before" frame is the pendulum frame of the
# last captive run on the stage 37d build. The lines of the talk are read from the source (CaptiveScript), so the captions
# cannot drift from the game. Test results: D:\dvor2007_work\logs\s38_regress_final.txt.
import io, re, os, glob
from PIL import Image

REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
SRC = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorPrologue.cpp'
# the full run of 03:27-04:01 with the line of "story" replaced by its rerun (see the head of the file and the text below)
RESULTS = r'D:\dvor2007_work\logs\s38_regress_final2.txt'

def newest(patterns, need):
    """the newest run folder that has the frame `need`"""
    for pat in patterns:
        for d in sorted(glob.glob(os.path.join(AUTO, pat)), reverse=True):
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

tied = newest(['s37r_tied_*', 's38c_*'], 's38c_l22')
stake = newest(['s37r_stake_*', 's38s_*'], 's38s_19_body_top')
old = None
for d in sorted(glob.glob(os.path.join(AUTO, 's37r_captive_20261114_*')), reverse=True):
    if os.path.exists(os.path.join(d, 's37c_01_pendulum_rest.png')):
        old = d; break

# every picture of this section is made here: the old set goes first (a renamed frame must not leave its file behind)
for stale in glob.glob(os.path.join(IMG, 's38_*.jpg')):
    os.remove(stale)

def t(name): return os.path.join(tied, name + '.png') if tied else None
def k(name): return os.path.join(stake, name + '.png') if stake else None

put(os.path.join(old, 's37c_01_pendulum_rest.png') if old else None, 's38_was_view')
for n in ('01_wake_hands', '02_down', '03_down_left', '04_front_top', '05_side', '05b_shins', '06_fall', '07_floor', '08_ropes_top', '09_ropes_fight'):
    put(t('s38c_' + n), 's38_c' + n)
for i in range(1, 23):
    put(t('s38c_l%02d' % i), 's38_l%02d' % i, None, 800)
STAKE = ['01_peek', '02_peek_notice', '03_run', '04_rail', '05_vault', '06_leap', '07_fly', '08_fly', '09_hit', '10_blood',
         '11_fold', '12_tug1', '13_tug2', '14_let_go', '15_rise', '16_after', '17_knife', '18_body', '19_body_top']
BIG = {'01_peek', '09_hit', '12_tug1', '15_rise', '19_body_top'}
for n in STAKE:
    put(k('s38s_' + n), 's38_s' + n, None, 1280 if n in BIG else 800)

# the talk, straight from the source
src = io.open(SRC, encoding='utf-8').read()
a = src.index('CaptiveScript[]'); b = src.index('};', a)
lines = [(w, x.replace('\\"', '"')) for w, x, _ in re.findall(r'\{TEXT\("([^"]*)"\),TEXT\("((?:[^"\\]|\\.)*)"\),(\d)\}', src[a:b])]
assert len(lines) == 22, len(lines)
talk_s = 1.8
for i, (w, x) in enumerate(lines):
    if i == 18: needle_at = talk_s
    talk_s += max(1.5, len(x) / 21.0 + .8) + .15

# numbers of the two new scenarios, from their own reports
def checks(folder):
    p = os.path.join(folder, 'auto_interact.json') if folder else None
    if not p or not os.path.exists(p): return {}
    out = {}
    # "PASS 010_s38_stake_phase s38_stake_phase=1.00 expected 1.00..1.00": the last value of every key
    for m in re.finditer(r'([\w:]+)=(-?[\d.]+) expected', io.open(p, encoding='utf-8', errors='ignore').read()):
        out[m.group(1)] = m.group(2)
    return out
def num(d, key, default='?'):
    return d.get(key, default)
def ru(d, key, digits=1, scale=1.0):
    """a measured value the Russian way: comma, no needless zeros"""
    v = d.get(key)
    if v is None: return '?'
    return (('%.' + str(digits) + 'f') % (float(v) * scale)).replace('.', ',')
def tally(folder):
    """(passed, failed) checks of a run, from its own report"""
    p = os.path.join(folder, 'auto_interact.json') if folder else None
    if not p or not os.path.exists(p): return (0, 0)
    txt = io.open(p, encoding='utf-8', errors='ignore').read()
    return (len(re.findall(r'"PASS ', txt)), len(re.findall(r'"FAIL ', txt)))
def checks_text(folder):
    ok, bad = tally(folder)
    return plural(ok + bad) + (', из них не прошло: %d' % bad if bad else '')
ck, cs = checks(tied), checks(stake)

s = io.open(REPORT, encoding='utf-8').read()
MARK = '<!-- s38 -->'
if MARK in s:
    a = s.index(MARK); b = s.index('<!-- /s38 -->') + len('<!-- /s38 -->')
    s = s[:a] + s[b:]

res = {}
if os.path.exists(RESULTS):
    raw = io.open(RESULTS, 'rb').read()
    enc = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8'
    for line in raw.decode(enc, errors='ignore').splitlines():
        m = re.match(r'\s*(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m: res[m.group(1)] = (int(m.group(2)), int(m.group(3)))
total_ok = sum(v[0] for v in res.values()); total_bad = sum(v[1] for v in res.values())
failed = [k_ for k_, v in res.items() if v[1] > 0]

def plural(n):
    w = 'проверок'
    if n % 10 == 1 and n % 100 != 11: w = 'проверка'
    elif n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14): w = 'проверки'
    return '%d %s' % (n, w)

def fig(name, cap, cls=''):
    return '<figure><img src="img/%s.jpg" alt="" loading="lazy"><figcaption%s>%s</figcaption></figure>\n' % (name, (' class="%s"' % cls) if cls else '', cap)

def esc(x): return x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

talk = ''.join(fig('s38_l%02d' % (i + 1), '<b>%s:</b> %s' % (esc(w), esc(x))) for i, (w, x) in enumerate(lines))

sec = MARK + """
<h2 id="s38">Этап 38 (15 ноября): плен и побег</h2>
<p>Три части: герой по‑настоящему связан, фурри говорят по‑новому, и ваша сцена с ножкой стула на лестнице. Все кадры сняты в игре автотестами.</p>

<h3>Герой связан, стул стоит лицом к фурри</h3>
<p><b>Что было.</b> «Связан» было только словом. В сцене не было ни тела героя, ни верёвок: камера висела над пустым стулом. И вы правы насчёт стула: модель стояла на четверть оборота вбок, то есть герой смотрел на фурри, а стул под ним смотрел в стену.</p>
<p><b>Что стало.</b></p>
<ul>
<li><b>Стул повёрнут</b> передом к фурри, спинка у героя за спиной. Автотест меряет угол между передом стула и направлением на середину группы фурри: """ + ru(ck, 's38_chair_error', 0) + """° (их четверо, стоят полукругом).</li>
<li><b>У героя есть тело.</b> Он сидит на стуле: ноги согнуты, куртка, колени. Опускаете взгляд — видите себя.</li>
<li><b>Шесть обвязок бельевой верёвкой</b> (гиена потом признаётся, что снял её с вашего балкона): запястья с узлом, бёдра к сиденью, живот и грудь к спинке, каждая голень к ножке стула. Всего около """ + ru(ck, 's38_rope_cm', 0, .01) + """ метров верёвки. Верёвки не нарисованы на текстуре — это настоящие витки, которые строятся по телу и по стулу.</li>
<li><b>Герой приходит в себя с опущенной головой:</b> первое, что он видит, — свои связанные руки. Потом голова поднимается, и взгляд ваш.</li>
<li>Когда вы раскачиваете стул, руки напрягаются в верёвке, а тело и верёвки качаются вместе со стулом.</li>
</ul>
<p><b>Оговорка.</b> Верёвки на голенях глазами героя не видны: их закрывают собственные колени, а наклониться привязанный не может. Они видны со стороны (кадр ниже). От первого лица видны запястья, бёдра, живот и грудь.</p>
<div class="shots">
""" + fig('s38_was_view', 'Было (этап 37г): тот же взгляд вперёд. Вниз смотреть было не на что: тела и верёвок в сцене не было', 'bad') + \
    fig('s38_c01_wake_hands', 'Стало. Герой очнулся с опущенной головой: связанные руки, верёвка через бёдра', 'good') + \
    fig('s38_c02_down', 'Взгляд вниз: узел на запястьях, витки через бёдра и живот') + \
    fig('s38_c04_front_top', 'Глазами фурри: стул стоит к ним лицом, герой привязан к спинке, руки связаны') + \
    fig('s38_c05_side', 'Сбоку: связанные запястья, обвязки вокруг живота и груди уходят за спинку стула') + \
    fig('s38_c05b_shins', 'Снизу спереди: голени привязаны к передним ножкам стула') + """</div>

<h3>Разговор фурри</h3>
<p>Разговор написан заново по вашим ответам: енот — участковый врач, который знает Серёгу с детства; Серёга матерится в полную силу; до укола около минуты; про Сашу упоминают. В нём есть все четыре вещи, которые вы просили: <b>объяснение</b> (бригада «Гармонии» прививает дом квартира за квартирой), <b>быт</b> (бельё сложили, молоко убрали), <b>вербовка</b> (должность старшего по подъезду и соцпакет) и <b>личное</b> (Борис Семёнович с третьего участка). Фурри вежливые и заботливые, не ругаются ни разу.</p>
<ul>
<li>Реплик """ + str(len(lines)) + """. От первой до слов «Доктор, прошу» — """ + ('%.0f' % needle_at) + """ секунд, весь разговор — """ + ('%.0f' % talk_s) + """.</li>
<li>Это только субтитры: голосов нет, вы их ещё не выбирали.</li>
<li>Кто говорит, тот кивает и ведёт лапой; гиена хихикает плечами и смотрит на говорящего; енот показывает шприц с первой своей реплики.</li>
<li>На слове «согласие» кот подходит с бланком и протягивает его между лисом и енотом, к лицу героя.</li>
<li><b>Маятник раскачки</b> появляется, когда енот идёт с иглой. Если начать качаться раньше, он появится сразу: дослушивать разговор не обязательно.</li>
<li>После укола сцена начинается не с пробуждения, а со слов лиса «Доктор, прошу»: слушать всё заново не придётся.</li>
</ul>
<p>Ниже все реплики по порядку, кадр на каждую.</p>
<div class="grid">
""" + talk + """</div>

<h3>Стул ломается, верёвки остаются на полу</h3>
<p>Раскачка работает как раньше. При ударе об пол стул ломается, обвязки слабеют и спадают: шесть мотков остаются лежать вокруг обломков. Фурри отшатываются, лис кричит: «Держите его! Нежно!»</p>
<div class="shots">
""" + fig('s38_c06_fall', 'Стул падает набок вместе с героем') + fig('s38_c07_floor', 'На полу: слева внизу — упавшая верёвка, рядом отломанная ножка') + \
    fig('s38_c08_ropes_top', 'Сверху: обломки стула и мотки верёвки') + \
    fig('s38_c09_ropes_fight', 'Герой встал: под ногами обломки и верёвки, в руке ножка стула') + """</div>

<h3>Ваша сцена: ножка стула в голову</h3>
<p>Сцена стоит между зачисткой квартиры и подъездом. Она идёт от первого лица, с руками героя в кадре.</p>
<ul>
<li>Квартира зачищена, ножка в руке. Вы открываете свою дверь (E) — и сцена берёт управление.</li>
<li>Пролётом ниже, спиной к вам, заяц клеит на стену объявление и разглаживает его лапами: «„Уважаемые жильцы! Прививка — это не больно“… Ровненько. Красота.» Серёга: «Красота, блядь.»</li>
<li>Подсказка — картинки: клавиша F и ножка. Если F не нажать, через 10 секунд герой пойдёт сам.</li>
<li>F: два шага, левая рука на перила, прыжок через них. Полёт """ + ru(cs, 's38_stake_flight', 2) + """ секунды: """ + ru(cs, 's38_stake_leap', 1, .01) + """ метра вперёд и """ + ru(cs, 's38_stake_drop', 1, .01) + """ метра вниз, последние мгновения замедлены.</li>
<li>Ножка входит в голову между ушей (промах острия по тесту — """ + ru(cs, 's38_stake_tip_error', 1) + """ см). Кровь на объявление и стену, брызги на экран. Заяц сползает по стене на колени.</li>
<li>Серёга дважды дёргает ножку: «Отдай.» — «Отдай, сука!» Не выходит. «…Ладно. Оставь себе.»</li>
<li>Он встаёт уже с ножом. Ножка остаётся в голове, тело — обычный труп из системы крови: лежит до конца игры, его можно бить и пинать.</li>
<li>Дальше подъезд проходится ножом и руками, как вы и хотели.</li>
</ul>
<p><b>Оговорка.</b> Движения героя и зайца собраны кодом, без захвата движений: настоящая анимация придёт на этапах 39–41.</p>
<div class="shots">
""" + fig('s38_s01_peek', 'Дверь открыта: заяц с объявлением пролётом ниже, подсказка F и ножка') + """</div>
<div class="grid">
""" + fig('s38_s02_peek_notice', 'Заяц разглаживает объявление') + fig('s38_s03_run', 'F: рывок к перилам') + fig('s38_s04_rail', 'У перил: заяц внизу ничего не слышит') + \
    fig('s38_s05_vault', 'Над перилами') + fig('s38_s06_leap', 'В воздухе: ножка занесена над головой') + fig('s38_s07_fly', 'Полёт') + fig('s38_s08_fly', 'Перед ударом: обе руки на ножке, время замедлено') + """</div>
<div class="shots">
""" + fig('s38_s09_hit', 'Удар: ножка в голове, кровь на объявлении') + """</div>
<div class="grid">
""" + fig('s38_s10_blood', 'Кровь') + fig('s38_s11_fold', 'Заяц оседает') + fig('s38_s13_tug2', '«Отдай, сука!»') + fig('s38_s14_let_go', 'Отпустил') + """</div>
<div class="shots">
""" + fig('s38_s12_tug1', 'Серёга тянет ножку обеими руками: «Отдай.»') + fig('s38_s15_rise', '«…Ладно. Оставь себе.»') + """</div>
<div class="grid">
""" + fig('s38_s16_after', 'Управление вернулось') + fig('s38_s17_knife', 'В руке нож, ножки больше нет') + fig('s38_s18_body', 'Тело осталось на коленях у стены') + """</div>
<div class="shots">
""" + fig('s38_s19_body_top', 'Сверху: заяц на коленях под своим объявлением, ножка торчит из головы; в руке героя нож') + """</div>

<h3>Проверка этапа 38</h3>
<p>Два новых сценария: <b>«Связан»</b> (""" + checks_text(tied) + """: верёвки на месте и в кадре, стул лицом к фурри, показаны все """ + str(len(lines)) + """ реплики, бланк кота перед героем, подсказка без слов, после падения шесть мотков на полу) и <b>«Ножка»</b> (""" + checks_text(stake) + """: подсказка F с ножкой, прыжок, попадание, два рывка, ножка осталась в голове, в руке нож, тело на месте, управление возвращено).</p>
""" + (("""<p>Полный прогон на итоговой сборке — """ + str(len(res)) + """ сценариев. 28 прошли сразу. Один сбился, и дело было не в игре: в сценарии «Сюжет» один кадр завис на 1,3 секунды между переносом героя к столу и проверкой подсказки. Первое нажатие E ничего не нашло, и следом не прошли проверки стола и батареи — 8 штук. Повтор этого сценария прошёл целиком: 69 из 69.</p>
<p><b>Итог: """ + ('%d сценариев, %s, провалов: %d' % (len(res), plural(total_ok + total_bad), total_bad)) + (' (' + ', '.join(failed) + ')' if failed else '') + """.</b> Старый сценарий «Плен» теперь ждёт енота с иглой: во время разговора маятника нет, и это тоже проверяется.</p>

<h3>Что нашлось по дороге</h3>
<ul>
<li><b>Тесты «висли» на запуске из‑за окна, которого никто не видит.</b> Когда диск D: занят, служба кэша движка стартует дольше минуты, и движок спрашивает «Ожидать готовности ZenServer?». У тестовой игры нет окна, поэтому вопрос оставался без ответа, а прогон стоял до таймаута. Так же завис по меньшей мере один запуск вечером 14 ноября, после перезагрузки: его журнал обрывается на этом же ожидании. Запускалка теперь сама отвечает «Да» и сообщает о любом другом таком окне.</li>
<li><b>Памяти компьютера не хватает на игру и ещё одну тяжёлую программу сразу.</b> Тестовая игра берёт 12–15 ГБ в первые же секунды. Файл подкачки Windows лежит только на C: и расти ему почти некуда, поэтому рядом с эмулятором Android (5–12 ГБ) игра не помещается: первый запуск регрессии съел диск C: до 213 МБ, и в ту же минуту у вас перезапустился Telegram — по всей видимости, из‑за этого. Теперь регрессия перед каждым сценарием ждёт 14 ГБ свободной памяти и не стартует, пока идёт ваша собственная игра. Надёжное лекарство — файл подкачки на D:, это настройка Windows на вашей стороне.</li>
</ul>""") if res else
"""<p class="bad"><b>Полный прогон на итоговой сборке ещё не выполнен.</b> Кадры выше сняты на предыдущей сборке этого же этапа; последняя правка (кот подходит с бланком) в игре не проверена.</p>""") + """
<!-- /s38 -->
"""
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, sec + anchor)
# (after this script run s38b_report_section.py again: it puts its own note on top and its section after this one)
for old_top in ('<!-- s36top -->', '<!-- s37top -->', '<!-- s37btop -->', '<!-- s37ctop -->', '<!-- s37dtop -->', '<!-- s38top -->', '<!-- s38btop -->'):
    if old_top in s:
        a = s.index(old_top); close = old_top.replace('<!-- ', '<!-- /'); b = s.index(close) + len(close)
        s = s[:a] + s[b:]
top_anchor = '<h2>Почему игра казалась «тормознутой»</h2>'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, '<!-- s38top --><div class="note"><b>Самое новое — этап 38:</b> <a href="#s38" style="color:inherit">герой связан верёвками и сидит лицом к фурри, новый разговор из 22 реплик, ножка стула в голову зайцу на лестнице</a>. Перед ним — <a href="#s37d" style="color:inherit">этап 37г</a>: полоска в дверях магазина, сигарета, поглаживание, столб.</div><!-- /s38top -->\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'scenarios', len(res), 'total', total_ok, total_bad, 'failed', failed, 'missing frames', missing)
print('tied', tied, 'stake', stake, 'old', old)
