# Stage 37c (editor, through MCP): the author's second batch of notes, the part that needs no new art.
#   flat:    the mouse to the right of the keyboard with its wire led behind the monitor to the system unit; the banknote,
#            the cigarettes, the iron stop hanging in the air; the plant leaves the window sill (its leaves went through the
#            curtain); the television gets a picture sheet (shown by the game when it is on);
#   balcony: the sledge stands in the corner on the floor (it was sunk into the slab and read as a chair on the stool),
#            the skis stand on the floor, the crate makes room;
#   yard:    the kiosk goes; the road and the pavements get the same 2.5 m tiling as the yard (they were smeared);
#   year:    posters re-imported without the year, a calendar without the year, scribbles with the year swapped.
# Idempotent: targets are absolute, own actors are labelled S37C_* and tagged S37COwned.
import json, math, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib
importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *

TEX = 'D:/dvor2007_work/gen/s37c_tex'
PROPS = 'D:/dvor2007_work/gen/s37c_props'
res = {'notes': []}
def note(*a): res['notes'].append(' '.join(str(x) for x in a))

# ------------------------------------------------------------------ assets
T_pad = tex_import(TEX + '/T_S37C_MousePad.png', BASE + '/Tex')
T_cal = tex_import(TEX + '/T_S37C_Calendar.png', BASE + '/Tex')
for n in ('poster_11_game6', 'poster_14_rap3', 'poster_15_band4'):
    if not tex_import('%s/%s.png' % (TEX, n), '/Game/Dvor2007/Decals/Posters', n): note('poster not imported', n)
res['meshes'] = fbx_static(PROPS + '/SM_S37C_TvScreen.fbx', BASE + '/Mesh') + fbx_static(PROPS + '/SM_S37C_MousePad.fbx', BASE + '/Mesh')
M_pad = tex_mat('M_S37C_MousePad', T_pad, rough=0.93)
M_wire = flat_mat('M_S37C_WireBlack', (0.018, 0.018, 0.02), 0.5)

# the television picture: unlit, the corners rounded like a tube, darker towards the rim
m = fresh('M_S37C_TvScreen')
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
m.set_editor_property('opacity_mask_clip_value', 0.08)
uv = expr(m, unreal.MaterialExpressionTextureCoordinate, -1700, 300)
half = expr(m, unreal.MaterialExpressionConstant2Vector, -1700, 450, r=0.5, g=0.5)
sub = expr(m, unreal.MaterialExpressionSubtract, -1500, 300); link(uv, '', sub, 'A'); link(half, '', sub, 'B')
ab = expr(m, unreal.MaterialExpressionAbs, -1350, 300); link(sub, '', ab, '')
two = expr(m, unreal.MaterialExpressionMultiply, -1200, 300); link(ab, '', two, 'A'); link(const(m, 2.0, -1350, 450), '', two, 'B')
pw = expr(m, unreal.MaterialExpressionPower, -1050, 300); link(two, '', pw, 'Base'); link(const(m, 8.0, -1200, 450), '', pw, 'Exp')
mr = expr(m, unreal.MaterialExpressionComponentMask, -900, 250, r=True, g=False, b=False, a=False); link(pw, '', mr, '')
mg = expr(m, unreal.MaterialExpressionComponentMask, -900, 400, r=False, g=True, b=False, a=False); link(pw, '', mg, '')
ssum = expr(m, unreal.MaterialExpressionAdd, -750, 300); link(mr, '', ssum, 'A'); link(mg, '', ssum, 'B')
inv = expr(m, unreal.MaterialExpressionOneMinus, -600, 420); link(ssum, '', inv, '')
to_prop(inv, '', MP.MP_OPACITY_MASK)
dim = expr(m, unreal.MaterialExpressionMultiply, -600, 250); link(ssum, '', dim, 'A'); link(const(m, 0.5, -750, 150), '', dim, 'B')
vig = expr(m, unreal.MaterialExpressionOneMinus, -450, 250); link(dim, '', vig, '')
sat = expr(m, unreal.MaterialExpressionSaturate, -320, 250); link(vig, '', sat, '')
tp = sample(m, T_pad, -900, -100, param='Tex')
boost = expr(m, unreal.MaterialExpressionScalarParameter, -900, 120, parameter_name='Boost', default_value=9.0)
mul1 = expr(m, unreal.MaterialExpressionMultiply, -550, -50); link(tp, 'RGB', mul1, 'A'); link(boost, '', mul1, 'B')
mul2 = expr(m, unreal.MaterialExpressionMultiply, -200, 0); link(mul1, '', mul2, 'A'); link(sat, '', mul2, 'B')
to_prop(mul2, '', MP.MP_EMISSIVE_COLOR)
M_tv = finish(m)

SM_tv = EA.load_asset(BASE + '/Mesh/SM_S37C_TvScreen'); SM_pad = EA.load_asset(BASE + '/Mesh/SM_S37C_MousePad')
if SM_tv: set_slots(SM_tv, {'*': M_tv})
if SM_pad: set_slots(SM_pad, {'*': M_pad})

# the calendar without the year: the same parent and settings as the old instance, the new picture
old_cal = EA.load_asset('/Game/Dvor2007/Materials/Instances/MI_Sign_Calendar_2007_Oct')
M_cal = None
if old_cal and T_cal:
    if not EA.does_asset_exist(BASE + '/MI_S37C_Calendar'): EA.duplicate_asset('/Game/Dvor2007/Materials/Instances/MI_Sign_Calendar_2007_Oct', BASE + '/MI_S37C_Calendar')
    M_cal = EA.load_asset(BASE + '/MI_S37C_Calendar')
    names = [str(n) for n in MEL.get_texture_parameter_names(M_cal)]
    done = False
    for n in names:
        cur = MEL.get_material_instance_texture_parameter_value(M_cal, n)
        if cur and ('Calendar' in cur.get_name() or len(names) == 1):
            MEL.set_material_instance_texture_parameter_value(M_cal, n, T_cal); done = True
    if not done and names:
        MEL.set_material_instance_texture_parameter_value(M_cal, names[0], T_cal)
    MEL.update_material_instance(M_cal); EA.save_loaded_asset(M_cal, False)
    res['calendar_params'] = names

# ------------------------------------------------------------------ the flat
set_level('L_Flat')
wipe('L_Flat', 'S37C_')
DESK = 756.0

def place(label, loc=None, rot=None, scale=None):
    a = one(label)
    if not a: note('missing', label); return None
    if loc is not None: a.set_actor_location(V(*loc), False, False)
    if rot is not None: a.set_actor_rotation(R(*rot), False)
    if scale is not None: a.set_actor_scale3d(V(*scale))
    return a

# -- the mouse
pad_old = one('S16K_Mesh_MousePad')
if pad_old: hide(pad_old)
mouse = one('S16K_Mesh_Mouse')
front = (math.sin(math.radians(8.0)), math.cos(math.radians(8.0)))      # where the mouse looks: to the monitor, a little to the keyboard
stub_local = None
if mouse:
    c = smc(mouse); sm = c.get_editor_property('static_mesh')
    pts = []
    try:
        d = sm.get_static_mesh_description(0)
        n = d.get_vertex_count()
        for i in range(n):
            vid = unreal.VertexID(i)
            if d.is_vertex_valid(vid):
                p = d.get_vertex_position(vid); pts.append((p.x, p.y, p.z))
    except Exception as ex:
        note('mesh description failed', repr(ex)[:160])
    bb = sm.get_bounding_box()
    res['mouse_box'] = [round(v, 2) for v in (bb.min.x, bb.min.y, bb.min.z, bb.max.x, bb.max.y, bb.max.z)]
    long_y = (bb.max.y - bb.min.y) >= (bb.max.x - bb.min.x)
    sign = 1.0
    if pts:
        ax = 1 if long_y else 0; ox = 0 if long_y else 1
        lo_a = min(p[ax] for p in pts); hi_a = max(p[ax] for p in pts); L = hi_a - lo_a
        def width(sel):
            q = [p[ox] for p in pts if sel(p[ax])]
            return (max(q) - min(q)) if q else 99.0
        w_hi = width(lambda t: t > hi_a - 0.12 * L); w_lo = width(lambda t: t < lo_a + 0.12 * L)
        sign = 1.0 if w_hi < w_lo else -1.0
        tipsel = [p for p in pts if (p[ax] > hi_a - 0.03 * L if sign > 0 else p[ax] < lo_a + 0.03 * L)]
        tip = [sum(p[k] for p in tipsel) / len(tipsel) for k in range(3)]
        stub_local = tip
        res['mouse_stub'] = {'verts': len(pts), 'w_hi': round(w_hi, 2), 'w_lo': round(w_lo, 2), 'sign': sign, 'tip': [round(v, 2) for v in tip]}
    # the local axis (sign * long axis) must look along front: yaw of local +X is th, local +Y is th + 90
    want = math.degrees(math.atan2(front[1], front[0]))          # world yaw of the front direction
    yaw = want - (90.0 if long_y else 0.0) - (0.0 if sign > 0 else 180.0)
    S = 1.2
    mouse.set_actor_scale3d(V(S, S, S)); mouse.set_actor_rotation(R(0, yaw, 0), False)
    mouse.set_actor_location(V(668.0, -4568.5, DESK + 0.32), False, False)
    mouse.set_actor_hidden_in_game(False); mouse.set_is_temporarily_hidden_in_editor(False)
    try: mouse.set_editor_property('hidden', False)
    except Exception: pass
    smc(mouse).set_visibility(True)
    lo, hi = bounds(mouse)
    move_by(mouse, dz=DESK + 0.31 - lo[2])
    t = mouse.get_actor_transform()
    if stub_local:
        w = t.transform_location(V(*stub_local)); tipw = (w.x, w.y, w.z)
    else:
        lo, hi = bounds(mouse); tipw = (668.0 + front[0] * 7.0, hi[1], lo[2] + 1.0)
    res['mouse'] = {'yaw': round(yaw, 1), 'tip_world': [round(v, 2) for v in tipw], 'bounds': [[round(v, 1) for v in bounds(mouse)[0]], [round(v, 1) for v in bounds(mouse)[1]]]}
    put_mesh('S37C_MousePad', SM_pad, (667.6, -4567.4, DESK + 0.01), rot=(0, -4, 0), mat=M_pad, shadow=False)
    # the wire: out of the mouse, between the ashtray and the open drive, past the books, over the back edge, down to the system unit
    z = DESK + 0.27
    s0 = (tipw[0] - front[0] * 0.8, tipw[1] - front[1] * 0.8, tipw[2])
    s1 = (tipw[0] + front[0] * 3.2, tipw[1] + front[1] * 3.2, z + 0.25)
    top = [s0, s1, (668.3, -4547.0, z), (671.6, -4534.5, z), (673.3, -4521.5, z), (672.8, -4510.0, z), (672.4, -4505.6, z)]
    drop = [(672.4, -4505.6, z), (672.25, -4503.4, DESK - 1.2), (672.1, -4502.6, DESK - 6.0), (671.8, -4502.4, 730.0), (671.0, -4502.5, 700.0), (669.5, -4503.0, 684.0),
            (664.0, -4504.5, 680.5), (648.0, -4508.0, 680.4), (630.0, -4516.0, 680.4), (620.0, -4523.5, 681.0), (616.0, -4526.6, 686.0), (615.0, -4527.3, 694.0)]
    n1 = cable('S37C_MouseWire', catmull(top, 2.2), 0.24, M_wire)
    n2 = cable('S37C_MouseWireDown', catmull(drop, 7.0), 0.24, M_wire)
    res['wire'] = [n1, n2]

# -- what stood where the pad lies now
place('S16K_Mesh_Mug', loc=(748.0, -4547.0, DESK))
place('S22_DeskMagazine', loc=(680.7, -4535.1, 756.2))
place('S16K_Mesh_Jewels', loc=(687.0, -4519.0, DESK))
a = place('INT_Money', loc=(606.0, -4541.0, DESK + 0.23), rot=(0, -15, 0))
a = one('INT_Cigarettes')
if a: rest_on(a, DESK, 0.02)

# -- the window sill: the plant moves to the sideboard, the jug gets smaller and stands behind the curtain
for lb in ('Plant_Sill', 'Plant_Sill_part01', 'Plant_Sill_part02'):
    place(lb, loc=(762.0, -4728.0, 764.0))
jug = one('Jug_Sill')
if jug:
    if unreal.Name('S37CScaled') not in list(jug.tags):
        s = jug.get_actor_scale3d(); jug.set_actor_scale3d(V(s.x * 0.8, s.y * 0.8, s.z * 0.8)); tags(jug, 'S37CScaled')
    lo, hi = bounds(jug)
    move_by(jug, dy=-4502.8 - hi[1])
    rest_on(jug, 765.0, 0.02)
iron = one('F8_Hall_SmoothingIron')
if iron: rest_on(iron, 680.0, 0.02)

# -- the television picture (hidden until the set is switched on)
tv = put_mesh('S37C_TvScreen', SM_tv, (750.9, -4770.15, 789.7), rot=(0, 180, 0), mat=M_tv, shadow=False, tagl=('DvorTvScreen',))
tv.set_actor_hidden_in_game(True)
smc(tv).set_mobility(unreal.ComponentMobility.MOVABLE)

# -- the calendar
cal = one('Calendar_2007') or one('Calendar_Wall')
if cal and M_cal:
    smc(cal).set_material(0, M_cal); cal.set_actor_label('Calendar_Wall')

# -- the balcony
FLOOR_B = 677.0
place('S37_Balcony_Crate', loc=(664.0, -4417.0, 677.0))
for lb, xy in (('S37_Balcony_Empty0', (656, -4422)), ('S37_Balcony_Empty1', (670, -4423)), ('S37_Balcony_Empty2', (658, -4410)), ('S37_Balcony_Empty3', (672, -4411)), ('S37_Balcony_Empty4', (664, -4417))):
    place(lb, loc=(xy[0], xy[1], 680.0))
sl = one('S37_Balcony_Sledge')
if sl:
    sl.set_actor_rotation(R(0, 0, 96), False)
    lo, hi = bounds(sl)
    move_by(sl, dx=663.5 - (lo[0] + hi[0]) / 2, dy=-4482.4 - lo[1], dz=FLOOR_B + 0.2 - lo[2])
    up = sl.get_actor_transform().transform_direction(V(0, 1, 0))
    res['sledge'] = {'bounds': [[round(v, 1) for v in bounds(sl)[0]], [round(v, 1) for v in bounds(sl)[1]]], 'long_axis_world': [round(up.x, 2), round(up.y, 2), round(up.z, 2)]}
for lb in ('S37_Balcony_Ski0', 'S37_Balcony_Ski1'):
    a = one(lb)
    if not a: continue
    lo, hi = bounds(a)
    move_by(a, dx=max(0.0, 395.0 - lo[0]), dz=FLOOR_B + 0.2 - lo[2])
    res[lb] = [[round(v, 1) for v in bounds(a)[0]], [round(v, 1) for v in bounds(a)[1]]]

# ------------------------------------------------------------------ the yard
set_level('L_Courtyard')
gone = []
for lb in ('S30Y_Kiosk', 'S30Y_KioskSign', 'S30Y_KioskLight', 'S37_Snd_KioskRadio'):
    a = one(lb)
    if a: EAS.destroy_actor(a); gone.append(lb)
reindex()
res['kiosk_removed'] = gone

# the road, the lane, the pavements: one tile is 2.5 m, as on the yard
SRC_WET = '/Game/Dvor2007/Materials/Instances/MI_Surf_asphalt_wet_94x82'
SRC_OLD = '/Game/Dvor2007/Materials/Instances/MI_Surf_asphalt_old_33p5x133p5'
def ground_mi(label, src, tint=None):
    a = one(label)
    if not a: note('missing', label); return
    lo, hi = bounds(a)
    u, v = (hi[0] - lo[0]) / 250.0, (hi[1] - lo[1]) / 250.0
    name = 'MI_S37C_Ground_%s' % label
    path = BASE + '/' + name
    if not EA.does_asset_exist(path): EA.duplicate_asset(src, path)
    mi = EA.load_asset(path)
    MEL.set_material_instance_vector_parameter_value(mi, 'Tiling', unreal.LinearColor(u, v, 0, 0))
    if tint: MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(tint[0], tint[1], tint[2], 1))
    MEL.update_material_instance(mi); EA.save_loaded_asset(mi, False)
    smc(a).set_material(0, mi)
    res.setdefault('ground', {})[label] = [round(u, 2), round(v, 2)]
ground_mi('S25_Street', SRC_WET, (0.62, 0.62, 0.64))
ground_mi('S25_CourtWestLane', SRC_WET, (0.74, 0.74, 0.75))
for lb in ('S25_ShopWalk', 'S25_OppositeWalk', 'S25_ReturnWalk', 'S27_NorthWalk'):
    ground_mi(lb, SRC_OLD)

# other flat pieces whose tiles are stretched: report (and fix those that use the yard's surface material)
stretch = []
for a in actors('L_Courtyard'):
    if not isinstance(a, unreal.StaticMeshActor): continue
    c = smc(a)
    if not c or a.get_editor_property('hidden'): continue
    m0 = c.get_material(0)
    if not isinstance(m0, unreal.MaterialInstanceConstant): continue
    par = m0.get_editor_property('parent')
    if not par or par.get_name() != 'M_Dvor_Surface': continue
    lo, hi = bounds(a)
    ex, ey, ez = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
    if ez > 30 or min(ex, ey) < 100: continue
    r = a.get_actor_rotation()
    if abs(r.pitch) > 1 or abs(r.roll) > 1 or abs((r.yaw + 45) % 90 - 45) > 1: continue
    t = MEL.get_material_instance_vector_parameter_value(m0, 'Tiling')
    if t.r <= 0 or t.g <= 0: continue
    swap = abs((r.yaw + 360) % 180 - 90) < 1
    tu, tv_ = (ex / t.r, ey / t.g) if not swap else (ey / t.r, ex / t.g)
    if max(tu, tv_) / max(min(tu, tv_), 1e-3) > 1.6 or tu < 100 or tu > 700:
        stretch.append({'label': a.get_actor_label(), 'mat': m0.get_name(), 'size': [round(ex), round(ey)], 'tile_cm': [round(tu), round(tv_)]})
res['stretched_left'] = stretch

# scribbles with the year in the stairwell
swap = {'marker_dvor_2007': ('marker_spartak_chempion', 'marker_seryoga_loh', 'marker_ne_kurit'), 'scratch_dima_2007': ('scratch_tsoi_zhiv',),
        'SHUMNY': ('tag_cluster_01_KRAZ', 'tag_cluster_04_DYM'), 'ZHUK': ('tag_cluster_04_DYM', 'tag_cluster_03_VOROBEY')}
ar = unreal.AssetRegistryHelpers.get_asset_registry()
dec_mis = {str(ad.asset_name): str(ad.package_name) for ad in ar.get_assets_by_path('/Game/Dvor2007/Materials', True) if '_Dec_' in str(ad.asset_name) or 'Dec_' in str(ad.asset_name)}
changed = []
for a in actors():
    if not isinstance(a, unreal.DecalActor): continue
    dm = a.decal.get_decal_material()
    if not dm: continue
    nm = dm.get_name()
    for key, repl in swap.items():
        if key in nm:
            new = None
            for r_ in repl:
                cand = [p for n, p in dec_mis.items() if n.endswith(r_)]
                if cand: new = EA.load_asset(cand[0]); break
            if new: a.decal.set_decal_material(new); changed.append([a.get_actor_label(), nm, new.get_name()])
            else: EAS.destroy_actor(a); changed.append([a.get_actor_label(), nm, 'removed'])
            break
res['decals'] = changed
# anything else in the levels that still shows a year in the name of its material
left = []
import re
for a in actors():
    for c in a.get_components_by_class(unreal.MeshComponent):
        for i in range(c.get_num_materials()):
            mm = c.get_material(i)
            if mm and re.search(r'(19[5-9]\d|20[0-2]\d)', mm.get_name()): left.append([a.get_actor_label(), mm.get_name()])
res['year_named_materials_in_use'] = left[:40]
res['errors'] = LOG['errors']
json.dump(res, open(r'D:\dvor2007_work\auto\s37c_fix_a.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: (v if not isinstance(v, (list, dict)) or len(json.dumps(v, ensure_ascii=False)) < 300 else '...') for k, v in res.items()}
print('S37C_FIX_A', json.dumps(result, ensure_ascii=False)[:3000])
