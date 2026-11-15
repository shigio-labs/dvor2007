# Scan trial (2026-11-15): adds the section "Проба сканов Megascans" to the stage report (before "Проверка", i.e. right
# after stage 38b) and a note under the title. Idempotent (markers). Text: scan_report_text.html next to this file, with
# {{...}} places filled here. Frames: the "before" run named in BEFORE and the newest scan_after_* run (the same step file,
# interact_steps_scan_trial.txt); the green wallpaper comes from the newest scan_green_* run. Cost: texture pool numbers
# of those runs and the frame times of scan_perf_off_* / scan_perf_on_* (interact_steps_scan_perf.txt).
# Also writes side-by-side pictures (before | after) into reports\stage30_combat\img\scan_pair_*.jpg.
import io, os, re, sys, glob, json
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
LOGS = r'D:\dvor2007_work\logs'
BEFORE = os.path.join(AUTO, 'scan_before_20261115_043059')


def newest(prefix):
    c = sorted(d for d in glob.glob(os.path.join(AUTO, prefix + '_*')) if os.path.isdir(d))
    return c[-1] if c else None


AFTER = newest('scan_after')
GREEN = newest('scan_green')
missing = []


def put(run, frame, out, width=1100):
    src = os.path.join(run, frame + '.png') if run else None
    if not src or not os.path.exists(src):
        missing.append(out)
        return
    im = Image.open(src).convert('RGB')
    if im.size[0] != width:
        im = im.resize((width, int(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(IMG, out + '.jpg'), quality=86)


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def side(out, items, width=1800):
    """items = [(run, frame, label)] laid in a row: one picture to show in the chat."""
    tiles = []
    w = width // len(items)
    for run, frame, label in items:
        src = os.path.join(run, frame + '.png') if run else None
        if not src or not os.path.exists(src):
            missing.append(out)
            return
        im = Image.open(src).convert('RGB')
        im = im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        f = font(28)
        d.rectangle((0, 0, d.textlength(label, font=f) + 24, 44), fill=(0, 0, 0))
        d.text((12, 5), label, font=f, fill=(255, 255, 255))
        tiles.append(im)
    sheet = Image.new('RGB', (w * len(tiles), tiles[0].size[1]))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * w, 0))
    sheet.save(os.path.join(IMG, out + '.jpg'), quality=88)


# name in the report -> frame of the step file
PAIRS = [
    ('scan_f_room', 'scan_f09_room_wide'), ('scan_f_south', 'scan_f04_south'), ('scan_f_wall', 'scan_f10_wall_detail'), ('scan_f_floor', 'scan_f11_floor_detail'),
    ('scan_s_landing', 'scan_s01_landing_west'), ('scan_s_down', 'scan_s05_down_stairs'), ('scan_s_dado', 'scan_s04_dado_detail'), ('scan_s_floor', 'scan_s10_floor_detail'),
    ('scan_y_down', 'scan_y06_walk_down'), ('scan_y_road', 'scan_y07_road'), ('scan_y_walklow', 'scan_y13_walk_low'),
]
for out, frame in PAIRS:
    put(BEFORE, frame, out + '_was')
    put(AFTER, frame, out + '_now')
if GREEN:
    put(GREEN, 'scan_f09_room_wide', 'scan_f_room_green')
    put(GREEN, 'scan_f10_wall_detail', 'scan_f_wall_green')
side('scan_pair_flat', [(BEFORE, 'scan_f09_room_wide', 'Было'), (AFTER, 'scan_f09_room_wide', 'Стало')])
side('scan_pair_wall', [(BEFORE, 'scan_f10_wall_detail', 'Было'), (AFTER, 'scan_f10_wall_detail', 'Стало')])
side('scan_pair_floor', [(BEFORE, 'scan_f11_floor_detail', 'Было'), (AFTER, 'scan_f11_floor_detail', 'Стало')])
side('scan_pair_stairs', [(BEFORE, 'scan_s01_landing_west', 'Было'), (AFTER, 'scan_s01_landing_west', 'Стало')])
side('scan_pair_yard', [(BEFORE, 'scan_y07_road', 'Было'), (AFTER, 'scan_y07_road', 'Стало')])
if GREEN:
    side('scan_pair_green', [(AFTER, 'scan_f09_room_wide', 'Бежевые (стоят сейчас)'), (GREEN, 'scan_f09_room_wide', 'Зелёные, как в скане')])


def report_json(run):
    p = os.path.join(run, 'auto_interact.json') if run else None
    return json.load(open(p, encoding='utf-8')) if p and os.path.exists(p) else {}


def required(j, tag):
    m = re.search(r'required=(\d+)', str(j.get('stream_' + tag, '')))
    return int(m.group(1)) if m else None


jb, ja = report_json(BEFORE), report_json(AFTER)
poff, pon = report_json(newest('scan_perf_off')), report_json(newest('scan_perf_on'))


def arrow(a, b, fmt='%d', unit=''):
    if a is None or b is None:
        return 'нет данных'
    return (fmt % a).replace('.', ',') + ' → ' + (fmt % b).replace('.', ',') + unit


def cost_row(title, stream_tag, perf_tag):
    mem = arrow(required(jb, stream_tag), required(ja, stream_tag), '%d', ' МБ') if stream_tag else '—'
    a, b = poff.get(perf_tag) or {}, pon.get(perf_tag) or {}
    fps = arrow(a.get('avg_fps'), b.get('avg_fps'), '%.0f')
    gpu = arrow(a.get('avg_gpu_ms'), b.get('avg_gpu_ms'), '%.1f', ' мс')
    return '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>\n' % (title, mem, fps, gpu)


cost_rows = (cost_row('Спальня', 'flat', 'flat') + cost_row('Подъезд', 'stairs', 'stairs') +
             cost_row('Двор, вид на проезд', 'yard', 'yard_road') + cost_row('Двор, взгляд под ноги', None, 'yard_down'))
facts = {}
fp = os.path.join(AUTO, 'scan_facts.json')
if os.path.exists(fp):
    facts = json.load(open(fp, encoding='utf-8'))
rec = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scan_apply_record.json')
nrec = len(json.load(open(rec, encoding='utf-8'))) if os.path.exists(rec) else 0


def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)


def pair(name, was, now):
    return '<div class="pair">\n' + fig(name + '_was', 'Было: ' + was) + fig(name + '_now', 'Стало: ' + now) + '</div>\n'


sec = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scan_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{PAIR_F_ROOM}}': pair('scan_f_room', 'обои с ровным тиснением и линолеум в клетку', 'старые обои и доски'),
    '{{PAIR_F_SOUTH}}': pair('scan_f_south', 'стена у двери', 'она же'),
    '{{PAIR_F_WALL}}': pair('scan_f_wall', 'стена с 70 сантиметров', 'она же: складки, пятна, трещинка'),
    '{{PAIR_F_FLOOR}}': pair('scan_f_floor', 'пол под столом', 'он же: щели, сучки, вытертые доски'),
    '{{PAIR_S_LANDING}}': pair('scan_s_landing', 'площадка у двери квартиры', 'она же: трещины в побелке, затоптанная плитка'),
    '{{PAIR_S_DOWN}}': pair('scan_s_down', 'лестница вниз', 'она же'),
    '{{PAIR_S_DADO}}': pair('scan_s_dado', 'панель и побелка вблизи', 'они же'),
    '{{PAIR_S_FLOOR}}': pair('scan_s_floor', 'пол площадки', 'он же'),
    '{{PAIR_Y_DOWN}}': pair('scan_y_down', 'дорожка под ногами (здесь уже стоял хороший скан)', 'она же'),
    '{{PAIR_Y_ROAD}}': pair('scan_y_road', 'проезд — гладкое чёрное зеркало', 'на мокром асфальте видно зерно'),
    '{{PAIR_Y_WALKLOW}}': pair('scan_y_walklow', 'дорожка и проезд с высоты 60 сантиметров', 'они же'),
    '{{GREEN}}': ('<div class="pair">\n' + fig('scan_f_room_green', 'Зелёные обои, как в скане') + fig('scan_f_wall_green', 'Они же вблизи') + '</div>\n') if GREEN else '',
    '{{COST_ROWS}}': cost_rows,
    '{{RECORDS}}': '%d поверхностей' % nrec,
}.items():
    sec = sec.replace(key, val)
for k, v in facts.items():
    sec = sec.replace('{{%s}}' % k, str(v))
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- scan -->', '<!-- /scan -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- scantop -->', '<!-- /scantop -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<h2>Почему игра казалась «тормознутой»</h2>'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Проба сканов Megascans:</b> <a href="#scan" style="color:inherit">спальня, подъезд и двор — было и стало на кадрах из игры</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'before', os.path.basename(BEFORE), 'after', os.path.basename(AFTER) if AFTER else None, 'green', os.path.basename(GREEN) if GREEN else None,
      'records', nrec, 'missing', missing, 'unfilled', left)
print(cost_rows)
