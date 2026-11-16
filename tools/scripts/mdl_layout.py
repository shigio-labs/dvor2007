# Stage 43: writes the table of the model switch, E:\dvor2007\Dvor2007\Config\DvorModels.json (read by DvorModels.cpp).
#   python -I mdl_layout.py
# Everything that is decided about WHERE a downloaded model goes is in this file. Mesh names are checked against what the
# import really made (D:\dvor2007_work\auto\mdl_ue_finish.json), so a typo stops the script instead of the game.
# Coordinates are the game's, in centimetres: +X north, +Y east; the hero's door is at (470, -4400), the road along his
# house runs along X at Y -4146 ... -3652.
import io, json, sys

FIN = {r['name']: r for r in json.load(io.open(r'D:\dvor2007_work\auto\mdl_ue_finish.json', encoding='utf-8'))}
OUT = r'E:\dvor2007\Dvor2007\Config\DvorModels.json'
bad = []


def M(name):
    if name not in FIN:
        bad.append(name)
        return ''
    return FIN[name]['path']


place, hide, remesh, alias = [], [], [], []


def P(pid, mesh, x, y, yaw=0.0, group='yard', when='', z=0.0, ground=True, collide=True, scale=1.0, roll=0.0, pitch=0.0, scale3=None):
    e = {'id': pid, 'mesh': M(mesh), 'group': group, 'pos': [round(x, 1), round(y, 1), round(z, 1)], 'yaw': yaw, 'ground': ground, 'collide': collide}
    if when: e['when'] = when
    if scale != 1.0: e['scale'] = scale
    if scale3: e['scale3'] = scale3
    if roll: e['roll'] = roll
    if pitch: e['pitch'] = pitch
    place.append(e)


def R(group, meshes, label='', mesh='', skip='', fit='real', yaw=0.0, lift=0.0, kmin=0.5, kmax=2.0):
    e = {'group': group, 'meshes': [M(m) for m in meshes], 'fit': fit, 'kmin': kmin, 'kmax': kmax}
    if label: e['label'] = label
    if mesh: e['mesh'] = mesh
    if skip: e['skip'] = skip
    if yaw: e['yaw'] = yaw
    if lift: e['lift'] = lift
    remesh.append(e)


def A(key, mesh, group='outbreak', yaw=None, scale=None):
    e = {'key': key, 'mesh': M(mesh), 'group': group}
    if yaw is not None: e['yaw'] = yaw
    if scale is not None: e['scale'] = scale
    alias.append(e)


# ------------------------------------------------------------------ the parked cars of the yard (matched by the name of the old model)
R('cars', ['car_zaz968'], mesh=r'^SM_zaz968$')
R('cars', ['car_niva2'], mesh=r'^SM_niva2121$')
R('cars', ['car_izh_scan'], mesh=r'^SM_izh2715_kabluk$')          # the «Гармония-Фарм» van; the outbreak still finds it (FDvorModels::NameOf)
R('cars', ['car_nexia'], mesh=r'^SM_sedan_w124style$')
R('cars', ['car_moskvich'], label=r'^Car_Parked_02$')
# the VAZ-2104 of the level is a body with eleven loose parts: all of them are hidden, the new one stands in their place
hide.append({'group': 'cars', 'box': [2510, -3481, 80, 270, 130, 130], 'label': r'^S15_Car_VAZ2104'})
P('vaz2104', 'car_vaz2104', 2510, -3481, yaw=0, group='cars')
# left as they are: the burning Moskvich and the alarm Passat (the outbreak paints and lights them by their own shape),
# both Volgas (the downloaded one has a black door), the VAZ-2109, the UAZ, the LuAZ.

# ------------------------------------------------------------------ the yard
R('yard', ['bench_soviet'], mesh=r'^SM_Bench_0[12]$', skip=r'^(Bench_A1|S21_ServiceBench)')   # Bench_A1 carries the newspaper and the bottle of the opening
R('yard', ['trash_containers_a'], mesh=r'^SM_Dumpster$')
P('picnic', 'ph_picnic_table', -700, -2800, yaw=0)
P('powerbox', 'ph_power_box', -2500, -3662, yaw=180)
P('bag_a', 'ms_bags_0', 1125, -4335, yaw=20, collide=False)
P('bag_b', 'ms_bags_2', 1160, -4285, yaw=140, collide=False)
P('tree_a', 'ms_tree_pruned', -3300, -4300, yaw=30, collide=False)
P('tree_b', 'ms_tree_pruned', 2620, -4310, yaw=200, collide=False)

# ------------------------------------------------------------------ the outbreak set: only while it stands ("when": "outbreak")
A('wreck_a', 'car_niva')
A('wreck_b', 'car_zaz968')
A('flood', 'ph_flood_tripod', yaw=0, scale=1.35)
A('crate', 'ms_crate', scale=1.25)
OB = dict(group='outbreak', when='outbreak')
P('block_a', 'ms_barrier', 1705, -4020, yaw=93, **OB)
P('block_b', 'ms_barrier', 1708, -3790, yaw=86, **OB)
P('block_c', 'ph_barrier', 1560, -3610, yaw=70, **OB)
P('megaphone', 'ph_megaphone', 1708, -3760, yaw=200, z=52, collide=False, **OB)
for i, (x, y) in enumerate(((1570, -4105), (1566, -3905), (1574, -3705), (640, -4075), (1290, -3745))):
    P('cone_%d' % i, 'ms_cone', x, y, yaw=37 * i, collide=False, **OB)
P('generator', 'ph_generator', 1800, -4185, yaw=15, **OB)
P('chassis', 'ms_chassis_burned', 2620, -3930, yaw=12, **OB)
P('box_a', 'ph_box', 1905, -4125, yaw=25, collide=False, **OB)
P('box_b', 'ms_boxes_3', 1950, -4150, yaw=70, collide=False, **OB)
P('box_c', 'ms_boxes_4', 1880, -4170, yaw=-15, collide=False, **OB)
P('bag_c', 'ms_bags_1', 905, -4172, yaw=60, collide=False, **OB)
P('bag_d', 'ms_bags_3', 968, -4180, yaw=215, collide=False, **OB)

# ------------------------------------------------------------------ the flat and the stairwell
R('flat', ['chair_soviet'], label=r'^K_Chair_A$', fit='height', kmin=0.9, kmax=1.15)
R('stairs', ['entrance_door'], label=r'^S21_NeighbourDoor_\d\d$', fit='height', kmin=0.9, kmax=1.1)
R('stairs', ['switchboard'], label=r'^S7_ElPanel_N\d+$', fit='length', kmin=0.6, kmax=1.2)

# ------------------------------------------------------------------ the shop: goods
# The level's own goods stay (sardines, and the boxes with their Russian labels: sugar, tea, pasta, biscuits - replacing
# those with small plain packets made the shelves poorer, seen in the first frames). The downloaded tins, packets and
# bottles go into the EMPTY stretches of the shelves - there are 34 metres of them - so the shop gets fuller, not emptier.
# the rack by the till keeps its tea: the price card over it says «ЧАЙ», and the till is Sasha's scene
R('shop', ['ms_bread_black'], label=r'^S26_Bread1_', fit='fit', kmin=0.7, kmax=1.2)

# ------------------------------------------------------------------ the shop: gondolas built from the modular shelving
# (a section: 50.3 deep, 100.5 wide, 165.8 tall, its back on the +X side at yaw 0; a board: 44.9 deep, the top of its plate
# 13.5 above its bottom - measured in the model: with 9.5 the bread sank four centimetres into the shelf). The level's gondolas are boards and boxes: they are hidden, the goods stay where they stand - the new boards
# are put under them at the same four heights (58, 96, 134, 172 cm). Sections are stretched 12% up to reach the top row.
if 'shop_gondola_base' in FIN:
    FLOOR = 14.0
    TOPS = (58.0, 96.0, 134.0, 172.0)
    hide.append({'group': 'shop', 'label': r'^S26_Gondola\d(Base|Back|Upright\d|Board\d|Red\d_-?\d+)$'})
    for gi, (gx, gy) in enumerate(((-5400.0, -2700.0), (-5650.0, -2700.0))):
        for i in range(6):
            y = gy + (i - 2.5) * 100.5
            for side, yaw in ((-1, 0.0), (1, 180.0)):
                P('gond%d_%d_%s' % (gi, i, 'a' if side < 0 else 'b'), 'shop_gondola_base', gx + side * 25.1, y, yaw=yaw, group='shop', z=FLOOR, ground=False, scale3=[1.0, 1.0, 1.12])
                for k, top in enumerate(TOPS):
                    P('gond%d_%d_%s_b%d' % (gi, i, 'a' if side < 0 else 'b', k), 'shop_gondola_board', gx + side * 28.0, y, yaw=yaw, group='shop', z=top - 13.5, ground=False, collide=False)
    # the bread shelf by the wall: one section stretched to its 130 x 70 cm
    hide.append({'group': 'shop', 'label': r'^S26_BreadShelf(Base|Back|Upright\d|Board\d|Red\d_-?\d+)$'})
    P('bread_base', 'shop_gondola_base', -5138.9, -3210, yaw=0, group='shop', z=FLOOR, ground=False, scale3=[1.45, 1.29, 1.12])
    for k, top in enumerate(TOPS):
        P('bread_b%d' % k, 'shop_gondola_board', -5143.1, -3210, yaw=0, group='shop', z=top - 13.5, ground=False, collide=False, scale3=[1.45, 1.29, 1.0])

# ------------------------------------------------------------------ the shop: new goods in the free stretches of the gondolas
import random, re as _re
ACT = json.load(io.open(r'D:\dvor2007_work\auto\mdl_inventory_actors.json', encoding='utf-8'))
SHOPA = [a for a in ACT if a[0] == 'L_ShopInterior' and a[4][0] > -8000]
SKIP = _re.compile(r'Gondola|Ceil|Floor|Wall|Lumin|Door|Basket|Crate|Stock|Fridge|Counter|Sasha|Mat$|Clock|CAM|Debug|Impulse|Checkout|Beer|Milk|BreadShelf|Bread|Apple|Freezer')
# name, width along the shelf, depth, height, how many on top of each other, rows in depth, highest shelf it may stand on
GOODS = [('goods_tins_fish_a', 10.2, 10.2, 2.6, 4, 2, 172), ('goods_tins_meat', 8.4, 8.4, 9.1, 2, 2, 172), ('goods_ussr_buckwheat', 13.4, 11.9, 21.0, 1, 2, 172),
         ('goods_ussr_can_a', 9.5, 9.2, 10.1, 2, 2, 172), ('goods_tins_milk', 7.5, 7.5, 8.1, 2, 2, 172), ('goods_ussr_rice', 13.3, 12.4, 21.0, 1, 2, 172),
         ('goods_tins_fish_b', 10.2, 10.2, 2.5, 4, 2, 172), ('goods_ussr_can_b', 9.5, 9.2, 10.1, 2, 2, 172), ('ph_bleach', 8.8, 6.1, 29.4, 1, 2, 134),
         ('goods_ussr_can_c', 9.5, 9.2, 10.1, 2, 2, 172), ('ph_cleaner', 21.9, 10.6, 30.0, 1, 1, 96), ('ph_wine_a', 7.5, 7.5, 29.8, 1, 1, 134), ('ph_wine_c', 8.0, 8.0, 30.6, 1, 1, 134)]
if 'shop_gondola_base' in FIN:
    rnd = random.Random(43)
    wine = 0
    pick = 0
    n_fill = 0
    for gi, gx in enumerate((-5400.0, -5650.0)):
        for side in (-1, 1):
            for lvl in (58.0, 96.0, 134.0, 172.0):
                iv = []
                for a in SHOPA:
                    if SKIP.search(a[1]): continue
                    x, y, z = a[4]; sx, sy, sz = a[5]
                    if abs(x - gx) < 48 and (x < gx) == (side < 0) and -3010 < y < -2390 and abs((z - sz / 2) - lvl) < 10:
                        iv.append((y - sy / 2, y + sy / 2))
                iv.sort()
                gaps, cur = [], -3000.0
                for a0, a1 in iv:
                    if a0 - cur > 22: gaps.append((cur, a0))
                    cur = max(cur, a1)
                if -2400.0 - cur > 22: gaps.append((cur, -2400.0))
                for g0, g1 in gaps:
                    # not over the joint between two sections (the upright of the next one stands there)
                    y = g0 + 4.0
                    while y < g1 - 10.0:
                        for _ in range(len(GOODS)):
                            name, w, dpt, h, stack, rows, top = GOODS[pick % len(GOODS)]
                            pick += 1
                            if lvl <= top and not (name.startswith('ph_wine') and wine >= 10):
                                break
                        run = max(1, min(int((g1 - 4.0 - y) / (w + 1.4)), rnd.randint(3, 6)))
                        if (g1 - 4.0 - y) < w: break
                        for i in range(run):
                            cy = y + w / 2 + i * (w + 1.4)
                            for r in range(rows):
                                dx = 21.0 + r * (dpt + 1.5)
                                if dx + dpt / 2 > 47.0: break
                                for k in range(stack if r == 0 else max(1, stack - rnd.randint(0, 1))):
                                    P('g%d_%d' % (n_fill, k), name, gx + side * dx + rnd.uniform(-0.6, 0.6), cy + rnd.uniform(-0.5, 0.5), yaw=rnd.uniform(0, 360) if h < 12 else (0 if side < 0 else 180) + rnd.uniform(-9, 9),
                                      group='shop', z=lvl + k * h, ground=False, collide=False)
                                    n_fill += 1
                            if name.startswith('ph_wine'): wine += 1
                        y += run * (w + 1.4) + rnd.uniform(5.0, 14.0)
    print('shop: new goods in the free stretches:', n_fill)

if bad:
    sys.exit('unknown meshes: %s' % sorted(set(bad)))
doc = {'_': 'written by tools/scripts/mdl_layout.py - edit that file, not this one', 'place': place, 'hide': hide, 'remesh': remesh, 'alias': alias}
json.dump(doc, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('table: place %d (outbreak %d), hide %d, remesh %d, alias %d -> %s' % (len(place), sum(1 for p in place if p.get('when')), len(hide), len(remesh), len(alias), OUT))
