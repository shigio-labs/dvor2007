# Stage 37b (editor, through MCP, read-only): facts about the level needed for the new work, written to
# D:\dvor2007_work\auto\s37b_survey.json - the computer desk, the entrance door, the shop, the animals.
import json
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

def brief(a):
    o, e = a.get_actor_bounds(False)
    d = {'label': a.get_actor_label(), 'class': a.get_class().get_name(), 'level': lvl_of(a),
         'loc': [round(v, 1) for v in (a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z)],
         'rot': [round(v, 1) for v in (a.get_actor_rotation().pitch, a.get_actor_rotation().yaw, a.get_actor_rotation().roll)],
         'scale': [round(v, 3) for v in (a.get_actor_scale3d().x, a.get_actor_scale3d().y, a.get_actor_scale3d().z)],
         'min': [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)], 'max': [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)],
         'tags': [str(t) for t in a.tags]}
    comps = []
    for c in a.get_components_by_class(unreal.MeshComponent):
        m = None
        if isinstance(c, unreal.StaticMeshComponent) and c.get_editor_property('static_mesh'): m = c.get_editor_property('static_mesh').get_path_name()
        if isinstance(c, unreal.SkeletalMeshComponent) and c.get_skeletal_mesh_asset(): m = c.get_skeletal_mesh_asset().get_path_name()
        mats = [c.get_material(i).get_path_name().split('.')[-1] if c.get_material(i) else None for i in range(c.get_num_materials())]
        comps.append({'comp': c.get_name(), 'mesh': m, 'mats': mats, 'hidden': bool(c.get_editor_property('hidden_in_game')) or not c.get_editor_property('visible')})
    if comps: d['comps'] = comps
    if a.get_editor_property('hidden'): d['hidden'] = True
    return d

res = {}
allacts = EAS.get_all_level_actors()
res['levels'] = sorted(set(lvl_of(a) for a in allacts))
# 1. the computer: whatever shows the desktop material, the keyboard / mouse / chair / desk around it, the computer joy
desk = []
for a in allacts:
    lb = a.get_actor_label(); tg = [str(t) for t in a.tags]
    hit = any(k in lb.lower() for k in ('monitor', 'keyboard', 'mouse', 'desktop', 'computer', 'chair', 'desk', 'pc_', 'systemunit', 'crt', 'screen')) or 'Joy=computer' in tg
    if not hit:
        for c in a.get_components_by_class(unreal.MeshComponent):
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if m and 'Desktop' in m.get_name(): hit = True
    if hit and lvl_of(a) in ('L_Flat', 'L_Dvor2007_P'): desk.append(brief(a))
res['desk'] = desk
# 2. doors of every kind
res['doors'] = [brief(a) for a in allacts if a.get_class().get_name() in ('DvorDoor', 'DvorShopDoor') or 'Door_Entrance' in a.get_actor_label() or 'Entrance' in a.get_actor_label()]
# 3. the shop: everything inside the hall box
shop = []
for a in allacts:
    l = a.get_actor_location()
    if lvl_of(a) == 'L_ShopInterior' or (-6000 < l.x < -4850 and -3400 < l.y < -1600 and l.z < 500): shop.append(brief(a))
res['shop'] = shop
# 4. animals and their places
res['animals'] = [brief(a) for a in allacts if any(str(t) in ('S37Cat', 'S37Dog', 'S37CatFlee', 'S37WarmCar', 'S37Crow', 'S37AlarmCar') for t in a.tags)]
json.dump(res, open(r'D:\dvor2007_work\auto\s37b_survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {'levels': res['levels'], 'desk': len(desk), 'doors': len(res['doors']), 'shop': len(shop), 'animals': len(res['animals'])}
print('S37B_SURVEY', result)
