# Model sourcing (2026-11-16): builds the page "Модели: что заменить и на что" for the author.
#   python -I mdl_page.py      -> E:\dvor2007\reports\models\index.html
# img\   = our own pictures (frames from the game, my renders of downloaded models) - they go into the repository
# thumbs\ = the authors' own previews of the candidates (Sketchfab, Fab, Poly Haven) - a local copy for viewing,
#           listed in .gitignore, never committed
import glob, html, io, json, os, re, sys, time, urllib.request
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r'D:\dvor2007_work\models'
API = os.path.join(ROOT, 'api')
OUT = r'E:\dvor2007\reports\models'
IMG = os.path.join(OUT, 'img')
THB = os.path.join(OUT, 'thumbs')
AUTO = r'D:\dvor2007_work\auto'
for d in (IMG, THB):
    os.makedirs(d, exist_ok=True)
E = html.escape
missing = []


def newest(tag):
    c = sorted(d for d in glob.glob(os.path.join(AUTO, tag + '_2*')) if os.path.isdir(d))
    return c[-1] if c else None


# ---- catalogues
P = json.load(io.open(os.path.join(HERE, 'mdl_picks.json'), encoding='utf-8'))
SF = {}
for f in glob.glob(os.path.join(API, 'sf', '*.json')):
    for r in json.load(io.open(f, encoding='utf-8')):
        SF.setdefault(r['uid'], r)
MS = {r['uid']: r for r in json.load(io.open(os.path.join(API, 'megascans_3d.json'), encoding='utf-8'))}
FAB = {}
for f in glob.glob(os.path.join(API, 'fab', '*.json')):
    for r in json.load(io.open(f, encoding='utf-8')):
        FAB.setdefault(r['uid'], r)
PH = json.load(io.open(os.path.join(API, 'polyhaven_models.json'), encoding='utf-8'))
MAN = json.load(io.open(os.path.join(ROOT, 'dl', 'manifest.json'), encoding='utf-8')) if os.path.exists(os.path.join(ROOT, 'dl', 'manifest.json')) else []
DL = {(m['src'], m['id']): m for m in MAN}
FACTS = json.load(io.open(os.path.join(ROOT, 'audit_facts.json'), encoding='utf-8')) if os.path.exists(os.path.join(ROOT, 'audit_facts.json')) else {}


def num(v):
    return ('%d' % v) if v < 1000 else ('%s тыс.' % (('%.0f' % (v / 1000.0)) if v >= 10000 else ('%.1f' % (v / 1000.0)).replace('.', ',').replace(',0', '')))


def find_sf(name, uid=None):
    if uid and uid in SF:
        return SF[uid]
    low = name.lower()
    for test in (lambda n: n == low, lambda n: n.startswith(low), lambda n: low in n):
        m = [r for r in SF.values() if test((r['name'] or '').lower())]
        if m:
            return sorted(m, key=lambda r: -r['likes'])[0]
    return None


def find_ms(name, uid=None):
    if uid and uid in MS:
        return MS[uid]
    m = [r for r in MS.values() if r['name'] == name]
    return m[0] if m else None


def copy_thumb(src_path, dst_name, w=420):
    dst = os.path.join(THB, dst_name)
    if os.path.exists(dst):
        return True
    if not os.path.exists(src_path):
        return False
    try:
        im = Image.open(src_path).convert('RGB')
        im.thumbnail((w, w), Image.LANCZOS)
        im.save(dst, quality=84)
        return True
    except Exception:
        return False


def ph_thumb(aid):
    dst = os.path.join(THB, 'ph_%s.jpg' % aid)
    if os.path.exists(dst):
        return True
    try:
        req = urllib.request.Request('https://cdn.polyhaven.com/asset_img/thumbs/%s.png?width=420&height=315' % aid, headers={'User-Agent': 'asset-survey/1.0'})
        raw = urllib.request.urlopen(req, timeout=40).read()
        tmp = dst + '.png'
        open(tmp, 'wb').write(raw)
        im = Image.open(tmp).convert('RGBA')
        bg = Image.new('RGBA', im.size, (40, 42, 46, 255))
        bg.alpha_composite(im)
        bg.convert('RGB').save(dst, quality=86)
        os.remove(tmp)
        time.sleep(0.2)
        return True
    except Exception:
        return False


def cand(c):
    src, name = c[0], c[1]
    uid = c[2] if len(c) > 2 else None
    d = {'src': src, 'name': name, 'ok': False}
    if src == 'sf':
        r = find_sf(name, uid)
        if not r:
            missing.append('sf:' + name)
            return d
        ok = copy_thumb(os.path.join(API, 'sf_thumbs', r['uid'] + '.jpg'), 'sf_%s.jpg' % r['uid'])
        d.update({'ok': True, 'title': r['name'], 'img': ('thumbs/sf_%s.jpg' % r['uid']) if ok else '', 'url': r['url'], 'author': r['author'] or '', 'badge': 'Sketchfab · ' + r['license'],
                  'cls': 'sf', 'facts': '%s треугольников · карты до %d px · %s МБ' % (num(r['faces']), r['tex_px'], ('%.0f' % r['size_mb'])), 'state': 'по превью автора; файл не скачан (нужен вход на Sketchfab)'})
    elif src == 'ms':
        r = find_ms(name, uid)
        if not r:
            missing.append('ms:' + name)
            return d
        ok = copy_thumb(os.path.join(API, 'fab_thumbs', r['uid'] + '.jpg'), 'ms_%s.jpg' % r['uid'])
        if not ok and r.get('thumb'):
            try:
                raw = urllib.request.urlopen(urllib.request.Request(r['thumb'], headers={'User-Agent': 'Mozilla/5.0'}), timeout=40).read()
                open(os.path.join(API, 'fab_thumbs', r['uid'] + '.jpg'), 'wb').write(raw)
                ok = copy_thumb(os.path.join(API, 'fab_thumbs', r['uid'] + '.jpg'), 'ms_%s.jpg' % r['uid'])
            except Exception:
                ok = False
        m = DL.get(('ms', r['uid']))
        facts = 'скан Megascans'
        state = 'по превью Quixel; скачивается через ваш Fab'
        if m and m.get('tris'):
            facts = '%s треугольников · карты %d px · %.0f МБ' % (num(m['tris']), m['max_px'], m['bytes'] / 1048576.0)
            state = 'скачано и проверено'
        d.update({'ok': True, 'title': r['name'], 'img': ('thumbs/ms_%s.jpg' % r['uid']) if ok else '', 'url': 'https://www.fab.com/listings/' + r['uid'], 'author': 'Quixel', 'badge': 'Megascans · Fab',
                  'cls': 'ms', 'facts': facts, 'state': state, 'dl': bool(m and m.get('tris'))})
    elif src == 'fab':
        r = FAB.get(uid)
        if not r:
            missing.append('fab:' + name)
            return d
        ok = copy_thumb(os.path.join(API, 'fab_thumbs', r['uid'] + '.jpg'), 'fab_%s.jpg' % r['uid'])
        cc = 'CC-BY' in (r.get('license') or '')
        mb = max([v[1] for v in (r.get('formats') or {}).values()] + [0])
        d.update({'ok': True, 'title': r['name'], 'img': ('thumbs/fab_%s.jpg' % r['uid']) if ok else '', 'url': r['url'], 'author': r.get('author') or '',
                  'badge': 'Fab · ' + ('CC-BY' if cc else 'бесплатно'), 'cls': 'fab', 'facts': ('файлы до %.0f МБ' % mb) if mb else 'бесплатная модель',
                  'state': 'по превью автора; скачивается через ваш Fab уже сейчас'})
    else:
        r = PH.get(name)
        if not r:
            missing.append('ph:' + name)
            return d
        ok = ph_thumb(name)
        m = DL.get(('ph', name))
        facts = '%s треугольников · карты до %d px' % (num(r.get('polycount') or 0), (r.get('max_resolution') or [0])[0])
        state = 'по превью Poly Haven'
        if m and m.get('tris'):
            facts = '%s треугольников · карты %d px · %.0f МБ' % (num(m['tris']), m['max_px'], m['bytes'] / 1048576.0)
            state = 'скачано и проверено'
        d.update({'ok': True, 'title': r.get('name') or name, 'img': ('thumbs/ph_%s.jpg' % name) if ok else '', 'url': 'https://polyhaven.com/a/' + name, 'author': ', '.join((r.get('authors') or {}).keys()),
                  'badge': 'Poly Haven · CC0', 'cls': 'ph', 'facts': facts, 'state': state, 'dl': bool(m and m.get('tris'))})
    return d


# ---- "now" pictures: frames from the game
NOWRUN = newest('mdl_now')
EXTRA = {
    'now_cordon': ('s42_views', 's42v_cordon'), 'now_floods': ('s42_views', 's42v_cordon_far'), 'now_blanket': ('s42_views', 's42v_blanket'), 'now_crates': ('s42_views', 's42v_van'),
    'now_shop_aisle': ('s37r_door', 's37b_s02_aisle'), 'now_shop_shelf': ('s37r_door', 's37b_s04_shelf_close'), 'now_shop_checkout': ('s37r_shop', 's31_checkout_after_voice'),
    'now_shop_fridges': ('s37r_door', 's37b_s03_fridges'),
}
CROP = {'now_cordon': (0.1, 0.25, 0.9, 0.95), 'now_floods': (0.3, 0.25, 0.8, 0.75), 'now_blanket': (0.2, 0.3, 0.8, 0.9), 'now_crates': (0.0, 0.35, 0.62, 0.95),
        'now_shop_aisle': (0.0, 0.0, 1.0, 0.86), 'now_shop_shelf': (0.0, 0.0, 1.0, 0.86), 'now_shop_checkout': (0.0, 0.0, 1.0, 0.86), 'now_shop_fridges': (0.0, 0.0, 1.0, 0.86)}


def now_img(name):
    if not name:
        return ''
    dst = os.path.join(IMG, name + '.jpg')
    src = None
    if name in EXTRA:
        run = newest(EXTRA[name][0])
        if run:
            src = os.path.join(run, EXTRA[name][1] + '.png')
    elif NOWRUN:
        src = os.path.join(NOWRUN, name + '.png')
    if not src or not os.path.exists(src):
        if os.path.exists(dst):
            return 'img/%s.jpg' % name
        missing.append('now:' + name)
        return ''
    im = Image.open(src).convert('RGB')
    w, h = im.size
    c = CROP.get(name, (0.14, 0.06, 0.86, 0.80))
    im = im.crop((int(w * c[0]), int(h * c[1]), int(w * c[2]), int(h * c[3])))
    im.thumbnail((640, 640), Image.LANCZOS)
    im.save(dst, quality=86)
    return 'img/%s.jpg' % name


# ---- my renders of downloaded models
def render_img(m):
    if not m.get('render'):
        return ''
    src = m['render'] + '_sheet.jpg'
    dst = os.path.join(IMG, 'r_%s_%s.jpg' % (m['src'], m['slug']))
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        im = Image.open(src).convert('RGB')
        im.thumbnail((1500, 1500), Image.LANCZOS)
        im.save(dst, quality=86)
    return 'img/r_%s_%s.jpg' % (m['src'], m['slug'])


# ---- page
h = []
h.append('''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Модели: что заменить и на что</title>
<style>
:root{--bg:#f4f3ef;--fg:#1d1d1b;--mut:#66645e;--card:#fff;--line:#d9d6cd;--acc:#8a3b12;--ms:#1f6f5c;--sf:#2a5a9a;--ph:#7a5a12;--now:#7a1f1f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:1500px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:30px;margin:8px 0 6px}h2{font-size:23px;margin:44px 0 8px;border-top:2px solid var(--line);padding-top:22px}h3{font-size:17px;margin:26px 0 8px}
p{max-width:980px}.mut{color:var(--mut)}.note{background:#fff8e6;border-left:4px solid #d8a018;padding:10px 14px;max-width:980px;margin:14px 0}
table{border-collapse:collapse;margin:10px 0;max-width:1100px}td,th{border:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top;font-size:15px}th{background:#ebe8df}
td.n{text-align:right;white-space:nowrap}
.row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:8px 0 20px}
@media(max-width:1000px){.row{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:560px){.row{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:6px;overflow:hidden;display:flex;flex-direction:column}
.card .pic{aspect-ratio:4/3;background:#2a2c30;display:flex;align-items:center;justify-content:center;overflow:hidden}
.card .pic img{width:100%;height:100%;object-fit:cover;display:block}.card.now .pic img{object-fit:cover}
.card .pic.empty{color:#b9b6ad;font-size:14px;text-align:center;padding:12px}
.card .tx{padding:8px 10px 10px;font-size:14px;line-height:1.4}.card .tt{font-weight:600;font-size:15px;overflow-wrap:anywhere}
.badge{display:inline-block;font-size:12px;font-weight:600;color:#fff;border-radius:3px;padding:1px 7px;margin-bottom:4px}
.b-now{background:var(--now)}.b-ms{background:var(--ms)}.b-sf{background:var(--sf)}.b-ph{background:var(--ph)}.b-fab{background:#5a3f8a}
.st{color:var(--mut);font-size:13px}.st.ok{color:#17623f;font-weight:600}
a{color:var(--sf)}figure{margin:10px 0 22px;max-width:1500px}figure img{width:100%;height:auto;border:1px solid var(--line);border-radius:6px;display:block}
figcaption{font-size:14px;color:var(--mut);padding-top:5px}
.pair2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2.6fr);gap:12px;align-items:start;margin:8px 0 22px}@media(max-width:900px){.pair2{grid-template-columns:1fr}}
nav{display:flex;flex-wrap:wrap;gap:4px 16px;margin:10px 0 0}nav a{white-space:nowrap}
</style></head><body><main>''')
h.append('<h1>Модели: что заменить и на что</h1>')
h.append('<p class="mut">Составлено 16 ноября 2026. В игру ничего не вставлено: это выбор для вас. Кадры «сейчас» сняты в игре, превью кандидатов — картинки их авторов, «мои превью» — скачанные модели, отрисованные мной при одном и том же свете.</p>')
h.append('<nav>' + ''.join('<a href="#%s">%s</a>' % (g['id'], E(g['title'])) for g in P['groups']) + '<a href="#mine">Мои превью скачанного</a><a href="#chars">Персонажи</a><a href="#need">Что нужно от вас</a><a href="#lic">Лицензии</a></nav>')

# diagnosis
h.append('<h2 id="why">Почему картинка «пластиковая»</h2>')
if FACTS:
    f = FACTS
    h.append('<p>Вы правы, и это видно в цифрах. Я пересчитал всё, что стоит в уровнях игры.</p>')
    h.append('<table><tr><th>Что посчитано</th><th>Сколько</th></tr>'
             '<tr><td>Деталей в уровнях всего</td><td class="n">%s</td></tr>'
             '<tr><td>Из них кубы, плоскости, цилиндры и шары движка</td><td class="n">%s (%d%%)</td></tr>'
             '<tr><td>Настоящих моделей (разных)</td><td class="n">%d</td></tr>'
             '<tr><td>Из них меньше 500 треугольников</td><td class="n">%d (%d%%)</td></tr>'
             '<tr><td>Без карты рельефа</td><td class="n">%d (%d%%)</td></tr>'
             '<tr><td>Без карты шероховатости</td><td class="n">%d (%d%%)</td></tr></table>' % (
                 '{:,}'.format(f['pieces']).replace(',', ' '), '{:,}'.format(f['prim']).replace(',', ' '), round(100.0 * f['prim'] / f['pieces']), f['meshes'], f['lt500'], round(100.0 * f['lt500'] / f['meshes']),
                 f['no_normal'], round(100.0 * f['no_normal'] / f['meshes']), f['no_rough'], round(100.0 * f['no_rough'] / f['meshes'])))
    h.append('<p>Карта рельефа даёт мелкие неровности, карта шероховатости — разницу между матовым и блестящим. Без них поверхность отражает свет одинаково во всех точках: это и есть «пластик». Мало треугольников — это прямые рёбра и плоские грани там, где в жизни скругления, щели и вмятины.</p>')
    rows = ''.join('<tr><td>%s</td><td class="n">%d</td><td class="n">%d</td><td class="n">%d</td><td class="n">%s</td></tr>' % (E(o['name']), o['meshes'], o['no_normal'], o['no_rough'], num(o['median_tris'])) for o in f['origins'])
    h.append('<table><tr><th>Откуда модели</th><th>Моделей</th><th>Без рельефа</th><th>Без шероховатости</th><th>Треугольников (медиана)</th></tr>' + rows + '</table>')
    h.append('<p>Из кубов собраны: дома дальнего плана, гаражи (301 куб), лестница и перила подъезда, скамейки, дальние фонари и деревья, «стенка» в комнате (20 кубов), письменный стол героя (3 куба), щиток, батареи. Магазин почти целиком из моих брусков: 271 товар по 20–230 треугольников.</p>')
h.append('<div class="note"><b>Оговорка.</b> Хорошие модели — половина дела. Вторая половина — свет и материалы самой игры: одна и та же модель в игре выглядит проще, чем на превью автора. Поэтому после вашего выбора я сначала поставлю выбранное в отдельную пробную комнату с дворовым светом и покажу кадры из игры, а уже потом — в уровни.</div>')

# sources
h.append('<h2 id="src">Откуда брать</h2>')
h.append('<table><tr><th>Источник</th><th>Что там</th><th>Лицензия</th><th>Что сейчас</th></tr>'
         '<tr><td><b>Megascans</b> (Quixel, через Fab)</td><td>Сканы настоящих предметов: %s бесплатных 3D-моделей. Мебель, мусор, коробки, заграждения, двери, батареи, хлеб, обгоревшие кузова</td><td>Fab Standard License, бесплатно с 5 ноября 2026; коммерческая игра разрешена</td><td>Работает: вы вошли в Fab в панели браузера, файлы ложатся на диск D:. Скачано %d</td></tr>'
         '<tr><td><b>Sketchfab</b></td><td>Главный источник всего советского: машины, подъездные двери, плиты, холодильники, гаражи, заборы, площадки</td><td>Беру только CC-BY и CC0: можно в коммерческой игре, автора CC-BY надо назвать в титрах</td><td><b>Нужен ваш вход.</b> Каталог и превью открыты, но скачивание только после входа в аккаунт</td></tr>'
         '<tr><td><b>Poly Haven</b></td><td>Около 520 моделей высокого качества: заграждения, прожекторы, мебель, бытовая химия, инструмент</td><td>CC0, без условий</td><td>Работает без входа. Скачано %d</td></tr>'
         '<tr><td><b>Meshy</b></td><td>Генерация того, чего нигде нет: свои товары с названиями игры, бутылки «НЯ!», звери</td><td>Платные кредиты вашего аккаунта</td><td><b>Ключ не работает:</b> в переменной MESHY_API_KEY лежит значение из 14 символов, это не ключ</td></tr></table>' % (
             '{:,}'.format(len(MS)).replace(',', ' '), sum(1 for m in MAN if m['src'] == 'ms'), sum(1 for m in MAN if m['src'] == 'ph')))

total_c = 0
for g in P['groups']:
    h.append('<h2 id="%s">%s</h2>' % (g['id'], E(g['title'])))
    h.append('<p>%s</p>' % E(g['lead']))
    for it in g['items']:
        h.append('<h3>%s</h3><div class="row">' % E(it['what']))
        ni = now_img(it.get('now'))
        if ni:
            h.append('<div class="card now"><div class="pic"><img src="%s" alt="" loading="lazy"></div><div class="tx"><span class="badge b-now">сейчас в игре</span><div class="st">%s</div></div></div>' % (ni, E(it.get('note') or '')))
        else:
            h.append('<div class="card now"><div class="pic empty">кадра нет</div><div class="tx"><span class="badge b-now">сейчас в игре</span><div class="st">%s</div></div></div>' % E(it.get('note') or '—'))
        for c in it['c']:
            d = cand(c)
            if not d['ok']:
                continue
            total_c += 1
            pic = ('<a href="%s"><img src="%s" alt="" loading="lazy"></a>' % (E(d['url']), d['img'])) if d['img'] else '<div class="pic empty">нет превью</div>'
            h.append('<div class="card"><div class="pic">%s</div><div class="tx"><span class="badge b-%s">%s</span><div class="tt"><a href="%s">%s</a></div><div>%s%s</div><div class="st%s">%s</div></div></div>' % (
                pic, d['cls'], E(d['badge']), E(d['url']), E(d['title']), (E(d['author']) + ' · ') if d['author'] else '', E(d['facts']), ' ok' if d.get('dl') else '', E(d['state'])))
        h.append('</div>')

# my renders
h.append('<h2 id="mine">Мои превью скачанного</h2>')
h.append('<p>Каждая модель снята с двух сторон при одном и том же пасмурном свете, третья картинка — та же модель серой, без картинок: по ней видно, сколько деталей в самой форме, а не нарисовано. Числа измерены по скачанным файлам.</p>')
PAIRS = {'industrial_junkyard_vehicle_chassis_burned_01': 'now_car_moskvich', 'concrete_barrier': 'now_cordon', 'concrete_road_barrier': 'now_cordon', 'flood_lights': 'now_floods',
         'plastic_crate': 'now_crates', 'cardboard_boxes_pack': 'now_crates', 'wrinkled_tarp': 'now_blanket', 'urban_office_equipment_desk_wood_large_01': 'now_desk', 'metal_office_desk': 'now_desk',
         'urban_japanese_street_bench_wood_worn_01': 'now_bench_cubes', 'industrial_abandoned_factory_railing_metal_modular': 'now_stairs', 'cashregister_01': 'now_shop_checkout',
         'steel_frame_shelves_03': 'now_shop_aisle', 'black_bread': 'now_shop_shelf'}
for m in sorted(MAN, key=lambda x: (0 if x['slug'] in PAIRS else 1, x['src'], x['name'])):
    ri = render_img(m)
    if not ri:
        continue
    cap = '<b>%s</b> — %s, %s. %s треугольников, карты %d px%s%s, файл %.0f МБ.' % (
        E(m['name']), 'Megascans' if m['src'] == 'ms' else 'Poly Haven', E(m['license']), num(m.get('tris') or 0), m.get('max_px') or 0,
        ', есть карта рельефа' if m.get('normal_map') else ', карты рельефа нет', ' и шероховатости' if m.get('rough_map') else '', m['bytes'] / 1048576.0)
    pn = now_img(PAIRS.get(m['slug'])) if m['slug'] in PAIRS else ''
    if pn:
        h.append('<div class="pair2"><figure><img src="%s" alt="" loading="lazy"><figcaption>Сейчас в игре</figcaption></figure><figure><img src="%s" alt="" loading="lazy"><figcaption>%s</figcaption></figure></div>' % (pn, ri, cap))
    else:
        h.append('<figure><img src="%s" alt="" loading="lazy"><figcaption>%s</figcaption></figure>' % (ri, cap))

h.append(io.open(os.path.join(HERE, 'mdl_page_tail.html'), encoding='utf-8').read())

# licences of what was downloaded
h.append('<h2 id="lic">Что скачано: файлы, размеры, лицензии</h2>')
h.append('<p>Всё лежит на диске D: (<code>D:\\dvor2007_work\\megascans</code> и <code>D:\\dvor2007_work\\models\\dl</code>), в проект игры и в репозиторий не попало.</p>')
rows = ''.join('<tr><td>%s</td><td><a href="%s">%s</a></td><td>%s</td><td class="n">%.1f МБ</td><td>%s</td></tr>' % (
    'Megascans, Fab' if m['src'] == 'ms' else 'Poly Haven', E(m['url']), E(m['name']), E(m['files'][0][0]), m['bytes'] / 1048576.0, E(m['license'])) for m in MAN)
h.append('<table><tr><th>Источник</th><th>Модель</th><th>Файл</th><th>Размер</th><th>Лицензия</th></tr>%s<tr><th colspan="3">Всего</th><th class="n">%.0f МБ</th><th></th></tr></table>' % (rows, sum(m['bytes'] for m in MAN) / 1048576.0))
h.append('<p class="mut">Кандидаты с Sketchfab показаны по открытому каталогу: названия, авторы и лицензии — как на их страницах на момент поиска; перед скачиванием я сверю лицензию каждой модели ещё раз.</p>')
h.append('</main></body></html>')
io.open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write('\n'.join(h))
print('page ok, candidates', total_c, 'downloaded', len(MAN), 'missing', missing)
