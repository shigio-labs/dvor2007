# Stage 42 (2026-11-16): adds the section "Этап 42: вспышка во дворе" to the stage report (before "Проверка") and a note
# under the title. Idempotent (markers). Text: s42_report_text.html, {{...}} filled here.
# Frames: the newest finished runs s42_views (the outbreak) / s42_views_was (dvor.outbreak 0) / s42_chase (the first scene);
# facts: auto\s42_human_post.json (the run), the newest s42 regression list, the frame rate of both views runs.
#   python -I s42_report_section.py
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


NOW, WAS, CHASE = newest('s42_views'), newest('s42_views_was'), newest('s42_chase')


def num(v, fmt='%.0f'):
    return (fmt % v).replace('.', ',')


def plural(n, one, few, many):
    k = n % 100
    if 11 <= k <= 14:
        return many
    return one if n % 10 == 1 else few if 2 <= n % 10 <= 4 else many


def put(run, frame, out, width=1100, crop=None):
    p = os.path.join(run, frame + '.png') if run else None
    if not p or not os.path.exists(p):
        missing.append(out)
        return
    im = Image.open(p).convert('RGB')
    if crop:
        im = im.crop(crop)
    im = im.resize((width, int(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(IMG, out + '.jpg'), quality=86)


def clip(out, first, last, w=800, ms=95):
    fr = [os.path.join(CHASE, 's42c_%02d.png' % i) for i in range(first, last + 1)] if CHASE else []
    fr = [p for p in fr if os.path.exists(p)]
    if len(fr) < 6:
        missing.append(out)
        return
    frames = []
    for p in fr:
        im = Image.open(p).convert('RGB')
        # the bottom strip of the frame carries the subtitles and the key hints: the scene is above it
        im = im.crop((0, 0, im.size[0], int(im.size[1] * 0.845)))
        frames.append(im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS))
    frames[0].save(os.path.join(IMG, out + '.webp'), save_all=True, append_images=frames[1:] + [frames[-1]] * 6, duration=ms, loop=0, quality=76, method=4)


VIEWS = ['exit', 'fire', 'crash', 'cordon', 'van', 'blanket']
for v in VIEWS:
    put(WAS, 's42v_' + v, 's42_%s_was' % v)
    put(NOW, 's42v_' + v, 's42_%s_now' % v)
put(NOW, 's42v_cordon_far', 's42_cordon_far')
put(CHASE, 's42c_converted', 's42_converted')
CLIP = [int(x) for x in os.environ.get('S42_CLIP', '20,44').split(',')]
clip('s42_clip_chase', CLIP[0], CLIP[1])


def fig(name, cap, ext='jpg'):
    return '<figure><img src="img/%s.%s" alt=""><figcaption>%s</figcaption></figure>\n' % (name, ext, cap)


def pair(name, was, now):
    return '<div class="pair">\n' + fig('s42_%s_was' % name, 'Было: ' + was) + fig('s42_%s_now' % name, 'Стало: ' + now) + '</div>\n'


# the run moved onto the neighbours
run_m = run_n = None
hp = os.path.join(AUTO, 's42_human_post.json')
if os.path.exists(hp):
    h = json.load(open(hp, encoding='utf-8'))['humans']
    run_m, run_n = h['MechanicB']['after']['speed'][0], h['NeighbourB']['after']['speed'][0]
else:
    missing.append('run speeds')

# the frame rate with the outbreak and without, at the same standing points
jn = json.load(open(os.path.join(NOW, 'auto_interact.json'), encoding='utf-8')) if NOW else {}
jw = json.load(open(os.path.join(WAS, 'auto_interact.json'), encoding='utf-8')) if WAS else {}
parts = []
worst = None
for tag, title in (('yard_fire', 'у горящей машины'), ('yard_along', 'проезд вдоль дома, у кордона'), ('yard_long', 'двор в длину, у фургона')):
    if tag in jn and tag in jw:
        a, b = jw[tag]['avg_fps'], jn[tag]['avg_fps']
        parts.append('%s — %s %s в секунду (без вспышки %s)' % (title, num(b), plural(int(round(b)), 'кадр', 'кадра', 'кадров'), num(a)))
        d = (a - b) / a * 100 if a > 0 else 0
        worst = d if worst is None else max(worst, d)
cost_note = 'нет данных'
cost_short = ''
if parts:
    cost_note = 'Замер в трёх точках двора, орда придержана, чтобы считать только декорации и свет: ' + '; '.join(parts) + '. '
    # where the cost sits: the same view with the shadows of the fire switched off (s42_cost run)
    cost = newest('s42_cost')
    jc = json.load(open(os.path.join(cost, 'auto_interact.json'), encoding='utf-8')) if cost else {}
    if worst is not None and worst < 4:
        cost_note += 'Разницы нет.'
        cost_short = 'На частоту кадров это не повлияло.'
    elif worst is not None:
        cost_short = 'Цена — до %s%% частоты кадров.' % num(worst)
        if 'fire_all' in jc and 'fire_noshadow' in jc and 'along_all' in jc and 'along_noshadow' in jc:
            cost_note += ('Почти вся цена — тени, которые огонь бросает по двору: с выключенными тенями (<code>dvor.outbreak.shadows 0</code>) у огня %s вместо %s, у кордона %s вместо %s. '
                          'Я оставил тени включёнными: бегущие силуэты и их тени на дороге и есть сцена. Сами декорации, дым и пламя почти ничего не стоят.' % (
                              num(jc['fire_noshadow']['avg_fps']), num(jc['fire_all']['avg_fps']), num(jc['along_noshadow']['avg_fps']), num(jc['along_all']['avg_fps'])))
        else:
            cost_note += 'Самая дорогая точка стоит %s%% частоты кадров.' % num(worst)

# the tests
reg = sorted(glob.glob(os.path.join(LOGS, 'regress_s42_*.txt')), key=os.path.getmtime)
last = {}
if reg:
    for line in io.open(reg[-1], encoding='utf-8-sig', errors='replace').read().splitlines():
        m = re.match(r'^(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m:
            last[m.group(1)] = (int(m.group(2)), int(m.group(3)))
scen, total, failed = len(last), sum(p + f for p, f in last.values()), sum(f for p, f in last.values())
bad = [n for n, (p, f) in last.items() if f]
test = 'Новый сценарий «outbreak» в наборе автотестов: декорации на месте, первая волна ждёт сцену, сосед пойман и превращён, бутылка берётся с ящиков у фургона, вторая пара выбегает, громкоговоритель отвечает у огня и у кордона, никто из врагов не появился на крыше — %s. ' % (
    ('%d из %d' % (last['outbreak'][0], sum(last['outbreak']))) if 'outbreak' in last else 'нет данных')
test += ('Полная регрессия: %d %s, %d %s, не прошло %d%s.' % (scen, plural(scen, 'сценарий', 'сценария', 'сценариев'), total, plural(total, 'проверка', 'проверки', 'проверок'),
                                                                        failed, (' (' + ', '.join(bad) + ')') if bad else '')) if scen else 'Полная регрессия: нет данных.'

# after the regression only the help texts of two console variables were corrected; three yard scenarios were repeated on
# that last build
san = os.path.join(LOGS, 's42_final_sanity.txt')
if os.path.exists(san):
    rows = re.findall(r'^(\w+)\s+pass=(\d+) fail=(\d+)', io.open(san, encoding='utf-8-sig', errors='replace').read(), flags=re.M)
    if rows:
        sp, sf = sum(int(p) for _, p, f in rows), sum(int(f) for _, p, f in rows)
        test += (' После регрессии в коде поправлены только тексты подсказок к двум настройкам; на этой последней сборке повторены %s: %d из %d.' % (
            ', '.join('«%s»' % n for n, _, _ in rows), sp, sp + sf))

sec = io.open(os.path.join(HERE, 's42_report_text.html'), encoding='utf-8').read()
for key, val in {
    '{{PAIR_EXIT}}': pair('exit', 'двор после подъезда — тот же мирный вечер', 'горит машина напротив, сигнализация, «отдыхающие», шары'),
    '{{CLIP_CHASE}}': fig('s42_clip_chase', 'С порога подъезда, замедлено: сосед бежит мимо горящей машины, лиса настигает его, розовое облако', 'webp'),
    '{{FIG_CONVERT}}': fig('s42_converted', 'Там же через несколько секунд: на месте соседа встал заяц'),
    '{{PAIR_FIRE}}': pair('fire', 'ряд машин через дорогу', 'одна из них горит'),
    '{{PAIR_CRASH}}': pair('crash', 'проезд перед подъездом', 'две машины лоб в лоб'),
    '{{PAIR_CORDON}}': pair('cordon', 'выезд со двора', 'кордон «Гармонии»'),
    '{{FIG_CORDON_FAR}}': fig('s42_cordon_far', 'Кордон от подъезда: прожекторы светят вдоль дороги в туман'),
    '{{PAIR_VAN}}': pair('van', 'фургон в ряду машин', 'ящики «НЯ!» у фургона развозки, водитель «отдыхает» у колеса'),
    '{{PAIR_TABLE}}': pair('blanket', 'стол с дегустацией у дома', 'стола нет; на его месте «отдыхающий» с шаром'),
    '{{RUN_M}}': num(run_m) if run_m else 'нет данных',
    '{{RUN_N}}': num(run_n) if run_n else 'нет данных',
    '{{COST_SHORT}}': cost_short,
    '{{COST_NOTE}}': cost_note,
    '{{TEST_NOTE}}': test,
}.items():
    sec = sec.replace(key, val)
left = re.findall(r'\{\{\w+\}\}', sec)

s = io.open(REPORT, encoding='utf-8').read()
MARK, END = '<!-- s42 -->', '<!-- /s42 -->'
if MARK in s:
    a = s.index(MARK)
    b = s.index(END, a) + len(END)
    s = s[:a] + s[b:].lstrip('\n')
anchor = '<h2>Проверка</h2>'
assert s.count(anchor) == 1
s = s.replace(anchor, MARK + '\n' + sec + END + '\n' + anchor)
TOP, TOPEND = '<!-- s42top -->', '<!-- /s42top -->'
if TOP in s:
    a = s.index(TOP)
    b = s.index(TOPEND, a) + len(TOPEND)
    s = s[:a] + s[b:].lstrip('\n')
top_anchor = '<!-- s38btop -->'
assert s.count(top_anchor) == 1
s = s.replace(top_anchor, TOP + '<div class="note"><b>Самое новое — этап 42, вспышка во дворе:</b> <a href="#s42" style="color:inherit">огонь, аварии, кордон «Гармонии», сосед, которого ловят на глазах, фургон с «НЯ!» — было и стало</a>.</div>' + TOPEND + '\n' + top_anchor)
# the note of stage 38b still called itself the newest
s = s.replace('<b>Самое новое — этап 38б:</b>', '<b>Этап 38б:</b>')
io.open(REPORT, 'w', encoding='utf-8').write(s)
print('report ok', len(s), 'now', NOW and os.path.basename(NOW), 'was', WAS and os.path.basename(WAS), 'chase', CHASE and os.path.basename(CHASE),
      'regression', scen, total, failed, bad, 'missing', missing, 'unfilled', left)
print(cost_note)
