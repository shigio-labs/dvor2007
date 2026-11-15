# Stage 39: adds the section "Этап 39" to the stage report (before "Проверка") and a note under the title. Idempotent.
# Text: s39_report_text.html next to this file, {{...}} places are filled here.
# Frames: the newest s39_lookold_* run (old animation, interact_steps_s39_look_old.txt) and the newest s39_look_* run (new
# layer, interact_steps_s39_look.txt). Numbers: the newest parade log (auto_s39_parade_*.log or the regression's
# auto_s37r_anim_*.log): old against new slide per movement, the measured loop speeds per species.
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


OLD, NEW = newest_dir('s39_lookold'), newest_dir('s39_look')


def font(size):
    for f in (r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def tile(run, frame, w, crop=(0.22, 0.06, 0.78, 1.0)):
    src = os.path.join(run, frame + '.png') if run else None
    if not src or not os.path.exists(src):
        missing.append(frame)
        return None
    im = Image.open(src).convert('RGB')
    W, H = im.size
    im = im.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
    return im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)


def rows(out, items, w=440):
    """items = [(label, run, [frames])]: one row of frames per item, the label in its corner."""
    strips = []
    for label, run, frames in items:
        tiles = [t for t in (tile(run, f, w) for f in frames) if t is not None]
        if not tiles:
            return
        h = tiles[0].size[1]
        row = Image.new('RGB', (w * len(tiles), h))
        for i, t in enumerate(tiles):
            row.paste(t, (i * w, 0))
        d = ImageDraw.Draw(row)
        f = font(30)
        d.rectangle((0, 0, d.textlength(label, font=f) + 28, 48), fill=(0, 0, 0))
        d.text((14, 6), label, font=f, fill=(255, 255, 255))
        strips.append(row)
    W = max(s.size[0] for s in strips)
    sheet = Image.new('RGB', (W, sum(s.size[1] for s in strips) + 6 * (len(strips) - 1)), (255, 255, 255))
    y = 0
    for s in strips:
        sheet.paste(s, (0, y))
        y += s.size[1] + 6
    sheet.save(os.path.join(IMG, out + '.jpg'), quality=86)


def pair(out, case, frames_old, frames_new):
    rows(out, [('Было', OLD, ['s39o_%s_%d' % (case, k) for k in frames_old]), ('Стало', NEW, ['s39l_%s_%d' % (case, k) for k in frames_new])])


pair('s39_pair_chase_bear', 'chase_bear', [1, 2, 3], [1, 2, 3])
pair('s39_pair_chase_fox', 'chase_fox', [1, 3, 4], [1, 3, 4])
pair('s39_pair_chase_cat', 'chase_cat', [2, 3, 4], [2, 3, 4])
pair('s39_pair_walk_fox', 'walk_fox', [1, 2, 3], [2, 3, 4])
pair('s39_pair_walk_bear', 'walk_bear', [1, 2, 3], [1, 2, 3])
pair('s39_pair_side_fox', 'side_fox', [2, 3, 4], [1, 2, 3])
pair('s39_pair_charge_bear', 'charge_bear', [2, 3, 4], [2, 3, 4])
rows('s39_new_others', [('Енот', NEW, ['s39l_chase_raccoon_%d' % k for k in (1, 2, 4)]), ('Скунс', NEW, ['s39l_chase_skunk_%d' % k for k in (2, 3, 4)])])


def newest_log():
    c = glob.glob(os.path.join(LOGS, 'auto_s39_parade_*.log')) + glob.glob(os.path.join(LOGS, 'auto_s37r_anim_*.log'))
    c = [f for f in c if 'DVOR_ANIM summary' in io.open(f, encoding='utf-8', errors='replace').read()]
    return max(c, key=os.path.getmtime) if c else None


LOG = newest_log()
num = {'old': {}, 'new': {}}
loops = {}
mode, cur = None, None
if LOG:
    for line in io.open(LOG, encoding='utf-8', errors='replace'):
        if 'cmd dvor.anim.loco 0' in line:
            mode = 'old'
        elif 'cmd dvor.anim.loco 1' in line:
            mode = 'new'
        m = re.search(r'DVOR_ANIM parade n=\d+ speed=(\d+) face=(\d+)', line)
        if m:
            cur = (int(m.group(1)), int(m.group(2)))
        m = re.search(r'DVOR_ANIM summary n=(\d+) slide=([\d.]+) body=(\d+) ratio=[\d.]+ \| steady n=(\d+) slide=([\d.]+) body=(\d+)', line)
        if m and mode and cur:
            num[mode][cur] = {'all': float(m.group(2)), 'body': int(m.group(3)), 'steady': float(m.group(5)), 'steady_body': int(m.group(6)), 'steady_n': int(m.group(4))}
        m = re.search(r'DVOR_LOCO set (\w+) valid=1 walk=(\d+) jog=(\d+)', line)
        if m:
            loops[m.group(1)] = (int(m.group(2)), int(m.group(3)))


def ru(v, fmt='%.0f'):
    return (fmt % v).replace('.', ',')


CASES = [((330, 0), 'Погоня, бег вперёд', '330'), ((150, 0), 'Шаг вперёд', '150'), ((700, 0), 'Рывок', '620–780'),
         ((120, 90), 'Шаг вбок (кружит рядом с героем)', '70–180'), ((160, 180), 'Отход назад', '160–300')]
slide_rows = ''
for key, title, game in CASES:
    o, n = num['old'].get(key), num['new'].get(key)
    if not o or not n:
        slide_rows += '<tr><td>%s</td><td>%s</td><td colspan="3">нет данных</td></tr>\n' % (title, game)
        continue
    bar = lambda v, col: '<span style="display:inline-block;height:10px;width:%dpx;background:%s;vertical-align:middle;margin-right:6px"></span>' % (max(2, int(v * 0.35)), col)
    slide_rows += '<tr><td>%s</td><td>%d см/с<br><small>в игре %s</small></td><td>%s%s см/с</td><td>%s%s см/с</td><td>%s см/с</td></tr>\n' % (
        title, key[0], game, bar(o['steady'], '#b3261e'), ru(o['steady']), bar(n['steady'], '#2e7d32'), ru(n['steady'], '%.1f'), ru(n['all']))
NAMES = [('fox', 'Лиса', 'ровный бег, руки свободно; основной бегун толпы'),
         ('hare', 'Заяц', 'пружинит: длинные шаги, корпус сильно ходит вверх-вниз'),
         ('hyena', 'Гиена', 'бежит низко: присев, спина наклонена вперёд, голова к герою'),
         ('raccoon', 'Енот', 'слегка пригнувшись, собранно'),
         ('cat_v1', 'Кот', 'мягкий пружинистый шаг, шаги чаще'),
         ('skunk', 'Скунс', 'семенит: шаги на треть короче и чаще, руки болтаются'),
         ('bear_v1', 'Медведь', 'вперевалку: ноги шире, корпус перекатывается над опорной ногой, шаги реже и длиннее')]
trait_rows = ''
for key, name, how in NAMES:
    w, j = loops.get(key, (0, 0))
    trait_rows += '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>\n' % (name, how, w or '—', j or '—')
old_speed = {}
p = os.path.join(AUTO, 's39_old_clip_speed.json')
if os.path.exists(p):
    old_speed = json.load(open(p))
lib = glob.glob(r'E:\dvor2007\Dvor2007\Content\Dvor2007\Anim\Lib\*\*.uasset')
facts = {}
fp = os.path.join(AUTO, 's39_facts.json')
if os.path.exists(fp):
    facts = json.load(open(fp, encoding='utf-8'))


def fig(name, cap):
    return '<figure><img src="img/%s.jpg" alt=""><figcaption>%s</figcaption></figure>\n' % (name, cap)


CLIPCAP = {'bear': 'Медведь', 'fox': 'Лиса', 'cat': 'Кот'}
clips = ''
for sp, name in CLIPCAP.items():
    if os.path.exists(os.path.join(IMG, 's39_clip_%s.webp' % sp)):
        clips += '<figure><img src="img/s39_clip_%s.webp" alt=""><figcaption>%s в погоне, 330 см/с, замедлено примерно вдвое. Смотрите на ступню, которая стоит на земле</figcaption></figure>\n' % (sp, name)
if clips:
    clips = '<p>Короткие ролики из игры: камера стоит на месте, фурри пробегает мимо. Слева старая анимация, справа новая, скорость тела одинаковая.</p>\n' + clips
oc, nc = num['old'].get((330, 0)), num['new'].get((330, 0))
ch = num['new'].get((700, 0))
sec = io.open(os.path.join(HERE, 's39_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{PAIR_CHASE_BEAR}}': fig('s39_pair_chase_bear', 'Медведь в погоне, 330 см/с. Было: ноги почти стоят, тело едет. Стало: бежит, каждый шаг отталкивается от земли'),
    '{{PAIR_CHASE_FOX}}': fig('s39_pair_chase_fox', 'Лиса в погоне, 330 см/с'),
    '{{PAIR_CHASE_CAT}}': fig('s39_pair_chase_cat', 'Кот в погоне, 330 см/с. Было: прогулочный шаг на скорости бега. Стало: бег'),
    '{{PAIR_WALK_FOX}}': fig('s39_pair_walk_fox', 'Лиса идёт шагом, 150 см/с. Было: клип спринта в замедлении. Стало: шаг'),
    '{{PAIR_WALK_BEAR}}': fig('s39_pair_walk_bear', 'Медведь идёт шагом, 150 см/с'),
    '{{PAIR_SIDE_FOX}}': fig('s39_pair_side_fox', 'Лиса идёт боком, 120 см/с, лицом к камере не поворачиваясь. Было: бежит «вперёд», а едет вбок. Стало: переступает вбок'),
    '{{PAIR_CHARGE_BEAR}}': fig('s39_pair_charge_bear', 'Медведь в рывке, 620 см/с'),
    '{{NEW_OTHERS}}': fig('s39_new_others', 'Енот и скунс в погоне, 330 см/с: новая анимация'),
    '{{CLIPS}}': clips,
    '{{SLIDE_ROWS}}': slide_rows,
    '{{TRAIT_ROWS}}': trait_rows,
    '{{OLD_CHASE}}': ru(oc['steady']) if oc else '?',
    '{{NEW_CHASE}}': ru(nc['steady'], '%.1f') if nc else '?',
    '{{CHARGE_BODY}}': str(ch['body']) if ch else '?',
    '{{SPECIES_N}}': 'семь',
    '{{BEAR_OLD}}': str(old_speed.get('bear_v1', 33)),
    '{{CLIPS_N}}': str(len(lib)),
    '{{CLIPS_MB}}': ru(sum(os.path.getsize(f) for f in lib) / 1048576.0),
    '{{FOX_WALK}}': str(loops.get('fox', (0, 0))[0]), '{{FOX_JOG}}': str(loops.get('fox', (0, 0))[1]),
    '{{BEAR_WALK}}': str(loops.get('bear_v1', (0, 0))[0]), '{{BEAR_JOG}}': str(loops.get('bear_v1', (0, 0))[1]),
}.items():
    sec = sec.replace(key, val)
for k, v in facts.items():
    sec = sec.replace('{{%s}}' % k, str(v))
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- s39 -->', '<!-- /s39 -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- s39top -->', '<!-- /s39top -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<h2>Почему игра казалась «тормознутой»</h2>'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Этап 39, движение врагов:</b> <a href="#s39" style="color:inherit">шаг и бег по записанным движениям, ступни больше не едут — кадры и замер</a>.</div>' + TOPEND + '\n' + top_anchor)
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'old', os.path.basename(OLD) if OLD else None, 'new', os.path.basename(NEW) if NEW else None, 'log', os.path.basename(LOG) if LOG else None)
print('numbers', json.dumps({k: {'%d/%d' % kk: vv for kk, vv in v.items()} for k, v in num.items()}, ensure_ascii=False))
print('loops', loops, 'missing', missing, 'unfilled', left)
