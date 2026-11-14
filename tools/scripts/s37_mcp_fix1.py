# Stage 37 (editor, through MCP): fixes found by the in-game autotest of the balcony.
#  - the window sill board still reached into the new door opening: it starts behind the middle frame now;
#  - the balcony door opens outward (onto the balcony): inward it left a 55 cm gap between the leaf and the sill;
#  - the old radiator pipes (hidden, kept as a record) no longer collide;
#  - reports what stands in front of the TV (the focus ray of the "small joy" did not reach it) and the balcony props.
# Idempotent. Result -> D:\dvor2007_work\auto\s37_fix1.json
import json
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

res = {}
set_level('L_Flat')

# --- window sill
lo, hi = bounds('WindowSill')
res['sill_before'] = [lo, hi]
if lo[0] < 545.0:
    cube_fit('WindowSill', (546.0, lo[1], lo[2]), (hi[0], hi[1], hi[2]))
res['sill_after'] = bounds('WindowSill')
for nm in ('WinFrame_Bottom', 'WinFrame_Mid', 'WinFrame_R', 'WinWall_Below', 'S37_Balcony_Threshold', 'F8_RoomRadiator', 'F8_RoomCurtain_L', 'F8_RoomCurtain_R', 'Plant_Sill'):
    a = one(nm)
    res['b_' + nm] = bounds(nm) if a else None

# --- the door opens outward
d = one('S37_Balcony_Door')
res['door_angle_before'] = d.get_editor_property('open_angle')
d.set_editor_property('open_angle', 88.0)
res['door_angle_after'] = d.get_editor_property('open_angle')
res['door_bounds'] = bounds('S37_Balcony_Door')
props = {}
for a in actors():
    lb = a.get_actor_label()
    if lb.startswith('S37_Balcony_') and not lb.startswith('S37_Balcony_Door'):
        props[lb] = bounds(lb)
res['balcony_props'] = props

# --- the old pipes
p = one('F8_RoomRadiator_add')
if p:
    p.set_actor_enable_collision(False)
    p.set_actor_hidden_in_game(True)
    res['pipes'] = {'collision': p.get_actor_enable_collision(), 'hidden': p.get_editor_property('hidden'), 'tags': [str(t) for t in p.tags]}

# --- what is around the TV
tv = one('TV_OnDresser')
if tv:
    o, e = tv.get_actor_bounds(False)
    res['tv'] = {'bounds': bounds('TV_OnDresser'), 'tags': [str(t) for t in tv.tags], 'class': tv.get_class().get_name()}
    near = []
    for a in actors():
        if a == tv: continue
        ao, ae = a.get_actor_bounds(False)
        if abs(ao.x - o.x) < e.x + ae.x + 30 and abs(ao.y - o.y) < e.y + ae.y + 30 and abs(ao.z - o.z) < e.z + ae.z + 30 and max(ae.x, ae.y, ae.z) < 150:
            near.append({'label': a.get_actor_label(), 'class': a.get_class().get_name(), 'o': [round(ao.x), round(ao.y), round(ao.z)], 'e': [round(ae.x), round(ae.y), round(ae.z)], 'tags': [str(t) for t in a.tags]})
    res['tv_near'] = near
    res['tv_trace'] = trace((640, -4770, 832), (o.x, o.y, o.z))

res['saved'] = save_levels()
json.dump(res, open(r'D:\dvor2007_work\auto\s37_fix1.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: res[k] for k in ('sill_before', 'sill_after', 'door_angle_after', 'saved')}
print('S37_FIX1', result)
