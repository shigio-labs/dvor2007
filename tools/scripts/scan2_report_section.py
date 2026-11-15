# Second wave of scans (2026-11-15): adds the section "Вторая волна сканов" to the stage report (before "Проверка", i.e.
# after stage 40) and a note under the title. Idempotent (markers). Text: scan2_report_text.html next to this file, with
# {{...}} places filled here. Frames: auto\scan2_before_merged (the views before the change, from three runs of the same
# step lines) and the newest scan2_after_* run (interact_steps_scan2.txt); the mud that was tried on the island comes from
# the first "after" run. Also writes side-by-side pictures (before | after) into reports\stage30_combat\img\scan2_pair_*.jpg.
import io, os, re, sys, glob, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
READY = r'D:\dvor2007_work\megascans\ready'
CONTENT = r'E:\dvor2007\Dvor2007\Content\Dvor2007\Scans'
BEFORE = os.path.join(AUTO, 'scan2_before_merged')
BEFORE_JSON = os.path.join(AUTO, 'scan2_before_20261115_173622')
TRY = os.path.join(AUTO, 'scan2_after_20261115_174726')
TRIAL_RECORDS = 55                      # what the scan trial had put on before this wave
AFTER = sorted(d for d in glob.glob(os.path.join(AUTO, 'scan2_after_*')) if os.path.isdir(d) and os.path.exists(os.path.join(d, 'auto_interact.json')))[-1]
missing = []


def put(run, frame, out, width=1100):
    src = os.path.join(run, frame + '.png')
    if not os.path.exists(src):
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
        src = os.path.join(run, frame + '.png')
        if not os.path.exists(src):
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
    ('scan2_k_west', 'scan2_k02_west'), ('scan2_k_south', 'scan2_k04_south'), ('scan2_k_wall', 'scan2_k07_wall_detail'),
    ('scan2_k_floor', 'scan2_k05_floor'), ('scan2_k_floorlow', 'scan2_k08_floor_detail'),
    ('scan2_h_floor', 'scan2_h03_floor'),
    ('scan2_t_up', 'scan2_t02_bath_up'), ('scan2_t_ceil', 'scan2_t01_bath_ceiling'),
    ('scan2_s_lobby', 'scan2_s02_lobby_ceiling'), ('scan2_s_cap', 'scan2_s01_stair_cap'), ('scan2_s_back', 'scan2_s03_lobby_ceiling_back'),
    ('scan2_s_mid', 'scan2_s06_soffit_mid'),
    ('scan2_y_road', 'scan2_y08_bed_from_road'), ('scan2_y_low', 'scan2_y03_bed_low'), ('scan2_y_along', 'scan2_y07_bed_along'),
    ('scan2_y_down', 'scan2_y02_bed_down'),
]
for out, frame in PAIRS:
    put(BEFORE, frame, out + '_was')
    put(AFTER, frame, out + '_now')
put(BEFORE, 'scan2_y06_island_low', 'scan2_y_island_was')
put(TRY, 'scan2_y06_island_low', 'scan2_y_island_try')
side('scan2_pair_kitchen', [(BEFORE, 'scan2_k02_west', 'Было'), (AFTER, 'scan2_k02_west', 'Стало')])
side('scan2_pair_kfloor', [(BEFORE, 'scan2_k08_floor_detail', 'Было'), (AFTER, 'scan2_k08_floor_detail', 'Стало')])
side('scan2_pair_lobby', [(BEFORE, 'scan2_s02_lobby_ceiling', 'Было'), (AFTER, 'scan2_s02_lobby_ceiling', 'Стало')])
side('scan2_pair_bed', [(BEFORE, 'scan2_y08_bed_from_road', 'Было'), (AFTER, 'scan2_y08_bed_from_road', 'Стало')])
side('scan2_pair_bath', [(BEFORE, 'scan2_t02_bath_up', 'Было'), (AFTER, 'scan2_t02_bath_up', 'Стало')])

# the five prepared scans: the whole patch above, a fragment below
cols = []
for k in ('Ceiling', 'DecorWallpaper', 'Linoleum', 'Mud', 'Leaves'):
    a = Image.open(os.path.join(READY, '_preview_%s_D.jpg' % k)).convert('RGB').resize((420, 420), Image.LANCZOS)
    b = Image.open(os.path.join(READY, '_preview_%s_crop.jpg' % k)).convert('RGB').resize((420, 420), Image.LANCZOS)
    c = Image.new('RGB', (420, 844), (0, 0, 0))
    c.paste(a, (0, 0))
    c.paste(b, (0, 424))
    cols.append(c)
sheet = Image.new('RGB', (420 * 5 + 4 * 4, 844), (0, 0, 0))
for i, c in enumerate(cols):
    sheet.paste(c, (i * 424, 0))
sheet.save(os.path.join(IMG, 'scan2_surfaces.jpg'), quality=88)


def lin(a):
    v = a.astype(np.float64) / 255.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lum(run, frame, box):
    p = os.path.join(run, frame + '.png')
    if not os.path.exists(p):
        return None
    a = np.asarray(Image.open(p).convert('RGB'))
    x0, y0, x1, y1 = box
    m = lin(a[y0:y1, x0:x1]).reshape(-1, 3).mean(axis=0)
    return float(m @ [0.2126, 0.7152, 0.0722])


def ratio(frame, box):
    a, b = lum(BEFORE, frame, box), lum(AFTER, frame, box)
    return (b / a) if a and b else None


# how much darker the kitchen walls are than the old ones: three patches of wall, the same in both runs
wall = [r for r in (ratio('scan2_k04_south', (80, 80, 800, 320)), ratio('scan2_k02_west', (1120, 60, 1560, 240)),
                    ratio('scan2_k09_wide', (600, 200, 1560, 800))) if r]
k_ratio = sum(wall) / len(wall) if wall else None
if k_ratio is None:
    k_darker = 'немного темнее'
elif k_ratio >= 0.97:
    k_darker = 'той же яркости, что у'
else:
    k_darker = 'примерно на %d %% темнее' % int(round((1.0 - k_ratio) * 100 / 5.0) * 5)
measures = {
    'kitchen_wall': k_ratio,
    'kitchen_floor': ratio('scan2_k08_floor_detail', (100, 500, 900, 880)),
    'stair_cap': ratio('scan2_s01_stair_cap', (200, 120, 1400, 660)),
    'lobby_ceiling': ratio('scan2_s02_lobby_ceiling', (120, 60, 600, 360)),
    'lobby_walls': ratio('scan2_s02_lobby_ceiling', (100, 700, 700, 880)),
    'bath_ceiling': ratio('scan2_t01_bath_ceiling', (100, 300, 500, 600)),
    'bath_walls': ratio('scan2_t02_bath_up', (300, 500, 1300, 850)),
    'hall_floor': ratio('scan2_h03_floor', (600, 300, 800, 600)),
}


def report_json(run):
    p = os.path.join(run, 'auto_interact.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def required(j, tag):
    m = re.search(r'required=(\d+)', str(j.get('stream_' + tag, '')))
    return int(m.group(1)) if m else None


# the texture memory is compared between two runs of the SAME steps: the "before" run and the first run with the scans on
# (the later runs look around longer and film more places, so their numbers are larger for that reason alone)
jb, ja = report_json(BEFORE_JSON), report_json(TRY)
jf = report_json(AFTER)
mx = [int(m) for m in re.findall(r'maxever=(\d+)', ' '.join(str(jf.get('stream_' + t, '')) for t in ('kitchen', 'flat2', 'stairs2', 'yard2')))]


def cost_row(title, tag):
    a, b = required(jb, tag), required(ja, tag)
    v = 'нет данных' if a is None or b is None else '%d → %d МБ' % (a, b)
    return '<tr><td>%s</td><td>%s</td></tr>\n' % (title, v)


cost_rows = (cost_row('Кухня', 'kitchen') + cost_row('Квартира после кухни, прихожей и спальни', 'flat2') +
             cost_row('Подъезд', 'stairs2') + cost_row('Двор: клумбы и островок', 'yard2'))
disk = 0
for k in ('Ceiling', 'DecorWallpaper', 'Linoleum', 'Leaves'):
    for n in os.listdir(os.path.join(CONTENT, k)):
        disk += os.path.getsize(os.path.join(CONTENT, k, n))
for n in ('MI_Scan_CeilingStair', 'MI_Scan_CeilingBath', 'MI_Scan_KitchenWall', 'MI_Scan_Linoleum', 'MI_Scan_Leaves'):
    disk += os.path.getsize(os.path.join(CONTENT, n + '.uasset'))
rec = os.path.join(HERE, 'scan_apply_record.json')
nrec = len(json.load(open(rec, encoding='utf-8'))) if os.path.exists(rec) else 0
facts = {}
fp = os.path.join(AUTO, 'scan2_facts.json')
if os.path.exists(fp):
    facts = json.load(open(fp, encoding='utf-8'))


def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)


def pair(name, was, now, second='_now', word='Стало: '):
    return '<div class="pair">\n' + fig(name + '_was', 'Было: ' + was) + fig(name + second, word + now) + '</div>\n'


sec = io.open(os.path.join(HERE, 'scan2_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{PAIR_K_WEST}}': pair('scan2_k_west', 'обои с мелким ромбом', 'старые обои с растительным узором'),
    '{{PAIR_K_SOUTH}}': pair('scan2_k_south', 'стена у прохода в прихожую', 'она же'),
    '{{PAIR_K_WALL}}': pair('scan2_k_wall', 'стена у мойки с 110 сантиметров', 'она же: видна льняная основа бумаги'),
    '{{PAIR_K_FLOOR}}': pair('scan2_k_floor', 'пол кухни — одна картинка, растянутая на всю комнату', 'плитка в клетку: потёртости, пятна, швы'),
    '{{PAIR_K_FLOORLOW}}': pair('scan2_k_floorlow', 'пол под столом', 'он же'),
    '{{PAIR_H_FLOOR}}': pair('scan2_h_floor', 'ровный линолеум', 'доски, те же, что в спальне'),
    '{{PAIR_T_UP}}': pair('scan2_t_up', 'потолок ванной', 'побелка отходит пластами'),
    '{{PAIR_T_CEIL}}': pair('scan2_t_ceil', 'он же, взгляд вверх', 'он же'),
    '{{PAIR_S_LOBBY}}': pair('scan2_s_lobby', 'потолок вестибюля у лампы', 'он же: краска вздулась и отходит'),
    '{{PAIR_S_CAP}}': pair('scan2_s_cap', 'потолок над верхней площадкой', 'он же'),
    '{{PAIR_S_BACK}}': pair('scan2_s_back', 'вестибюль, вид на лестницу', 'он же'),
    '{{PAIR_S_MID}}': pair('scan2_s_mid', 'марши и площадка снизу', 'они же: та же побелка'),
    '{{PAIR_Y_ROAD}}': pair('scan2_y_road', 'клумба у стены дома — гладкое коричневое зеркало', 'мокрая листва'),
    '{{PAIR_Y_LOW}}': pair('scan2_y_low', 'клумба с высоты 40 сантиметров', 'она же'),
    '{{PAIR_Y_ALONG}}': pair('scan2_y_along', 'клумба вдоль дома', 'она же'),
    '{{PAIR_Y_DOWN}}': pair('scan2_y_down', 'под ногами', 'то же место'),
    '{{PAIR_Y_ISLAND}}': pair('scan2_y_island', 'островок двора со старой поверхностью (она и осталась)', 'серая плоская грязь', '_try', 'Проба скана, снята: '),
    '{{COST_ROWS}}': cost_rows,
    '{{K_DARKER}}': k_darker,
    '{{MAXEVER}}': ('%d' % max(mx)) if mx else 'нет данных',
    '{{DISK_MB}}': '%d' % round(disk / 1048576.0),
    '{{RECORDS}}': '%d записей' % nrec,
    '{{RECORDS_NEW}}': '%d' % (nrec - TRIAL_RECORDS),
}.items():
    sec = sec.replace(key, val)
for k, v in facts.items():
    sec = sec.replace('{{%s}}' % k, str(v))
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- scan2 -->', '<!-- /scan2 -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- scan2top -->', '<!-- /scan2top -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- s40top -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Вторая волна сканов:</b> <a href="#scan2" style="color:inherit">кухня, прихожая, ванная, потолки подъезда и клумбы — было и стало на кадрах из игры</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'after', os.path.basename(AFTER), 'records', nrec, 'disk MB', round(disk / 1048576.0), 'missing', missing, 'unfilled', left)
print('brightness after/before:', {k: (round(v, 2) if v else None) for k, v in measures.items()})
print(cost_rows)
