# Stage 37 (editor, through MCP): the facade of the house still had its wall panel under the old window - right in the new
# balcony doorway (found by the in-game autotest: "route blocker Block_A_West_HoleFill"). The instance that crosses the doorway is
# narrowed to the part under the remaining window (X 544..), or removed when nothing of it is left.
# Idempotent. Result -> D:\dvor2007_work\auto\s37_fix2.json.   Set APPLY = False to only report.
import json
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

APPLY = True
DOOR = ((448.0, -4520.0, 684.0), (536.0, -4460.0, 900.0))   # the doorway (a little inside and outside the wall)
KEEP_FROM_X = 544.0

res = {'instances': [], 'changed': []}

def world_box(xf, mn, mx):
    xs, ys, zs = [], [], []
    for cx in (mn.x, mx.x):
        for cy in (mn.y, mx.y):
            for cz in (mn.z, mx.z):
                p = unreal.MathLibrary.transform_location(xf, unreal.Vector(cx, cy, cz))
                xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]

def hits(lo, hi):
    return all(lo[i] < DOOR[1][i] and hi[i] > DOOR[0][i] for i in range(3))

for a in actors():
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        sm = c.get_editor_property('static_mesh')
        if not sm: continue
        bb = sm.get_bounding_box()
        n = c.get_instance_count()
        for i in range(n - 1, -1, -1):
            xf = c.get_instance_transform(i, True)
            lo, hi = world_box(xf, bb.min, bb.max)
            if not hits(lo, hi): continue
            rec = {'actor': a.get_actor_label(), 'comp': c.get_name(), 'index': i, 'lo': [round(v, 1) for v in lo], 'hi': [round(v, 1) for v in hi],
                   'scale': [round(v, 3) for v in (xf.scale3d.x, xf.scale3d.y, xf.scale3d.z)], 'yaw': round(xf.rotation.rotator().yaw, 1), 'mesh': sm.get_name()}
            res['instances'].append(rec)
            if not APPLY: continue
            if hi[0] <= KEEP_FROM_X + 1.0:
                c.remove_instance(i); rec['action'] = 'removed'
            else:
                # shrink along world X so the panel spans KEEP_FROM_X..hi: scale about the centre, then move the centre
                k = (hi[0] - KEEP_FROM_X) / (hi[0] - lo[0])
                yaw = xf.rotation.rotator().yaw % 180.0
                s = xf.scale3d
                if abs(yaw) < 1.0 or abs(yaw - 180.0) < 1.0: s = unreal.Vector(s.x * k, s.y, s.z)
                else: s = unreal.Vector(s.x, s.y * k, s.z)
                nx = unreal.Transform(location=xf.translation, rotation=xf.rotation.rotator(), scale=s)
                lo2, hi2 = world_box(nx, bb.min, bb.max)
                nx.translation = unreal.Vector(xf.translation.x + (hi[0] - hi2[0]), xf.translation.y, xf.translation.z)
                c.update_instance_transform(i, nx, True, True, True)
                lo3, hi3 = world_box(c.get_instance_transform(i, True), bb.min, bb.max)
                rec['action'] = 'narrowed'; rec['new'] = [[round(v, 1) for v in lo3], [round(v, 1) for v in hi3]]
            res['changed'].append(rec)

# anything else solid standing in the doorway (static mesh actors with collision)
others = []
for a in actors():
    if a.get_class().get_name() != 'StaticMeshActor': continue
    o, e = a.get_actor_bounds(False)
    lo = [o.x - e.x, o.y - e.y, o.z - e.z]; hi = [o.x + e.x, o.y + e.y, o.z + e.z]
    if hits(lo, hi) and not a.get_actor_label().startswith('S37_Balcony_Door'):
        others.append({'label': a.get_actor_label(), 'lo': [round(v, 1) for v in lo], 'hi': [round(v, 1) for v in hi], 'collision': a.get_actor_enable_collision(), 'hidden': a.get_editor_property('hidden')})
res['others'] = others
res['trace_through'] = trace((494, -4560, 760), (494, -4420, 760))
res['trace_low'] = trace((494, -4560, 700), (494, -4420, 700))
if APPLY: res['saved'] = save_levels()
json.dump(res, open(r'D:\dvor2007_work\auto\s37_fix2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {'instances': len(res['instances']), 'changed': len(res['changed']), 'others': len(others), 'trace_through': res['trace_through'], 'trace_low': res['trace_low']}
print('S37_FIX2', result)
