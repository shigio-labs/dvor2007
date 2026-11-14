# Stage 37 (editor, through MCP): s37_mcp_fix2.py removed the facade panel X 90.9..454.5 under the windows west of the balcony
# door (it crossed the doorway by 6 cm) - that would be a hole in the house. Put it back, ending at the door frame (X 448).
# Idempotent: adds the panel only when nothing fills X 100..440 at the facade plane.
import json
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

res = {}
a = one('Block_A_West_HoleFill')
c = a.get_components_by_class(unreal.InstancedStaticMeshComponent)[0]
sm = c.get_editor_property('static_mesh')
bb = sm.get_bounding_box()
res['mesh_box'] = [[bb.min.x, bb.min.y, bb.min.z], [bb.max.x, bb.max.y, bb.max.z]]

def box_of(i):
    xf = c.get_instance_transform(i, True)
    xs, ys, zs = [], [], []
    for cx in (bb.min.x, bb.max.x):
        for cy in (bb.min.y, bb.max.y):
            for cz in (bb.min.z, bb.max.z):
                p = unreal.MathLibrary.transform_location(xf, unreal.Vector(cx, cy, cz))
                xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return [round(min(xs), 1), round(min(ys), 1), round(min(zs), 1)], [round(max(xs), 1), round(max(ys), 1), round(max(zs), 1)]

have = False
rows = []
for i in range(c.get_instance_count()):
    lo, hi = box_of(i)
    rows.append([i, lo, hi])
    if lo[2] < 700 and hi[2] > 740 and lo[0] < 150 and hi[0] > 400: have = True
res['before'] = rows
if not have:
    lo = (90.9, -4484.0, 680.0); hi = (448.0, -4480.0, 765.0)
    sx = (hi[0] - lo[0]) / (bb.max.x - bb.min.x); sy = (hi[1] - lo[1]) / (bb.max.y - bb.min.y); sz = (hi[2] - lo[2]) / (bb.max.z - bb.min.z)
    loc = unreal.Vector(lo[0] - bb.min.x * sx, lo[1] - bb.min.y * sy, lo[2] - bb.min.z * sz)
    idx = c.add_instance(unreal.Transform(location=loc, rotation=unreal.Rotator(0, 0, 0), scale=unreal.Vector(sx, sy, sz)), True)
    res['added'] = [idx, box_of(idx)]
res['after'] = [[i] + list(box_of(i)) for i in range(c.get_instance_count())]
res['saved'] = save_levels()
json.dump(res, open(r'D:\dvor2007_work\auto\s37_fix3.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {'added': res.get('added'), 'count': c.get_instance_count(), 'saved': res['saved']}
print('S37_FIX3', result)
