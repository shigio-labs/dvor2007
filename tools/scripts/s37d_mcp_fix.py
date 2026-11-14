# Stage 37d (editor, through MCP): the author's third batch of notes, the level part.
#   - the shop and pharmacy fronts re-imported: the wall sheets no longer have a face across the open doorway;
#   - the two street lamp posts were stretched 3.7 times sideways (75 cm wide instead of 20): natural thickness;
#   - a list of other props of the yard and the flat that are stretched the same way (report only).
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib
importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
res = {'notes': []}
SRC = 'D:/dvor2007_work/gen/s37c_facade'
SLOT = {'plaster': 'M_S37C_Plaster_PX', 'plaster_ny': 'M_S37C_Plaster_NY', 'granite': 'M_S37C_Granite_PX', 'granite_ny': 'M_S37C_Granite_NY', 'panel': 'M_S37C_Panel_PX',
        'trim_white': 'M_S37C_TrimWhite', 'trim_dark': 'M_S37C_TrimDark', 'steel': 'M_S37C_Steel', 'green': 'M_S37C_PharmGreen', 'red': 'M_S37C_ShopRed',
        'concrete': 'M_S37C_Concrete', 'rubber': 'M_S37C_Rubber', 'lamp': 'M_S37C_LampLit', 'sign': 'M_S37C_Sign', 'sign_lit': 'M_S37C_SignLit', 'blinds': 'M_S37C_Blinds'}
glass = EA.load_asset('/Game/Dvor2007/Materials/Instances/MI_Glass_ShopWindow')
res['imported'] = fbx_static(SRC + '/SM_S37C_PharmacyFront.fbx', BASE + '/Mesh', combine=True) + fbx_static(SRC + '/SM_S37C_ShopFront.fbx', BASE + '/Mesh', combine=True)
for n in ('SM_S37C_PharmacyFront', 'SM_S37C_ShopFront'):
    sm = EA.load_asset(BASE + '/Mesh/' + n)
    for i, slot in enumerate(sm.static_materials):
        nm = str(slot.material_slot_name)
        m = glass if nm == 'glass_dark' else (EA.load_asset(BASE + '/' + SLOT[nm]) if nm in SLOT else None)
        if m: sm.set_material(i, m)
        else: res['notes'].append('no material for %s/%s' % (n, nm))
    EA.save_loaded_asset(sm, False)
    res[n] = {'tris': sm.get_num_triangles(0), 'slots': len(sm.static_materials)}
# the lamp posts
posts = {}
for lb in ('S25_StreetFixture0', 'S25_StreetFixture1'):
    a = one(lb)
    if not a: res['notes'].append('missing ' + lb); continue
    s = a.get_actor_scale3d(); lo0, hi0 = bounds(a)
    a.set_actor_scale3d(V(1.0, 1.0, s.z))
    lo, hi = bounds(a)
    posts[lb] = {'was': [round(s.x, 2), round(s.y, 2), round(s.z, 2)], 'width_was': round(hi0[0] - lo0[0]), 'width_now': round(hi[0] - lo[0]), 'bottom': [round(lo0[2], 1), round(lo[2], 1)]}
res['posts'] = posts
# other props stretched sideways (not the engine's basic shapes, which are sized by scale on purpose)
BASIC = ('Cube', 'Cylinder', 'Plane', 'Sphere', 'Cone', 'SM_SolidCubeNanite')
odd = []
for a in actors():
    if not isinstance(a, unreal.StaticMeshActor) or a.get_editor_property('hidden'): continue
    c = smc(a); m = c.get_editor_property('static_mesh') if c else None
    if not m or m.get_name() in BASIC or m.get_name().startswith('SM_S37') : continue
    s = a.get_actor_scale3d()
    v = sorted([abs(s.x), abs(s.y), abs(s.z)])
    if v[0] <= 0: continue
    if v[2] / v[0] > 1.6:
        l = a.get_actor_location()
        odd.append({'label': a.get_actor_label(), 'lvl': lvl_of(a), 'mesh': m.get_name(), 'scale': [round(s.x, 2), round(s.y, 2), round(s.z, 2)], 'loc': [round(l.x), round(l.y), round(l.z)]})
res['stretched_props'] = odd
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.save_all_dirty_levels(); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(r'D:\dvor2007_work\auto\s37d_fix.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: v for k, v in res.items() if k != 'stretched_props'}; result['stretched_n'] = len(odd)
print('S37D_FIX', json.dumps(result, ensure_ascii=False)[:1800])
