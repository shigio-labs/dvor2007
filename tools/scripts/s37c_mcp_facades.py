# Stage 37c (editor, through MCP): new fronts for the pharmacy and for «Сиксеновочка».
#   textures and materials (own, generated), the two front models, the old flat pieces and posters removed, lamps moved
#   under the new canopies. Idempotent: own actors are S37C_* / S37COwned in L_Courtyard.
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib
importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
TEX = 'D:/dvor2007_work/gen/s37c_facade/tex'
SRC = 'D:/dvor2007_work/gen/s37c_facade'
res = {'notes': [], 'removed': []}
def note(*a): res['notes'].append(' '.join(str(x) for x in a))

T = {}
for n in ('Plaster', 'Granite', 'Panel'):
    T[n] = tex_import('%s/T_S37C_%s.png' % (TEX, n), BASE + '/Tex'); T[n + '_N'] = tex_import('%s/T_S37C_%s_N.png' % (TEX, n), BASE + '/Tex', normal=True)
T['Blinds'] = tex_import(TEX + '/T_S37C_Blinds.png', BASE + '/Tex')
T['Atlas'] = tex_import(TEX + '/T_S37C_SignAtlas.png', BASE + '/Tex')

def wa_mat(name, key, tu, tv, face, tint=(1, 1, 1)):
    """Tiles by world position on a wall that looks at +X ('PX'), +Y ('PY') or -Y ('NY'); the normal map is turned into world space by hand."""
    U, Nn = {'PX': ((0, 1, 0), (1, 0, 0)), 'PY': ((-1, 0, 0), (0, 1, 0)), 'NY': ((1, 0, 0), (0, -1, 0))}[face]
    Bv = (0, 0, -1)
    m = fresh(name)
    m.set_editor_property('tangent_space_normal', False)
    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1900, 0)
    du = expr(m, unreal.MaterialExpressionDotProduct, -1650, -80); link(wp, '', du, 'A'); link(const3(m, [c / float(tu) for c in U], -1900, -220), '', du, 'B')
    dv = expr(m, unreal.MaterialExpressionDotProduct, -1650, 120); link(wp, '', dv, 'A'); link(const3(m, [c / float(tv) for c in Bv], -1900, 220), '', dv, 'B')
    uv = expr(m, unreal.MaterialExpressionAppendVector, -1450, 0); link(du, '', uv, 'A'); link(dv, '', uv, 'B')
    ts = sample(m, T[key], -1150, -150); link(uv, '', ts, 'UVs')
    tn = expr(m, unreal.MaterialExpressionVectorParameter, -1150, -420, parameter_name='Tint', default_value=unreal.LinearColor(tint[0], tint[1], tint[2], 1))
    mul = expr(m, unreal.MaterialExpressionMultiply, -850, -250); link(ts, 'RGB', mul, 'A'); link(tn, '', mul, 'B')
    to_prop(mul, '', MP.MP_BASE_COLOR); to_prop(ts, 'A', MP.MP_ROUGHNESS)
    ns = sample(m, T[key + '_N'], -1150, 250, True); link(uv, '', ns, 'UVs')
    parts = []
    for i, (ch, vec) in enumerate((('R', U), ('G', Bv), ('B', Nn))):
        cm = expr(m, unreal.MaterialExpressionComponentMask, -850, 200 + i * 130, r=(ch == 'R'), g=(ch == 'G'), b=(ch == 'B'), a=False); link(ns, 'RGB', cm, '')
        mm = expr(m, unreal.MaterialExpressionMultiply, -650, 200 + i * 130); link(cm, '', mm, 'A'); link(const3(m, vec, -850, 620 + i * 110), '', mm, 'B')
        parts.append(mm)
    a1 = expr(m, unreal.MaterialExpressionAdd, -450, 260); link(parts[0], '', a1, 'A'); link(parts[1], '', a1, 'B')
    a2 = expr(m, unreal.MaterialExpressionAdd, -300, 320); link(a1, '', a2, 'A'); link(parts[2], '', a2, 'B')
    nz = expr(m, unreal.MaterialExpressionNormalize, -160, 320); link(a2, '', nz, 'VectorInput')
    to_prop(nz, '', MP.MP_NORMAL)
    return finish(m)

M = {}
M['plaster'] = wa_mat('M_S37C_Plaster_PX', 'Plaster', 300, 300, 'PX')
M['plaster_ny'] = wa_mat('M_S37C_Plaster_NY', 'Plaster', 300, 300, 'NY')
M['granite'] = wa_mat('M_S37C_Granite_PX', 'Granite', 120, 120, 'PX')
M['granite_ny'] = wa_mat('M_S37C_Granite_NY', 'Granite', 120, 120, 'NY')
M['panel'] = wa_mat('M_S37C_Panel_PX', 'Panel', 240, 120, 'PX')
M['trim_white'] = flat_mat('M_S37C_TrimWhite', (0.58, 0.58, 0.56), 0.45)
M['trim_dark'] = flat_mat('M_S37C_TrimDark', (0.03, 0.033, 0.037), 0.4)
M['steel'] = flat_mat('M_S37C_Steel', (0.42, 0.43, 0.45), 0.34, metal=0.85)
M['green'] = flat_mat('M_S37C_PharmGreen', (0.018, 0.15, 0.065), 0.38)
M['red'] = flat_mat('M_S37C_ShopRed', (0.26, 0.022, 0.03), 0.4)
M['concrete'] = flat_mat('M_S37C_Concrete', (0.22, 0.22, 0.21), 0.9)
M['rubber'] = flat_mat('M_S37C_Rubber', (0.014, 0.014, 0.015), 0.85)
M['lamp'] = flat_mat('M_S37C_LampLit', (0.9, 0.85, 0.7), 0.5, emissive=(26.0, 21.0, 13.0))

def atlas_mat(name, glow_default, lit):
    m = fresh(name)
    ts = sample(m, T['Atlas'], -800, 0)
    to_prop(ts, 'RGB', MP.MP_BASE_COLOR)
    g = expr(m, unreal.MaterialExpressionScalarParameter, -800, 260, parameter_name='Glow', default_value=glow_default)
    mul = expr(m, unreal.MaterialExpressionMultiply, -500, 150); link(ts, 'RGB', mul, 'A'); link(g, '', mul, 'B')
    to_prop(mul, '', MP.MP_EMISSIVE_COLOR)
    to_prop(const(m, 0.35 if lit else 0.55, -800, 420), '', MP.MP_ROUGHNESS)
    return finish(m)
M['sign'] = atlas_mat('M_S37C_Sign', 0.10, False)
M['sign_lit'] = atlas_mat('M_S37C_SignLit', 2.6, True)
m = fresh('M_S37C_Blinds')
ts = sample(m, T['Blinds'], -800, 0); to_prop(ts, 'RGB', MP.MP_BASE_COLOR); to_prop(ts, 'A', MP.MP_ROUGHNESS)
g = expr(m, unreal.MaterialExpressionScalarParameter, -800, 260, parameter_name='Glow', default_value=0.22)
warm = expr(m, unreal.MaterialExpressionMultiply, -620, 160); link(ts, 'RGB', warm, 'A'); link(const3(m, (1.0, 0.78, 0.5), -800, 400), '', warm, 'B')
mul = expr(m, unreal.MaterialExpressionMultiply, -450, 200); link(warm, '', mul, 'A'); link(g, '', mul, 'B'); to_prop(mul, '', MP.MP_EMISSIVE_COLOR)
M['blinds'] = finish(m)
ar = unreal.AssetRegistryHelpers.get_asset_registry()
def find_asset(name):
    for ad in ar.get_assets_by_path('/Game/Dvor2007', True):
        if str(ad.asset_name) == name: return ad.get_asset()
    return None
M['glass_dark'] = find_asset('MI_Glass_ShopWindow') or find_asset('M_PharmacyDarkGlass')
res['glass'] = M['glass_dark'].get_path_name() if M['glass_dark'] else None

res['imported'] = fbx_static(SRC + '/SM_S37C_PharmacyFront.fbx', BASE + '/Mesh', combine=True) + fbx_static(SRC + '/SM_S37C_ShopFront.fbx', BASE + '/Mesh', combine=True)
meshes = {}
for n in ('SM_S37C_PharmacyFront', 'SM_S37C_ShopFront'):
    sm = EA.load_asset(BASE + '/Mesh/' + n)
    if not isinstance(sm, unreal.StaticMesh): note('mesh missing', n); continue
    slots = []
    for i, slot in enumerate(sm.static_materials):
        nm = str(slot.material_slot_name); slots.append(nm)
        if nm in M and M[nm]: sm.set_material(i, M[nm])
        else: note('no material for slot', n, nm)
    EA.save_loaded_asset(sm, False)
    b = sm.get_bounding_box()
    meshes[n] = sm
    res[n] = {'slots': slots, 'box': [round(v, 1) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]}

# ------------------------------------------------------------------ the level
set_level('L_Courtyard')
for a in owned('L_Courtyard', 'S37C_Pharmacy') + owned('L_Courtyard', 'S37C_Shop'):
    if a.get_actor_label() != 'S37C_ShopApron': EAS.destroy_actor(a)      # the paving slab belongs to s37c_mcp_fix_e.py
reindex()
keep = ('S25_PharmacyBody', 'S25_PharmacyRoof', 'S25_PharmacyPractical')
for a in actors('L_Courtyard'):
    lb = a.get_actor_label()
    if (lb.startswith('S25_Pharmacy') or lb.startswith('S29_Pharmacy')) and lb not in keep and not lb.startswith('S29_PharmacyPlanter') and not lb.startswith('S29_PharmacyWasteBin'):
        res['removed'].append(lb); EAS.destroy_actor(a)
shop_old = ['Shop_SignBox', 'S25_ShopSignFace', 'Sign_Shesterochka', 'Poster_HlebMoloko', 'Poster_Akciya', 'Sign_Schedule', 'S25_ShopName', 'S25_ShopMotto',
            'S25_ShopWindowV-237', 'S25_ShopWindowV0', 'S25_ShopWindowV237', 'S25_ShopWindowH93', 'S25_ShopWindowH297',
            'Shop_DoorFrame0', 'Shop_DoorGlass0', 'Shop_DoorFrame1', 'Shop_DoorGlass1', 'Shop_DoorInterior', 'Shop_VitrineFrame', 'Shop_VitrineInterior',
            'Shop_Kiosk_Machine']
for a in actors('L_Courtyard'):
    lb = a.get_actor_label()
    if lb in shop_old or lb.startswith('S25_ShopDoorV') or lb.startswith('S25_ShopDoorH'):
        res['removed'].append(lb); EAS.destroy_actor(a)
reindex()
if 'SM_S37C_PharmacyFront' in meshes: put_mesh('S37C_PharmacyFront', meshes['SM_S37C_PharmacyFront'], (-4960.0, -3900.0, 0.0), shadow=True)
if 'SM_S37C_ShopFront' in meshes: put_mesh('S37C_ShopFront', meshes['SM_S37C_ShopFront'], (-4940.0, -2500.0, 0.0), shadow=True)
# the wooden cube by the wall becomes a small stack of bottle crates
crates = one('Shop_Crates')
crate_mesh = find_asset('plastic_crate_01_1k')
if crates and crate_mesh:
    res['removed'].append('Shop_Crates'); EAS.destroy_actor(crates); reindex()
if crate_mesh:
    for i, (x, y, z, yaw) in enumerate(((-4872.0, -1688.0, 14.0, 4.0), (-4868.0, -1736.0, 14.0, -7.0), (-4870.0, -1690.0, 40.5, 12.0))):
        put_mesh('S37C_ShopCrate%d' % i, crate_mesh, (x, y, z), rot=(0, yaw, 0), collide=True)
# lamps under the canopies
for lb, loc in (('S25_PharmacyPractical', (-4894.0, -4050.0, 252.0)), ('LGT_Shop_Entrance', (-4822.0, -2650.0, 256.0))):
    a = one(lb)
    if a: a.set_actor_location(V(*loc), False, False)
    else: note('no light', lb)
res['errors'] = LOG['errors']
json.dump(res, open(r'D:\dvor2007_work\auto\s37c_facades.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: v for k, v in res.items() if k != 'removed'}; result['removed_n'] = len(res['removed'])
print('S37C_FACADES', json.dumps(result, ensure_ascii=False)[:2600])
