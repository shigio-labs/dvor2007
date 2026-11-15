# Realism trial (2026-11-16): adds the section "Проба реализма" to the stage report (before "Проверка", i.e. after stage 41)
# and a note under the title. Idempotent (markers). Text: look_report_text.html next to this file, {{...}} filled here.
# Frames: the newest finished look_old_* and look_new_* runs (interact_steps_look_old.txt / _new.txt, the same points,
# dvor.look 0 and 1 on one build); the price in frames: the newest look_cost_* run (the look switched inside one run);
# the shop from inside: the newest look_in_* run.
# The author's target pictures: D:\dvor2007_work\refs\realism_2026-11-15 (his own generated pictures, a reference for the look).
#   python -I look_report_section.py
import io, os, re, sys, glob, json
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # look_measure.py (own script) is read from here even in isolated mode
import cv2
import look_measure as LM
REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
REFS = r'D:\dvor2007_work\refs\realism_2026-11-15'
missing = []


def newest(tag):
    c = sorted(d for d in glob.glob(os.path.join(AUTO, tag + '_2*')) if os.path.isdir(d) and os.path.exists(os.path.join(d, 'auto_interact.json')))
    return c[-1] if c else None


OLD, NEW, COST, IN, VAR = newest('look_old'), newest('look_new'), newest('look_cost'), newest('look_in'), newest('look_var')


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def load(path, w):
    if not path or not os.path.exists(path):
        return None
    im = Image.open(path).convert('RGB')
    h = int(w * 9 / 16)
    # the author's pictures are not 16:9: cut to the middle band so the three tiles line up
    r = im.size[0] / im.size[1]
    if abs(r - 16 / 9) > 0.02:
        if r > 16 / 9:
            nw = int(im.size[1] * 16 / 9)
            x0 = (im.size[0] - nw) // 2
            im = im.crop((x0, 0, x0 + nw, im.size[1]))
        else:
            nh = int(im.size[0] * 9 / 16)
            y0 = (im.size[1] - nh) // 2
            im = im.crop((0, y0, im.size[0], y0 + nh))
    return im.resize((w, h), Image.LANCZOS)


def put(run, frame, out, width=1100):
    im = load(os.path.join(run, frame + '.png') if run else None, width)
    if im is None:
        missing.append(out)
        return
    im.save(os.path.join(IMG, out + '.jpg'), quality=86)


def side(out, items, width=1800):
    """items = [(path, label)] in a row: one picture to show in the chat and in the report."""
    w = width // len(items)
    tiles = []
    for path, label in items:
        im = load(path, w)
        if im is None:
            missing.append(out)
            return
        d = ImageDraw.Draw(im)
        f = font(26)
        d.rectangle((0, 0, d.textlength(label, font=f) + 24, 42), fill=(0, 0, 0))
        d.text((12, 5), label, font=f, fill=(255, 255, 255))
        tiles.append(im)
    sheet = Image.new('RGB', (w * len(tiles) + 4 * (len(tiles) - 1), tiles[0].size[1]), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * (w + 4), 0))
    sheet.save(os.path.join(IMG, out + '.jpg'), quality=88)


def frame(run, view):
    return os.path.join(run, 'look_%s.png' % view) if run else None


# (view, name in the report, the author's picture or None)
VIEWS = [('v1_entrance', 'entrance', '23.webp'), ('v2_yard_along', 'along', '13.webp'), ('v8_yard_long', 'long', None), ('v9_island', 'island', None),
         ('v3_facade', 'facade', None), ('v4_shop', 'shop', '14.webp'), ('v5_bus', 'bus', '15.webp'), ('v6_lobby', 'lobby', None), ('v7_window', 'window', None)]
for view, name, ref in VIEWS:
    put(OLD, 'look_' + view, 'look_%s_was' % name)
    put(NEW, 'look_' + view, 'look_%s_now' % name)
    if ref:
        side('look_trio_%s' % name, [(frame(OLD, view), 'Игра: было'), (frame(NEW, view), 'Игра: стало'), (os.path.join(REFS, ref), 'Ваша картинка')], 1950)


# the shop from inside: its own run (the look off and on at the same spot, after the greeting at the till is over)
put(IN, 'look_v10_shop_in_old', 'look_shopin_was')
put(IN, 'look_v10_shop_in_new', 'look_shopin_now')


# what the handles do: one view of the newest tuning run (look_steps.py: a = the defaults, b = thicker fog, c = earlier, d = later)
def var_frame(c):
    return os.path.join(VAR, 'look_v8_yard_long_%s.png' % c) if VAR else None


side('look_handles', [(var_frame('a'), 'Сейчас'), (var_frame('b'), 'Туман гуще'), (var_frame('c'), 'Раньше вечером'), (var_frame('d'), 'Позже вечером')], 2200)


# the look in play: two frames of the regression run on the final build (the walk to the shop, the yard fight stage)
put(newest('s37r_story'), 's37s_13_dog', 'look_game_dog')
put(newest('s37r_strikes'), 's40s_new_stage', 'look_game_fight')


def js(run):
    p = os.path.join(run, 'auto_interact.json') if run else None
    return json.load(open(p, encoding='utf-8')) if p and os.path.exists(p) else {}


def num(v, fmt='%.1f'):
    return (fmt % v).replace('.', ',')


# the price in frames: the same point, the look off and on, twice each, inside one run
jc = js(COST)
cost_rows = ''
facts = {}
for tag, title in (('yard_along', 'Проезд вдоль дома'), ('yard_long', 'Двор в длину')):
    o = [jc[k] for k in ('%s_old1' % tag, '%s_old2' % tag) if k in jc]
    n = [jc[k] for k in ('%s_new1' % tag, '%s_new2' % tag) if k in jc]
    if not o or not n:
        missing.append('cost ' + tag)
        cost_rows += '<tr><td>%s</td><td>нет данных</td><td>нет данных</td><td>нет данных</td></tr>\n' % title
        continue
    fo, fn = sum(x['avg_fps'] for x in o) / len(o), sum(x['avg_fps'] for x in n) / len(n)
    go, gn = sum(x['avg_gpu_ms'] for x in o) / len(o), sum(x['avg_gpu_ms'] for x in n) / len(n)
    facts[tag] = (fo, fn, go, gn)
    cost_rows += '<tr><td>%s</td><td>%s → %s</td><td>%s → %s мс</td><td>%s</td></tr>\n' % (title, num(fo, '%.0f'), num(fn, '%.0f'), num(go), num(gn),
                                                                                    ('−%s %%' % num((1 - fn / fo) * 100, '%.0f')) if fn < fo * 0.98 else 'в пределах погрешности')


# the numbers table: the author's pictures, the game as built, the game now - measured the same way (look_measure.py)
def pc(v):
    return num(v * 100, '%.1f') + ' %'


def num_row(title, st):
    f, g = st['fog'], st['ground']
    return '<tr><td>%s</td><td>%s</td><td>%s / %s</td><td>%s</td><td>%s</td></tr>\n' % (title, pc(f[0]), num(f[1], '%.2f'), num(f[2], '%.2f'), pc(g[0]), pc(st['whole']))


NAMES = {'v1_entrance': 'у подъезда', 'v2_yard_along': 'проезд вдоль дома', 'v8_yard_long': 'двор в длину', 'v5_bus': 'остановка'}
TNAMES = {'23 entrance': 'у подъезда', '13 yard': 'двор', '15 bus stop': 'остановка', '14 shop': 'магазин'}
num_rows = '<tr><th colspan="5">Ваши картинки</th></tr>\n'
stats = {'target': {}, 'old': {}, 'new': {}}
for tag, (f, boxes) in LM.TARGETS.items():
    im = cv2.imread(os.path.join(REFS, f))
    if im is None:
        missing.append('target ' + tag)
        continue
    stats['target'][tag] = LM.stats(im, boxes, True)
    num_rows += num_row(TNAMES[tag], stats['target'][tag])
for key, run, title in (('old', OLD, 'Игра, как была'), ('new', NEW, 'Игра сейчас')):
    num_rows += '<tr><th colspan="5">%s</th></tr>\n' % title
    for view, boxes in LM.BOXES.items():
        im = cv2.imread(frame(run, view)) if run else None
        if im is None:
            missing.append('%s %s' % (key, view))
            continue
        stats[key][view] = LM.stats(im, boxes)
        num_rows += num_row(NAMES[view], stats[key][view])


def span(key, part, i=0):
    v = [(s[part][i] if part != 'whole' else s['whole']) for s in stats[key].values()]
    return (min(v), max(v)) if v else (0.0, 0.0)


def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)


def pair(name, was, now):
    return '<div class="pair">\n' + fig('look_%s_was' % name, 'Было: ' + was) + fig('look_%s_now' % name, 'Стало: ' + now) + '</div>\n'


extra = {}
fp = os.path.join(AUTO, 'look_facts.json')
if os.path.exists(fp):
    extra = json.load(open(fp, encoding='utf-8'))
sec = io.open(os.path.join(HERE, 'look_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{TRIO_ENTRANCE}}': fig('look_trio_entrance', 'У подъезда: игра как была, игра с новым светом и воздухом, ваша картинка'),
    '{{TRIO_ALONG}}': fig('look_trio_along', 'Двор: игра как была, игра сейчас, ваша картинка'),
    '{{TRIO_SHOP}}': fig('look_trio_shop', 'Магазин: игра как была, игра сейчас, ваша картинка'),
    '{{TRIO_BUS}}': fig('look_trio_bus', 'Остановка: игра как была, игра сейчас, ваша картинка'),
    '{{PAIR_ENTRANCE}}': pair('entrance', 'ясная тёмная ночь, свет только под фонарём', 'сумерки в тумане: дальние дома уходят в дымку, у фонаря ореол'),
    '{{PAIR_ALONG}}': pair('along', 'проезд вдоль дома', 'он же'),
    '{{PAIR_LONG}}': pair('long', 'двор в длину', 'он же: фонарь светит конусом в тумане'),
    '{{PAIR_ISLAND}}': pair('island', 'островок с лавкой', 'он же'),
    '{{PAIR_FACADE}}': pair('facade', 'стена дома у подъезда', 'она же'),
    '{{PAIR_SHOP}}': pair('shop', 'магазин', 'он же'),
    '{{PAIR_BUS}}': pair('bus', 'остановка', 'она же'),
    '{{PAIR_LOBBY}}': pair('lobby', 'вестибюль подъезда', 'он же: свет внутри дома не менялся'),
    '{{PAIR_WINDOW}}': pair('window', 'спальня', 'она же: в комнатах туман не появляется'),
    '{{PAIR_SHOPIN}}': pair('shopin', 'магазин внутри', 'он же: без дымки'),
    '{{NUM_ROWS}}': num_rows,
    '{{GAME_DOG}}': fig('look_game_dog', 'По дороге в магазин: кадр из автотеста сюжета'),
    '{{GAME_FIGHT}}': fig('look_game_fight', 'Драка во дворе: кадр из автотеста ударов. Туман отделяет тех, кто рядом, от фона'),
    '{{HANDLES}}': fig('look_handles', 'Двор в длину. Слева направо: как сейчас; <code>dvor.look.fog 0.4</code>; раньше вечером (<code>sky 2.2</code>, <code>emit 0.55</code>, <code>foglum 0.8</code>); позже (<code>sky 1.0</code>, <code>emit 0.3</code>, <code>foglum 0.45</code>)'),
    '{{COST_ROWS}}': cost_rows,
}.items():
    sec = sec.replace(key, val)
for k, v in extra.items():
    sec = sec.replace('{{%s}}' % k, str(v))
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- look -->', '<!-- /look -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- looktop -->', '<!-- /looktop -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- s41top -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Проба реализма:</b> <a href="#look" style="color:inherit">двор в сумерках и тумане — было, стало и ваши картинки рядом</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'old', OLD and os.path.basename(OLD), 'new', NEW and os.path.basename(NEW), 'cost', COST and os.path.basename(COST), 'missing', missing, 'unfilled', left)
print(cost_rows)
for key in ('target', 'old', 'new'):
    print(key, 'fog %.3f-%.3f' % span(key, 'fog'), 'fog r/g %.2f-%.2f' % span(key, 'fog', 1), 'fog b/g %.2f-%.2f' % span(key, 'fog', 2),
          'ground %.3f-%.3f' % span(key, 'ground'), 'whole %.3f-%.3f' % span(key, 'whole'))
print({k: tuple(round(x, 1) for x in v) for k, v in facts.items()})
