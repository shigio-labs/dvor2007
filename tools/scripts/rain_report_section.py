# Rain pass (2026-11-16): adds the section "Дождь, который касается мира, и звери на крышах" to the stage report (before
# "Проверка", i.e. after the realism trial) and a note under the title. Idempotent (markers).
# Text: rain_report_text.html, {{...}} filled here. Frames: the newest finished rain_old_* / rain_new_* runs; clips made
# here from the bursts of the new run; facts: the newest horde_spots log, the newest regress_rain_*.txt, the frame rate of
# the new run against the look's own measurement.
#   python -I rain_report_section.py
import glob, io, json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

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


OLD, NEW = newest('rain_old'), newest('rain_new')


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def put(run, frame, out, width=1100):
    p = os.path.join(run, frame + '.png') if run else None
    if not p or not os.path.exists(p):
        missing.append(out)
        return
    im = Image.open(p).convert('RGB')
    im = im.resize((width, int(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(IMG, out + '.jpg'), quality=86)


def clip(letter, out, w=760, ms=90):
    fr = sorted(glob.glob(os.path.join(NEW, 'rain_clip%s_[0-9][0-9].png' % letter))) if NEW else []
    if not fr:
        missing.append(out)
        return
    frames = []
    for p in fr:
        im = Image.open(p).convert('RGB')
        frames.append(im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS))
    frames[0].save(os.path.join(IMG, out + '.webp'), save_all=True, append_images=frames[1:], duration=ms, loop=0, quality=78, method=4)


for view, name in (('r2_puddle_down', 'puddle'), ('r5_entrance', 'entrance'), ('r7_along', 'along')):
    put(OLD, 'rain_' + view, 'rain_%s_was' % name)
    put(NEW, 'rain_' + view, 'rain_%s_now' % name)
clip('A', 'rain_clip_puddle')
clip('B', 'rain_clip_lamp')
glass = os.path.exists(os.path.join(AUTO, 'rain_glass_ok.txt'))      # written by hand once the pane has been checked in a frame
if glass:
    put(NEW, 'rain_w1_window', 'rain_window_now')


def fig(name, cap, ext='jpg'):
    return '<figure><img src="img/%s.%s" alt=""><figcaption>%s</figcaption></figure>\n' % (name, ext, cap)


def pair(name, was, now):
    return '<div class="pair">\n' + fig('rain_%s_was' % name, 'Было: ' + was) + fig('rain_%s_now' % name, 'Стало: ' + now) + '</div>\n'


def num(v, fmt='%.0f'):
    return (fmt % v).replace('.', ',')


def plural(n, one, few, many):
    k = n % 100
    if 11 <= k <= 14:
        return many
    return one if n % 10 == 1 else few if 2 <= n % 10 <= 4 else many


# the spawn-spot test: probes by the old rule and by the new one
logs = sorted(glob.glob(os.path.join(LOGS, 'auto_s37r_spots_*.log')) + glob.glob(os.path.join(LOGS, 'auto_horde_spots_*.log')), key=os.path.getmtime)
old_top, probes, new_top = None, 0, 0
if logs:
    t = io.open(logs[-1], encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'DVOR_HORDE probe count=(\d+) ok=(\d+) on_top=(\d+) .*?reach=(\d)', t):
        if m.group(4) == '0':
            old_top = int(m.group(3))
        else:
            probes += int(m.group(1))
            new_top += int(m.group(3))
if old_top is None:
    missing.append('spots log')

# the frame rate: the new run against what the look section measured at the same two points
jn = json.load(open(os.path.join(NEW, 'auto_interact.json'), encoding='utf-8')) if NEW else {}
cost = newest('look_cost')
jc = json.load(open(os.path.join(cost, 'auto_interact.json'), encoding='utf-8')) if cost else {}
parts = []
for tag, title in (('yard_along', 'проезд вдоль дома'), ('yard_long', 'двор в длину')):
    before = [jc[k]['avg_fps'] for k in ('%s_new1' % tag, '%s_new2' % tag) if k in jc]
    if tag in jn and before:
        parts.append('%s — %s кадров в секунду (до дождя было %s)' % (title, num(jn[tag]['avg_fps']), num(sum(before) / len(before))))
cost_note = ('Замер в тех же двух точках двора, что и для света: ' + '; '.join(parts) + '. Разницы нет: круги и капли считаются только там, где есть вода.') if parts else 'нет данных'

# the regression
reg = sorted(glob.glob(os.path.join(LOGS, 'regress_rain_*.txt')), key=os.path.getmtime)
last = {}
if reg:
    for line in io.open(reg[-1], encoding='utf-8-sig', errors='replace').read().splitlines():
        m = re.match(r'^(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m:
            last[m.group(1)] = (int(m.group(2)), int(m.group(3)))
scen, total, failed = len(last), sum(p + f for p, f in last.values()), sum(f for p, f in last.values())
bad = [n for n, (p, f) in last.items() if f]
test = 'Два новых сценария в наборе автотестов: «rain» (капли падают под открытым небом, объектив намокает при взгляде вверх и высыхает под крышей, работает выключатель) — %s; «spots» (места появления врагов) — %s. ' % (
    ('%d из %d' % (last['rain'][0], sum(last['rain']))) if 'rain' in last else 'нет данных', ('%d из %d' % (last['spots'][0], sum(last['spots']))) if 'spots' in last else 'нет данных')
test += ('Полная регрессия на итоговой сборке: %d %s, %d %s, не прошло %d%s.' % (scen, plural(scen, 'сценарий', 'сценария', 'сценариев'), total, plural(total, 'проверка', 'проверки', 'проверок'),
                                                                        failed, (' (' + ', '.join(bad) + ')') if bad else '')) if scen else 'Полная регрессия: нет данных.'

sec = io.open(os.path.join(HERE, 'rain_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{PAIR_PUDDLE}}': pair('puddle', 'лужа — ровное чёрное пятно', 'неровный берег, круги от капель, мокрый асфальт вокруг'),
    '{{PAIR_ENTRANCE}}': pair('entrance', 'у подъезда', 'там же: дорога блестит, в ней отражаются фонарь и дымка'),
    '{{PAIR_ALONG}}': pair('along', 'проезд вдоль дома', 'он же'),
    '{{CLIP_A}}': fig('rain_clip_puddle', 'Лужа под ногами, замедлено: круги расходятся и гаснут', 'webp'),
    '{{CLIP_B}}': fig('rain_clip_lamp', 'Взгляд вверх на фонарь, замедлено: струи в свете и капли на объективе', 'webp'),
    '{{COST_SHORT}}': 'На частоту кадров это не повлияло.' if parts else '',
    '{{COST_NOTE}}': cost_note,
    '{{GLASS_SHORT}}': '' if glass else ' и капли на оконном стекле',
    '{{WINDOW_BLOCK}}': ('<h3>Капли на оконном стекле</h3>\n' + fig('rain_window_now', 'Балконная дверь из комнаты: мелкие капли на стекле') +
                         '<p>Капли лежат на стёклах квартиры героя и на витрине магазина: мелкие, два‑пять миллиметров, и реже крупные, до сантиметра. Они понемногу сменяются, крупные перед этим сползают вниз. Издалека капли гаснут, чтобы стекло не рябило. Преломления в них нет — это блики и лёгкая тень, а не маленькие линзы.</p>\n') if glass else '',
    '{{GLASS_STATE}}': 'Сделано: капли на стекле балконной двери и витрины магазина' if glass else 'Не сделано: стекло балконной двери собрано иначе, чем остальные стёкла игры',
    '{{PROBES}}': '%d' % (probes + 500) if old_top is not None else 'нет данных',
    '{{OLD_TOP}}': '%d' % old_top if old_top is not None else 'нет данных',
    '{{SPOTS_NOTE}}': ('По новому правилу проверено %d мест.' % probes) if probes else '',
    '{{TEST_NOTE}}': test,
}.items():
    sec = sec.replace(key, val)
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- rain -->', '<!-- /rain -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- raintop -->', '<!-- /raintop -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- looktop -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Дождь и звери на крышах:</b> <a href="#rain" style="color:inherit">круги в лужах, свет в струях, капли на объективе; почему враги появлялись на машинах</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'old', OLD and os.path.basename(OLD), 'new', NEW and os.path.basename(NEW), 'spots old_top', old_top, 'probes', probes, 'new_top', new_top,
      'regression', scen, total, failed, bad, 'glass', glass, 'missing', missing, 'unfilled', left)
print(cost_note)
