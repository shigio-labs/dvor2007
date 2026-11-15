# Stage 41: adds the section "Этап 41" to the stage report (before "Проверка", i.e. after the second wave of scans) and a
# note under the title. Idempotent (markers). Text: s41_report_text.html next to this file, {{...}} filled here.
# Clips: reports\stage30_combat\img\s41_clip_<name>.webp (made by s41_clips.py). Numbers: the DVOR_KITVIS lines of the
# newest s41_old and s41_after runs (the same step lines, the old and the new picture on one build). Facts for the test
# paragraph: auto\s41_facts.json.
import io, os, re, sys, glob, json

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
LOGS = r'D:\dvor2007_work\logs'
AUTO = r'D:\dvor2007_work\auto'


def newest_log(tag):
    """The log of the newest run of that tag that reached its end."""
    c = sorted(glob.glob(os.path.join(LOGS, 'auto_%s_*.log' % tag)), key=os.path.getmtime, reverse=True)
    for p in c:
        s = io.open(p, encoding='utf-8', errors='replace').read()
        if 'DVOR_AUTO WRITTEN' in s:
            return p, s
    return None, ''


def swings(text):
    return [(int(m.group(1)), float(m.group(2)), float(m.group(3))) for m in re.finditer(r'DVOR_KITVIS swing=(\d+) vis=\d out=([\d.]+) seen=([\d.]+)', text)]


po, so = newest_log('s41_old')
pn, sn = newest_log('s41_after')
O, N = swings(so), swings(sn)
# the order of the swings in interact_steps_s41_moves.txt: A | A B | A B C | heavy | A B C (the combo) | slash stab.
# The swing filmed on its own is the last of its group.
ROWS = [('Ножка: удар справа', 0), ('Ножка: обратный удар', 2), ('Ножка: широкий удар', 5), ('Ножка: тяжёлый удар', 6), ('Нож: рез', 10), ('Нож: укол', 11)]
missing = []


def num(v, fmt):
    return (fmt % v).replace('.', ',')


rows = ''
for title, i in ROWS:
    if i >= len(O) or i >= len(N) or O[i][0] != N[i][0]:
        missing.append(title)
        rows += '<tr><td>%s</td><td>нет данных</td><td>нет данных</td></tr>\n' % title
        continue
    rows += '<tr><td>%s</td><td>%s → %s</td><td>%s → %s</td></tr>\n' % (title, num(O[i][1], '%.2f'), num(N[i][1], '%.2f'),
                                                                     num(O[i][2] * 100, '%.0f %%'), num(N[i][2] * 100, '%.0f %%'))


def clip(name, cap):
    p = os.path.join(IMG, 's41_clip_%s.webp' % name)
    if not os.path.exists(p):
        missing.append('clip ' + name)
        return ''
    return '<figure><img src="img/s41_clip_%s.webp" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)


facts = {}
fp = os.path.join(AUTO, 's41_facts.json')
if os.path.exists(fp):
    facts = json.load(open(fp, encoding='utf-8'))
sec = io.open(os.path.join(HERE, 's41_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{CLIP_LEGA}}': clip('legA', 'Первый удар связки: справа сверху вниз налево'),
    '{{CLIP_LEGB}}': clip('legB', 'Второй: обратный, слева направо'),
    '{{CLIP_LEGC}}': clip('legC', 'Третий: широкий, через весь кадр'),
    '{{CLIP_COMBO}}': clip('combo', 'Вся связка подряд: как удары переходят один в другой'),
    '{{CLIP_HEAVY}}': clip('legHeavy', 'Тяжёлый удар двумя руками сверху'),
    '{{CLIP_SLASH}}': clip('knifeSlash', 'Рез ножом'),
    '{{CLIP_STAB}}': clip('knifeStab', 'Укол ножом'),
    '{{CLIP_TAKE}}': clip('rifleTake', 'Автомат берут в руки'),
    '{{CLIP_RELOAD}}': clip('rifleReload', 'Перезарядка (замедлена вдвое)'),
    '{{NUM_ROWS}}': rows,
}.items():
    sec = sec.replace(key, val)
for k, v in facts.items():
    sec = sec.replace('{{%s}}' % k, str(v))
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- s41 -->', '<!-- /s41 -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- s41top -->', '<!-- /s41top -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- scan2top -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Этап 41, руки героя и оружие:</b> <a href="#s41" style="color:inherit">взмахи, которые видно, подъём и перезарядка автомата — ролики «было и стало» и замер</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'old', os.path.basename(po) if po else None, len(O), 'new', os.path.basename(pn) if pn else None, len(N), 'missing', missing, 'unfilled', left)
print(rows)
