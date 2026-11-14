# Stage 37b (editor, through MCP): the shop «Сиксеновочка» becomes a neighbourhood supermarket of 2007.
#   - textures and materials (own, generated): tiled floor, glazed tiles on the lower walls, painted plaster, suspended
#     ceiling, enamelled shelving with perforated backs; the goods atlas; a plain screen material for the hero's monitor;
#   - the old "box with a sticker" on the shelves becomes a block of real packs (same place, same shelf), the red strips on
#     the shelf edges become price rails with tags;
#   - new: two freezer chests, storage lockers, a payment terminal, a pallet of lemonade with a yellow price sign,
#     cold light inside the fridges, the hum of fridges and lamps (S37Snd points, Room=1).
# The hall, the till with Sasha, the counter and her things are not touched. Idempotent (labels S37B_*, tag S37BOwned).
import json, re, random
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/Environment/S37B'
TEX = 'D:/dvor2007_work/gen/s37b_shop/tex'
res = {'errors': [], 'materials': [], 'skinned': {}, 'swapped': {}, 'spawned': []}
random.seed(3772)

# ------------------------------------------------------------------ textures
def tex(name, normal=False):
    t = unreal.AssetImportTask()
    t.filename = '%s/%s.png' % (TEX, name); t.destination_path = BASE + '/Tex'; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(BASE + '/Tex/' + name)
    if not a:
        res['errors'].append('texture ' + name); return None
    if normal:
        a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        a.set_editor_property('srgb', False)
    else:
        a.set_editor_property('srgb', True)
    EA.save_loaded_asset(a, False)
    return a

T = {}
for n in ('Floor', 'WallTile', 'Paint', 'Ceiling', 'ShelfBack'):
    T[n] = tex('T_S37B_' + n); T[n + '_N'] = tex('T_S37B_' + n + '_N', True)
T['Atlas'] = tex('T_S37B_ShopAtlas')

# ------------------------------------------------------------------ materials
def fresh(name):
    path = BASE + '/' + name
    if EA.does_asset_exist(path):
        m = EA.load_asset(path)
        MEL.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    return m

def finish(m):
    MEL.recompile_material(m); EA.save_loaded_asset(m, False); res['materials'].append(m.get_name()); return m

def sample(m, texture, x, y, normal=False):
    ts = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, x, y)
    ts.set_editor_property('texture', texture)
    ts.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    return ts

def world_mat(name, key, size, plane, rough_mul=1.0):
    """A material that tiles by world position: plane 'xy' floors and ceilings, 'xz' walls that face along Y, 'yz' walls that face along X."""
    m = fresh(name)
    wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1500, 0)
    mask = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -1250, 0)
    mask.set_editor_property('r', 'x' in plane); mask.set_editor_property('g', 'y' in plane); mask.set_editor_property('b', 'z' in plane); mask.set_editor_property('a', False)
    MEL.connect_material_expressions(wp, '', mask, '')
    c2 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant2Vector, -1250, 220)
    c2.set_editor_property('r', float(size)); c2.set_editor_property('g', float(-size if 'z' in plane else size))
    div = MEL.create_material_expression(m, unreal.MaterialExpressionDivide, -1000, 0)
    MEL.connect_material_expressions(mask, '', div, 'A'); MEL.connect_material_expressions(c2, '', div, 'B')
    ts = sample(m, T[key], -700, -100); MEL.connect_material_expressions(div, '', ts, 'UVs')
    MEL.connect_material_property(ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
    if rough_mul != 1.0:
        k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -700, 150); k.set_editor_property('r', rough_mul)
        mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 100)
        MEL.connect_material_expressions(ts, 'A', mul, 'A'); MEL.connect_material_expressions(k, '', mul, 'B')
        MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        MEL.connect_material_property(ts, 'A', unreal.MaterialProperty.MP_ROUGHNESS)
    tn = sample(m, T[key + '_N'], -700, 300, True); MEL.connect_material_expressions(div, '', tn, 'UVs')
    MEL.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    return finish(m)

def flat_mat(name, colour, rough, metal=0.0):
    m = fresh(name)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 0)
    c.set_editor_property('constant', unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200); r.set_editor_property('r', rough)
    MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if metal > 0:
        k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 320); k.set_editor_property('r', metal)
        MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_METALLIC)
    return finish(m)

M = {}
M['Floor'] = world_mat('M_S37B_Floor', 'Floor', 120.0, 'xy')
M['Ceiling'] = world_mat('M_S37B_Ceiling', 'Ceiling', 60.0, 'xy')
M['WallTile_NY'] = world_mat('M_S37B_WallTile_NY', 'WallTile', 60.0, 'xz')
M['WallTile_NX'] = world_mat('M_S37B_WallTile_NX', 'WallTile', 60.0, 'yz')
M['Paint_NY'] = world_mat('M_S37B_Paint_NY', 'Paint', 260.0, 'xz')
M['Paint_NX'] = world_mat('M_S37B_Paint_NX', 'Paint', 260.0, 'yz')
M['ShelfBack'] = world_mat('M_S37B_ShelfBack', 'ShelfBack', 64.0, 'yz')
M['Enamel'] = flat_mat('M_S37B_Enamel', (0.80, 0.81, 0.82), 0.38)
M['FridgeWhite'] = flat_mat('M_S37B_FridgeWhite', (0.86, 0.88, 0.9), 0.28)
# the goods atlas
m = fresh('M_S37B_ShopAtlas')
ts = sample(m, T['Atlas'], -600, 0)
MEL.connect_material_property(ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 250); r.set_editor_property('r', 0.5)
MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
M['Atlas'] = finish(m)
# the hero's monitor: the canvas as it is, no tube glass over it
m = fresh('M_S37B_Screen')
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
tp = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
tp.set_editor_property('parameter_name', 'Tex'); tp.set_editor_property('texture', T['Atlas'])
b = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 250); b.set_editor_property('parameter_name', 'Boost'); b.set_editor_property('default_value', 1.0)
mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 0)
MEL.connect_material_expressions(tp, 'RGB', mul, 'A'); MEL.connect_material_expressions(b, '', mul, 'B')
MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
M['Screen'] = finish(m)

# ------------------------------------------------------------------ meshes
opt = unreal.FbxImportUI()
opt.import_mesh = True; opt.import_as_skeletal = False; opt.import_materials = False; opt.import_textures = False; opt.import_animations = False
opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
sm = opt.static_mesh_import_data
sm.combine_meshes = False; sm.auto_generate_collision = False; sm.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
sm.build_nanite = False
t = unreal.AssetImportTask()
t.filename = 'D:/dvor2007_work/gen/s37b_shop/S37B_Shop.fbx'; t.destination_path = BASE + '/Mesh'
t.automated = True; t.replace_existing = True; t.save = True; t.options = opt
AT.import_asset_tasks([t])
glass = None
for cand in ('/Game/Dvor2007/Materials/Instances/MI_Glass_FridgeGlass', '/Game/Dvor2007/Materials/Instances/MI_Glass_ShopDoorIn'):
    if EA.does_asset_exist(cand): glass = EA.load_asset(cand); break
if not glass:
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in ar.get_assets_by_path('/Game/Dvor2007', True):
        if str(a.asset_name) in ('MI_Glass_FridgeGlass', 'MI_Glass_ShopDoorIn'):
            glass = a.get_asset(); break
res['glass'] = glass.get_path_name() if glass else None
SM = {}
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for name in ('Sugar', 'Grechka', 'Makarony', 'Chips', 'Cookies', 'Tea', 'Choco', 'Juice', 'Kefir', 'PromoStack', 'Freezer', 'Lockers', 'Terminal', 'PromoSign0', 'PromoSign1', 'Rail620', 'Rail200'):
    a = EA.load_asset(BASE + '/Mesh/SM_S37B_' + name)
    if not isinstance(a, unreal.StaticMesh):
        res['errors'].append('mesh ' + name); continue
    for i, slot in enumerate(a.static_materials):
        a.set_material(i, glass if ('Glass' in str(slot.material_slot_name) and glass) else M['Atlas'])
    if name in ('PromoStack', 'Freezer', 'Lockers', 'Terminal') and sub.get_simple_collision_count(a) == 0:
        sub.add_simple_collisions(a, unreal.ScriptingCollisionShapeType.BOX)
    EA.save_loaded_asset(a, False)
    SM[name] = a

# ------------------------------------------------------------------ the hall as it stands: new skins
def lvl_actors():
    return [a for a in actors() if lvl_of(a) in ('L_ShopInterior', 'L_Courtyard') or True]

rules = [
    (r'^S26_Floor$', 'Floor'), (r'^S26_Ceiling$', 'Ceiling'),
    (r'^S26_(South|North)Paint$', 'Paint_NY'), (r'^S26_StockSouth$', 'Paint_NY'), (r'^S26_(South|North)Dado$', 'WallTile_NY'),
    (r'^S26_BackPaint$', 'Paint_NX'), (r'^S26_FrontPaint', 'Paint_NX'), (r'^S26_Stock(FrontA|FrontB|Header|FrontInfill|DoorJamb)$', 'Paint_NX'), (r'^S26_BackDado$', 'WallTile_NX'),
    (r'^S26_Gondola\d+Back$', 'ShelfBack'), (r'^S26_FridgeBack\d+$', 'ShelfBack'),
    (r'^S26_Gondola\d+(Base|Upright\d+|Board\d+)$', 'Enamel'), (r'^S26_BreadShelf(Base|Back|Upright\d+|Board\d+)$', 'Enamel'), (r'^S26_Impulse(Shelf|Board\d+)$', 'Enamel'),
    (r'^S26_Fridge(Top|Base)\d+$', 'FridgeWhite'), (r'^S26_FridgeSide\d+_', 'FridgeWhite'),
]
packs = {'Sugar': 'Sugar', 'Cookies': 'Cookies', 'Chips': 'Chips', 'Tea': 'Tea', 'Choco': 'Choco', 'Juice': 'Juice', 'Makarony': 'Makarony', 'Grechka': 'Grechka'}
shop = [a for a in actors() if a.get_actor_label().startswith('S26_')]
for a in shop:
    lb = a.get_actor_label()
    c = smc(a) if isinstance(a, unreal.StaticMeshActor) else None
    if not c: continue
    for pat, key in rules:
        if re.match(pat, lb):
            for i in range(c.get_num_materials()): c.set_material(i, M[key])
            res['skinned'][key] = res['skinned'].get(key, 0) + 1
            break
    else:
        mesh_now = c.get_editor_property('static_mesh')
        mesh_name = mesh_now.get_name() if mesh_now else ''
        if re.match(r'^S26_Gondola\d+Red\d+_', lb) or re.match(r'^S26_FridgeRed\d+_', lb):
            rail = 'Rail620' if 'Gondola' in lb else 'Rail200'
            if rail in SM and mesh_name != SM[rail].get_name():
                o, e = a.get_actor_bounds(False)
                c.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
                c.set_static_mesh(SM[rail]); a.set_actor_scale3d(V(1, 1, 1)); a.set_actor_rotation(R(), False); a.set_actor_location(o, False, False)
                c.set_material(0, M['Atlas'])
                c.set_editor_property('mobility', unreal.ComponentMobility.STATIC)
                res['swapped'][rail] = res['swapped'].get(rail, 0) + 1
        elif lb.startswith('S26_Pack') and c.get_num_materials() > 0 and c.get_material(0):
            mat = c.get_material(0).get_name()
            kind = next((v for k, v in packs.items() if mat.endswith('Groc_' + k)), None)
            if kind and kind in SM:
                o, e = a.get_actor_bounds(False)
                c.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
                c.set_static_mesh(SM[kind]); a.set_actor_scale3d(V(1, 1, 1))
                a.set_actor_rotation(R(0, random.choice((0.0, 180.0)) + random.uniform(-3, 3), 0), False)
                a.set_actor_location(V(o.x, o.y, o.z - e.z), False, False)
                c.set_material(0, M['Atlas'])
                c.set_editor_property('mobility', unreal.ComponentMobility.STATIC)
                res['swapped'][kind] = res['swapped'].get(kind, 0) + 1

# ------------------------------------------------------------------ new things
set_level('L_ShopInterior')
for a in actors():
    if unreal.Name('S37BOwned') in list(a.tags): EAS.destroy_actor(a)
FLOOR = 14.0
def put(label, key, x, y, yaw=0.0, z=FLOOR, tagl=()):
    a = EAS.spawn_actor_from_object(SM[key], V(x, y, z), R(0, yaw, 0))
    a.set_actor_label(label); a.set_folder_path('Stage37B')
    a.tags = [unreal.Name('S37BOwned'), unreal.Name('NoKnock')] + [unreal.Name(t) for t in tagl]
    res['spawned'].append(label)
    return a
if all(k in SM for k in ('Freezer', 'Lockers', 'Terminal', 'PromoStack', 'PromoSign0', 'PromoSign1')):
    put('S37B_Freezer_Stock', 'Freezer', -5470, -2152, 90)
    put('S37B_Freezer_Window', 'Freezer', -5004, -2250, 0)
    put('S37B_Lockers', 'Lockers', -4987, -2945, 0)
    put('S37B_Terminal', 'Terminal', -4986, -2858, 0)
    put('S37B_PromoStack', 'PromoStack', -5265, -2520, 0)
    put('S37B_PromoSign_Stack', 'PromoSign0', -5212, -2452, 0)
    put('S37B_PromoSign_Shelf', 'PromoSign1', -5330, -2362, 0)
# ---- the shelves were half empty: every free place gets a block of goods (rows of the same pack, as a shop sets them out)
occ = []
for a in actors():
    lb = a.get_actor_label()
    if lb.startswith(('S26_Pack', 'S26_Milk', 'S26_Beer', 'S26_Bread', 'S26_Apple', 'S26_Product_')):
        o, e = a.get_actor_bounds(False)
        occ.append((o.x, o.y, o.z, e.x, e.y, e.z))
def is_free(x, y, z):
    for ox, oy, oz, ex, ey, ez in occ:
        if abs(ox - x) < ex + 10 and abs(oy - y) < ey + 12 and (oz - ez) < z + 30 and (oz + ez) > z - 2: return False
    return True
packs_x = [a.get_actor_location().x for a in actors() if a.get_actor_label().startswith('S26_Pack')]
cols = []
for nominal in (-5670.0, -5630.0, -5420.0, -5380.0):
    near = [x for x in packs_x if abs(x - nominal) < 16]
    cols.append(sum(near) / len(near) if near else nominal)
kinds = ['Sugar', 'Grechka', 'Makarony', 'Chips', 'Cookies', 'Tea', 'Choco', 'Juice']
filled = 0
def fill_row(x, z, y0, y1, pick):
    """Blocks of goods in every gap of one shelf row that is wider than a block."""
    global filled
    taken = sorted((oy - ey, oy + ey) for (ox, oy, oz, ex, ey, ez) in occ if abs(ox - x) < ex + 10 and (oz - ez) < z + 30 and (oz + ez) > z - 2)
    cur = y0
    gaps = []
    for lo, hi in taken + [(y1, y1)]:
        if lo - cur > 25.0: gaps.append((cur, min(lo, y1)))
        cur = max(cur, hi)
    for lo, hi in gaps:
        n = int((hi - lo - 2.0) // 23.5)
        for i in range(n):
            y = lo + (hi - lo) * (i + 0.5) / n
            put('S37B_Fill_%03d' % filled, pick(y), x, y, random.choice((0.0, 180.0)) + random.uniform(-3, 3), z)
            filled += 1
if all(k in SM for k in kinds + ['Kefir']):
    for ci, x in enumerate(cols):
        for li, z in enumerate((58.2, 96.2, 134.2, 172.2)):
            fill_row(x, z, -3004.0, -2396.0, lambda y, ci=ci, li=li: kinds[(ci * 3 + li * 5 + int((y + 3010.0) // 98.0) * 7) % len(kinds)])
    # the fridges: kefir beside the milk, juice under the beer
    for y0, y1, kind, levels in ((-2948.0, -2752.0, 'Kefir', (62.2, 102.2, 142.2, 182.2)), (-2728.0, -2532.0, 'Kefir', (62.2, 102.2, 142.2, 182.2)), (-3168.0, -2972.0, 'Juice', (62.2, 102.2))):
        for z in levels:
            fill_row(-5872.0, z, y0, y1, lambda y, kind=kind: kind)
res['filled'] = filled
def spawn(cls, label, x, y, z, tagl=()):
    a = EAS.spawn_actor_from_class(cls, V(x, y, z), R())
    a.set_actor_label(label); a.set_folder_path('Stage37B')
    a.tags = [unreal.Name('S37BOwned')] + [unreal.Name(t) for t in tagl]
    res['spawned'].append(label)
    return a
# cold light inside the open fridges
for i, y in enumerate((-3070, -2850, -2630)):
    a = spawn(unreal.PointLight, 'S37B_FridgeLight%d' % i, -5868, y, 203)
    lc = a.get_component_by_class(unreal.PointLightComponent)
    lc.set_editor_property('mobility', unreal.ComponentMobility.STATIONARY)
    lc.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    lc.set_editor_property('intensity', 9.0)
    lc.set_editor_property('light_color', unreal.Color(r=206, g=230, b=255, a=255))
    lc.set_editor_property('attenuation_radius', 260.0)
    lc.set_editor_property('source_length', 180.0)
    lc.set_editor_property('cast_shadows', False)
# sounds of the room (ADvorYardLife voices; Room=1: never muffled as a yard sound)
for label, x, y, z, tagl in (
        ('S37B_Snd_Fridges', -5850, -2850, 120, ('S37Snd', 'Snd=S37_ShopFridge', 'Vol=0.5', 'Inner=220', 'Fall=1000', 'Room=1', 'Lpf=0')),
        ('S37B_Snd_Freezer', -5470, -2152, 60, ('S37Snd', 'Snd=S37_ShopFridge', 'Vol=0.32', 'Inner=90', 'Fall=520', 'Room=1', 'Lpf=0')),
        ('S37B_Snd_Freezer2', -5004, -2250, 60, ('S37Snd', 'Snd=S37_ShopFridge', 'Vol=0.28', 'Inner=90', 'Fall=480', 'Room=1', 'Lpf=0')),
        ('S37B_Snd_Lamp', -5750, -2300, 300, ('S37Snd', 'Snd=S37_LampBuzz', 'Vol=0.22', 'Inner=120', 'Fall=560', 'Room=1', 'Lpf=0'))):
    spawn(unreal.TargetPoint, label, x, y, z, tagl)
# the fluorescent light of a shop: colder
cold = 0
for a in actors():
    if re.match(r'^S26_Fluorescent\d+$', a.get_actor_label()):
        lc = a.get_component_by_class(unreal.RectLightComponent)
        if lc:
            lc.set_editor_property('use_temperature', True); lc.set_editor_property('temperature', 4700.0); cold += 1
res['cold_lights'] = cold
res['saved'] = save_levels()
json.dump(res, open(r'D:\dvor2007_work\auto\s37b_shop.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: (v if k != 'spawned' else len(v)) for k, v in res.items()}
print('S37B_SHOP', result)
