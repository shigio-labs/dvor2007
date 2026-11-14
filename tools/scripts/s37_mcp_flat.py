# -*- coding: utf-8 -*-
# Stage 37 (editor, through MCP): the flat for the new opening.
#   - the bedroom window becomes a balcony block: a door (left) + the window (right); a balcony outside with a railing,
#     a stool with an ashtray, a bicycle, a crate of empties, washing on the lines
#   - the phone lies on the nightstand (it buzzes there when the hero wakes up)
#   - tags for the game: sounds heard in the flat (S37Snd points), the "small joys" (DvorJoy), the balcony door
# Idempotent: everything it creates is labelled S37_* and tagged S37Owned; re-running rebuilds it. Existing actors are only re-shaped.
import unreal
exec(open(r'D:\dvor2007_work\scripts\s37_lib.py', encoding='utf-8').read())
res = {'errors': [], 'removed': {}}

WHITE = '/Game/Dvor2007/Materials/Instances/MI_Col_WindowFrameWhite'
GLASS = '/Game/Dvor2007/Materials/Instances/MI_Glass_FlatWindow'
BRASS = '/Game/Dvor2007/Materials/Instances/MI_Col_DoorHandleBrass'
FLOOR_Z = 680.0
# door opening between the left jamb and the post
JAMB_L = (440.0, 448.0); POST = (536.0, 544.0); JAMB_R = (632.0, 640.0)
FRAME_Y = (-4502.0, -4490.0)

res['removed']['L_Flat'] = destroy_owned('L_Flat')
res['removed']['L_Courtyard_flatpart'] = destroy_owned('L_Courtyard', prefix='S37_Balcony')

# ------------------------------------------------------------------ the wall and the frame
set_level('L_Flat')
cube_fit('WinWall_Below', (POST[1], -4500, FLOOR_Z), (640, -4484, 765))
cube_fit('WinFrame_R', (JAMB_L[0], FRAME_Y[0], FLOOR_Z), (JAMB_L[1], FRAME_Y[1], 915))
cube_fit('WinFrame_Mid', (POST[0], FRAME_Y[0], FLOOR_Z), (POST[1], FRAME_Y[1], 915))
cube_fit('WinFrame_Bottom', (POST[1], FRAME_Y[0], 765), (JAMB_R[0], FRAME_Y[1], 773))
cube_fit('WindowSill', (POST[0] - 4, -4529, 761), (650, -4499, 765))
# the old glass was a plane turned on its side (140 wide, 190 tall, 26 cm outside the frame): now it fills the window sash
g = one('WinGlass')
g.set_actor_rotation(R(roll=90), False); g.set_actor_scale3d(V((JAMB_R[0] - POST[1]) / 100.0, (907 - 773) / 100.0, 1.0)); g.set_actor_location(V((POST[1] + JAMB_R[0]) * 0.5, -4495.0, 840.0), False, False)
move('WinHandle', (POST[1] + 5, -4503, 850))
for lb in ('Plant_Sill', 'Plant_Sill_part01', 'Plant_Sill_part02'):
    move(lb, (574, -4516, 766))
# a threshold under the door
box('S37_Balcony_Threshold', (JAMB_L[1], -4502, FLOOR_Z - 2), (POST[0], -4484, FLOOR_Z + 2.5), mat=WHITE, folder='Stage37/Balcony')

# the radiator stood where the door is now: it moves under the window sash; its old pipe set ran across the door opening,
# so it is hidden and replaced by a riser in the corner behind the desk with two short feeds
rad = one('F8_RoomRadiator'); radd = one('F8_RoomRadiator_add')
rad.set_actor_location(V(581.0 + (552.0 - 554.55), -4529.0, 680.0), False, False)      # bounds were 519.4..589.7 around the pivot at 552
radd.set_actor_hidden_in_game(True); radd.set_is_temporarily_hidden_in_editor(True)
c_ = smc(radd)
if c_: c_.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
tags(radd, 'S37Hidden')
res['radiator_after'] = bounds('F8_RoomRadiator')
PIPE = '/Game/Dvor2007/Materials/Instances/MI_Col_RadiatorPaint'
def pipe(label, a, b, r=1.6):
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    yaw = math.degrees(math.atan2(dy, dx)); pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    # the engine cylinder stands along Z: pitch it down onto the segment
    return mesh(label, CYL, ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5), R(pitch=pitch - 90.0, yaw=yaw), (r / 50.0, r / 50.0, ln / 100.0), mat=PIPE, collide=False, folder='Stage37/Balcony')
rb = res['radiator_after']
pipe('S37_Rad_Riser', (636.0, -4503.5, 680.0), (636.0, -4503.5, 945.0), 2.0)
for i, z in enumerate((702.0, 744.0)):
    pipe('S37_Rad_Feed%dA' % i, (rb[1][0] - 2.0, -4520.0, z), (636.0, -4520.0, z))
    pipe('S37_Rad_Feed%dB' % i, (636.0, -4520.0, z), (636.0, -4503.5, z))
# the left desk leg reached the wall: shorten it so the radiator fits behind it
cube_fit('Desk_LegL', (596, -4583, 680), (600, -4538, 752))

# the curtain over the door stays gathered at the wall (it used to spread over the whole opening); the hit box that
# opens / closes the curtains covers the window sash only, so it does not stand between the hero and the balcony door
cur = one('S10_Curtain_Room')
try:
    rc = list(cur.get_editor_property('ratio_closed')); ro = list(cur.get_editor_property('ratio_open'))
    res['curtain_ratios_before'] = [rc, ro]
    if len(rc) > 1 and len(ro) > 1:
        rc[1] = min(ro[1], 0.34); ro[1] = rc[1]
        cur.set_editor_property('ratio_closed', rc); cur.set_editor_property('ratio_open', ro)
    hb = cur.get_component_by_class(unreal.BoxComponent)
    if hb:
        hb.set_box_extent(V(6, 44, 80)); hb.set_world_location(V(590.0, -4533.0, 850.0), False, False)
        res['curtain_box'] = [str(hb.get_world_location()), str(hb.get_editor_property('box_extent'))]
except Exception as ex:
    res['errors'].append('curtain %r' % ex)

# ------------------------------------------------------------------ outside wall piece (it belongs to the yard level)
set_level('L_Courtyard')
cube_fit('S20_Exterior_WinWall_Below', (POST[1], -4484, FLOOR_Z), (640, -4482.8, 765))
PANEL = mats_of('S20_Exterior_WinWall_Below')[0]
# the wall strip beside the door jamb outside is already there (S20_Exterior_WinWall_Right covers X 410..440)

# ------------------------------------------------------------------ the balcony (outside, 3rd floor)
set_level('L_Flat')
BAL_Y = -4483.0
bal = mesh('S37_Balcony_Slab', '/Game/PostSovietWorld/Meshes/SM_Balcony01_Var07', (540, BAL_Y, 560.0), R(), folder='Stage37/Balcony')
# find the slab top under the middle of the balcony and put it 3 cm below the room floor
h = trace((540, BAL_Y + 55, 900), (540, BAL_Y + 55, 300))
res['balcony_first_trace'] = h
if h and h['actor'] == 'S37_Balcony_Slab':
    bal.set_actor_location(V(540, BAL_Y, 560.0 + (FLOOR_Z - 3.0 - h['p'][2])), False, False)
else:
    res['errors'].append('balcony mesh has no collision under the trace: %s' % h)
res['balcony_bounds'] = bounds('S37_Balcony_Slab')
res['balcony_top'] = trace((540, BAL_Y + 55, 900), (540, BAL_Y + 55, 300))
res['balcony_rail_front'] = trace((540, BAL_Y + 20, FLOOR_Z + 60), (540, BAL_Y + 220, FLOOR_Z + 60))
res['balcony_rail_side'] = trace((540, BAL_Y + 50, FLOOR_Z + 60), (240, BAL_Y + 50, FLOOR_Z + 60))

# ------------------------------------------------------------------ the balcony door
door_cls = unreal.load_class(None, '/Script/Dvor2007.DvorDoor')
d = EAS.spawn_actor_from_class(door_cls, V(JAMB_L[1] + 2.0, -4496.0, FLOOR_Z + 2.5), R(yaw=-90))
d.set_actor_label('S37_Balcony_Door'); d.set_folder_path('Stage37/Balcony'); tags(d, S37_TAG, 'DvorBalconyDoor')
d.set_editor_property('leaf_size', V(4.0, 84.0, 222.0))
d.set_editor_property('open_angle', -74.0)
d.set_editor_property('open_speed_deg', 95.0)
d.set_editor_property('leaf_material', load(WHITE)); d.set_editor_property('handle_material', load(BRASS))
d.set_editor_property('prompt_open', 'E — открыть балкон'); d.set_editor_property('prompt_close', 'E — закрыть балкон')
hinge = None
for c in d.get_components_by_class(unreal.SceneComponent):
    if c.get_name() == 'Hinge': hinge = c
    if c.get_name() == 'Leaf':
        c.set_visibility(False, False); c.set_hidden_in_game(True, False)
    if c.get_name() == 'Handle':
        c.set_visibility(False, False); c.set_hidden_in_game(True, False)
_BY['S37_Balcony_Door'] = d
res['door_bounds'] = bounds('S37_Balcony_Door')
X0, X1 = JAMB_L[1] + 2.0, JAMB_L[1] + 86.0     # the leaf, closed
Z0, Z1 = FLOOR_Z + 2.5, FLOOR_Z + 224.5
parts = [
    ('StileL', (X0, -4499, Z0), (X0 + 7, -4493, Z1), WHITE), ('StileR', (X1 - 7, -4499, Z0), (X1, -4493, Z1), WHITE),
    ('RailBottom', (X0 + 7, -4499, Z0), (X1 - 7, -4493, Z0 + 12), WHITE), ('RailMid', (X0 + 7, -4499, 768), (X1 - 7, -4493, 778), WHITE),
    ('RailTop', (X0 + 7, -4499, Z1 - 10), (X1 - 7, -4493, Z1), WHITE), ('Panel', (X0 + 7, -4497.5, Z0 + 12), (X1 - 7, -4494.5, 768), WHITE),
    ('Glass', (X0 + 7, -4496.4, 778), (X1 - 7, -4495.6, Z1 - 10), GLASS),
    ('HandleIn', (X1 - 12, -4504, 782), (X1 - 4, -4499, 796), BRASS), ('HandleOut', (X1 - 12, -4493, 782), (X1 - 4, -4488, 796), BRASS),
]
for nm, lo, hi, mat in parts:
    p = box('S37_Balcony_Door_' + nm, lo, hi, mat=mat, collide=False, movable=True, folder='Stage37/Balcony')
    p.attach_to_component(hinge, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)

# ------------------------------------------------------------------ things on the balcony
BZ = FLOOR_Z - 3.0
stool = mesh('S37_Balcony_Stool', '/Game/SovietKitchen/Meshes/Objects/Taburet01', (602, BAL_Y + 52, BZ), R(yaw=24), folder='Stage37/Balcony')
sb = bounds('S37_Balcony_Stool')
mesh('S37_Balcony_Ashtray', '/Game/PostSovietWorld/Meshes/SM_Ashtray01A', (604, BAL_Y + 50, sb[1][2]), R(yaw=40), folder='Stage37/Balcony', collide=False, tagl=('DvorBalconyAshtray',))
mesh('S37_Balcony_Crate', '/Game/Dvor2007/ThirdParty/plastic_crate_01/plastic_crate_01_1k', (664, BAL_Y + 34, BZ), R(yaw=8), folder='Stage37/Balcony')
BOTTLE = '/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/SM_beer_bottle_empty_nolabel'
for i, (dx, dy) in enumerate(((-8, -5), (6, -6), (-6, 7), (8, 6), (0, 0))):
    mesh('S37_Balcony_Empty%d' % i, BOTTLE, (664 + dx, BAL_Y + 34 + dy, BZ + 3), R(yaw=37 * i), (0.01, 0.01, 0.01), folder='Stage37/Balcony', collide=False)
# winter things nobody took down: a sledge on its side under the window, skis in the corner
mesh('S37_Balcony_Sledge', '/Game/SovietMisc/Meshes/Objects/SM_Sledge01', (590, BAL_Y + 16, BZ + 22), R(roll=82, yaw=0), folder='Stage37/Balcony', collide=False)
mesh('S37_Balcony_Ski0', '/Game/SovietMisc/Meshes/Objects/SM_Ski01', (402, BAL_Y + 10, BZ + 6), R(pitch=84, yaw=20), folder='Stage37/Balcony', collide=False)
mesh('S37_Balcony_Ski1', '/Game/SovietMisc/Meshes/Objects/SM_Ski01', (410, BAL_Y + 16, BZ + 6), R(pitch=81, yaw=35), folder='Stage37/Balcony', collide=False)
mesh('S37_Balcony_Boots', '/Game/SovietMisc/Meshes/Objects/SM_Boots01A', (556, BAL_Y + 14, BZ), R(yaw=100), folder='Stage37/Balcony', collide=False)
res['sledge_bounds'] = bounds('S37_Balcony_Sledge'); res['ski_bounds'] = bounds('S37_Balcony_Ski0')

# ------------------------------------------------------------------ the phone on the nightstand
ph = one('S16K_Mesh_Phone')
ph.set_actor_location(V(520.0, -4876.0, 741.8), False, False); ph.set_actor_rotation(R(yaw=118), False)
smc(ph).set_mobility(unreal.ComponentMobility.MOVABLE)
tags(ph, 'DvorWakePhone', 'NoKnock')

# ------------------------------------------------------------------ sounds of the flat (the game reads these points)
def snd(label, loc, name, vol, inner, fall, extra=()):
    point(label, loc, ('S37Snd', 'Snd=' + name, 'Vol=%.2f' % vol, 'Inner=%d' % inner, 'Fall=%d' % fall) + tuple(extra), folder='Stage37/Sounds')
snd('S37_Snd_TvWall', (396, -4770, 800), 'S37_TvWall', 0.55, 160, 900, ('Lpf=0',))
snd('S37_Snd_Clock', (528, -4893, 752), 'S37_ClockTick', 0.30, 60, 380)
snd('S37_Snd_Fridge', (842, -4862, 740), 'S37_FridgeHum', 0.35, 70, 420)
snd('S37_Snd_Tap', (1158, -4798, 792), 'S37_TapDrip', 0.40, 80, 520)

# ------------------------------------------------------------------ small joys (E on them: a line, a sound, a light)
def joy(label, kind):
    a = one(label)
    if not a: res['errors'].append('joy actor missing ' + label); return
    tags(a, 'DvorJoy', 'Joy=' + kind, 'NoKnock')
joy('TV_OnDresser', 'tv'); joy('S13_Kitchen_Radio', 'radio'); joy('K_Kettle', 'kettle'); joy('F8_RoomRadiator', 'radiator')
joy('K8_Radiator01', 'radiator'); joy('S16K_Mesh_Keyboard', 'computer'); joy('S16K_Mesh_LCD', 'computer'); joy('K8_Pan01', 'pelmeni'); joy('S16K_Mesh_CDs', 'cassette')

res['saved'] = save_levels()
print('S37_FLAT', res)
result = res
