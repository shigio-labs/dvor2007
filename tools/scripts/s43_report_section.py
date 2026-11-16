# Stage 43 (2026-11-16): adds the section "Этап 43: хорошие модели вместо простых" to the stage report (before "Проверка")
# and a note under the title. Idempotent (markers). Text: s43_report_text.html, {{...}} filled here.
# Frames: the newest finished runs s43_yard_new / s43_yard_was / s43_inside_new / s43_inside_was;
# frame rate: s43_fps_new / s43_fps_was (the stage 42 view steps with their three measuring points);
# facts: auto\mdl_ue_finish.json, auto\mdl_credits.json, the newest logs\regress_s43_*.txt.
#   python -I s43_report_section.py
import glob, io, json, os, re, sys
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
LOGS = r'D:\dvor2007_work\logs'
missing = []


def newest(tag):
    c = sorted(d for d in glob.glob(os.path.join(AUTO, tag + '_2*')) if os.path.isdir(d) and os.path.exists(os.path.join(d, 'auto_interact.json')))
    return c[-1] if c else None


YN, YW, IN, IW = newest('s43_yard_new'), newest('s43_yard_was'), newest('s43_inside_new'), newest('s43_inside_was')
FN, FW = newest('s43_fps_new'), newest('s43_fps_was')


def num(v, fmt='%.0f'):
    return (fmt % v).replace('.', ',')


def plural(n, one, few, many):
    k = n % 100
    if 11 <= k <= 14:
        return many
    return one if n % 10 == 1 else few if 2 <= n % 10 <= 4 else many


def put(run, frame, out, width=1100):
    p = os.path.join(run, frame + '.png') if run else None
    if not p or not os.path.exists(p):
        missing.append(out)
        return False
    im = Image.open(p).convert('RGB')
    im = im.resize((width, int(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(IMG, out + '.jpg'), quality=86)
    return True


def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)


def pair(run_w, run_n, frame, was, now):
    put(run_w, 's43_' + frame, 's43_%s_was' % frame)
    put(run_n, 's43_' + frame, 's43_%s_now' % frame)
    return '<div class="pair">\n' + fig('s43_%s_was' % frame, 'Было: ' + was) + fig('s43_%s_now' % frame, 'Стало: ' + now) + '</div>\n'


# ---- numbers
fin = json.load(io.open(os.path.join(AUTO, 'mdl_ue_finish.json'), encoding='utf-8'))
cred = json.load(io.open(os.path.join(AUTO, 'mdl_credits.json'), encoding='utf-8'))
n_keys = len(set(re.search(r'/Models43/([^/]+)/', r['path']).group(1) for r in fin))
disk = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(r'E:\dvor2007\Dvor2007\Content\Dvor2007\Models43') for f in fs) / 1e9

jn = json.load(open(os.path.join(FN, 'auto_interact.json'), encoding='utf-8')) if FN else {}
jw = json.load(open(os.path.join(FW, 'auto_interact.json'), encoding='utf-8')) if FW else {}
parts, worst = [], None
for tag, title in (('yard_fire', 'у горящей машины'), ('yard_along', 'проезд вдоль дома, у кордона'), ('yard_long', 'двор в длину, у фургона')):
    if tag in jn and tag in jw:
        a, b = jw[tag]['avg_fps'], jn[tag]['avg_fps']
        parts.append('%s — %s %s в секунду (со старыми моделями %s)' % (title, num(b), plural(int(round(b)), 'кадр', 'кадра', 'кадров'), num(a)))
        d = (a - b) / a * 100 if a > 0 else 0
        worst = d if worst is None else max(worst, d)
if parts:
    cost_note = 'Замер в трёх точках двора во время вспышки, орда придержана: ' + '; '.join(parts) + '. '
    if worst is not None and worst < 1:
        cost_note += 'Разницы нет.'
        cost_short = 'На частоту кадров это не повлияло.'
    else:
        cost_note += 'Новые модели стоят около %s%% частоты кадров.' % num(worst)
        cost_short = 'Цена — около %s%% частоты кадров во дворе.' % num(worst)
else:
    cost_note, cost_short = 'Нет данных замера.', ''
    missing.append('fps')

reg = sorted(glob.glob(os.path.join(LOGS, 'regress_s43_*.txt')), key=os.path.getmtime)
last = {}
if reg:
    for line in io.open(reg[-1], encoding='utf-8-sig', errors='replace').read().splitlines():
        m = re.match(r'^(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m:
            last[m.group(1)] = (int(m.group(2)), int(m.group(3)))
scen, total, failed = len(last), sum(p + f for p, f in last.values()), sum(f for p, f in last.values())
bad = [n for n, (p, f) in last.items() if f]
test = ('Новый сценарий «models» в наборе автотестов: модели включены, ни одна не потерялась, фургон вспышки находится и после замены, '
        'команда <code>dvor.models 0</code> убирает всё поставленное и возвращает прежние модели, обратно — ставит снова — %s. ' % (
            ('%d из %d' % (last['models'][0], sum(last['models']))) if 'models' in last else 'нет данных'))
test += ('Полная регрессия с включёнными моделями: %d %s, %d %s, не прошло %d%s.' % (
    scen, plural(scen, 'сценарий', 'сценария', 'сценариев'), total, plural(total, 'проверка', 'проверки', 'проверок'), failed, (' (' + ', '.join(bad) + ')') if bad else '')) if scen else 'Полная регрессия: нет данных.'
if not scen:
    missing.append('regression')

rows = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>\n' % (c['name'], c['author'], c['library'], c['license']) for c in cred)
credits = '<table>\n<tr><th>Модель</th><th>Автор</th><th>Откуда</th><th>Лицензия</th></tr>\n' + rows + '</table>\n'

sec = io.open(os.path.join(HERE, 's43_report_text.html'), encoding='utf-8').read()
put(YN, 's43_chassis', 's43_chassis_now')
fill = {
    '{{N_MODELS}}': '%d' % len(cred),
    '{{N_KEYS}}': '%d' % n_keys,
    '{{N_GOODS}}': '%d' % sum(1 for e in json.load(io.open(r'E:\dvor2007\Dvor2007\Config\DvorModels.json', encoding='utf-8'))['place'] if e['id'].startswith('g') and e['id'][1:2].isdigit() and e['group'] == 'shop' and 'gond' not in e['id']),
    '{{COST_SHORT}}': cost_short,
    '{{COST_NOTE}}': cost_note,
    '{{DISK_GB}}': num(disk, '%.1f'),
    '{{CREDITS}}': credits,
    '{{TEST_NOTE}}': test,
    '{{PAIR_VAN}}': pair(YW, YN, 'van', 'фургон развозки и розовые кубики', 'настоящий «каблучок», бутылки на ящиках'),
    '{{PAIR_NEXIA}}': pair(YW, YN, 'nexia', 'седан в ряду', 'тот же ряд'),
    '{{PAIR_MOSKVICH}}': pair(YW, YN, 'moskvich', 'машина у дальнего проезда', '«Москвич»'),
    '{{PAIR_NIVA2}}': pair(YW, YN, 'niva2', '«Нива»', '«Нива»'),
    '{{PAIR_ZAZ}}': pair(YW, YN, 'zaz', '«Запорожец»', '«Запорожец»'),
    '{{PAIR_VAZ2104}}': pair(YW, YN, 'vaz2104', '«четвёрка» за кордоном', '«четвёрка»'),
    '{{PAIR_BENCH}}': pair(YW, YN, 'bench2', 'скамейка на острове двора', 'скамейка с бетонными боковинами'),
    '{{PAIR_PICNIC}}': pair(YW, YN, 'picnic', 'остров двора', 'стол на острове'),
    '{{PAIR_TREE}}': pair(YW, YN, 'tree', 'газон у дома', 'обрезанный тополь'),
    '{{PAIR_BAGS}}': pair(YW, YN, 'bags', 'урна у подъезда', 'мешки у урны'),
    '{{PAIR_CRASH}}': pair(YW, YN, 'crash', 'авария перед подъездом', 'те же две машины — новые'),
    '{{PAIR_CORDON}}': pair(YW, YN, 'cordon', 'кордон', 'конусы и бетонный блок перед заграждением'),
    '{{PAIR_CORDON_SIDE}}': pair(YW, YN, 'cordon_side', 'прожектор — мачта из цилиндров', 'прожектор на строительной треноге'),
    '{{PAIR_BEHIND}}': pair(YW, YN, 'behind', 'за заграждением', 'бетонный блок, рупор, тренога'),
    '{{PAIR_CRATES}}': pair(YW, YN, 'crates', 'бутылки «НЯ!» на розовых кубиках', 'на пластиковых ящиках'),
    '{{FIG_CHASSIS}}': fig('s43_chassis_now', 'За кордоном: обгоревший остов'),
    '{{PAIR_SHOP_WIDE}}': pair(IW, IN, 'shop_wide', 'магазин от входа', 'стеллажи из сборных секций'),
    '{{PAIR_SHOP_GONDOLA}}': pair(IW, IN, 'shop_gondola', 'стеллаж из досок', 'стеллаж с ценниками, пакеты и банки'),
    '{{PAIR_SHOP_AISLE}}': pair(IW, IN, 'shop_aisle', 'проход между стеллажами', 'проход между стеллажами'),
    '{{PAIR_SHOP_BREAD}}': pair(IW, IN, 'shop_bread', 'хлебная полка', 'хлебная полка, на средней — чёрный хлеб'),
    '{{PAIR_FLAT_CHAIR}}': pair(IW, IN, 'flat_chair', 'стул на кухне', 'венский стул'),
    '{{PAIR_STAIRS_DOOR}}': pair(IW, IN, 'stairs_door', 'дверь соседей', 'железная дверь'),
    '{{PAIR_STAIRS_PANEL}}': pair(IW, IN, 'stairs_panel', 'щиток — плоская коробка', 'щиток со счётчиком'),
}
for key, val in fill.items():
    sec = sec.replace(key, val)
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- s43 -->', '<!-- /s43 -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- s43top -->', '<!-- /s43top -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- s42top -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Самое новое — этап 43, хорошие модели вместо простых:</b> <a href="#s43" style="color:inherit">машины, скамейки, кордон, ящики у фургона, стеллажи магазина — было и стало</a>.</div>' + TOPEND + '\n' + top_anchor)
s = s.replace('<b>Самое новое — этап 42, вспышка во дворе:</b>', '<b>Этап 42, вспышка во дворе:</b>')
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'yard', YN and os.path.basename(YN), YW and os.path.basename(YW), 'inside', IN and os.path.basename(IN), IW and os.path.basename(IW),
      'fps', FN and os.path.basename(FN), FW and os.path.basename(FW), 'regression', scen, total, failed, bad, 'missing', missing, 'unfilled', left)
print(cost_note)
