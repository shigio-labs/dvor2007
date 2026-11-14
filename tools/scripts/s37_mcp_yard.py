# -*- coding: utf-8 -*-
# Stage 37 (editor, through MCP): the yard without people - traces of people, animals, machines and the points the game
# reads for sounds and little events. Everything created here is labelled S37_* and tagged S37Owned (re-running rebuilds it).
# Existing actors are only moved / tagged / hidden (never deleted).
import math, random, unreal
exec(open('D:/dvor2007_work/scripts/s37_lib.py', encoding='utf-8').read())
res = {'errors': [], 'counts': {}}
LVL = 'L_Courtyard'
res['removed'] = destroy_owned(LVL, keep=lambda lb: lb.startswith('S37_Balcony'))
set_level(LVL)
rnd = random.Random(37)

def hide(label):
    a = one(label)
    if not a: res['errors'].append('hide: no ' + label); return
    a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
    c = smc(a)
    if c: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    tags(a, 'S37Hidden')
def shift(label, dx, dy, dz=0.0):
    a = one(label)
    if not a: res['errors'].append('shift: no ' + label); return
    key = 'S37From=%d,%d,%d' % (round(a.get_actor_location().x), round(a.get_actor_location().y), round(a.get_actor_location().z))
    old = [str(t) for t in a.tags if str(t).startswith('S37From=')]
    if old:   # already moved by an earlier run: start again from the remembered place
        x, y, z = [float(v) for v in old[0][8:].split(',')]
    else:
        l = a.get_actor_location(); x, y, z = l.x, l.y, l.z
        tags(a, key)
    a.set_actor_location(V(x + dx, y + dy, z + dz), False, False)
def snd(label, loc, name, vol, inner, fall, extra=()):
    point(label, loc, ('S37Snd', 'Snd=' + name, 'Vol=%.2f' % vol, 'Inner=%d' % inner, 'Fall=%d' % fall) + tuple(extra), folder='Stage37/Sounds')
def yaw_for(dx, dy):
    """Actor yaw that turns a mesh modelled facing +Y towards the world direction (dx, dy)."""
    return math.degrees(math.atan2(-dx, dy))
ANIM = '/Game/Dvor2007/Environment/S37/Animals/%s/SM_S37_%s/StaticMeshes/SM_S37_%s'
def animal(label, kind, loc, face, tagl, scale=1.0):
    a = mesh(label, ANIM % (kind, kind, kind), loc, R(yaw=yaw_for(*face)), (scale, scale, scale), tagl=tagl, folder='Stage37/Animals', collide=False, movable=True)
    return a
BOTTLE = '/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/SM_beer_bottle_empty_nolabel'

# ------------------------------------------------------------------ 1. the kiosk stood in the middle of the road: onto the lawn by the walk
shift('S30Y_Kiosk', 825, -160, 2); shift('S30Y_KioskSign', 825, -160, 2); shift('S30Y_KioskLight', 825, -160, 2)
shift('S25_RetailShrub3_3', 150, 25); shift('S25_RetailShrub3_0', 255, 5); shift('S25_Bin3', -345, 130, 8)
snd('S37_Snd_KioskRadio', (-3440, -3510, 150), 'S37_RadioKitchen', 0.40, 150, 950)
res['kiosk'] = bounds('S30Y_Kiosk')

# ------------------------------------------------------------------ 2. the transformer annex at the end wall of the next house
TR = mesh('S37_Transformer', '/Game/PostSovietWorld/Meshes/Building/SM_Transformator_01', (-2330, -3359, 6), R(yaw=90), (0.72, 0.72, 0.72), tagl=('S37Transformer', 'NoKnock'), folder='Stage37/Transformer')
res['transformer'] = bounds('S37_Transformer')
door_y = res['transformer'][0][1]
hide('S16K_Bush_043'); hide('S16K_Bush_057'); shift('S16K_Bush_061', 150, 15)
snd('S37_Snd_Transformer', (-2330, door_y - 20, 150), 'S37_Transformer', 0.75, 220, 1400)
tags(one('StreetLight_00_LGT'), 'S37Flicker')
roof_z = res['transformer'][1][2]
res['tr_roof'] = trace((-2330, door_y + 60, roof_z + 200), (-2330, door_y + 60, 0))
res['tr_face'] = trace((-2200, door_y - 300, 150), (-2200, door_y + 300, 150))

# ------------------------------------------------------------------ 3. the dog on a chain by the annex
dh = mesh('S37_DogHouse', ANIM % ('doghouse', 'doghouse', 'doghouse'), (-2850, -3470, 6), R(yaw=yaw_for(0.45, -0.89)), tagl=('S37DogHouse',), folder='Stage37/Animals')
dog = animal('S37_Dog', 'dog_lying', (-2770, -3590, 6), (0.25, -0.97), ('S37Dog',))
ax, ay, az = -2822.0, -3510.0, 22.0; bx, by, bz = -2772.0, -3572.0, 30.0
n = 9
for i in range(n):
    t = (i + 0.5) / n
    sag = -18.0 * math.sin(math.pi * t)
    x, y, z = ax + (bx - ax) * t, ay + (by - ay) * t, max(8.0, az + (bz - az) * t + sag)
    mesh('S37_DogChain%02d' % i, '/Game/PostSovietWorld/Meshes/Embankment/SM_Chain_01', (x, y, z), R(yaw=math.degrees(math.atan2(by - ay, bx - ax)), roll=rnd.uniform(-40, 40), pitch=rnd.uniform(-12, 12)),
         (0.75, 0.75, 0.75), tagl=('S37DogChain',), folder='Stage37/Animals', collide=False)

# ------------------------------------------------------------------ 4. the "kabluchok" left half-repaired: tools, a lamp, a stool with tea
hide('S29_Toolbox')
mesh('S37_Repair_Toolbox', '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_Toolbox', (-1462, -3642, 6), R(yaw=18), (0.6, 0.6, 0.6), folder='Stage37/Repair')
mesh('S37_Repair_Wrench0', '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_Wrench_01', (-1520, -3604, 7), R(yaw=-35), folder='Stage37/Repair', collide=False)
mesh('S37_Repair_Wrench1', '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_Wrench_01', (-1600, -3576, 7), R(yaw=70), folder='Stage37/Repair', collide=False)
mesh('S37_Repair_Lamp', '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_Lamp_01', (-1548, -3628, 24), R(yaw=35, pitch=-8), folder='Stage37/Repair', collide=False)
move('S29_RepairWarm', (-1535, -3612, 48))
st = mesh('S37_Repair_Stool', '/Game/SovietKitchen/Meshes/Objects/Taburet01', (-1418, -3700, 6), R(yaw=12), folder='Stage37/Repair')
sz = bounds('S37_Repair_Stool')[1][2]
mesh('S37_Repair_Mug', '/Game/Dvor2007/ThirdParty/Meshy/Room/mug_enamel_flowers/mug_enamel_flowers/StaticMeshes/SM_mug_enamel_flowers', (-1425, -3704, sz), R(yaw=200), folder='Stage37/Repair', collide=False)
mesh('S37_Repair_Glass', '/Game/PostSovietWorld/Meshes/Furniture/SM_Glassfull', (-1408, -3694, sz), R(), folder='Stage37/Repair', collide=False)
mesh('S37_Repair_Can', '/Game/Dvor2007/ThirdParty/Meshy/Room/beer_can_crushed/beer_can_crushed/StaticMeshes/SM_beer_can_crushed', (-1380, -3660, 6), R(yaw=40), folder='Stage37/Repair', collide=False)
snd('S37_Snd_CarRadio', (-1580, -3480, 105), 'S37_MusicWindow', 0.55, 130, 1250)

# ------------------------------------------------------------------ 5. a car that has just come home: warm bonnet, a cat on it
car = one('S16G_Car_passat_b3style')
car.set_actor_location(V(-150.0, -4042.0, 0.0), False, False); car.set_actor_rotation(R(yaw=180), False)
tags(car, 'S37WarmCar', 'S37From=1099,-3481,0')
cb = bounds('S16G_Car_passat_b3style'); res['warm_car'] = cb
res['warm_hood_w'] = trace((cb[0][0] + 70, -4042, 300), (cb[0][0] + 70, -4042, 0))
res['warm_hood_e'] = trace((cb[1][0] - 70, -4042, 300), (cb[1][0] - 70, -4042, 0))
res['warm_roof'] = trace(((cb[0][0] + cb[1][0]) * 0.5, -4042, 300), ((cb[0][0] + cb[1][0]) * 0.5, -4042, 0))
tags(one('S16G_Car_moskvich2141'), 'S37AlarmCar')
HOOD_X = cb[1][0] - 62.0
animal('S37_Cat_Hood', 'cat_sit', (HOOD_X, -4046, 93.0), (0.9, -0.45), ('S37Cat', 'Idx=3', 'Near=250'))
point('S37_CatFlee3', (-520, -4120, 8), ('S37CatFlee', 'Idx=3'), folder='Stage37/Animals')

# ------------------------------------------------------------------ 6. the bench by the entrance: nobody, only what they left
seat = 0.0
for yy in range(-4312, -4268, 4):
    hb = trace((862, yy, 120), (862, yy, 0))
    if hb and hb['actor'] == 'Bench_A1' and 30 < hb['p'][2] < 58: seat = max(seat, hb['p'][2])
if seat <= 0: seat = 46.0
res['bench_seat'] = seat
mesh('S37_Bench_Paper', '/Game/Dvor2007/ThirdParty/Meshy/Room/newspaper_tv_guide/SM_newspaper_tv_guide', (862, -4296, seat + 0.3), R(yaw=14), (0.01, 0.01, 0.01), folder='Stage37/Traces', collide=False)
mesh('S37_Bench_Bottle', BOTTLE, (956, -4296, seat + 0.3), R(yaw=40), (0.01, 0.01, 0.01), folder='Stage37/Traces', collide=False, tagl=('S37Trace',))
res['bench_paper'] = trace((862, -4292, 120), (862, -4292, 0))
animal('S37_Cat_Bench', 'cat_loaf', (996, -4296, seat + 0.3), (-1.0, 0.15), ('S37Cat', 'Idx=0', 'Near=230'))
point('S37_CatFlee0', (1180, -4470, 14), ('S37CatFlee', 'Idx=0'), folder='Stage37/Animals')

# cigarette butts: by the entrance door, under the hero's balcony, by the bench
butts = [(rnd.uniform(430, 470), rnd.uniform(-4485, -4420), 12.4) for _ in range(7)] + [(rnd.uniform(578, 625), rnd.uniform(-4485, -4420), 12.4) for _ in range(7)] + \
        [(rnd.uniform(410, 680), rnd.uniform(-4362, -4310), 14.4) for _ in range(9)] + [(rnd.uniform(800, 1000), rnd.uniform(-4266, -4236), 14.4) for _ in range(7)]
for i, (x, y, z) in enumerate(butts):
    mesh('S37_Butt%02d' % i, CYL, (x, y, z), R(pitch=90, yaw=rnd.uniform(0, 360)), (0.0075, 0.0075, 0.026), mat='/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper', folder='Stage37/Traces/Butts', collide=False, shadow=False)
res['counts']['butts'] = len(butts)

# ------------------------------------------------------------------ 7. notices and writing on the walls along the way
src = one('S7_Notice_Voda')
if src:
    r0 = src.get_actor_rotation(); s0 = src.get_actor_scale3d()
    res['notice_src'] = [str(r0), str(s0), mats_of('S7_Notice_Voda')]
    for i, (x, z, mat, roll) in enumerate(((428, 152, 'MI_Sign_S7_Notice_Hand', 2.5), (453, 147, 'MI_Sign_S7_Notice_Voda', -3.0), (-2440, 150, 'MI_Sign_S7_Notice_Sobranie', 1.5), (-2408, 146, 'MI_Sign_S7_Notice_Hand', -2.0))):
        a = mesh('S37_Notice%d' % i, PLANE, (x, -4496.2, z), R(pitch=r0.pitch, yaw=r0.yaw - 90.0, roll=r0.roll + roll), (s0.x, s0.y, s0.z), mat='/Game/Dvor2007/Materials/Instances/' + mat, folder='Stage37/Traces', collide=False, shadow=False)
else:
    res['errors'].append('no S7_Notice_Voda to copy the notice orientation from')
# decals: copy the orientation of an existing wall decal that uses a stage 18 material, turned to a wall that looks north (+Y)
ref = None
for a in actors():
    if a.get_class().get_name() == 'DecalActor':
        m = a.decal.get_decal_material()
        if m and 'MI_S18_Dec_' in m.get_name():
            ref = a; break
if ref:
    res['decal_ref'] = [ref.get_actor_label(), lvl_of(ref), str(ref.get_actor_rotation()), str(ref.decal.get_editor_property('decal_size')), ref.decal.get_decal_material().get_name()]
D18 = '/Game/Dvor2007/Materials/S18/MI_S18_Dec_'
def wall_decal(label, name, x, z, w, h, wall_y=-4497.0, face=(0, 1), depth=12.0):
    # the decal box looks along its local X; turn X into the wall (against the wall normal)
    yaw = math.degrees(math.atan2(-face[1], -face[0]))
    return decal(label, D18 + name, (x, wall_y + face[1] * 2.0, z), R(yaw=yaw, roll=90.0 + rnd.uniform(-4, 4)), (depth, w * 0.5, h * 0.5))
wall_decal('S37_Graf0', 'tag_cluster_02_SHUMNY', -330, 120, 150, 90)
wall_decal('S37_Graf1', 'marker_spartak_chempion', -980, 135, 120, 60)
wall_decal('S37_Graf2', 'chalk_zdes_byl_vasya', -1760, 110, 110, 50)
wall_decal('S37_Graf3', 'marker_katya_dima', -2180, 140, 100, 60)
wall_decal('S37_Graf4', 'tag_cluster_04_DYM', -2880, 125, 160, 95)
wall_decal('S37_Graf5', 'marker_kto_ukral_lampochku', 250, 150, 120, 50)
wall_decal('S37_Graf6', 'leak_streaks_rust', -1300, 230, 90, 220)
# on the annex front (it looks south, -Y)
wall_decal('S37_GrafT0', 'tag_cluster_01_KRAZ', -2520, 120, 170, 100, wall_y=door_y, face=(0, -1))
wall_decal('S37_GrafT1', 'tag_cluster_05_ZHUK', -2120, 110, 130, 80, wall_y=door_y, face=(0, -1))
wall_decal('S37_GrafT2', 'leak_streaks_water', -2600, 200, 80, 190, wall_y=door_y, face=(0, -1))

# ------------------------------------------------------------------ 8. washing on the lines (seen from the balcony), it sways in the wind
poles = mesh('S37_Laundry_Poles', '/Game/Dvor2007/Yard30/SM_S30_ClothesPoles', (640, -3170, 6), R(), folder='Stage37/Laundry')
pb = bounds('S37_Laundry_Poles'); res['laundry_poles'] = pb
line_z = pb[1][2] - 12.0
cloths = [(-150, 0, 70, 95, 0), (-70, 0, 55, 60, 1), (20, 0, 120, 110, 2), (120, 0, 45, 80, 3), (-110, 1, 90, 70, 2), (10, 1, 60, 100, 0), (105, 1, 75, 65, 1)]
cy = [(pb[0][1] + pb[1][1]) * 0.5 - 30.0, (pb[0][1] + pb[1][1]) * 0.5 + 30.0]
for i, (dx, row, w, h, c) in enumerate(cloths):
    mesh('S37_Laundry_Cloth%d' % i, CUBE, (640 + dx, cy[row], line_z - h * 0.5), R(), (w / 100.0, 0.012, h / 100.0), mat='/Game/Dvor2007/Materials/Instances/MI_Col_Laundry%d' % c,
         tagl=('S37Sway', 'Top=%d' % round(line_z)), folder='Stage37/Laundry', collide=False, movable=True)

# ------------------------------------------------------------------ 9. crows and cats
crows = [((-940, -4160), (0.2, 1)), ((-1012, -4160), (-0.4, 0.9)), ((-1098, -4160), (0.7, 0.7)), ((-1160, -4160), (-1, 0.2))]
fz = trace((-940, -4160, 300), (-940, -4160, 0)); res['fence_top'] = fz
for i, ((x, y), f) in enumerate(crows):
    animal('S37_Crow_F%d' % i, 'crow', (x, y, (fz['p'][2] if fz else 86.0) - 1.0), f, ('S37Crow', 'Grp=0'))
for i, (x, f) in enumerate(((-2240, (0.3, -1)), (-2395, (-0.5, -0.8)), (-2470, (0.8, -0.6)))):
    h = trace((x, door_y + 22, roof_z + 200), (x, door_y + 22, 0))
    animal('S37_Crow_T%d' % i, 'crow', (x, door_y + 22, (h['p'][2] if h else roof_z) - 1.0), f, ('S37Crow', 'Grp=1'))
h = trace((330, -2860, 600), (330, -2860, 0)); res['gribok_top'] = h
for i, (dx, dy, f) in enumerate(((0, 0, (0.3, -1)), (38, 22, (-1, -0.3)))):
    hh = trace((330 + dx, -2860 + dy, 600), (330 + dx, -2860 + dy, 0))
    animal('S37_Crow_G%d' % i, 'crow', (330 + dx, -2860 + dy, (hh['p'][2] if hh else 213.0) - 1.0), f, ('S37Crow', 'Grp=2'))
h = trace((-2500, -4322, 500), (-2500, -4322, 100)); res['lamp_head_top'] = h
animal('S37_Crow_L0', 'crow', (-2500, -4322, (h['p'][2] if h else 287.0) - 1.0), (0.4, 0.9), ('S37Crow', 'Grp=3'))
# a cat in the tyre flowerbed by the far entrance, one on the annex roof corner
h = trace((-2130, -4300, 200), (-2130, -4300, 0)); res['tyre_top'] = h
animal('S37_Cat_Tyre', 'cat_sit', (-2130, -4300, (h['p'][2] if h else 26.0)), (0.5, 0.86), ('S37Cat', 'Idx=1', 'Near=240'))
point('S37_CatFlee1', (-2330, -4480, 14), ('S37CatFlee', 'Idx=1'), folder='Stage37/Animals')
h = trace((-2010, door_y + 30, roof_z + 200), (-2010, door_y + 30, 0))
animal('S37_Cat_Roof', 'cat_loaf', (-2010, door_y + 30, (h['p'][2] if h else roof_z)), (0.2, -1), ('S37Cat', 'Idx=2', 'Near=0'))

# ------------------------------------------------------------------ 10. somebody smoking on a balcony of the next house (far away)
h = trace((-1838, -2415, 900), (-1838, -2415, 500)); res['smoker_floor'] = h
sm_cls = unreal.SkeletalMeshActor
sk = EAS.spawn_actor_from_class(sm_cls, V(-1838, -2415, (h['p'][2] if h else 697.0)), R(yaw=-90))
sk.set_actor_label('S37_Smoker'); sk.set_folder_path('Stage37/People'); tags(sk, S37_TAG, 'S37Smoker', 'NoKnock')
c = sk.get_component_by_class(unreal.SkeletalMeshComponent)
c.set_skinned_asset_and_update(load('/Game/Dvor2007/Prologue29/SK_MechanicB'))
c.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
ad = c.get_editor_property('animation_data'); ad.anim_to_play = load('/Game/Dvor2007/Prologue29/A_MechanicB_Idle'); ad.saved_looping = True; ad.saved_playing = True
c.set_editor_property('animation_data', ad)
c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
_BY['S37_Smoker'] = sk
res['smoker'] = bounds('S37_Smoker')

# the one who is always a little ahead and turns into the next house
for i, p in enumerate(((-3650, -3560, 14), (-3650, -3275, 14), (-3320, -3272, 8), (-3140, -3190, 8))):
    point('S37_Figure%d' % i, p, ('S37Figure', 'Idx=%d' % i), folder='Stage37/People')

# ------------------------------------------------------------------ 11. cars that pass
pa = [(-4060, -1300, 4), (-4060, -3480, 4), (-4000, -3720, 4), (-3800, -3812, 6), (-3000, -3812, 6), (2640, -3812, 6), (2900, -3720, 6), (3020, -3420, 6), (3020, -2760, 6)]
for i, p in enumerate(pa): point('S37_DriveA%d' % i, p, ('S37Drive', 'Path=A', 'Idx=%d' % i), folder='Stage37/Drive')
pb2 = [(-4400, -3040, 4), (-4400, -2400, 4), (-4360, -1500, 4), (-4360, -260, 4)]
for i, p in enumerate(pb2): point('S37_DriveB%d' % i, p, ('S37Drive', 'Path=B', 'Idx=%d' % i), folder='Stage37/Drive')

# ------------------------------------------------------------------ 12. a pay phone by the shop, sounds of the houses
ph = mesh('S37_Payphone', '/Game/PostSovietWorld/Meshes/Furniture/SM_Payphone', (-4790, -3215, 14), R(yaw=0), folder='Stage37/Street', tagl=('NoKnock',))
res['payphone'] = bounds('S37_Payphone')
snd('S37_Snd_Football', (140, -4488, 340), 'S37_Football', 0.50, 160, 1400, ('Window=1',))
snd('S37_Snd_TvEast', (1300, -4488, 620), 'S37_TvWall', 0.45, 160, 1200, ('Window=1',))
snd('S37_Snd_Quarrel', (-700, -4488, 640), 'S37_Quarrel', 0.95, 260, 2700, ('Window=1', 'Every=45-85', 'First=14'))
snd('S37_Snd_Stairs', (-2500, -4488, 400), 'S37_StairsTalk', 0.70, 220, 1800, ('Window=1', 'Every=60-95', 'First=30'))
snd('S37_Snd_DogFar', (2700, -700, 150), 'S37_DogBark1|S37_DogBark2|S37_DogBark3', 0.60, 900, 9500, ('Every=28-70', 'First=8'))
snd('S37_Snd_Train', (-9000, 6000, 400), 'S37_Train', 0.90, 4000, 42000, ('Every=150-230', 'First=50'))
snd('S37_Snd_DoorFar', (3500, -4440, 150), 'S37_DoorSlamFar', 0.60, 600, 7500, ('Every=80-150', 'First=40'))
point('S37_AlarmYell', (-420, -4488, 930), ('S37AlarmYell',), folder='Stage37/Sounds')
point('S37_WarmHood', (HOOD_X + 10, -4042, 98), ('S37WarmHood',), folder='Stage37/Sounds')
snd('S37_Snd_Hood', (HOOD_X + 10, -4042, 95), 'S37_HoodTick', 0.55, 70, 520)

res['counts']['owned'] = len([a for a in actors(LVL) if unreal.Name(S37_TAG) in list(a.tags)])
res['saved'] = save_levels()
import json
json.dump(res, open('D:/dvor2007_work/auto/s37_yard_result.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('S37_YARD errors=%s owned=%d' % (res['errors'], res['counts']['owned']))
result = {'errors': res['errors'], 'counts': res['counts']}
