# Stage 37c (read-only): every actor whose bounds touch one of the named boxes -> auto\s37c_near.json
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *
BOXES = {
 'radiator_front': ((560, -4575, 700), (640, -4505, 760)),
 'curtain_leaf': ((560, -4545, 760), (700, -4490, 960)),
 'balcony': ((380, -4498, 640), (720, -4380, 960)),
 'tv': ((730, -4810, 740), (800, -4730, 830)),
 'wall_posters': ((780, -4960, 780), (800, -4500, 930)),
 'desk_under': ((590, -4640, 660), (800, -4500, 756)),
}
res = {}
for k, (lo, hi) in BOXES.items():
    rows = []
    for a in EAS.get_all_level_actors():
        o, e = a.get_actor_bounds(False)
        if e.x == 0 and e.y == 0 and e.z == 0: continue
        if max(e.x, e.y, e.z) > 400: continue
        if o.x + e.x < lo[0] or o.x - e.x > hi[0] or o.y + e.y < lo[1] or o.y - e.y > hi[1] or o.z + e.z < lo[2] or o.z - e.z > hi[2]: continue
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        m = c.get_editor_property('static_mesh') if c else None
        l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
        rows.append({'label': a.get_actor_label(), 'cls': a.get_class().get_name(), 'lvl': lvl_of(a),
                     'loc': [round(l.x, 1), round(l.y, 1), round(l.z, 1)], 'rot': [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)],
                     'scale': [round(s.x, 3), round(s.y, 3), round(s.z, 3)],
                     'min': [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)], 'max': [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)],
                     'mesh': m.get_name() if m else None,
                     'mats': [c.get_material(i).get_name() if c.get_material(i) else None for i in range(c.get_num_materials())][:3] if c else None,
                     'hidden': bool(a.get_editor_property('hidden')), 'tags': [str(t) for t in a.tags][:6]})
    res[k] = rows
json.dump(res, open(r'D:\dvor2007_work\auto\s37c_near.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: len(v) for k, v in res.items()}
print('S37C_NEAR', result)
