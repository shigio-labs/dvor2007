# Stage 40: adds the section "Этап 40" to the stage report (before "Проверка") and a note under the title. Idempotent.
# Text: s40_report_text.html next to this file, {{...}} places are filled here.
# Numbers: the newest strikes log (auto_s40_strikes_*.log or the regression's auto_s37r_strikes_*.log) - reach of every
# strike per species, the measured loops, the paw gap with the old clips and with the library on the test stage; the newest
# horde logs (auto_s40_horde_old_*.log / _new_*.log) - the same gap in a real fight. Frames: the newest s40_gallery_* run;
# the clips are made by s40_clips.py.
import glob
import io
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
REPORT = r'E:\dvor2007\reports\stage30_combat\index.html'
IMG = r'E:\dvor2007\reports\stage30_combat\img'
AUTO = r'D:\dvor2007_work\auto'
LOGS = r'D:\dvor2007_work\logs'
HERE = os.path.dirname(os.path.abspath(__file__))
missing = []


def newest_dir(prefix):
    c = sorted(d for d in glob.glob(os.path.join(AUTO, prefix + '_*')) if os.path.isdir(d))
    return c[-1] if c else None


def newest_log(patterns, must):
    c = []
    for p in patterns:
        c += glob.glob(os.path.join(LOGS, p))
    c = [f for f in c if must in io.open(f, encoding='utf-8', errors='replace').read()]
    return max(c, key=os.path.getmtime) if c else None


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def ru(v, fmt='%.0f'):
    return (fmt % v).replace('.', ',')


# ---------------------------------------------------------------- numbers of the test stage
LOG = newest_log(['auto_s40_strikes_*.log', 'auto_s37r_strikes_*.log'], 'DVOR_MOVES summary')
reach, loops, wind = {}, {}, {}
gap = {'old': None, 'new': None}
mode = 'new'
if LOG:
    for line in io.open(LOG, encoding='utf-8', errors='replace'):
        if 'cmd dvor.anim.moves 0' in line:
            mode = 'old'
        elif 'cmd dvor.anim.moves 1' in line:
            mode = 'new'
        m = re.search(r'DVOR_MOVES set (\w+) valid=1 strikes=(\S+)', line)
        if m:
            reach[m.group(1)] = [(a.split(':')[0], int(a.split(':')[1].replace('cm', ''))) for a in m.group(2).strip(',').split(',') if ':' in a]
        m = re.search(r'DVOR_LOCO set (\w+) valid=1 walk=(\d+) jog=(\d+)', line)
        if m:
            sp = re.search(r'\| sprint (\d+)cm/s', line)
            loops[m.group(1)] = (int(m.group(2)), int(m.group(3)), int(sp.group(1)) if sp else 0)
        m = re.search(r'DVOR_MOVES \S+_Enemy_(\w+) role=\d+ attack .*? -> wind ([\d.]+) len ([\d.]+)', line)
        if m:
            wind[m.group(1)] = (float(m.group(2)), float(m.group(3)))
        m = re.search(r'DVOR_MOVES summary strikes=(\d+) reacts=\d+ deaths=\d+ blows=(\d+) pawgap=([-\d.]+)', line)
        if m and int(m.group(2)) >= 4 and gap[mode] is None:
            gap[mode] = (float(m.group(3)), int(m.group(2)))


def horde(which):
    f = newest_log(['auto_s40_horde_%s_*.log' % which], 'DVOR_MOVES summary')
    if not f:
        return None
    # per furry: blows, mean gap, and how high it stands (one that climbed onto a kerb or a car swings over his head: left out)
    blows, total, skipped = 0, 0.0, 0
    for line in io.open(f, encoding='utf-8', errors='replace'):
        m = re.search(r'DVOR_MOVES (\S+) strikes=\d+ reacts=\d+ deaths=\d+ blows=(\d+) pawgap=([-\d.]+) .* hips=(-?\d+)', line)
        if m and m.group(1) != 'summary' and int(m.group(2)) > 0:
            if int(m.group(4)) > 150:
                skipped += int(m.group(2))
                continue
            blows += int(m.group(2))
            total += float(m.group(3)) * int(m.group(2))
    return {'blows': blows, 'gap': total / blows, 'skipped': skipped} if blows else None


H_OLD, H_NEW = horde('old'), horde('new')

# ---------------------------------------------------------------- the gallery of strikes
GAL = newest_dir('s40_gallery')
MOVE_RU = {'jab': 'джеб', 'cross': 'кросс', 'hook': 'хук с выпадом', 'scratch': 'удар зомби', 'straight': 'прямой с шагом', 'lefthook': 'левый хук',
           'charged': 'заряженный удар', 'chop': 'удар сверху', 'throw': 'бросок', 'slam': 'удар сверху по земле'}
SP_RU = {'fox': 'Лиса', 'hare': 'Заяц', 'hyena': 'Гиена', 'raccoon': 'Енот', 'cat': 'Кот', 'cat_v1': 'Кот', 'skunk': 'Скунс', 'bear': 'Медведь', 'bear_v1': 'Медведь'}


def gallery(out, items, cols=3, w=620, crop=(0.06, 0.02, 0.9, 0.9), run=None):
    """items = [(frame, label, crop or None)]"""
    tiles = []
    for frame, label, cr in items:
        src = os.path.join(run or GAL, frame + '.png') if (run or GAL) else None
        if not src or not os.path.exists(src):
            missing.append(frame)
            continue
        im = Image.open(src).convert('RGB')
        W, H = im.size
        c = cr or crop
        im = im.crop((int(c[0] * W), int(c[1] * H), int(c[2] * W), int(c[3] * H)))
        im = im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        f = font(26)
        d.rectangle((0, 0, d.textlength(label, font=f) + 24, 42), fill=(0, 0, 0))
        d.text((12, 5), label, font=f, fill=(255, 255, 255))
        tiles.append(im)
    if not tiles:
        return False
    h = min(t.size[1] for t in tiles)
    rows_n = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w + (cols - 1) * 6, rows_n * h + (rows_n - 1) * 6), (255, 255, 255))
    for i, t in enumerate(tiles):
        r, k = divmod(i, cols)
        sheet.paste(t.crop((0, 0, w, h)), (k * (w + 6), r * (h + 6)))
    sheet.save(os.path.join(IMG, out + '.jpg'), quality=86)
    return True


WIDE = (0.1, 0.0, 0.92, 0.92)
has_gallery = gallery('s40_gallery', [
    ('g_fox_hook', 'Лиса: хук с выпадом', None), ('g_hare_cross', 'Заяц: кросс', None), ('g_hyena_lefthook', 'Гиена: левый хук', None),
    ('g_raccoon_jab', 'Енот: джеб', None), ('g_skunk_scratch', 'Скунс: удар зомби', None), ('g_cat_scratch', 'Кот: удар зомби', None),
    ('g_bear_charged', 'Медведь: заряженный удар', WIDE), ('g_bear_slam', 'Медведь: удар сверху', WIDE), ('g_cat_throw', 'Кот: бросок бутылки', (0.0, 0.0, 1.0, 1.0))])

# the same blows through the hero's eyes
FP = newest_dir('s40_fp')
FULL = (0.0, 0.0, 1.0, 1.0)
has_fp = gallery('s40_fp', [('fp_fox_hook', 'Лиса: хук', FULL), ('fp_fox_jab', 'Лиса: джеб', FULL), ('fp_hare_cross', 'Заяц: кросс', FULL), ('fp_hyena_lefthook', 'Гиена: левый хук', FULL),
                            ('fp_cat_scratch', 'Кот: удар зомби', FULL), ('fp_bear_charged', 'Медведь: заряженный удар', FULL), ('fp_hit_1', 'Лиса получила тяжёлый удар', FULL),
                            ('fp_death_2', 'Лиса убита: отлетает', FULL)], cols=4, w=470, run=FP) if FP else False

# a frame of the real fight: the first wave of the horde has reached the hero
HORDE = newest_dir('s40_horde_new')
has_horde = False
if HORDE:
    src = os.path.join(HORDE, 's40h_1_5.png')
    if os.path.exists(src):
        im = Image.open(src).convert('RGB')
        im = im.resize((1280, int(im.size[1] * 1280 / im.size[0])), Image.LANCZOS)
        im.save(os.path.join(IMG, 's40_horde.jpg'), quality=86)
        has_horde = True
    else:
        missing.append('s40h_1_5')

# ---------------------------------------------------------------- text
dl_rows = ''
for name, shown, what in (('UAL1_Standard.zip', 'Universal Animation Library[Standard].zip', '43 движения: шаг, бег, спринт, удары кулаком, удар сверху, реакции на попадание, падение, кувырок'),
                          ('UAL2_Standard.zip', 'Universal Animation Library 2[Standard].zip', '43 движения: шаг и удар зомби, хук, бросок, отлёт от удара, подъём с земли, прыжок')):
    p = os.path.join(r'D:\dvor2007_work\quaternius\dl', name)
    size = os.path.getsize(p) if os.path.exists(p) else 0
    dl_rows += '<tr><td>%s</td><td>%s МБ</td><td>quaternius.itch.io</td><td>CC0 (общественное достояние)</td><td>%s</td></tr>\n' % (shown, ru(size / 1048576.0, '%.2f'), what)

ORDER = [('fox', 'Лиса'), ('hare', 'Заяц'), ('hyena', 'Гиена'), ('raccoon', 'Енот'), ('cat_v1', 'Кот'), ('skunk', 'Скунс'), ('bear_v1', 'Медведь')]
strike_rows = ''
for key, name in ORDER:
    r = reach.get(key, [])
    strike_rows += '<tr><td>%s</td><td>%s</td><td>%s</td></tr>\n' % (name, ', '.join(MOVE_RU.get(a, a) for a, _ in r) or '—', ', '.join(str(b) for _, b in r) or '—')
sprint_rows = ''
for key, name in ORDER:
    w, j, s = loops.get(key, (0, 0, 0))
    sprint_rows += '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>\n' % (name, w or '—', j or '—', s or '—')
gap_rows = ''
if gap['old'] and gap['new']:
    gap_rows += '<tr><td>Тестовая площадка: лиса, заяц и кот бьют стоящего героя, по два удара</td><td>%s см</td><td>%s см</td></tr>\n' % (ru(gap['old'][0], '%.1f'), ru(gap['new'][0], '%.1f'))
if H_OLD and H_NEW:
    gap_rows += '<tr><td>Настоящая драка: первая волна орды добегает до героя и 48 секунд бьёт его (со старыми клипами %d ударов, с новыми %d)</td><td>%s см</td><td>%s см</td></tr>\n' % (
        H_OLD['blows'], H_NEW['blows'], ru(H_OLD['gap'], '%.1f'), ru(H_NEW['gap'], '%.1f'))
names_used = sorted({a for v in reach.values() for a, _ in v})
CLIPS = [('fox_hook', 'Лиса, удар. Было: один клип на все случаи. Стало: хук с выпадом, один из четырёх её ударов'),
         ('bear_charged', 'Медведь, удар. Было: взмах двумя лапами. Стало: заряженный удар с долгим замахом'),
         ('hare_cross', 'Заяц, удар. Стало: кросс с подшагом'),
         ('cat_scratch', 'Кот, удар. Стало: «удар зомби» — широкий взмах когтями'),
         ('hit_heavy', 'Тяжёлое попадание по лисе спереди'),
         ('hit_back', 'Попадание по гиене со спины: её толкает на героя'),
         ('death_light', 'Обычный смертельный удар по еноту. Было: складывается кучей. Стало: пятится, оседает и ложится на спину'),
         ('death_back', 'Смертельный удар зайцу в спину: шаг вперёд и падение'),
         ('death_front', 'Тяжёлый смертельный удар по лисе: тело отлетает, как и раньше'),
         ('sprint_fox', 'Лиса в рывке. Было: ускоренный бег (этап 39). Стало: спринт'),
         ('sprint_bear', 'Медведь в рывке')]
clips = ''
for key, cap in CLIPS:
    if os.path.exists(os.path.join(IMG, 's40_clip_%s.webp' % key)):
        clips += '<figure><img src="img/s40_clip_%s.webp" alt=""><figcaption>%s</figcaption></figure>\n' % (key, cap)
    else:
        missing.append('clip ' + key)
facts = {}
fp = os.path.join(AUTO, 's40_facts.json')
if os.path.exists(fp):
    facts = json.load(open(fp, encoding='utf-8'))
sec = io.open(os.path.join(HERE, 's40_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{DOWNLOAD_ROWS}}': dl_rows,
    '{{CLIPS}}': clips,
    '{{STRIKE_ROWS}}': strike_rows,
    '{{SPRINT_ROWS}}': sprint_rows,
    '{{GAP_ROWS}}': gap_rows,
    '{{HORDE}}': '<figure><img src="img/s40_horde.jpg" alt=""><figcaption>Настоящая драка: первая волна орды прижала героя к двери подъезда. Здесь мерился второй ряд таблицы</figcaption></figure>\n' if has_horde else '',
    '{{FP}}': '<figure><img src="img/s40_fp.jpg" alt=""><figcaption>Те же удары глазами героя — так их видите вы</figcaption></figure>\n' if has_fp else '',
    '{{GALLERY}}': '<figure><img src="img/s40_gallery.jpg" alt=""><figcaption>Кадры в момент удара: лапа приходит в героя. Тестовая площадка на дороге вдоль дома</figcaption></figure>\n' if has_gallery else '',
    '{{STRIKES_N}}': 'восемь' if len(names_used) == 7 else str(len(names_used) + 1),   # семь в наборах видов и удар сверху у медведя
    '{{NEW_GAP}}': ru(gap['new'][0]) if gap['new'] else '?',
    '{{OLD_GAP}}': ru(gap['old'][0]) if gap['old'] else '?',
    '{{FOX_WIND}}': ru(wind.get('fox', (0, 0))[0], '%.2f'),
    '{{BEAR_WIND}}': ru(wind.get('bear_v1', (0, 0))[0], '%.2f'),
}.items():
    sec = sec.replace(key, val)
for k, v in facts.items():
    sec = sec.replace('{{%s}}' % k, str(v))
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- s40 -->', '<!-- /s40 -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- s40top -->', '<!-- /s40top -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- s39top -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Этап 40, удары, попадания и падения:</b> <a href="#s40" style="color:inherit">записанные удары по дистанции, реакции на попадание, падение замертво и спринт — ролики и замер</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'log', os.path.basename(LOG) if LOG else None, 'gallery', os.path.basename(GAL) if GAL else None)
print('gap', gap, 'horde', H_OLD, H_NEW)
print('reach', reach)
print('loops', loops, 'wind', wind)
print('missing', missing, 'unfilled', left)
