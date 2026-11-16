# Sheet 6 of the game map: the three BUILT locations close up - the flat, the stairwell, the shop - drawn from the level inventory,
# with what is still to be added to them (pink).
#   python -I map_act1.py      -> codex/02_Геймдизайн/map/06_квартира_подъезд_магазин.png
import json, re, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
from map_kit import *
import map_locs as ML
from map_locs import K, room, tag, note, R, hold, pick, card, sbar

act = json.load(open(r'D:\dvor2007_work\auto\mdl_inventory_actors.json', encoding='utf-8'))
FLAT = [a for a in act if a[0] == 'L_Flat']
SHOP = [a for a in act if a[0] == 'L_ShopInterior' and a[4][0] > -8000]
YARD = [a for a in act if a[0] == 'L_Courtyard']


def bb(a):
    return (a[4][0] - a[5][0] / 2, a[4][0] + a[5][0] / 2, a[4][1] - a[5][1] / 2, a[4][1] + a[5][1] / 2)


# =====================================================================================  1. the flat (sheet x = -X, y = +Y: the yard is up)
def FT(X, Y):
    return ((1320 - X) / 100.0, (Y + 5460) / 100.0)


def fbox(ax, X0, X1, Y0, Y1, fc, ec=None, lw=0.8, z=3, alpha=1.0):
    (x0, y0), (x1, y1) = FT(X0, Y0), FT(X1, Y1)
    box(ax, x0, y0, x1, y1, fc, ec, lw, z, alpha)


def draw_flat(ax):
    ax.set_facecolor('#d9d2c2')
    for nm, col in (('Floor', '#f3ead6'), ('K_Floor', '#efe6cf'), ('Hall_Floor', '#eadfc8'), ('S9_Bath_TileFloor', '#dfe7e6'), ('S37_Balcony_Slab', '#e3ded1')):
        for a in FLAT:
            if a[1] == nm:
                b = bb(a); fbox(ax, b[0], b[1], b[2], b[3], col, None, z=2)
    for a in FLAT:
        if re.search(r'Wall|Partition|Tile$|Front_|WinWall', a[1]) and a[5][2] > 150 and min(a[5][0], a[5][1]) < 30 and a[4][2] < 900:
            b = bb(a); fbox(ax, b[0], b[1], b[2], b[3], K['wall'], None, z=6)
    furn = r'^(S9_Bed_Frame|Desk_Top|K8_Table01$|S9_Bath_Tub|Hall_Bench|S13_Stenka_Plinth|K_Buffet_CCBY_Object_4|S16K_Mesh_Sideboard|K8_Stove01|K8_FK0\d_\w+|Nightstand$|S9_Bath_Toilet|S9_Bath_Sink|S16K_Mesh_CoatRack|S37_Balcony_Stool|S37_Balcony_Sledge|S37_Balcony_Crate|S16K_Mesh_Chair|K_Chair_A|K8_Taburet_[AB]|Desk_Pedestal|F8_Room_Heater)$'
    for a in FLAT:
        if re.search(furn, a[1]):
            b = bb(a); fbox(ax, b[0], b[1], b[2], b[3], '#b08d5e', '#6d5330', 0.6, z=4)
    fbox(ax, 838, 900, -4895, -4830, '#e9eef0', '#6d7780', 0.8, z=4)                 # the fridge
    fbox(ax, 560, 650, -4775, -4685, '#c2337a', None, z=3.5, alpha=0.28)            # the place of the chair in the captive scene
    F = lambda X, Y, s, **k: label(ax, *FT(X, Y), s, **k)
    for X, Y, s in ((600, -4630, 'комната'), (990, -4980, 'кухня'), (640, -4975, 'прихожая'), (1010, -5210, 'ванная'), (470, -4425, 'балкон')):
        F(X, Y, s, size=9.4, weight='bold', color=C['soft'], hl=2.2, hc='#f3ead6')
    for X, Y, s, rt in ((460, -4840, 'кровать', 90), (640, -4575, 'стол, компьютер', 0), (440, -4612, 'стенка', 90), (905, -4800, 'холодильник', 0), (1002, -4672, 'стол', 0),
                        (1128, -4720, 'плита,\nмойка', 0), (1113, -5350, 'ванна', 0), (770, -4840, 'тумба\nс ТВ', 0)):
        F(X, Y, s, size=7.6, hl=2.0, hc='#f3ead6', ls=1.0, rot=rt)
    F(560, -5150, 'дверь на лестницу', size=8, color=C['done'], hl=2.2, hc='#d9d2c2', weight='bold')
    F(960, -4420, '↑ двор: окна смотрят\nна проезд и на фургон', size=8.4, color=C['soft'], hl=2.2, hc='#d9d2c2')
    pts = [(470, -4720), (600, -4800), (700, -4900), (870, -4905)]
    R(ax, [FT(*p) for p in pts], color=C['done'], lw=1.8, arrow=False)
    R(ax, [FT(870, -4905), FT(700, -4840), FT(520, -4540), FT(520, -4450)], color=C['done'], lw=1.8, arrow=False)
    R(ax, [FT(520, -4470), FT(640, -4540), FT(690, -4600)], color=C['done'], lw=1.8, arrow=False)
    R(ax, [FT(605, -4780), FT(585, -4930), FT(560, -5100)], color=C['done'], lw=1.8)
    for X, Y, s in ((462, -4690, '1'), (935, -4905, '2'), (540, -4410, '3'), (700, -4640, '4'), (605, -4730, '5'), (760, -4560, '6'), (500, -5060, '7')):
        tag(ax, *FT(X, Y), s, 'done')
    xl, yl = ax.get_xlim(), ax.get_ylim()
    scale_bar(ax, xl[1] * 0.04, yl[1] * 0.03, 3, step=1, h=yl[1] * 0.011, size=8)


FLAT_BEATS = [
    ('1', 'done', 'Кровать: тяжёлое пробуждение — темно, за стеной телевизор, своё тело видно от первого лица. Темп медленный.'),
    ('2', 'done', 'Кухня: холодильник пуст. Причина выйти из дома.'),
    ('3', 'done', 'Балкон: последняя сигарета, во дворе срабатывает и замолкает сигнализация.'),
    ('4', 'done', 'Компьютер: письмо, переписка с Сашей — монитор на весь экран.'),
    ('5', 'done', 'После похода за пивом и удара в подъезде — «СПУСТЯ ПАРУ ЧАСОВ»: стул посреди комнаты, верёвки, разговор с тремя фурри, раскачивание.'),
    ('6', 'done', 'Драка: ножка стула и нож. Енот-доктор уходит через окно.'),
    ('7', 'done', 'Дверь на лестницу — и сразу сцена с колом.'),
]
FLAT_NEED = ('Квартира 8 × 9 м на третьем этаже, построена и обставлена: 551 предмет. Строить нечего. По моделям: на кухне уже стоит венский стул (этап 43); '
             'письменный стол, комод, плита, батарея и ковёр скачаны, но не вставлены — холодильник, стол с компьютером и стул из сцены плена завязаны на игру.')


# =====================================================================================  2. the stairwell: a section
def draw_stairs(ax):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    Wd, Hd = xl[1], yl[1]
    ax.set_facecolor('#e9eef0')
    g = 2.0
    box(ax, 0, 0, Wd, g, '#cfc9bd', None, z=1)
    x0, x1 = 4.2, 12.6            # the stairwell between the yard (left) and the flats (right)
    fl = [g + 0.6, g + 4.2, g + 7.8, g + 11.4]
    box(ax, x0, g, x1 + 5.5, fl[3] + 3.0, '#d9d2c2', K['wall'], 1.4, z=2)
    for k, y in enumerate(fl[:3]):
        box(ax, x0, y - 0.25, x1 + 5.5, y, K['wall'], None, z=3)
    box(ax, x0, fl[3] - 0.25, x1 + 5.5, fl[3], K['wall'], None, z=3, alpha=0.5)
    box(ax, x1, g, x1 + 0.2, fl[3] + 3.0, K['wall'], None, z=3)
    for k in range(3):                      # flights, schematic
        ya, yb = fl[k], fl[k + 1]
        ym = (ya + yb) / 2
        ax.plot([x0 + 3.2, x0 + 6.6], [ya, ym], color=K['wall'], lw=2.2, zorder=4)
        ax.plot([x0 + 6.6, x0 + 3.2], [ym, yb - 0.25], color=K['wall'], lw=2.2, zorder=4)
        box(ax, x0 + 6.6, ym - 0.2, x0 + 9.2, ym, K['wall'], None, z=4)
    box(ax, x0 - 0.15, g + 0.6, x0 + 0.15, g + 2.8, C['done'], None, z=6)                     # the street door
    for k, (y, s) in enumerate(zip(fl[:3], ('1 этаж · холл', '2 этаж', '3 этаж'))):
        note(ax, x0 + 0.3, y + 3.0, s, size=8.6, ha='left', hc='#d9d2c2', weight='bold')
    room(ax, x1 + 0.2, fl[2], 5.3, 3.35, '#f3ead6', 'квартира\nгероя', size=8.4, lw=1.0, z=3.5)
    note(ax, x1 + 2.9, fl[3] + 1.5, '4–9 этажи:\nтолько фасад', size=8, color=C['soft'], hc='#d9d2c2')
    note(ax, x1 + 2.9, fl[1] + 1.7, 'двери соседей\nзаперты', size=7.8, color=C['soft'], hc='#d9d2c2')
    note(ax, x1 + 2.9, fl[0] + 1.7, 'почтовые\nящики', size=7.8, color=C['soft'], hc='#d9d2c2')
    note(ax, 2.0, g + 0.55, 'двор', size=9, color=C['soft'], hc='#e9eef0', weight='bold')
    note(ax, 2.1, g + 3.9, 'дверь:\nзагрузка', size=7.8, color=C['done'], hc='#e9eef0')
    R(ax, [(x1 + 0.2, fl[2] + 1.0), (x0 + 7.4, fl[2] + 1.0), (x0 + 7.4, fl[1] + 2.2)], color=C['done'], lw=1.8, arrow=False)
    R(ax, [(x0 + 7.4, fl[1] + 2.2), (x0 + 4.6, fl[1] + 0.8), (x0 + 7.6, fl[0] + 2.2), (x0 + 4.4, fl[0] + 0.8), (x0 + 0.3, fl[0] + 0.8), (1.0, fl[0] + 0.8)], color=C['done'], lw=1.8)
    tag(ax, x0 + 2.0, fl[0] + 1.7, '1', 'done'); tag(ax, x0 + 8.3, fl[1] + 2.6, '2', 'done'); tag(ax, x0 + 4.6, fl[1] + 1.45, '3', 'done')
    tag(ax, x0 + 0.9, fl[0] + 0.35, '4', 'done'); tag(ax, x0 + 7.4, fl[0] + 0.8, 'Б', 'plan')
    note(ax, Wd * 0.5, Hd - 0.9, 'разрез, вид сбоку; высоты условные', size=9, color=C['soft'], hc='#e9eef0', style='italic')


STAIR_BEATS = [
    ('1', 'done', 'Холл первого этажа. Серёга возвращается с пивом: фурри крутят спираль-хвост, поворот, удар, чёрный экран «СПУСТЯ ПАРУ ЧАСОВ».'),
    ('2', 'done', 'После плена: на площадке ниже квартиры стоит фурри спиной. Прыжок через перила — ножка стула входит как кол и остаётся в голове.'),
    ('3', 'done', 'Спуск: засада на лестнице, коты прыгают с перил. Дальше — с ножом или с пустыми руками.'),
    ('4', 'done', 'Дверь во двор — честная загрузка, за ней вспышка.'),
    ('Б', 'plan', 'Босс подъезда по плану — Медведь-управдом в холле: мегафон с «правилами подъезда», швыряет почтовые ящики, удар об пол; уязвим, пока читает объявление. Не построен.'),
]
STAIR_NEED = ('Построено три этажа и холл; квартира героя на третьем. В сценарии было «девять этажей вниз» — этажи с четвёртого по девятый существуют только как фасад. '
              'Для босса нужны: модель медведя-управдома, почтовые ящики, которые можно оторвать, и холл пошире — сейчас он 4 × 6 м, для боя с медведем тесно. '
              'Двери соседей и щиток уже заменены (этап 43); перила и батарея скачаны, но не вставлены.')


# =====================================================================================  3. the shop (sheet x = -X, y = +Y, as on sheet 1)
def ST(X, Y):
    return ((-3780 - X) / 100.0, (Y + 3440) / 100.0)


def sboxg(ax, X0, X1, Y0, Y1, fc, ec=None, lw=0.8, z=3, alpha=1.0, ls='-'):
    (x0, y0), (x1, y1) = ST(X0, Y0), ST(X1, Y1)
    box(ax, x0, y0, x1, y1, fc, ec, lw, z, alpha, None, ls)


def draw_shop(ax):
    ax.set_facecolor(K['out'])
    sboxg(ax, -4490, -3870, -3440, -600, K['road'], None, z=1.5)                       # the shop street
    sboxg(ax, -4840, -4600, -3440, -600, K['walk'], None, z=1.6)
    sboxg(ax, -7400, -6090, -3440, -600, C['house'], C['soft'], 1.0, z=2)             # the slab behind
    sboxg(ax, -5955, -4925, -3315, -1685, '#e9cf93', K['wall'], 1.6, z=2.5)            # the shop
    sboxg(ax, -5930, -4950, -3280, -1720, '#f6ecd0', None, z=2.6)
    sboxg(ax, -5940, -4950, -3440, -3330, C['pharm'], C['soft'], 1.0, z=2.5)           # the pharmacy edge
    for a in SHOP:
        nm = a[1]
        b = bb(a)
        if re.search(r'Wall$|StockSouth|StockFront[AB]|StockFrontInfill|StockDoorJamb', nm):
            sboxg(ax, b[0], b[1], b[2], b[3], K['wall'], None, z=6)
        elif re.search(r'^S26_Gondola\dBase$|^S26_FridgeBase\d$|^S30_ShopCounter$|^S37B_Freezer_Stock$|^S26_BreadShelf(Base|Board0)$|^S26_CrateFloor|^S26_StockBox\d|^S29_BasketBase|^S26_ImpulseBoard125', nm):
            sboxg(ax, b[0], b[1], b[2], b[3], '#b08d5e', '#6d5330', 0.6, z=4)
    for a in YARD:
        if re.match(r'Shop_Facade_[ABC]$', a[1]):
            b = bb(a); sboxg(ax, b[0], b[1], b[2], b[3], K['wall'], None, z=6)
        if a[1] == 'Shop_VitrineGlass':
            b = bb(a); sboxg(ax, b[0] - 6, b[1] + 6, b[2], b[3], '#8fc0d6', None, z=6)
        if a[1] == 'BusShelter':
            b = bb(a); sboxg(ax, b[0], b[1], b[2], b[3], '#8fa7b5', C['soft'], 0.8, z=4)
        if a[1] == 'S14_DrivableCar_Matiz' and a[3].endswith('Matiz_Body'):
            b = bb(a); sboxg(ax, b[0], b[1], b[2], b[3], '#c9442e', '#22262b', 0.8, z=5)
        if a[1] == 'S37_Payphone':
            b = bb(a); sboxg(ax, b[0], b[1], b[2], b[3], '#7b5c3c', None, z=4)
    sboxg(ax, -4958, -4930, -2830, -2470, C['plan'], None, z=7)                         # the doors + the shutter
    # proposals (pink, dashed)
    sboxg(ax, -5170, -4960, -3275, -3060, '#f6dbe7', C['plan'], 1.4, z=5, ls=(0, (4, 2)))   # the guard's post
    sboxg(ax, -5800, -5700, -1735, -1695, C['plan'], None, z=7)                         # the back door
    S = lambda X, Y, s, **k: label(ax, *ST(X, Y), s, **k)
    for X, Y, s, sz in ((-5400, -2700, 'стеллажи', 7.6), (-5650, -2700, 'стеллажи', 7.6), (-5795, -2850, 'холодильники', 7.6), (-5750, -1915, 'подсобка', 8),
                        (-5200, -1905, 'касса Саши', 8), (-5470, -2235, 'морозилка', 7.4), (-5190, -2905, 'фрукты', 7.4)):
        S(X, Y, s, size=sz, hl=2.0, hc='#f6ecd0', rot=90 if s in ('стеллажи', 'холодильники') else 0)
    S(-5065, -3168, 'пост\nохраны', size=7.8, color=C['plan'], hl=0, weight='bold')
    S(-4880, -2085, 'витрина', size=8, color='#3c6f86', rot=90, hl=2.2)
    S(-3960, -1700, 'торговая улица', size=8.6, color=C['soft'], rot=90, hl=2.2, hc=K['road'])
    S(-6240, -2300, 'дом-пластина, 9 этажей', size=8.6, color=C['ink'], rot=90, hl=0)
    S(-5450, -1250, '«Матиз» Саши', size=8.4, color='#8f2e1e', weight='bold', hl=2.2)
    S(-4800, -1260, 'остановка', size=7.6, hl=2.2, rot=90)
    S(-5440, -3385, 'аптека', size=8, hl=0)
    S(-4060, -2560, 'орда', size=10.5, color=C['danger'], weight='bold', hl=2.4, hc=K['road'])
    for (Xa, Ya, Xb, Yb) in ((-3900, -3250, -4880, -2760), (-3900, -2650, -4890, -2650), (-3900, -2000, -4890, -2150)):
        ax.annotate('', xy=ST(Xb, Yb), xytext=ST(Xa, Ya), zorder=16, arrowprops=dict(arrowstyle='-|>', color=C['danger'], lw=2.4, mutation_scale=16, alpha=0.75))
    R(ax, [ST(-4700, -3300), ST(-4760, -2700), ST(-5060, -2650)], lw=2.0, arrow=False)
    R(ax, [ST(-5060, -2650), ST(-5070, -3040)], lw=1.8, arrow=False)
    R(ax, [ST(-5060, -2650), ST(-5180, -2330), ST(-5300, -2100), ST(-5540, -1950), ST(-5750, -1850), ST(-5750, -1640), ST(-5560, -1450)], lw=2.0)
    R(ax, [ST(-5380, -1330), ST(-5000, -1560), ST(-4180, -1500), ST(-4180, -780)], lw=2.2, ls=(0, (5, 2)))
    for X, Y, s, k in ((-4700, -3160, '1', 'plan'), (-5010, -2540, '2', 'plan'), (-5200, -2060, '3', 'done'), (-5120, -3110, '4', 'plan'), (-5850, -1990, '5', 'plan'),
                       (-5020, -2100, '6', 'plan'), (-5850, -1610, '7', 'plan'), (-4180, -1050, '8', 'plan')):
        tag(ax, *ST(X, Y), s, k)
    xl, yl = ax.get_xlim(), ax.get_ylim()
    scale_bar(ax, xl[1] * 0.05, yl[1] * 0.03, 6, step=2, h=yl[1] * 0.011, size=8)


SHOP_BEATS = [
    ('1', 'plan', 'Забег под роллет: орда в спину, двери уже едут вниз.'),
    ('2', 'plan', 'Автодвери и роллет. Саша опускает его с пульта — перед самым носом орды. Здесь же, если вы решите так, — встреча с соседом-фурри.'),
    ('3', 'done', 'Касса Саши. Сцена из начала игры и её голос остаются как есть; сюда придёт новая, реалистичная Саша.'),
    ('4', 'plan', 'Пост охраны у входа: пистолет в ящике стола. Поста пока нет — место у глухой стены слева от дверей.'),
    ('5', 'plan', 'Подсобка: ключи от «Матиза».'),
    ('6', 'plan', 'Витрина рядом с кассой трещит под напором — это часы сцены: когда стекло лопнет, пора уходить.'),
    ('7', 'plan', 'Чёрный ход из подсобки в торец. Двери пока нет; «Матиз» стоит в трёх метрах от стены.'),
    ('8', 'plan', 'Выезд по торговой улице — начало погони (см. лист 1: дороги дальше остановки ещё нет).'),
]
SHOP_NEED = ('Зал 10 × 15,6 м построен: два ряда стеллажей, три холодильника, касса, подсобка 3,6 × 3,9 м. Достроить: роллет, пост охраны, дверь чёрного хода, около 60 м выезда. '
             'Стеллажи из сборных секций и новый товар на полках уже стоят (этап 43); кассовый узел и витрина-холодильник скачаны, но не вставлены. '
             'Этикетки на товарах — без настоящих марок. Витрина как «часы» сцены и пост у входа — мои предложения.')


def main():
    fig = sheet(ML.W, ML.H)
    title(fig, 'Лист 6 · Построенное крупно: квартира, подъезд, магазин',
          'Квартира и магазин сняты с уровней игры, масштаб точный. Тёмные метки — что уже играется, розовые — что добавится.', size=23)
    a = text_axes(fig, [0.60, 0.948, 0.388, 0.036])
    x = 0.0
    for col, t, s in ((C['done'], '1', 'построено и играется'), (C['plan'], '1', 'дальше по плану'), (C['plan'], 'Б', 'босс, не построен')):
        a.text(x + 0.02, 0.5, t, fontsize=9, color='white', fontweight='bold', ha='center', va='center',
               bbox=dict(boxstyle='circle,pad=0.25', facecolor=col, edgecolor='white', linewidth=1.0))
        a.text(x + 0.05, 0.5, s, fontsize=10, va='center', color=C['ink'])
        x += 0.09 + len(s) * 0.017
    card(fig, 0, '1', 'Квартира героя', '12', 'done', 'пробуждение, потом плен и первая драка · построена', 10.8, draw_flat, FLAT_BEATS, FLAT_NEED)
    card(fig, 1, '2', 'Подъезд', '8', 'done', 'удар, кол, спуск · построен без босса', 18.6, draw_stairs, STAIR_BEATS, STAIR_NEED)
    card(fig, 2, '3', '«Сиксеновочка»', 'часть 10', 'done', 'зал построен · побег — следующий большой этап', 26.0, draw_shop, SHOP_BEATS, SHOP_NEED)
    save(fig, '06_квартира_подъезд_магазин.png')


if __name__ == '__main__':
    main()
