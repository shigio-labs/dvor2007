# Sheet 1 of the game map: the hero's district as it is BUILT (drawn from the level inventory), with the story beats on it.
#   python -I map_district.py      -> codex/02_Геймдизайн/map/01_район_героя.png
# Sheet orientation = the player's view from his own door: the hero's house at the bottom, the yard above,
# the shop to the right.  sheet x = -X (game), sheet y = +Y (game), metres.  North (+X by the level's own block names) is to the LEFT.
import json, re, sys, collections
sys.path.insert(0, r'D:\dvor2007_work\scripts')
from map_kit import *

act = json.load(open(r'D:\dvor2007_work\auto\mdl_inventory_actors.json', encoding='utf-8'))
YARD = [a for a in act if a[0] == 'L_Courtyard']
SHOP = [a for a in act if a[0] == 'L_ShopInterior']


def T(X, Y):
    return (-X / 100.0, Y / 100.0)


def bb(a):
    return (a[4][0] - a[5][0] / 2, a[4][0] + a[5][0] / 2, a[4][1] - a[5][1] / 2, a[4][1] + a[5][1] / 2)


def rows(rx, src=YARD):
    return [a for a in src if re.search(rx, a[1])]


def gbox(ax, X0, X1, Y0, Y1, fc, ec=None, lw=0.8, z=3, alpha=1.0, hatch=None, ls='-'):
    (x0, y0), (x1, y1) = T(X0, Y0), T(X1, Y1)
    return box(ax, x0, y0, x1, y1, fc, ec, lw, z, alpha, hatch, ls)


def gbb(ax, a, fc, ec=None, lw=0.8, z=3, alpha=1.0):
    b = bb(a)
    return gbox(ax, b[0], b[1], b[2], b[3], fc, ec, lw, z, alpha)


W, H = 2600, 1800
fig = sheet(W, H)
title(fig, 'Лист 1 · Район героя — что построено и что на нём будет',
      'Снято с уровней игры (4722 предмета), масштаб точный. Лист повёрнут «как видит игрок от своей двери»: дом героя внизу, двор перед ним, магазин справа.')
XL = (-90.0, 91.0)      # sheet x = -X/100  ->  X from 9000 (left, north) to -9100 (right, south)
YL = (-64.5, 40.5)
ax = map_axes(fig, [0.012, 0.232, 0.806, 0.806 * W / H * (YL[1] - YL[0]) / (XL[1] - XL[0])], XL, YL)

# ---------- ground
for a in rows(r'^Lawn_'): gbb(ax, a, C['lawn'], z=2)
gbox(ax, -2250, 2732, -3460, -1972, C['lawn'], z=2)                       # the green island inside its curbs
for a in rows(r'^(S25_SoilBed|S22_Garden_|S27_Bed_)'): gbb(ax, a, C['soil'], z=2, alpha=0.75)
gbox(ax, -5000, 7000, -4132, -3663, C['road'], z=1.5)                     # the road along the hero's house
gbox(ax, -1882, 3291, -1763, -1283, C['road'], z=1.5)                     # the far side of the yard ring
gbox(ax, 2732, 3291, -4132, -1283, C['road'], z=1.5)
for a in rows(r'^S25_(Street|CourtWestLane)$'): gbb(ax, a, C['road'], z=1.6)
for a in rows(r'^Street$'): gbb(ax, a, C['avenue'], z=1.6)
for a in rows(r'^(Sidewalk_|S25_ShopWalk|S25_OppositeWalk|S25_ReturnWalk|S27_NorthWalk|S37C_ShopApron)'): gbb(ax, a, C['walk'], z=2.2)
gbox(ax, -10800, -8200, -7300, 4300, C['lawn'], z=1.2, alpha=0.55)          # the strip of bare trees beyond the avenue

# ---------- trees
seen = set()
for a in rows(r'^(Tree|BareTree|S25_RetailTree|S27_Tree|S21_DistrictTree|S20_BareTree|S22_Tree)'):
    k = (round(a[4][0], -2), round(a[4][1], -2))
    if k in seen: continue
    seen.add(k)
    x, y = T(a[4][0], a[4][1])
    disc(ax, x, y, 2.0, C['tree'], None, z=8.5, alpha=0.42)
    disc(ax, x, y, 0.28, '#5d7350', None, z=8.6, alpha=0.9)

# ---------- houses
ROOF = {a[1][:-5]: a for a in rows(r'^(Block_[A-Z]_\w+|Block_Street_S|Block_Far_\d|Tower_BehindShop|S9_Block_D_West)_Roof$')}
names = {
    'Block_A_West': ('ДОМ ГЕРОЯ · 9 этажей, 120 м, 4 подъезда', C['hero']),
    'Block_B_North': ('дом\n9 эт.', C['house']),
    'Block_C_East': ('дом напротив · 9 этажей, 75 м (живые окна)', C['house']),
    'S9_Block_D_West': ('дом\n9 эт.', C['house']),
    'Block_Street_S': ('дом-пластина · 9 этажей, 90 м', C['house']),
    'Block_Far_1': ('дальний дом (задник)', C['far']),
    'Block_Far_2': ('дальний дом · 12 этажей (задник)', C['far']),
    'Block_Far_3': ('', C['far']),
}
for k, a in ROOF.items():
    nm, col = names.get(k, ('', C['far']))
    b = bb(a)
    gbox(ax, b[0], b[1], b[2], b[3], col, C['soft'], 1.1, z=5)
    x, y = T(a[4][0], a[4][1])
    if nm:
        horiz = a[5][0] > a[5][1]
        big = k in ('Block_A_West', 'Block_C_East', 'Block_Far_2')
        if k == 'Block_Street_S': x, y = T(a[4][0], 600)
        label(ax, x, y, nm, size=10.5 if big else 8.6, weight='bold' if k == 'Block_A_West' else 'normal', rot=0 if horiz else 90, hl=0, color=C['ink'])

# the hero's house: entrances, the flat (3rd floor), the stairwell
for i, a in enumerate(sorted(rows(r'^Block_A_West_EntranceLamp\d_WallLamp$'), key=lambda r: r[4][0])):
    x, y = T(a[4][0], -4490)
    box(ax, x - 0.9, y - 0.25, x + 0.9, y + 0.9, '#3b352f', None, z=9)
    if abs(a[4][0] - 516) > 50:
        label(ax, x, y - 2.0, 'подъезд', size=7.5, color=C['soft'], hl=0)
gbox(ax, 400, 800, -5600, -5116, '#e9e2d2', C['done'], 1.0, z=9)             # stairwell
gbox(ax, 400, 800, -5116, -4508, '#e9e2d2', C['done'], 1.0, z=9, alpha=0.55)   # lobby (ground floor) / hall + room above
gbox(ax, 410, 1172, -4928, -4500, '#f1e9d6', C['done'], 1.4, z=9.2)           # room + kitchen
gbox(ax, 870, 1150, -5380, -5130, '#f1e9d6', C['done'], 1.0, z=9.2)           # bath
gbox(ax, 392, 688, -4513, -4383, '#f1e9d6', C['done'], 1.0, z=9.2)            # balcony

# ---------- shop row
for a in rows(r'^Shop_Roof$'): gbb(ax, a, C['shop'], C['soft'], 1.2, z=5)
for a in rows(r'^S25_PharmacyRoof$'): gbb(ax, a, C['pharm'], C['soft'], 1.2, z=5)
gbox(ax, -5930, -4940, -3280, -1720, '#f3dfae', None, z=5.2)                 # shop floor
for a in rows(r'^S26_Gondola\dBase$|^S26_FridgeBase\d$|^S30_ShopCounter$|^S37B_Freezer_Stock$', SHOP): gbb(ax, a, '#8a6a2b', None, z=5.4)
gbox(ax, -5930, -5570, -2110, -1720, '#e9cf93', C['soft'], 0.8, z=5.3)       # stock room
gbox(ax, -4946, -4928, -2830, -2470, C['plan'], None, z=9.5)                 # automatic doors

# ---------- garages, utility
G = collections.defaultdict(list)
for a in rows(r'^S21_Garage_\d\d'): G[a[1][11:13]].append(a)
for k, rs in G.items():
    X0 = min(bb(a)[0] for a in rs); X1 = max(bb(a)[1] for a in rs); Y0 = min(bb(a)[2] for a in rs); Y1 = max(bb(a)[3] for a in rs)
    gbox(ax, X0, X1, Y0, Y1, C['garage'], C['soft'], 0.7, z=5)
for a in rows(r'^S37_Transformer$|^S21_UtilityRoof$'): gbb(ax, a, C['util'], C['soft'], 0.9, z=5.5)
for a in rows(r'^S27_WastePad$'): gbb(ax, a, '#c9c2b4', C['soft'], 0.6, z=3)
for a in rows(r'^S27_WasteDumpster_'): gbb(ax, a, '#56634f', None, z=6)
for a in rows(r'^BusShelter$'): gbb(ax, a, '#8fa7b5', C['soft'], 0.8, z=6)
for a in rows(r'^S30Y_Rakushka$'): gbb(ax, a, C['garage'], C['soft'], 0.8, z=6)
for a in rows(r'^S37_DogHouse$|^S37_Payphone$'): gbb(ax, a, '#7b5c3c', None, z=6)

# ---------- small things: fences, benches, lamps, playground
for a in rows(r'^Fence[ABC]\d'):
    b = bb(a); (x0, y0), (x1, y1) = T(b[0], b[2]), T(b[1], b[3])
    ax.plot([x0, x1], [y0, y1], color='#6d6a60', lw=0.9, zorder=6)
for a in rows(r'^GraffitiFence_'):
    b = bb(a); (x0, y0), (x1, y1) = T(a[4][0], b[2]), T(a[4][0], b[3])
    ax.plot([x0, x1], [y0, y1], color='#7a4a3a', lw=1.6, zorder=6)
for a in YARD:
    m = a[3].split('/')[-1]
    if m in ('SM_Bench_01', 'SM_Bench_02'): gbb(ax, a, '#7b5c3c', None, z=6.5)
for a in rows(r'^StreetLight_\d\d$|^LampPost_\d\d_Pole$|^S25_StreetFixture\d$|^S21_ServicePole_'):
    x, y = T(a[4][0], a[4][1]); disc(ax, x, y, 0.55, '#f2d35b', '#6b5a14', 0.7, z=9)
for a in rows(r'^PG_Sandbox$|^PG_Basket$|^S30Y_Gribok$|^S19_Playground_Swing$|^PG_Teeter$|^S37_Laundry_Poles$|^S30Y_CarpetBeater$|^S30Y_Turnik$'):
    if a[5][0] * a[5][1] < 300: continue
    gbb(ax, a, '#c8873c', '#7a4f1d', 0.6, z=6.2, alpha=0.9)
gbox(ax, 1500, 1790, -3226, -2836, 'none', '#7a4f1d', 1.0, z=6.2)             # the climbing frame

# ---------- cars
CAR = {}
for a in rows(r'^S16G_Car_'): CAR[a[1][9:]] = a
for a in rows(r'^Car_Parked_02$'): CAR['parked02'] = a
for a in YARD:
    m = a[3].split('/')[-1]
    if a[1] == 'Car_LuAZ_01' and m == 'SM_Luaz_01': CAR['luaz'] = a
    if a[1] == 'S15_Car_Uaz469': CAR['uaz469'] = a
    if a[1] == 'S15_Car_VAZ2104': CAR['vaz2104'] = a
    if a[1] == 'S14_DrivableCar_Matiz' and m == 'Matiz_Body': CAR['matiz'] = a
for k, a in CAR.items():
    col = {'matiz': '#c9442e', 'izh2715_kabluk': C['plan'], 'moskvich2141': '#3a2f2a', 'passat_b3style': '#d08a1e'}.get(k, C['car'])
    gbb(ax, a, col, '#22262b', 0.7, z=7)
P = rows(r'^PAZ')
gbox(ax, min(bb(a)[0] for a in P), max(bb(a)[1] for a in P), min(bb(a)[2] for a in P), max(bb(a)[3] for a in P), '#d9b84a', '#22262b', 0.7, z=7)

# ---------- stage 42 set (spawned by code, not in the level file): crash, cordon
gbox(ax, 560, 960, -4020, -3840, '#5a4a40', '#22262b', 0.7, z=7); gbox(ax, 960, 1320, -3975, -3790, '#5a4a40', '#22262b', 0.7, z=7)
gbox(ax, 1625, 1655, -4146, -3652, C['plan'], None, z=8)                     # the cordon barrier
gbox(ax, 1820, 2230, -3990, -3800, '#56634f', '#22262b', 0.7, z=7)           # the UAZ behind it
for X, Y in ((-67, -3481), (1050, -3880)):
    x, y = T(X, Y); disc(ax, x, y, 2.6, '#f0842a', None, z=7.6, alpha=0.55); disc(ax, x, y, 1.2, '#ffd257', None, z=7.7, alpha=0.9)

# ---------- names of places
L = lambda X, Y, s, **k: label(ax, *T(X, Y), s, **k)
L(-6020, -2500, '«СИКСЕНОВОЧКА»', size=10, weight='bold', rot=90, hl=2.4, color='#7a5410')
L(-5440, -3900, 'АПТЕКА', size=9.5, weight='bold', rot=90, hl=0)
L(-5750, -1915, 'под-\nсобка', size=7.2, hl=0, color=C['ink'])
L(-3650, -820, 'торговая улица · 6 м', size=8.6, rot=90, color=C['soft'], hl=2.2)
L(-7500, -2500, 'УЛИЦА КОСМОНАВТОВ · 14 м · по ней уйдёт погоня', size=11, rot=90, weight='bold', color=C['soft'])
L(-9500, 1200, 'голые деревья, забор с граффити\nдальше — башня 16 этажей (55 м от улицы)', size=8.5, rot=90, color=C['soft'])
L(4600, -3895, 'проезд вдоль дома героя · 5 м', size=8.6, color=C['soft'], hl=0)
L(-3050, -4020, 'забег с ордой', size=8.4, weight='bold', color=C['danger'], hl=2.4)
L(-3300, -4335, 'путь за пивом · ≈ 70 м', size=8, color=C['done'], hl=2.2)
L(-1250, -2560, 'остров двора\n50 × 15 м', size=8.6, color='#3f4a33', hl=2.2)
L(1650, 2265, 'гаражи (12 боксов)', size=8.6, hl=2.0)
L(5290, 2520, 'ТП', size=8, hl=0)
L(5600, -820, 'мусорка', size=7.8, hl=2)
L(3000, -2022, 'ракушка', size=7.5, hl=0, rot=90)
L(-2318, -3356, 'ТП\n(кирпич)', size=7.5, hl=0)
L(-4800, -1151, 'оста-\nновка', size=7.2, hl=0, rot=0)
L(-7846, -8050, 'ПАЗ', size=8, weight='bold', hl=2)
L(-5450, -1100, '«Матиз» Саши', size=8.6, weight='bold', color='#8f2e1e', hl=2.4)
L(-1681, -3150, 'фургон «Гармония-Фарм»', size=8.4, weight='bold', color=C['plan'], hl=2.4)
L(1640, -4330, 'кордон', size=8.6, weight='bold', color=C['plan'], hl=2.4)
L(940, -4215, 'авария', size=8, color=C['danger'], hl=2.2)
L(-67, -3215, 'горит', size=8, color=C['danger'], hl=2.2)
L(-150, -4225, 'сигнализация', size=7.6, color='#8a5a08', hl=2.2)
L(1420, -4760, 'квартира героя · 3-й этаж', size=8.4, weight='bold', color=C['done'], ha='right', hl=2.4)
L(860, -5480, 'лестница', size=7.8, color=C['done'], ha='right', hl=2.2)

# ---------- routes
door = (470, -4400)
walk = [door, (470, -4262), (-4230, -4262), (-4230, -2650), (-4900, -2650)]
route(ax, [T(*p) for p in walk], C['done'], lw=1.5, ls=(0, (4, 3)), arrow=True, head=7)
run = [(380, -3900), (-4180, -3900), (-4180, -2760), (-4890, -2760)]
route(ax, [T(*p) for p in run], C['danger'], lw=2.6, arrow=True)
out = [(-5450, -1380), (-5050, -1560), (-4060, -1500), (-4060, 2450), (-7500, 2450), (-7500, 4150)]
route(ax, [T(*p) for p in out], C['plan'], lw=2.4, ls=(0, (6, 3)), arrow=True)
gbox(ax, -4490, -3870, -50, 2800, C['road'], C['plan'], 0.9, z=1.7, alpha=0.5, ls='--')      # the street that has to be extended
gbox(ax, -6800, -4490, 2100, 2800, C['road'], C['plan'], 0.9, z=1.7, alpha=0.5, ls='--')
L(-4760, 1250, 'достроить\n≈ 60 м дороги', size=8.4, color=C['plan'], hl=2.4)
L(-7500, 3300, 'погоня →', size=9, weight='bold', color=C['plan'], rot=90, hl=2.4)

# ---------- beat markers: dark = built and playable, pink = next (planned)
for X, Y, s in ((640, -4680, '1'), (-2600, -4262, '2'), (-5230, -2000, '3'), (600, -5360, '4'), (760, -3520, '5'), (-1681, -3740, '6'), (-3300, -3640, '7')):
    mark(ax, *T(X, Y), s, 'done')
for X, Y, s in ((-420, -4640, 'A'), (700, -2330, 'B'), (-4700, -2990, 'C'), (-4990, -2420, 'D'), (-5760, -2290, 'E'), (-5760, -1560, 'F'), (-6100, 2450, 'G')):
    mark(ax, *T(X, Y), s, 'plan')
ax.annotate('', xy=T(-420, -4330), xytext=T(-420, -4520), zorder=19, arrowprops=dict(arrowstyle='-|>', color=C['plan'], lw=1.8, mutation_scale=14))

# ---------- measures
def dim(X0, Y0, X1, Y1, s, off=(0, 0), rot=0):
    (x0, y0), (x1, y1) = T(X0, Y0), T(X1, Y1)
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), zorder=17, arrowprops=dict(arrowstyle='<|-|>', color=C['soft'], lw=0.9, mutation_scale=9))
    label(ax, (x0 + x1) / 2 + off[0], (y0 + y1) / 2 + off[1], s, size=8, color=C['soft'], rot=rot, hl=2.2)
dim(-1882, -700, 3278, -700, '52 м между домами', off=(0, 1.3))
dim(3020, -4490, 3020, -90, '44 м', off=(-1.5, 12), rot=90)

scale_bar(ax, -60, YL[0] + 2.0, 40, step=10, h=0.9)
compass(ax, 2, YL[0] + 3.6, 3.4, north_deg=180)
label(ax, 7, YL[0] + 3.6, 'север — влево (ось +X игры)', size=8.2, color=C['soft'], hl=2, ha='left')

# ---------- text panels
pr = panel(fig, [0.828, 0.232, 0.160, 0.672])
y = 0.972
y = para(pr, 0.06, y, 'Условные знаки', size=13, weight='bold', width=30)
y -= 0.012
import matplotlib.patches as mp
def key(yy, col, s, ec=None, kind='box'):
    if kind == 'box':
        pr.add_patch(mp.Rectangle((0.06, yy - 0.019), 0.10, 0.021, facecolor=col, edgecolor=ec or C['soft'], linewidth=0.8))
    elif kind == 'line':
        pr.plot([0.06, 0.16], [yy - 0.009, yy - 0.009], color=col, lw=2.4, ls=ec or '-')
    else:
        pr.text(0.11, yy - 0.009, s[0], fontsize=9, color='white', fontweight='bold', ha='center', va='center',
                bbox=dict(boxstyle='circle,pad=0.25', facecolor=col, edgecolor='white', linewidth=1.0)); s = s[2:]
    return para(pr, 0.21, yy, s, size=9.6, width=27) - 0.012
y = key(y, C['hero'], 'дом героя')
y = key(y, C['house'], 'жилые дома района')
y = key(y, C['far'], 'дальние дома — задник')
y = key(y, C['shop'], 'магазин (внутри построен)')
y = key(y, C['pharm'], 'аптека (только фасад)')
y = key(y, C['garage'], 'гаражи, ракушка')
y = key(y, C['lawn'], 'газоны, остров двора')
y = key(y, C['car'], 'машины двора')
y = key(y, C['done'], '1 построено, играется', kind='mark')
y = key(y, C['plan'], 'A дальше по плану', kind='mark')
y = key(y, C['danger'], 'забег с ордой (есть)', ec='-', kind='line')
y = key(y, C['plan'], 'выезд на «Матизе» (нет)', ec='--', kind='line')
y -= 0.006
y = para(pr, 0.06, y, 'Размеры', size=13, weight='bold', width=30)
y -= 0.008
for s in ('двор между домами 52 × 44 м', 'дверь героя → фургон «НЯ!» 23 м', 'фургон → двери магазина 45 м', 'дверь героя → кордон 12 м',
          'весь путь за пивом ≈ 70 м', 'магазин внутри 10 × 15,6 м', 'земля уровня 235 × 205 м'):
    y = para(pr, 0.06, y, '· ' + s, size=9.6, width=34) - 0.004
y -= 0.01
y = para(pr, 0.06, y, 'Что не так на карте', size=13, weight='bold', width=30)
y -= 0.008
for s in ('Из района нет выезда: торговая улица обрывается за остановкой, а старый выезд закрыт аптекой.',
          'Дом-пластина по данным уровня стоит на 4,6 м на проезжей части ул. Космонавтов и на её деревьях. Игрок туда не ходит — проверю в игре, когда будем строить выезд.',
          'У аптеки, трёх подъездов дома героя и всех соседних домов нет нутра — это фасады.'):
    y = para(pr, 0.06, y, '· ' + s, size=9.4, width=35) - 0.006

pb = panel(fig, [0.012, 0.016, 0.976, 0.200])
cols = [0.012, 0.262, 0.512, 0.762]
pb.text(cols[0], 0.93, 'Построено и играется', fontsize=13, fontweight='bold', color=C['done'], va='top')
pb.text(cols[2], 0.93, 'Дальше по вашему порядку (мои предложения по местам — розовым)', fontsize=13, fontweight='bold', color=C['plan'], va='top')
done = [
    ('1', 'Квартира, 3-й этаж: тяжёлое пробуждение, пустой холодильник, балкон и последняя сигарета, компьютер. Позже здесь же плен на стуле и драка.'),
    ('2', 'Путь за пивом, около 70 м по тихому двору: окна, звуки, животные, людей нет.'),
    ('3', '«Сиксеновочка»: Саша на кассе (сцену и голос не трогаем).'),
    ('4', 'Подъезд: удар, «СПУСТЯ ПАРУ ЧАСОВ», после плена — кол на лестнице, выход через загрузку.'),
    ('5', 'Вспышка во дворе: горящий «Москвич», сигнализация, авария, кордон «Гармонии» с прожекторами, люди под пледами, две погони за соседями.'),
    ('6', 'Фургон «Гармония-Фарм»: ящики «НЯ!» у борта, водитель «отдыхает» у колеса.'),
    ('7', 'Забег с ордой до магазина. Здесь игра сейчас кончается: «ПРОДОЛЖЕНИЕ СЛЕДУЕТ».'),
]
plan = [
    ('A', 'Сосед бросает автомат с балкона. Место: 4-й этаж дома героя, сразу справа от подъезда — над машиной с сигнализацией; автомат падает на газон у дорожки.'),
    ('B', 'Глоток «НЯ!» у фургона → «розовая бойня». Арена — остров двора и кольцо проездов вокруг него: 60 × 25 м, враги идут из-за кордона и из подъездов.'),
    ('C', 'Сосед уже фурри — «тяжёлый выбор». Предлагаю у дверей магазина, перед самой Сашей; запасное место — проезд у кирпичной ТП.'),
    ('D', 'Автодвери, Саша, роллет падает перед носом орды.'),
    ('E', 'Внутри: ключи от «Матиза» в подсобке, пистолет — на посту охраны у входа (поста пока нет, см. лист 6).'),
    ('F', 'Чёрный ход из подсобки в торец — «Матиз» стоит в 3 м от стены.'),
    ('G', 'Выезд: по торговой улице влево от остановки, вокруг торца дома-пластины, на ул. Космонавтов — начало погони.'),
]
yy = 0.80
for i, (t, s) in enumerate(done):
    c = cols[0] if i < 4 else cols[1]
    if i == 4: yy = 0.80
    yy = bullet(pb, c, yy, t, 'done', s, size=11, width=69, lh=0.068, dx=0.016, tag_size=9.5, tx=0.006)
yy = 0.80
for i, (t, s) in enumerate(plan):
    c = cols[2] if i < 3 else cols[3]
    if i == 3: yy = 0.80
    yy = bullet(pb, c, yy, t, 'plan', s, size=11, width=69, lh=0.068, dx=0.016, tag_size=9.5, tx=0.006)

save(fig, '01_район_героя.png')
