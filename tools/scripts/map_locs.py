# Sheets 3-5 of the game map: rough plans of the locations that are not built yet (4 ... 13 of the approved plan).
#   python -I map_locs.py [3] [4] [5]     -> codex/02_Геймдизайн/map/03_...png, 04_...png, 05_...png
# Everything here is a PROPOSAL for the layout: the content of each location (events, enemies, bosses, anomalies) is the approved plan,
# the geometry, the sizes and the order of the beats inside a location are mine.
import sys, math, random, textwrap
sys.path.insert(0, r'D:\dvor2007_work\scripts')
from map_kit import *

W, H = 2600, 1800
K = dict(out='#e6e1d4', road='#cfc9bd', walk='#ded9cc', room='#f6f0e2', shop='#f1dfb3', dark='#57515c', arena='#f2cfc7', boss='#e6aba2', svc='#d6d1c5',
         green='#cddab9', water=C['water'], anom='#e2d0f2', wall='#4a443d', stall='#d9a45f', metal='#9aa3a8', army='#c3c7a7', pink='#ecc6da', forest=C['forest'],
         yellow='#e9d98a', field='#ddd6b4')
COLS = [0.012, 0.3413, 0.6706]
CW = 0.3174
PLAN_T, PLAN_H = 0.872, 0.470          # top and height of the plan axes (figure fractions)
ASPECT = (CW * W) / (PLAN_H * H)       # width / height of a plan frame


def frame(w):
    """A plan frame w metres wide with the card's aspect -> (xlim, ylim)."""
    return (0, w), (0, w / ASPECT)


def room(ax, x, y, w, h, kind='room', name=None, size=8.0, ec=None, lw=1.0, z=4, rot=0, color=None, weight='normal', alpha=1.0, ls='-', hatch=None, at=None):
    box(ax, x, y, x + w, y + h, K.get(kind, kind), ec or K['wall'], lw, z, alpha, hatch, ls)
    if name:
        lx, ly = at or (x + w / 2, y + h / 2)
        label(ax, lx, ly, name, size=size, rot=rot, hl=0, z=z + 1, color=color or ('white' if kind == 'dark' else C['ink']), weight=weight, ls=1.05)


def tag(ax, x, y, s, kind='plan', size=9.6):
    mark(ax, x, y, s, kind, size=size)


def note(ax, x, y, s, size=8.2, color=None, ha='center', weight='normal', rot=0, hc=None, style='normal'):
    label(ax, x, y, s, size=size, color=color or C['ink'], ha=ha, weight=weight, rot=rot, hl=2.3, hc=hc or K['out'], ls=1.05, style=style)


def pick(ax, x, y):
    """A thing to pick up: a gold diamond (what it is - in the room's own label)."""
    ax.scatter([x], [y], marker='D', s=46, color=C['gold'], edgecolors='white', linewidths=0.9, zorder=24)


def hold(ax, x, y, w, h, s=None):
    """A place where the horde is held: red dashed outline."""
    box(ax, x, y, x + w, y + h, 'none', C['danger'], 1.6, z=15, ls=(0, (4, 2)))
    if s:
        label(ax, x + w / 2, y + h + ax.get_ylim()[1] * 0.014, s, size=7.8, color=C['danger'], weight='bold', hl=2.2)


def card(fig, i, num, name, mins, kind, sub, lim_w, draw, beats, need, wrap=95):
    x0 = COLS[i]
    fig.text(x0 + 0.012, 0.915, num, fontsize=14 if len(num) < 3 else 10.5, color='white', fontweight='bold', ha='center', va='center',
             bbox=dict(boxstyle='circle,pad=0.3', facecolor=C[kind], edgecolor='white', linewidth=1.4))
    fig.text(x0 + 0.030, 0.927, name, fontsize=17.5, fontweight='bold', color=C['ink'], ha='left', va='top')
    fig.text(x0 + CW, 0.921, '%s мин' % mins, fontsize=12, color=C['soft'], ha='right', va='top')
    fig.text(x0 + 0.030, 0.9005, sub, fontsize=10.6, color=C['soft'], ha='left', va='top')
    xl, yl = frame(lim_w)
    ax = map_axes(fig, [x0, PLAN_T - PLAN_H, CW, PLAN_H], xl, yl)
    ax.set_facecolor(K['out'])
    draw(ax)
    tx = panel(fig, [x0, 0.014, CW, PLAN_T - PLAN_H - 0.014 - 0.010])
    y = 0.962
    lh = 0.0352
    for t, k, s in beats:
        y = bullet(tx, 0.012, y, t, k, s, size=10.9, width=wrap, lh=lh, dx=0.058, tag_size=9.4 if len(t) < 2 else 8.4, tx=0.026)
    y -= 0.004
    tx.plot([0.02, 0.98], [y, y], color=C['faint'], lw=0.8)
    y -= 0.020
    tx.text(0.02, y, 'ЧТО СТРОИТЬ И КАКИЕ НАБОРЫ МОДЕЛЕЙ НУЖНЫ', fontsize=8.2, fontweight='bold', color=C['soft'], va='top')
    y -= 0.034
    for ln in textwrap.wrap(need, wrap + 10):
        tx.text(0.02, y, ln, fontsize=10.4, color=C['ink'], va='top'); y -= lh * 0.97
    if y < 0.0:
        print('TEXT OVERFLOW in card', num, round(y, 3))
    return ax


def sbar(ax, m, step=None, right=False):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    x = xl[1] * (0.965) - m if right else xl[1] * 0.035
    scale_bar(ax, x, yl[1] * 0.026, m, step=step or m / 2, h=yl[1] * 0.011, size=8)


def legend_strip(fig):
    a = text_axes(fig, [0.47, 0.948, 0.518, 0.036])
    items = [('mark', C['plan'], '1', 'шаг маршрута'), ('mark', C['danger'], 'Б', 'босс'), ('mark', C['anomaly'], 'А', 'вход в аномалию'),
             ('dia', C['gold'], '', 'что подобрать'), ('hold', C['danger'], '', 'держим орду'), ('line', C['plan'], '', 'маршрут')]
    x = 0.0
    for k, col, t, s in items:
        if k == 'mark':
            a.text(x + 0.014, 0.5, t, fontsize=9, color='white', fontweight='bold', ha='center', va='center',
                   bbox=dict(boxstyle='circle,pad=0.25', facecolor=col, edgecolor='white', linewidth=1.0))
        elif k == 'dia':
            a.scatter([x + 0.014], [0.5], marker='D', s=46, color=col, edgecolors='white', linewidths=0.9)
        elif k == 'hold':
            a.add_patch(patches.Rectangle((x + 0.002, 0.22), 0.024, 0.56, facecolor='none', edgecolor=col, linewidth=1.5, linestyle=(0, (4, 2))))
        else:
            a.plot([x, x + 0.028], [0.5, 0.5], color=col, lw=2.6)
        a.text(x + 0.036, 0.5, s, fontsize=10, va='center', color=C['ink'])
        x += 0.058 + len(s) * 0.0118


def R(ax, pts, **k):
    k.setdefault('lw', 2.3); k.setdefault('z', 18); k.setdefault('head', 7)
    route(ax, pts, k.pop('color', C['plan']), **k)


# ---------------------------------------------------------------- an unrolled route in three runs (the chase, the motorcycle ride)
def strip(ax, names, events, caption, river_row=None, rails_row=None, extras=None):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    Wd, Hd = xl[1], yl[1]
    rows = [Hd * 0.775, Hd * 0.485, Hd * 0.195]
    x0, x1 = Wd * 0.215, Wd * 0.785
    rw = Hd * 0.058
    if river_row is not None:
        y = rows[river_row]
        box(ax, 0, y - rw * 2.75, Wd, y - rw * 1.45, K['water'], None, z=1)
        label(ax, Wd * 0.5, y - rw * 2.1, 'в о д а', size=9, color='#5b8199', style='italic', hl=0)
    for (ya, yb, xx, th1, th2) in ((rows[0], rows[1], x1, -90, 90), (rows[1], rows[2], x0, 90, 270)):
        cy = (ya + yb) / 2; r = (ya - yb) / 2
        ax.add_patch(patches.Wedge((xx, cy), r + rw / 2, th1, th2, width=rw, facecolor='#fbfaf5', edgecolor='#bdb6a8', linewidth=0.9, zorder=2.9))
    for i, y in enumerate(rows):
        box(ax, x0, y - rw / 2, x1, y + rw / 2, '#fbfaf5', '#bdb6a8', 0.9, z=3)
        ax.plot([x0, x1], [y, y], color='#cfc9bd', lw=0.8, ls=(0, (6, 5)), zorder=3.2)
        label(ax, x0, y - rw * 0.98, names[i], size=9.0, weight='bold', color=C['soft'], ha='left', hl=2.3, hc=K['out'])
    if rails_row is not None:
        for d in (0.2, -0.2):
            ax.plot([x0, x1], [rows[rails_row] + rw * d, rows[rails_row] + rw * d], color=C['rail'], lw=1.1, ls=(0, (2, 2)), zorder=3.4)
    for i, y in enumerate(rows):
        a, b = (x0, x1) if i != 1 else (x1, x0)
        route(ax, [(a, y), (b, y)], C['plan'], lw=2.6, ls=(0, (5, 2)), z=10, head=8, arrow=(i == 2))
    for r, t, s, k, txt, tier in events:
        x = x0 + (x1 - x0) * t; y = rows[r]
        tag(ax, x, y, s, k, size=9.6)
        yy = y + rw * (1.35 if tier == 0 else 2.75)
        if tier == 1:
            ax.plot([x, x], [y + rw * 0.6, yy - rw * 0.55], color=C['faint'], lw=0.8, zorder=9)
        label(ax, x, yy, txt, size=8.4, hl=2.3, hc=K['out'], va='center', ls=1.05)
    label(ax, Wd * 0.5, Hd * 0.962, caption, size=9.4, color=C['soft'], hl=0)
    if extras:
        extras(ax, rows, x0, x1, rw, Wd, Hd)


# =====================================================================================  4. the chase
def chase_extras(ax, rows, x0, x1, rw, Wd, Hd):
    xg = x0 + (x1 - x0) * 0.52
    room(ax, xg - Wd * 0.04, rows[1] - rw * 2.15, Wd * 0.08, rw * 0.85, 'shop', 'АЗС', size=7.6, z=3.6)
    xb = x0 + (x1 - x0) * 0.02
    box(ax, xb - Wd * 0.006, rows[1] - rw * 0.62, xb + Wd * 0.006, rows[1] + rw * 0.62, C['plan'], None, z=11)
    ax.scatter([x1 + Wd * 0.05], [rows[2]], marker='X', s=200, color=C['danger'], edgecolors='white', linewidths=1.0, zorder=14)


def draw_chase(ax):
    ev = [
        (0, 0.02, '1', 'plan', 'выезд из-за\nдома-пластины', 0), (0, 0.26, '2', 'plan', 'первая «шестёрка»:\nвыдавить в столб', 1),
        (0, 0.50, '3', 'plan', 'заслон «Гармонии»:\nобъезд по газону', 0), (0, 0.75, '4', 'plan', 'две «Волги»\nберут в клещи', 1),
        (0, 0.99, '5', 'plan', 'кольцо: трамвай\nна круге', 0),
        (1, 0.80, '6', 'plan', 'трамвай в лоб —\nна встречную', 0), (1, 0.55, '7', 'plan', 'АЗС: враг влетает\nв колонки, взрыв', 1),
        (1, 0.30, '8', 'plan', 'тихая минута:\nспор, чей «Матиз»', 0), (1, 0.05, '9', 'plan', 'мост закрыт:\nразворот ручником', 1),
        (2, 0.30, 'Б', 'danger', 'ПАЗ-таран: выбить водителя,\nавтобус уходит в реку', 0), (2, 0.66, '10', 'plan', 'выстрел по колесу\nна Рыночной', 0),
        (2, 0.97, '11', 'plan', 'встречный КрАЗ.\nТемнота', 0),
    ]
    strip(ax, ['ул. Космонавтов · 1,2 км', 'проспект с трамваем · 1,4 км', 'набережная · 0,6 км  и  Рыночная ул. · 0,3 км'], ev,
          'Развёртка маршрута, не в масштабе: три отрезка, двенадцать событий, ≈ 3,5 км', river_row=2, rails_row=1, extras=chase_extras)


CHASE_BEATS = [
    ('1', 'plan', 'Выезд. Саша с пистолетом охраны высовывается в окно, Серёга за рулём — вид от третьего лица, как у «Матиза» сейчас. Полминуты на то, чтобы привыкнуть к рулю.'),
    ('2', 'plan', 'Первый преследователь подрезает. Урок на всю главу: прижать его к столбу или к стоящей машине, а не убегать.'),
    ('3', 'plan', 'Заслон поперёк улицы — тот же полосатый барьер и прожектора, что во дворе. Объезд по газону и тротуару.'),
    ('4', 'plan', '«Волги» с двух сторон; Саша снимает фурри с крыш, пока игрок держит машину ровно.'),
    ('5', 'plan', 'Кольцо. Трамвай идёт по кругу — его можно подставить преследователям.'),
    ('6', 'plan', 'Проспект: трамвай-«обнимашка» навстречу, уход на встречную полосу.'),
    ('7', 'plan', 'АЗС: первый большой взрыв игры. Его же можно устроить самому, выдавив туда врага.'),
    ('8', 'plan', 'Тихая минута посреди погони: бытовой спор — диалог, на который есть правило в плане.'),
    ('9', 'plan', 'У моста кордон с «ежами». Из города не выехать — разворот на набережную.'),
    ('Б', 'danger', 'ПАЗ-таран. Тот самый автобус, что стоит на ул. Космонавтов в начале игры: бьёт в борт, на крыше фурри. Выбить водителя — автобус пробивает парапет.'),
    ('10', 'plan', 'Пробитое колесо, машину тянет вбок.'),
    ('11', 'plan', 'Встречный КрАЗ. Чёрный экран.'),
]
CHASE_NEED = ('Город из пака PosrSovietCity (его раскладку ещё надо открыть в движке): проспект в четыре полосы, кольцо, набережная с парапетом. '
              'Достроить выезд из района героя (≈ 60 м дороги). Модели: трамвай, АЗС, «ежи» и барьеры, КрАЗ, 3–4 машины погони (есть «Волга», «шестёрка», ПАЗ); мост — только въезд. '
              'Новое в коде: машины-преследователи, Саша-стрелок, столкновения, взрыв. Вода нужна только как вид с набережной.')


# =====================================================================================  5. streets and the market
def draw_market(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    room(ax, 8, 0, 18, yl[1], 'road', None, ec='none', z=2)
    room(ax, 0, 16, xl[1], 16, 'road', None, ec='none', z=2)
    note(ax, 17, 150, 'Рыночная ул.', rot=90, size=8.4, color=C['soft'], hc=K['road'])
    box(ax, 46, 46, 232, 196, K['walk'], K['wall'], 1.6, z=3)
    box(ax, 45, 92, 47.5, 108, K['walk'], None, z=3.2)
    box(ax, 182, 195, 198, 197.5, C['plan'], None, z=3.2)
    for k in range(9):
        room(ax, 30, 44 + k * 13, 9, 9, 'shop', None, lw=0.8)
    for k, y in enumerate((60, 80, 100, 120)):
        box(ax, 62, y, 148, y + 5, K['stall'], K['wall'], 0.8, z=4, hatch='////')
    room(ax, 98, 87.5, 16, 6, 'metal', None, lw=1.0, z=6)
    hold(ax, 84, 68, 44, 31, 'оборона с кузова')
    for k in range(6):
        room(ax, 160, 54 + k * 13, 10, 9, 'shop' if k != 1 else '#e98d8d', None, lw=0.8)
    room(ax, 138, 148, 90, 44, 'boss', None, lw=1.6)
    room(ax, 206, 148, 22, 44, 'svc', 'холод,\nщиток', size=7.4, lw=1.0, z=4.5)
    for k in range(5):
        box(ax, 146 + k * 12, 156, 150 + k * 12, 184, '#b98a84', None, z=4.6)
    note(ax, 172, 143.5, 'мясной павильон', size=8.8, weight='bold', hc=K['walk'])
    note(ax, 105, 131, 'открытые ряды под тентами', size=8.4, hc=K['walk'])
    # the square and the front of the mall
    room(ax, 120, 228, 112, 20, '#e6c36f', 'ТЦ «Радуга»', size=10, lw=1.4, z=3, weight='bold')
    note(ax, 150, 212, 'площадь перед ТЦ', size=8.8, color=C['soft'])
    room(ax, 27, 22, 9, 5, '#c9442e', None, lw=0.8, z=6)
    room(ax, 12, 34, 7, 16, 'metal', None, lw=0.8, z=6)
    ax.scatter([24], [27], marker='X', s=160, color=C['danger'], edgecolors='white', linewidths=1.0, zorder=14)
    note(ax, 40, 8, '«Матиз» на крыше', size=7.8, ha='left', hc=K['out'])
    note(ax, 6, 42, 'КрАЗ', size=7.8, hc=K['road'], rot=90)
    R(ax, [(60, 30), (130, 24), (222, 24)], color=C['danger'], lw=2.0, ls=(0, (5, 3)))
    note(ax, 150, 38, 'фургон «Санитарной бригады» увозит Сашу →', size=8.2, color=C['danger'], hc=K['out'])
    R(ax, [(31, 30), (43, 38), (43, 100), (60, 100), (60, 90), (98, 90)], arrow=False)
    R(ax, [(114, 90), (154, 90), (154, 72), (160, 72)], arrow=False)
    R(ax, [(170, 72), (176, 72), (176, 140), (172, 150), (172, 170), (212, 170), (212, 186), (190, 190), (190, 224)])
    for x, y, s, k in ((31, 37, '1', 'plan'), (43, 70, '2', 'plan'), (53, 106, '3', 'plan'), (106, 96, '4', 'plan'), (136, 113, '5', 'plan'), (154, 64, '6', 'plan'),
                       (166, 170, 'Б', 'danger'), (217, 178, '7', 'plan'), (198, 205, '8', 'plan')):
        tag(ax, x, y, s, k)
    pick(ax, 165, 71.5); note(ax, 174, 62, 'катана', size=7.8, color='#7a5410', ha='left', weight='bold', hc=K['walk'])
    pick(ax, 34.5, 61.5)
    sbar(ax, 50, 25, right=True)


MARKET_BEATS = [
    ('1', 'plan', 'Серёга выползает из-под перевёрнутого «Матиза». Сашу без сознания грузят в фургон бригады — он уезжает, не догнать.'),
    ('2', 'plan', 'Улица ларьков: первые драки в одиночку, без машины и без напарницы. Что под руку попало.'),
    ('3', 'plan', 'Ворота рынка. Шум аварии поднял всех, кто «отдыхал» между рядами.'),
    ('4', 'plan', 'Грузовик посреди рядов: залезть в кузов и держать орду сверху — здесь игра учит обороне с высоты.'),
    ('5', 'plan', 'Медведь-танк. Швыряет лавки и машины, ломает ряды: укрытий всё меньше, приходится уходить.'),
    ('6', 'plan', 'Ларёк «Сувениры из Японии»: катана — первое оружие, которое режет пополам.'),
    ('Б', 'danger', 'Мясной павильон, Кабан-мясник: тесак, туши на крюках. Рубит всё рядом, включая своих — толпу можно подвести под его удар.'),
    ('7', 'plan', 'Щиток в подсобке павильона: мини-игра с проводами открывает электроворота.'),
    ('8', 'plan', 'Выход на площадь перед торговым центром.'),
]
MARKET_NEED = ('Площадка 240 × 210 м: улица из пака города плюс свой рынок. Модели: ларьки 3–4 видов, прилавки с тентами, ящики с овощами и фруктами (сканы Megascans), весы, '
               'грузовик-«бычок» или «Газель», туши и крюки, холодильная дверь, электрощит, ворота-роллет. Новое в коде: медведь бросает предметы и ломает прилавки; '
               'оборона с высоты (враги лезут в кузов); катана и разрез пополам. Босс — новая модель.')


# =====================================================================================  6. the mall
def mall_floor(ax, ox, oy, name, fill_atrium=True):
    room(ax, ox, oy, 110, 70, 'room', None, lw=1.6, z=3)
    note(ax, ox + 1, oy + 75, name, size=9.2, weight='bold', ha='left')
    room(ax, ox + 100, oy + 60, 10, 10, 'metal', 'лифт', size=6.4, lw=0.8, z=5)
    room(ax, ox + 100, oy + 18, 10, 42, 'svc', None, lw=0.8, z=4)
    box(ax, ox + 35, oy + 25, ox + 75, oy + 45, '#ece6d6' if fill_atrium else '#cfc8ba', K['wall'], 0.9, z=4, ls='-' if fill_atrium else (0, (3, 2)))
    for ex in (ox + 35, ox + 70):
        box(ax, ex, oy + 30, ex + 5, oy + 40, '#b8b1a4', K['wall'], 0.6, z=4.5, hatch='----')


def draw_mall(ax):
    P = {'1': (10, 148), '2': (130, 148), '3': (10, 42), '0': (130, 42)}
    # ---- floor 1
    ox, oy = P['1']
    mall_floor(ax, ox, oy, '1 этаж · атриум')
    room(ax, ox, oy, 30, 18, 'shop', 'спорттовары:\nбиты', size=6.8, at=(ox + 17, oy + 9))
    room(ax, ox + 76, oy, 34, 18, 'room', 'обувь, цветы', size=6.8)
    room(ax, ox, oy + 52, 32, 18, 'shop', 'хозтовары:\n«Дружба», топор', size=6.8, at=(ox + 18, oy + 61))
    room(ax, ox + 32, oy + 52, 68, 18, 'svc', 'супермаркет · роллеты опущены', size=6.8)
    room(ax, ox + 80, oy + 20, 20, 30, 'dark', 'тёмный\nбутик', size=7, at=(ox + 90, oy + 27))
    room(ax, ox, oy + 20, 20, 30, 'room', 'кафе', size=6.8, at=(ox + 10, oy + 44))
    box(ax, ox + 44, oy - 1.5, ox + 66, oy + 1.5, C['plan'], None, z=6)
    note(ax, ox + 55, oy - 6.5, 'вход с площади', size=7.8, color=C['plan'])
    room(ax, ox + 48, oy + 30, 14, 10, 'pink', 'сцена', size=6.6, lw=0.8, z=5)
    R(ax, [(ox + 55, oy - 2), (ox + 55, oy + 21)], arrow=False)
    R(ax, [(ox + 55, oy + 21), (ox + 27, oy + 21), (ox + 22, oy + 14)], arrow=False, lw=1.7)
    R(ax, [(ox + 27, oy + 21), (ox + 27, oy + 49), (ox + 22, oy + 56)], arrow=False, lw=1.7)
    R(ax, [(ox + 55, oy + 21), (ox + 78, oy + 22), (ox + 90, oy + 36), (ox + 96, oy + 51), (ox + 104, oy + 57)])
    tag(ax, ox + 55, oy + 9, '1'); tag(ax, ox + 68, oy + 48.5, '2'); tag(ax, ox + 27, oy + 35, '3'); tag(ax, ox + 90, oy + 42, '4')
    pick(ax, ox + 5, oy + 5); pick(ax, ox + 5, oy + 65)
    # ---- floor 2
    ox, oy = P['2']
    mall_floor(ax, ox, oy, '2 этаж · галереи', fill_atrium=False)
    room(ax, ox, oy + 52, 44, 18, 'anom', 'игровые автоматы:\n«Морской бой»', size=6.8, at=(ox + 16, oy + 61))
    room(ax, ox, oy, 46, 18, 'shop', '«Детский мир»:\n«Поющий мишка»', size=6.8, at=(ox + 18, oy + 9))
    room(ax, ox + 54, oy, 56, 18, 'room', 'электроника:\nстена телевизоров', size=6.8, at=(ox + 90, oy + 9))
    room(ax, ox + 44, oy + 52, 56, 18, 'room', 'одежда, мебель', size=6.8)
    R(ax, [(ox + 104, oy + 57), (ox + 92, oy + 24), (ox + 66, oy + 9)], arrow=False)
    R(ax, [(ox + 66, oy + 9), (ox + 40, oy + 9), (ox + 30, oy + 22), (ox + 30, oy + 48), (ox + 36, oy + 58)])
    tag(ax, ox + 66, oy + 9, '5'); tag(ax, ox + 40, oy + 9, '6'); tag(ax, ox + 37, oy + 62, 'А', 'anomaly')
    pick(ax, ox + 5, oy + 5)
    # ---- floor 3
    ox, oy = P['3']
    mall_floor(ax, ox, oy, '3 этаж · фудкорт', fill_atrium=False)
    room(ax, ox, oy, 62, 22, 'arena', None)
    room(ax, ox, oy + 48, 62, 22, 'arena', None)
    room(ax, ox, oy + 22, 32, 26, 'arena', None)
    note(ax, ox + 15, oy + 8, 'фудкорт', size=8, weight='bold', hc=K['arena'])
    room(ax, ox + 62, oy + 52, 38, 18, 'room', 'кинотеатр', size=6.8)
    room(ax, ox + 78, oy, 32, 18, 'boss', 'пост охраны', size=6.8, at=(ox + 95, oy + 5))
    hold(ax, ox + 1, oy + 1, 76, 68, None)
    R(ax, [(ox + 36, oy + 58), (ox + 16, oy + 36), (ox + 30, oy + 14), (ox + 78, oy + 12)], arrow=False)
    R(ax, [(ox + 78, oy + 12), (ox + 96, oy + 24), (ox + 105, oy + 44), (ox + 105, oy + 59)])
    tag(ax, ox + 16, oy + 44, '7'); tag(ax, ox + 60, oy + 12, 'Б', 'danger'); tag(ax, ox + 94, oy + 40, '8')
    # ---- the dock
    ox, oy = P['0']
    room(ax, ox, oy, 110, 70, 'svc', None, lw=1.6, z=3)
    note(ax, ox + 1, oy + 75, 'подвал · разгрузочный двор', size=9.2, weight='bold', ha='left')
    room(ax, ox + 100, oy + 60, 10, 10, 'metal', 'лифт', size=6.4, lw=0.8, z=5)
    for k in range(4):
        room(ax, ox + 10 + k * 20, oy + 48, 12, 14, '#c9b38f', None, lw=0.6, z=4)
    room(ax, ox + 40, oy + 14, 22, 10, '#f3f1ea', 'фургон', size=6.8, lw=1.0, z=5)
    box(ax, ox - 1.5, oy + 10, ox + 1.5, oy + 28, C['plan'], None, z=6)
    R(ax, [(ox + 104, oy + 58), (ox + 92, oy + 36), (ox + 64, oy + 20)], arrow=False)
    R(ax, [(ox + 40, oy + 19), (ox + 6, oy + 19), (ox - 6, oy + 19)])
    tag(ax, ox + 82, oy + 30, '9')
    note(ax, ox + 30, oy + 5, '← выезд: к госпиталю', size=7.8, color=C['plan'], hc=K['svc'])
    sbar(ax, 50, 25)


MALL_BEATS = [
    ('1', 'plan', 'Вход с площади. Внутри горит свет, играет музыка, всё выглядит открытым — и это хуже темноты.'),
    ('2', 'plan', 'Атриум: заяц-аниматор с мегафоном на сцене созывает орду. Разбить мегафон — волны редеют.'),
    ('3', 'plan', 'Магазины-арсеналы: в «Спорттоварах» биты, в «Хозтоварах» бензопила «Дружба» и топор.'),
    ('4', 'plan', 'Эскалаторы завалены. Наверх — только через тёмный бутик, где плачет зайчиха-«ведьма»: пройти тихо или сразу из обреза.'),
    ('5', 'plan', 'Электроника: стена телевизоров, на всех «Гармония-ТВ» — первый раз видим вышку, к которой придём в конце.'),
    ('6', 'plan', '«Детский мир»: «Поющий мишка» — приманка, на которую сбегается орда.'),
    ('А', 'anomaly', 'Зал автоматов. «Морской бой» — мини-игра; соседний автомат затягивает в «Ретро-шутер 90-х» (босс Кибер-енот). Назад — с супер-обрезом и ретро-рывком.'),
    ('7', 'plan', 'Фудкорт: большая волна, столы и стойки как укрытия.'),
    ('Б', 'danger', 'Охранник-носорог: шокер, щит, таран по витринам. Бить сбоку, когда застрял в стекле.'),
    ('8', 'plan', 'Служебный коридор, грузовой лифт: вызвать и продержаться, пока едет.'),
    ('9', 'plan', 'Разгрузочный двор: фургон «Санитарной бригады» с ключами. На нём — в госпиталь, куда такие фургоны и возят.'),
]
MALL_NEED = ('Здание 110 × 70 м, три этажа и подвал. Это первый из трёх «казённых интерьеров» (ТЦ, госпиталь, телецентр): один набор стен, потолков, плитки, дверей, '
             'лестниц и лифтов на все три; он же в жёлтом — Backrooms. Свои модели ТЦ: эскалатор, витрины с роллетами, столы фудкорта, игровые автоматы, телевизоры, манекены, '
             'фургон бригады. Новое в коде: зайчиха-ведьма, аниматор, вызов лифта под натиском. Здесь первый мир-аномалия — система аномалий должна быть готова до ТЦ, как и стоит в плане.')


# =====================================================================================  7. the hospital
def hosp_floor(ax, ox, oy, name):
    room(ax, ox, oy, 104, 30, 'room', None, lw=1.6, z=3)
    box(ax, ox, oy + 12, ox + 104, oy + 18, '#ebe5d6', None, z=3.5)
    note(ax, ox, oy + 33.2, name, size=9.2, weight='bold', ha='left')
    room(ax, ox + 46, oy + 18, 12, 12, 'metal', 'лифт', size=6.6, lw=0.8, z=5)
    room(ax, ox + 46, oy, 12, 12, 'svc', 'лестн.', size=6.6, lw=0.8, z=5)


def draw_hospital(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    F2, F1, F0 = (10, 90), (10, 50), (10, 10)
    # ---- floor 1
    ox, oy = F1
    hosp_floor(ax, ox, oy, '1 этаж · приёмный покой и палаты')
    room(ax, ox, oy + 18, 22, 12, 'room', 'приёмный\nпокой', size=7, at=(ox + 13, oy + 24))
    room(ax, ox + 22, oy + 18, 24, 12, 'pink', 'палата', size=7, at=(ox + 31, oy + 24))
    room(ax, ox + 58, oy + 18, 23, 12, 'pink', 'палата', size=7)
    room(ax, ox + 81, oy + 18, 23, 12, 'pink', 'палата', size=7)
    room(ax, ox, oy, 18, 12, 'room', 'регистра-\nтура', size=7, at=(ox + 7, oy + 6))
    room(ax, ox + 18, oy, 28, 12, 'room', 'процедурная', size=7)
    room(ax, ox + 58, oy, 46, 12, 'pink', 'палаты', size=7)
    box(ax, ox - 1.2, oy + 11, ox + 1.2, oy + 19, C['plan'], None, z=6)
    room(ax, ox - 9, oy + 12.5, 7, 5, '#f3f1ea', None, lw=0.8, z=5)
    R(ax, [(ox - 2, oy + 15), (ox + 52, oy + 15), (ox + 52, oy + 9)])
    for sx, sy in ((3.5, 21), (15, 9), (42.5, 22)):
        R(ax, [(ox + sx, oy + 15), (ox + sx, oy + sy)], arrow=False, lw=1.7)
    tag(ax, ox + 3.5, oy + 26.5, '1'); tag(ax, ox + 15, oy + 3.5, '2'); tag(ax, ox + 42.5, oy + 26.5, '3'); tag(ax, ox + 63, oy + 15, '4')
    # ---- floor 2
    ox, oy = F2
    hosp_floor(ax, ox, oy, '2 этаж · операционная и кабинет главврача')
    room(ax, ox, oy + 18, 30, 12, 'arena', 'операционная', size=7)
    room(ax, ox + 30, oy + 18, 16, 12, 'room', 'ордина-\nторская', size=7, at=(ox + 40.5, oy + 23))
    room(ax, ox + 58, oy + 18, 24, 12, 'room', 'архив', size=7)
    room(ax, ox + 82, oy + 18, 22, 12, 'shop', 'главврач:\nсейф', size=7, at=(ox + 90, oy + 22))
    room(ax, ox, oy, 46, 12, 'room', 'реанимация', size=7)
    room(ax, ox + 58, oy, 46, 12, 'pink', 'лаборатория «Гармонии»', size=7)
    R(ax, [(ox + 52, oy + 9), (ox + 52, oy + 14)], arrow=False)
    R(ax, [(ox + 16, oy + 14), (ox + 93, oy + 14)], arrow=False)
    for sx in (5, 33.5, 100):
        R(ax, [(ox + sx, oy + 14), (ox + sx, oy + 21)], arrow=False, lw=1.7)
    R(ax, [(ox + 5, oy + 14), (ox + 16, oy + 14)], arrow=False)
    R(ax, [(ox + 93, oy + 14), (ox + 100, oy + 14)], arrow=False)
    R(ax, [(ox + 100, oy + 16.5), (ox + 62, oy + 16.5), (ox + 56, oy + 21)])
    tag(ax, ox + 5, oy + 26.5, '5'); tag(ax, ox + 33.5, oy + 26.5, '6'); tag(ax, ox + 100, oy + 26.5, '7')
    pick(ax, ox + 85.5, oy + 27)
    # ---- the basement
    ox, oy = F0
    hosp_floor(ax, ox, oy, 'подвал · морг и аптечный склад')
    room(ax, ox, oy + 18, 46, 12, 'dark', 'морг', size=7.4)
    room(ax, ox, oy, 46, 12, 'svc', 'котельная, прачечная', size=7)
    room(ax, ox + 58, oy, 46, 30, 'boss', None, lw=1.4)
    for k in range(4):
        box(ax, ox + 64 + k * 9, oy + 4, ox + 67 + k * 9, oy + 22, '#b98a84', None, z=4.6)
    note(ax, ox + 81, oy + 26.5, 'аптечный склад', size=7.6, weight='bold', hc=K['boss'])
    hold(ax, ox + 59, oy + 1, 44, 28)
    R(ax, [(ox + 50, oy + 19), (ox + 50, oy + 14), (ox + 22, oy + 14), (ox + 22, oy + 22)], arrow=False)
    R(ax, [(ox + 50, oy + 14), (ox + 62, oy + 14), (ox + 84, oy + 10)], arrow=False)
    R(ax, [(ox + 84, oy + 10), (ox + 62, oy + 17), (ox + 55, oy + 21)])
    tag(ax, ox + 10, oy + 24, '8'); tag(ax, ox + 93, oy + 10, 'Б', 'danger'); tag(ax, ox + 52, oy + 26.5, 'А', 'anomaly')
    note(ax, ox + 52, oy + 33.2, 'кнопка «0»', size=7.8, color=C['anomaly'], weight='bold')
    note(ax, ox - 5.5, oy + 46, 'фургон', size=7, rot=90)
    sbar(ax, 20, 10, right=True)


HOSP_BEATS = [
    ('1', 'plan', 'Приёмный покой. Фургон бригады въезжает сам — свои машины здесь не проверяют. Тихо, чисто, пахнет клубникой.'),
    ('2', 'plan', 'Регистратура: зверьки-медсёстры вызывают «следующего». Врагов мало — это локация тишины, а не мясорубки.'),
    ('3', 'plan', 'Палаты: люди под розовыми пледами на капельницах — те самые, что «отдыхали» во дворе. Не будить.'),
    ('4', 'plan', 'Лифт без карты не едет. Наверх — по лестнице.'),
    ('5', 'plan', 'Операционная за стеклом: енот-доктор «ведёт приём». Это участковый врач героя из сцены плена.'),
    ('6', 'plan', 'Ординаторская: цифры кода спрятаны в плакатах о пользе «Гармонии».'),
    ('7', 'plan', 'Кабинет главврача, сейф: карта от лифта и накладная — Сашу увезли на военную базу «для показательной вакцинации».'),
    ('8', 'plan', 'Подвал, морг: самое тихое место игры.'),
    ('Б', 'danger', 'Аптечный склад: енот на погрузчике. Залпы шприцами — «Гармония» растёт, нужно пиво; погрузчик перегревается, тогда и бить.'),
    ('А', 'anomaly', 'Лифт, кнопка «0». Этажа с таким номером нет — двери открываются в Backrooms.'),
]
HOSP_NEED = ('Корпус 104 × 30 м: два этажа и подвал — второй «казённый интерьер» на том же наборе, что ТЦ. Свои модели: койки, капельницы, каталки, операционная лампа, шкафы, сейф, '
             'холодильные камеры, стеллажи, погрузчик, плакаты (наши). Новое в коде: «спящие», которых нельзя будить; дротики «Гармонии» издалека; босс на технике; код сейфа.')


# =====================================================================================  8. the Backrooms
def draw_backrooms(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    Wd, Hd = xl[1], yl[1]
    ax.set_facecolor('#e3d27c')
    random.seed(5)
    step = 10
    for i in range(int(Wd // step) + 1):
        for j in range(int(Hd // step) + 1):
            x, y = i * step, j * step
            edge = min(x, y, Wd - x, Hd - y)
            al = max(0.12, min(1.0, edge / 28.0)) * 0.75
            if random.random() < 0.46:
                ax.plot([x, x + step], [y, y], color='#8f7f33', lw=1.3, alpha=al, zorder=2)
            if random.random() < 0.46:
                ax.plot([x, x], [y, y + step], color='#8f7f33', lw=1.3, alpha=al, zorder=2)
    Z = '#efe2a0'
    room(ax, 10, 10, 13, 13, 'metal', 'лифт', size=7, lw=1.0, z=5)
    room(ax, 32, 10, 52, 42, Z, None, lw=1.2)
    for i in range(6):
        for j in range(5):
            box(ax, 36 + i * 8, 14 + j * 7.6, 40.5 + i * 8, 18.5 + j * 7.6, '#c9b65c', '#8f7f33', 0.5, z=4.5)
    note(ax, 58, 55.5, 'опенспейс', size=8.4, weight='bold', hc=Z)
    room(ax, 100, 16, 34, 26, Z, 'переговорная', size=7.6, lw=1.2, at=(117, 37.5))
    box(ax, 108, 23, 126, 31, '#c9b65c', '#8f7f33', 0.6, z=4.5)
    room(ax, 60, 64, 40, 36, 'dark', 'тёмный зал', size=8, lw=1.2, at=(80, 94))
    room(ax, 10, 76, 40, 52, Z, None, lw=1.2)
    for k in range(6):
        box(ax, 14 + k * 6, 80, 16.5 + k * 6, 124, '#b9a650', None, z=4.5)
    note(ax, 30, 131.5, 'архив', size=8.4, weight='bold', hc=Z)
    room(ax, 94, 108, 46, 40, 'boss', None, lw=1.6)
    note(ax, 117, 142, 'отдел кадров', size=8.4, weight='bold', hc=K['boss'])
    box(ax, 124, 114, 134, 122, '#b98a84', '#7a4f47', 0.6, z=4.6)
    note(ax, 129, 110.5, 'принтер', size=6.8, hc=K['boss'])
    box(ax, 141, 126, 143.5, 138, C['plan'], None, z=6)
    R(ax, [(23, 16), (40, 30), (70, 30), (100, 30)], arrow=False)
    R(ax, [(117, 42), (117, 56), (106, 60), (100, 82)], arrow=False)
    R(ax, [(100, 82), (80, 80), (60, 82), (50, 100)], arrow=False, ls=(0, (2, 2)))
    R(ax, [(117, 56), (52, 58), (52, 76), (50, 100)], arrow=False, lw=1.7)
    R(ax, [(50, 100), (30, 102), (30, 128), (60, 136), (94, 128)], arrow=False)
    R(ax, [(120, 126), (142, 132), (Wd - 1, 132)])
    for k, (x, y) in enumerate(((70, 134.5), (82, 131.5), (128, 128), (136, 130.5))):
        disc(ax, x, y, 1.3, '#fff3a8', '#8f7f33', 0.6, z=19)
    tag(ax, 28, 26, '1'); tag(ax, 58, 36, '2'); tag(ax, 92, 30, '3'); tag(ax, 117, 24, '4'); tag(ax, 80, 74, '5'); tag(ax, 30, 112, '6')
    tag(ax, 108, 126, 'Б', 'danger'); tag(ax, 135, 138, '7')
    pick(ax, 84, 36)
    note(ax, 80, 86.5, 'ведьма', size=7.2, color='white', hc=K['dark'])
    note(ax, Wd - 3, 6, 'коридоры уходят за край:\nу этого места нет стен снаружи', size=8.6, color='#6f6328', hc='#e3d27c', style='italic', ha='right')
    note(ax, Wd - 2, 152.5, 'дверь «ВЫХОД» → в парк', size=8.2, color=C['plan'], hc='#e3d27c', ha='right', weight='bold')
    sbar(ax, 40, 20)


BACK_BEATS = [
    ('1', 'plan', 'Двери лифта открываются в жёлтый коридор; лифта за спиной уже нет. Серёга — клерк в галстуке, картинка как с видеокассеты.'),
    ('2', 'plan', 'Опенспейс: фурри в костюмах стучат по клавишам и не замечают, пока не зашумишь.'),
    ('3', 'plan', 'Степлер-пулемёт на столе — оружие этого мира.'),
    ('4', 'plan', 'Переговорная: «планёрка» оборачивается засадой.'),
    ('5', 'plan', 'Тёмный зал, где плачет ведьма. Через него короче (пунктир), в обход — дольше и с боем.'),
    ('6', 'plan', 'Архив: лабиринт стеллажей, свет гаснет секциями.'),
    ('Б', 'danger', 'Отдел кадров. Начальник — огромная сова в костюме: бесконечный принтер «приказов» (бумажные волны), телепорт между коридорами.'),
    ('7', 'plan', 'Выход — по мигающим лампам. Дверь с табличкой «ВЫХОД» открывается в «Комнату страха» парка: из одного кошмара в другой. С собой — степлер и «нуль-клип».'),
]
BACK_NEED = ('Лабиринт ≈ 150 × 150 м из 6–8 повторяющихся комнат — самая дешёвая по моделям локация: тот же набор стен и потолков, жёлтые обои и ковролин (сканы есть), '
             'лампы дневного света, офисные столы, принтеры. Дорогое здесь — правила мира: «профиль аномалии» (камера, оружие, интерфейс, фильтр, музыка); '
             'на нём же держатся три остальных мира. Выход в парк — моё предложение: так Серёга попадает на другой конец города без поездки.')


# =====================================================================================  9. the park
def draw_park(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    Wd, Hd = xl[1], yl[1]
    box(ax, 286, 0, Wd, Hd, K['forest'], None, z=1)
    random.seed(9)
    for k in range(40):
        disc(ax, random.uniform(289, Wd - 1), random.uniform(3, Hd - 3), 2.6, '#8fa77c', None, z=1.2, alpha=0.9)
    box(ax, 15, 22, 285, 298, K['green'], K['wall'], 1.6, z=2)
    box(ax, 138, 21, 162, 23.5, C['soft'], None, z=3)
    note(ax, 150, 12, 'главные ворота — заперты снаружи', size=8, color=C['soft'])
    box(ax, 143, 24, 157, 262, K['walk'], None, z=2.5)                # the central alley
    box(ax, 60, 143, 240, 157, K['walk'], None, z=2.5)
    disc(ax, 150, 150, 12, K['water'], '#8fb0c4', 0.8, z=3)
    room(ax, 24, 228, 66, 60, 'dark', '«Комната\nстраха»', size=8.6, lw=1.4, at=(57, 270), weight='bold')
    disc(ax, 86, 186, 16, K['pink'], K['wall'], 1.0, z=4); disc(ax, 86, 186, 3, K['wall'], None, z=4.2)
    note(ax, 86, 207, 'карусель', size=7.8, hc=K['green'])
    room(ax, 70, 78, 50, 40, 'room', 'автодром', size=7.8)
    ax.add_patch(patches.Ellipse((48, 62), 46, 60, facecolor=K['water'], edgecolor='#8fb0c4', linewidth=0.8, zorder=3))
    note(ax, 48, 62, 'пруд', size=7.8, color='#5b8199', hc=K['water'])
    room(ax, 168, 112, 32, 20, 'shop', 'тир', size=7.8)
    room(ax, 168, 166, 14, 14, 'shop', None, lw=0.8)
    note(ax, 175, 185, '«молот силы»', size=7.4, hc=K['green'])
    disc(ax, 238, 190, 28, 'none', '#8b3f68', 1.6, z=4)
    for a in range(0, 360, 30):
        ax.plot([238, 238 + 28 * math.cos(math.radians(a))], [190, 190 + 28 * math.sin(math.radians(a))], color='#8b3f68', lw=0.7, zorder=4)
        disc(ax, 238 + 28 * math.cos(math.radians(a)), 190 + 28 * math.sin(math.radians(a)), 2.4, K['pink'], '#8b3f68', 0.6, z=4.2)
    note(ax, 238, 155, 'колесо обозрения', size=7.8, hc=K['green'])
    room(ax, 196, 236, 80, 48, 'anom', 'контактный зоопарк', size=8, lw=1.2, at=(236, 278))
    room(ax, 112, 208, 12, 10, 'metal', None, lw=0.8)
    note(ax, 118, 224, 'щитовая', size=7.6, hc=K['green'])
    room(ax, 178, 36, 98, 64, 'arena', None, lw=1.2)
    room(ax, 248, 44, 24, 48, 'pink', 'сцена', size=7.8, lw=1.0, rot=90, z=5)
    for k in range(5):
        box(ax, 186 + k * 11, 46, 190 + k * 11, 90, '#b98a84', None, z=4.6)
    note(ax, 214, 104.5, '«Зелёный театр»', size=8, weight='bold', hc=K['green'])
    hold(ax, 180, 38, 94, 60)
    # the coaster
    room(ax, 134, 262, 32, 14, 'shop', 'станция', size=7.2, lw=1.0)
    tr = [(166, 270), (190, 292), (230, 289), (262, 293), (284, 280), (300, 250), (Wd - 2, 232)]
    ax.plot([p[0] for p in tr], [p[1] for p in tr], color='#7a2d57', lw=3.0, zorder=6, solid_capstyle='round')
    ax.plot([p[0] for p in tr], [p[1] for p in tr], color='#f3d9e6', lw=1.0, zorder=6.1, ls=(0, (2, 2)))
    note(ax, 228, 300.5, 'американские горки', size=7.8, hc=K['out'])
    note(ax, Wd - 9, 150, 'лес → военная часть', size=8.4, color='#3f5a2f', rot=90, hc=K['forest'], weight='bold')
    # the route
    R(ax, [(57, 252), (40, 240), (57, 228), (80, 206)], arrow=False)
    R(ax, [(92, 172), (120, 152), (150, 164), (175, 160), (212, 176)], arrow=False)
    R(ax, [(238, 218), (238, 236)], arrow=False)
    R(ax, [(214, 240), (160, 226), (124, 214)], arrow=False)
    R(ax, [(120, 208), (148, 140), (190, 100), (214, 84)], arrow=False)
    R(ax, [(196, 70), (150, 110), (150, 262)], arrow=False)
    R(ax, [(166, 270), (190, 292), (230, 289), (262, 293), (284, 280), (300, 250)], lw=1.6)
    for x, y, s, k in ((57, 244, '1', 'plan'), (112, 160, '2', 'plan'), (224, 181, '3', 'plan'), (160, 122, '4', 'plan'), (238, 250, 'А', 'anomaly'),
                       (124, 200, '5', 'plan'), (214, 68, '6', 'plan'), (238, 68, 'Б', 'danger'), (150, 252, '7', 'plan')):
        tag(ax, x, y, s, k)
    sbar(ax, 50, 25)


PARK_BEATS = [
    ('1', 'plan', '«Комната страха». Дверь из Backrooms захлопнулась; в темноте просыпается Пушистик — погоня по коридорам с ловушками, без боя.'),
    ('2', 'plan', 'Аллеи: ростовые куклы у каруселей двигаются, только когда на них не смотришь. Луч фонаря их замораживает.'),
    ('3', 'plan', 'Колесо обозрения — лезем по спицам и кабинкам. Сверху видно часть за лесом: прожектора, вертолёт. Теперь ясно, куда идти.'),
    ('4', 'plan', 'Тир и «молот силы»: мини-игры за патроны и пиво.'),
    ('А', 'anomaly', 'Контактный зоопарк: аномалия «Уютная ферма» (босс — хомяк на комбайне «Дон»). Назад — с вилами и «урожаем».'),
    ('5', 'plan', 'Щитовая: первый рубильник игры — последний будет на вышке. Включает свет и музыку: без тока горки не поедут.'),
    ('6', 'plan', '«Зелёный театр»: музыка зовёт всю орду. Продержаться до конца песни.'),
    ('Б', 'danger', 'К сцене выходит Пушистик — бой с гигантским талисманом-аниматроником.'),
    ('7', 'plan', 'Горки: спуск со стрельбой. Последний подъём обрывается над забором — вагонетку выбрасывает в лес, к военной части.'),
]
PARK_NEED = ('Площадка 270 × 275 м — самая «модельная» локация: колесо обозрения, карусель, автодром, горки с вагонеткой, тир, сцена, ларьки, ограда, гирлянды. Всё брать готовым '
             '(Sketchfab, Fab) и доводить; куклы-аниматроники — наши же фурри «в пластике». Новое в коде: враги, которые двигаются только вне взгляда; езда по рельсам со стрельбой; '
             'оборона «до конца песни» (песня — ваша). Рубильник в щитовой — моё предложение: так финальный жест игры встретится дважды.')


# =====================================================================================  10. the base
def draw_base(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    Wd, Hd = xl[1], yl[1]
    ax.set_facecolor(K['forest'])
    random.seed(4)
    box(ax, 0, 318, Wd, Hd, K['field'], None, z=1)
    box(ax, 400, 60, Wd, Hd, K['field'], None, z=1)
    for k in range(150):
        x, y = random.uniform(2, Wd - 2), random.uniform(2, Hd - 2)
        if 40 < x and y > 52 and (y > 312 or x > 392): continue
        if 44 < x < 406 and 54 < y < 406: continue
        disc(ax, x, y, 4.2, '#8fa77c', None, z=1.2, alpha=0.9)
    box(ax, 50, 60, 400, 400, '#d9d5c4', K['wall'], 1.8, z=2)
    for x, y in ((50, 60), (400, 60), (50, 400), (400, 400)):
        room(ax, x - 6, y - 6, 12, 12, 'metal', None, lw=0.8, z=5)
    box(ax, 49, 104, 51.5, 118, K['forest'], None, z=3)                 # the hole
    box(ax, 236, 398.5, 264, 401.5, C['plan'], None, z=6)               # the gate
    box(ax, 243, 400, 257, Hd, K['road'], None, z=1.5)
    note(ax, 250, 412, 'КПП', size=8.4, weight='bold', hc=K['field'])
    room(ax, 70, 76, 120, 44, 'svc', None, lw=1.2)
    for k in range(5):
        room(ax, 76 + k * 22, 82, 14, 30, 'metal' if k != 3 else '#6f7d5a', None, lw=0.7, z=5)
    note(ax, 130, 126.5, 'автопарк: «Уралы», БТР', size=8, weight='bold', hc='#d9d5c4')
    room(ax, 66, 160, 40, 130, 'room', 'казарма', size=8.4, rot=90)
    room(ax, 128, 250, 56, 40, 'room', 'столовая', size=8)
    room(ax, 196, 150, 74, 44, 'shop', 'штаб', size=9, weight='bold', at=(250, 160))
    room(ax, 196, 222, 96, 110, 'arena', None, lw=1.0, ls=(0, (3, 2)))
    note(ax, 244, 322, 'плац', size=8.4, weight='bold', hc=K['arena'])
    room(ax, 316, 318, 70, 62, 'shop', 'склад:\nАКМ, РПГ-7,\nгранаты', size=7.8, lw=1.4, at=(351, 362))
    disc(ax, 336, 118, 32, '#e9e4d0', K['wall'], 1.2, z=3)
    label(ax, 336, 118, 'H', size=15, weight='bold', hl=0, z=4, color=C['soft'])
    note(ax, 336, 79, 'вертолётная площадка', size=8, hc='#d9d5c4')
    room(ax, 312, 196, 20, 20, 'boss', None, lw=1.2, z=5)
    note(ax, 348, 207, '«Утёс»\nна вышке', size=8, weight='bold', ha='left', hc='#d9d5c4', color=C['danger'])
    hold(ax, 284, 150, 104, 74)
    for (xa, ya, xb, yb) in ((176, 432, 226, 404), (250, 452, 250, 408), (360, 446, 290, 404), (432, 300, 394, 240), (430, 380, 396, 330)):
        ax.annotate('', xy=(xb, yb), xytext=(xa, ya), zorder=16, arrowprops=dict(arrowstyle='-|>', color=C['danger'], lw=2.6, mutation_scale=18, alpha=0.75))
    note(ax, 108, 446, 'буквально огромная толпа — с поля', size=9, weight='bold', color=C['danger'], hc=K['field'])
    R(ax, [(18, 96), (50, 111), (84, 126)], arrow=False)
    R(ax, [(84, 126), (130, 134), (110, 150), (88, 172)], arrow=False)
    R(ax, [(106, 220), (150, 206), (200, 180)], arrow=False)
    R(ax, [(232, 194), (240, 240), (300, 300), (330, 320)], arrow=False)
    R(ax, [(350, 318), (336, 250), (322, 216)], arrow=False)
    R(ax, [(322, 196), (330, 160), (336, 140)])
    for x, y, s, k in ((34, 92, '1', 'plan'), (146, 142, '2', 'plan'), (86, 196, '3', 'plan'), (216, 174, '4', 'plan'), (262, 264, '5', 'plan'), (334, 334, '6', 'plan'),
                       (300, 206, '7', 'plan'), (268, 380, 'Б', 'danger'), (360, 132, '8', 'plan')):
        tag(ax, x, y, s, k)
    note(ax, 22, 76, 'дыра\nв заборе', size=7.8, hc=K['forest'])
    note(ax, 22, 230, 'лес', size=9, color='#3f5a2f', hc=K['forest'], style='italic')
    sbar(ax, 100, 50)


BASE_BEATS = [
    ('1', 'plan', 'Дыра в заборе со стороны леса. Прожектора, патрули — внутрь тайком.'),
    ('2', 'plan', 'Автопарк: между «Уралами» и БТР. Один из них потом приедет за нами.'),
    ('3', 'plan', 'Казарма: «новенькие» спят в розовом. Не будить.'),
    ('4', 'plan', 'Штаб: карта и журнал вылетов — Сашу увезли бортом в соседний город, на телевышку «Гармония-ТВ». По рации отвечает экипаж Ми-8: «держите площадку, идём».'),
    ('5', 'plan', 'Тревога. На плацу — лис-командир с огнемётом «любви».'),
    ('6', 'plan', 'Склад: патроны к АКМ, РПГ-7, гранаты — всё, что понадобится через минуту.'),
    ('7', 'plan', '«Утёс» на вышке у площадки: толпа идёт с поля через КПП и поваленный забор. Держаться, пока летит вертолёт.'),
    ('Б', 'danger', 'Генерал-барсук на БТР таранит ворота, с брони сыплется десант. РПГ-7 и пулемёт.'),
    ('8', 'plan', 'Ми-8 садится. Взлёт под обстрелом, стрельба из двери по толпе внизу.'),
]
BASE_NEED = ('Территория 350 × 340 м и поле. Модели: забор с колючкой, вышки, казарма, боксы, «Уралы», БТР, Ми-8, «Утёс», ящики, мешки с песком — готовые есть на Sketchfab. '
             'Технически самое трудное место игры: «огромная толпа» (дальние бегуны одним куском с запечённой анимацией, вблизи — настоящие враги), стрельба со станка, '
             'взлёт и стрельба из двери. Кто прилетает на Ми-8, в плане не сказано — предлагаю людей: последний пьяный экипаж.')


# =====================================================================================  11. the motorcycle ride
def moto_extras(ax, rows, x0, x1, rw, Wd, Hd):
    ax.scatter([x0 - Wd * 0.05], [rows[0]], marker='X', s=200, color=C['danger'], edgecolors='white', linewidths=1.0, zorder=14)
    xs = x0 + (x1 - x0) * 0.34
    room(ax, xs - Wd * 0.05, rows[1] - rw * 2.25, Wd * 0.10, rw * 1.0, 'dark', 'экран', size=7.4, z=3.6)
    xt = x1 + Wd * 0.06
    ax.plot([xt + Wd * 0.03, xt + Wd * 0.03], [rows[2] + rw * 0.6, rows[2] + rw * 3.4], color=C['ink'], lw=2.2, zorder=7)
    for r in (0.02, 0.035, 0.05):
        ax.add_patch(patches.Arc((xt + Wd * 0.03, rows[2] + rw * 3.4), Wd * r * 2, Wd * r * 2, theta1=20, theta2=160, color=C['plan'], lw=1.2, zorder=7))


def draw_moto(ax):
    ev = [
        (0, 0.0, '1', 'plan', 'жёсткая посадка\nна гаражи', 0), (0, 0.30, '2', 'plan', 'гараж-клуб байкеров:\nугнать «Урал»', 1),
        (0, 0.62, '3', 'plan', 'по крышам гаражей:\nтрамплины, прыжки', 0), (0, 0.97, '4', 'plan', 'съезд на проспект:\nстая с цепями', 1),
        (1, 0.72, '5', 'plan', 'тоннель:\nтолько фары', 0), (1, 0.34, '6', 'plan', 'площадь, большой экран:\nСаша в эфире, отсчёт', 1),
        (1, 0.04, '7', 'plan', 'колонна фургонов\nнавстречу', 0),
        (2, 0.34, 'Б', 'danger', 'мост: дуэль с Волком —\nцепь, прыжки, сбросить', 0), (2, 0.70, '8', 'plan', 'серпантин\nна холм', 1),
        (2, 0.97, '9', 'plan', 'шлагбаум\nтелецентра', 0),
    ]
    strip(ax, ['гаражи на окраине · 0,8 км', 'проспект · 1,8 км', 'мост и подъём к вышке · 1,4 км'], ev,
          'Развёртка маршрута, не в масштабе: три отрезка, десять событий, ≈ 4 км', river_row=2, extras=moto_extras)


MOTO_BEATS = [
    ('1', 'plan', 'Ми-8 подбит над городом — жёсткая посадка на гаражи. Утро: первый дневной свет за всю игру.'),
    ('2', 'plan', 'Гараж-клуб байкеров-фурри: угнать «Урал» с коляской.'),
    ('3', 'plan', 'По крышам гаражей: трамплины из досок, прыжки через проезды.'),
    ('4', 'plan', 'Съезд на проспект: стая байкеров с цепями, стрельба одной рукой.'),
    ('5', 'plan', 'Тоннель: темнота, только фары и искры.'),
    ('6', 'plan', 'Площадь с большим экраном: в прямом эфире Саша на «сцене вакцинации», идёт обратный отсчёт — теперь мы знаем, что опаздываем.'),
    ('7', 'plan', 'Колонна «санитарных» фургонов навстречу: лавировать.'),
    ('Б', 'danger', 'Мост: дуэль на мотоциклах с Волком, вожаком байкеров — цепь, прыжки. Сбросить с моста.'),
    ('8', 'plan', 'Серпантин на холм к телецентру.'),
    ('9', 'plan', 'Шлагбаум — насквозь, прямо в стеклянные двери.'),
]
MOTO_NEED = ('Тот же город из пака, что в погоне, но другие кварталы, днём и без дождя — второй город почти даром. Достроить: ряды гаражей с трамплинами, мост, въезд на холм. '
             'Модели: «Урал» с коляской, 2–3 мотоцикла, цепи, большой экран. Новое в коде: мотоцикл (сейчас есть только машина), стрельба на ходу, враги на мотоциклах, дуэль. '
             'Экран с отсчётом — моё предложение.')


# =====================================================================================  12-13. the tower
def draw_tower(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    Wd, Hd = xl[1], yl[1]
    ax.set_facecolor('#e9eef0')
    gy = 12
    poly(ax, [(0, 0), (Wd, 0), (Wd, gy), (20, gy), (0, gy - 5)], '#cfd6b8', '#aab592', 0.8, z=1)
    bx0, bx1 = 22, 96
    floors = [(gy, 10, 'room', '1 · вестибюль: турникеты, охрана'), (gy + 10, 10, 'room', '2 · «Гармония-Новости», детская студия'),
              (gy + 20, 10, 'anom', '3 · аниме-канал'), (gy + 30, 10, 'svc', '4 · аппаратные: последняя передышка'),
              (gy + 40, 20, 'boss', '5 · главная студия: «сцена вакцинации»')]
    for y, h, kind, name in floors:
        room(ax, bx0, y, bx1 - bx0, h, kind, None, lw=1.2, z=3)
        note(ax, bx0 + 3, y + h - 2.6, name, size=8.2, ha='left', hc=K.get(kind, kind), weight='bold')
    room(ax, bx0, gy, 8, 60, 'svc', None, lw=0.8, z=3.5, alpha=0.85)             # the stairs
    for k in range(12):
        ax.plot([bx0, bx0 + 8], [gy + 2.5 + k * 5, gy + 5 + k * 5], color=K['wall'], lw=0.6, zorder=4)
    box(ax, bx0 + 30, gy, bx0 + 38, gy + 6, '#b8b1a4', K['wall'], 0.6, z=4)    # turnstiles
    box(ax, bx0 + 42, gy, bx0 + 50, gy + 6, '#b8b1a4', K['wall'], 0.6, z=4)
    room(ax, 70, gy + 40, 22, 5, 'pink', 'сцена', size=7.2, lw=0.8, z=5)
    for k in range(4):
        box(ax, 36 + k * 7, gy + 40, 41 + k * 7, gy + 42 + k * 1.6, '#b98a84', None, z=4.6)
    hold(ax, bx0 + 9, gy + 41, bx1 - bx0 - 10, 18)
    # the mast
    mx = 84
    top = Hd - 32
    poly(ax, [(mx - 8, gy + 60), (mx + 8, gy + 60), (mx + 3.2, top), (mx - 3.2, top)], '#dfe3e6', C['ink'], 1.2, z=3)
    for k in range(9):
        y0 = gy + 60 + k * (top - gy - 60) / 9.0; y1 = gy + 60 + (k + 1) * (top - gy - 60) / 9.0
        w0 = 8 - 4.8 * k / 9.0; w1 = 8 - 4.8 * (k + 1) / 9.0
        ax.plot([mx - w0, mx + w1], [y0, y1], color=C['soft'], lw=0.7, zorder=3.5)
        ax.plot([mx + w0, mx - w1], [y0, y1], color=C['soft'], lw=0.7, zorder=3.5)
    ax.plot([mx, mx], [gy + 60, top], color=C['plan'], lw=1.6, ls=(0, (3, 2)), zorder=6)
    zy = gy + 60 + (top - gy - 60) * 0.45
    poly(ax, [(mx - 12, zy - 2), (mx - 4, zy + 1.6), (mx + 4, zy - 1.6), (mx + 12, zy + 2), (mx + 12, zy + 5), (mx + 4, zy + 1.4), (mx - 4, zy + 4.6), (mx - 12, zy + 1)], '#e9eef0', None, z=7)
    note(ax, mx + 14, zy + 1.5, 'мачта ≈ 180 м\n(на рисунке сжата)', size=7.8, ha='left', color=C['soft'], hc='#e9eef0')
    room(ax, mx - 14, top, 28, 9, 'shop', 'эфирная: рубильник', size=7.6, lw=1.4, z=5)
    ax.plot([mx, mx], [top + 9, Hd - 13], color=C['ink'], lw=2.0, zorder=5)
    for r in (3.5, 6.5, 9.5):
        ax.add_patch(patches.Arc((mx, Hd - 13), r * 2, r * 2, theta1=20, theta2=160, color=C['plan'], lw=1.3, zorder=7))
    ax.add_patch(patches.Ellipse((mx - 30, top + 6), 20, 24, facecolor='#d9c4ee', edgecolor=C['anomaly'], linewidth=1.4, linestyle=(0, (3, 2)), zorder=4))
    note(ax, mx - 30, top + 6, 'портал', size=8, color=C['anomaly'], weight='bold', hc='#d9c4ee')
    # the route
    R(ax, [(4, gy + 2), (bx0 + 4, gy + 2)], arrow=False)
    R(ax, [(bx0 + 4, gy + 2), (bx0 + 4, gy + 12), (60, gy + 13)], arrow=False, lw=1.8)
    R(ax, [(bx0 + 4, gy + 12), (bx0 + 4, gy + 22), (52, gy + 23)], arrow=False, lw=1.8)
    R(ax, [(bx0 + 4, gy + 22), (bx0 + 4, gy + 32), (50, gy + 33)], arrow=False, lw=1.8)
    R(ax, [(bx0 + 4, gy + 32), (bx0 + 4, gy + 47), (60, gy + 48), (mx, gy + 52), (mx, gy + 60)], arrow=False, lw=1.8)
    for x, y, s, k in ((12, gy + 5, '1', 'plan'), (58, gy + 4, '2', 'plan'), (70, gy + 14, '3', 'plan'), (64, gy + 24, 'А', 'anomaly'), (60, gy + 34, '4', 'plan'),
                       (52, gy + 51, 'Б', 'danger'), (mx - 13, gy + 68, '5', 'plan'), (mx + 19, top + 4.5, '13', 'plan')):
        tag(ax, x, y, s, k, size=9.6 if len(s) < 2 else 8.4)
    note(ax, 10, gy - 6, '«Урал» влетает\nв двери', size=7.8, hc='#cfd6b8')
    note(ax, 4, Hd - 6, 'разрез, вид сбоку', size=9, color=C['soft'], ha='left', hc='#e9eef0', style='italic')


TOWER_BEATS = [
    ('1', 'plan', '«Урал» влетает в стеклянные двери телецентра.'),
    ('2', 'plan', 'Вестибюль: турникеты, охрана — все виды фурри разом, финальная орда начинается здесь.'),
    ('3', 'plan', 'Этаж новостей и детской студии: «Гармония-Новости» в прямом эфире рассказывают про нас, пока мы ломаем им декорации.'),
    ('А', 'anomaly', 'Этаж аниме-канала: аномалия «Аниме-институт» (кошка-яндере). Назад — с катаной и приёмом «ПИВНОЙ РАЗРЕЗ!».'),
    ('4', 'plan', 'Аппаратные: тихий коридор перед главной студией. Последнее пиво.'),
    ('Б', 'danger', 'Главная студия, «сцена вакцинации», Саша на сцене. Мягков вкалывает себе всё сразу — химера в три фазы: медвежья сила, кошачья ловкость, облака скунса. В конце — маленький аллергик в шерсти.'),
    ('5', 'plan', 'Саша свободна. Вдвоём — в лифт мачты, наверх.'),
    ('13', 'plan', 'Эфирная. Серёга дёргает рубильник — эфир «Гармонии» гаснет. За спиной открывается портал; он обнимает Сашу и ничего не видит. Титры.'),
]
TOWER_NEED = ('Телецентр 75 × 50 м в пять уровней — третий «казённый интерьер», плюс мачта с лифтом и комната наверху. Свои модели: студийные камеры и свет, пульты, '
              'декорации детской передачи, трибуны, экраны. Самое дорогое: Мягков-химера (три фазы — по сути три босса), четвёртый мир-аномалия, сцена финала и портал.')


def sheet3():
    fig = sheet(W, H)
    title(fig, 'Лист 3 · Город героя: погоня, рынок, торговый центр',
          'Планы-наброски. Что происходит в локации — из утверждённого плана; где что стоит и в каком порядке идём — моё предложение.', size=23)
    legend_strip(fig)
    card(fig, 0, '4', 'Погоня', '10', 'plan', 'Серёга за рулём, Саша стреляет · мини-босс ПАЗ-таран', 250, draw_chase, CHASE_BEATS, CHASE_NEED)
    card(fig, 1, '5', 'Улицы и рынок', '12', 'plan', 'первый раз один и пешком · босс Кабан-мясник', 240, draw_market, MARKET_BEATS, MARKET_NEED)
    card(fig, 2, '6', 'ТЦ «Радуга»', '15', 'plan', 'арсеналы и первая большая аномалия · босс Охранник-носорог', 250, draw_mall, MALL_BEATS, MALL_NEED)
    save(fig, '03_погоня_рынок_тц.png')


def sheet4():
    fig = sheet(W, H)
    title(fig, 'Лист 4 · Госпиталь, Backrooms, парк «Сказка»',
          'Планы-наброски. Что происходит в локации — из утверждённого плана; где что стоит и в каком порядке идём — моё предложение.', size=23)
    legend_strip(fig)
    card(fig, 0, '7', 'Госпиталь «Гармония-Фарм»', '12', 'plan', 'тихий хоррор · босс Енот на погрузчике', 124, draw_hospital, HOSP_BEATS, HOSP_NEED)
    card(fig, 1, '8', 'Backrooms', '10', 'anomaly', 'мир-аномалия · босс Начальник отдела кадров', 150, draw_backrooms, BACK_BEATS, BACK_NEED)
    card(fig, 2, '9', 'Парк аттракционов «Сказка»', '15', 'plan', 'ночной хоррор и оборона у сцены · босс Пушистик', 316, draw_park, PARK_BEATS, PARK_NEED)
    save(fig, '04_госпиталь_backrooms_парк.png')


def sheet5():
    fig = sheet(W, H)
    title(fig, 'Лист 5 · Военная база, безымянный город, телевышка',
          'Планы-наброски. Что происходит в локации — из утверждённого плана; где что стоит и в каком порядке идём — моё предложение.', size=23)
    legend_strip(fig)
    card(fig, 0, '10', 'Военная база', '15', 'plan', 'тайком внутрь, потом «Утёс» и толпа · босс Генерал-барсук на БТР', 440, draw_base, BASE_BEATS, BASE_NEED)
    card(fig, 1, '11', 'Безымянный город: мотоцикл', '10', 'plan', 'гонка на «Урале» с коляской · босс Волк', 250, draw_moto, MOTO_BEATS, MOTO_NEED)
    card(fig, 2, '12–13', 'Телевышка «Гармония-ТВ» и рубильник', '15 + 3', 'plan', 'логово · последний предводитель Мягков-химера', 124, draw_tower, TOWER_BEATS, TOWER_NEED)
    save(fig, '05_база_город_вышка.png')


if __name__ == '__main__':
    which = sys.argv[1:] or ['3', '4', '5']
    if '3' in which: sheet3()
    if '4' in which: sheet4()
    if '5' in which: sheet5()
