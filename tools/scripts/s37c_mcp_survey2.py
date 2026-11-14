# Stage 37c (editor, through MCP, read-only): second look.
#  - props of the flat / balcony / stairwell that hang in the air or are sunk into what they stand on (bounds of every
#    mesh actor, plus a collision trace), with what they would stand on;
#  - everything around the kiosk; the ground materials (parent, textures, scalar parameters);
#  - the television set (mesh bounds in its own space).
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *
MEL = unreal.MaterialEditingLibrary
acts = EAS.get_all_level_actors()
W_ = W()
rows = []
for a in acts:
    if a.get_editor_property('hidden'): continue
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if not c or not c.get_editor_property('static_mesh') or not c.is_visible(): continue
    o, e = a.get_actor_bounds(False)
    rows.append((a, (o.x - e.x, o.y - e.y, o.z - e.z), (o.x + e.x, o.y + e.y, o.z + e.z), c))
print('mesh actors', len(rows))

def zone(lo, hi):
    cx, cy, cz = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
    if 380 < cx < 1200 and -5300 < cy < -4380 and 640 < cz < 980: return 'flat'
    return None

res = {'props': []}
for a, lo, hi, c in rows:
    if zone(lo, hi) is None: continue
    ext = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
    if max(ext) > 160 or max(ext) < 1.0: continue
    area = max(ext[0] * ext[1], 1e-3)
    best = (-1e9, '-'); sunk = (0.0, '-'); side = []
    for b, blo, bhi, bc in rows:
        if b is a: continue
        bext = (bhi[0] - blo[0], bhi[1] - blo[1], bhi[2] - blo[2])
        ox = min(hi[0], bhi[0]) - max(lo[0], blo[0]); oy = min(hi[1], bhi[1]) - max(lo[1], blo[1])
        if ox <= 0.2 or oy <= 0.2:
            # side contact: bounds within 1.5 cm sideways and overlapping in height
            gx = max(lo[0], blo[0]) - min(hi[0], bhi[0]); gy = max(lo[1], blo[1]) - min(hi[1], bhi[1])
            oz = min(hi[2], bhi[2]) - max(lo[2], blo[2])
            if max(gx, 0) < 1.5 and max(gy, 0) < 1.5 and oz > 0.5 and (gx > -1e6):
                if (ox > 0.2 or gx < 1.5) and (oy > 0.2 or gy < 1.5): side.append(b.get_actor_label())
            continue
        big_shell = max(bext[0], bext[1]) > 250 and bext[2] > 60       # a mesh with walls: its bounds mean nothing
        if big_shell: continue
        if ox * oy < 0.12 * area and ox * oy < 6.0: continue
        if bhi[2] <= lo[2] + 2.5:
            if bhi[2] > best[0]: best = (bhi[2], b.get_actor_label())
        elif blo[2] < lo[2] and bhi[2] < hi[2] - 0.5 and bext[2] < 30 and (bext[0] > ext[0] * 0.8 or bext[1] > ext[1] * 0.8):
            d = bhi[2] - lo[2]
            if d > sunk[0]: sunk = (d, b.get_actor_label())
    # collision under the middle
    mx, my = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    h = unreal.SystemLibrary.line_trace_single(W_, V(mx, my, (lo[2] + hi[2]) / 2), V(mx, my, lo[2] - 400), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
    tz = None; tl = '-'
    if h:
        t = h.to_tuple(); tz = t[4].z; tl = t[9].get_actor_label() if t[9] else '?'
        if tz <= lo[2] + 2.5 and tz > best[0]: best = (tz, tl + ' (trace)')
        elif tz > lo[2] + 2.5 and tz < hi[2] and (tz - lo[2]) > sunk[0] and 'Slab' in tl: sunk = (tz - lo[2], tl + ' (trace)')
    gap = lo[2] - best[0]
    if gap > 1.5 or sunk[0] > 2.0:
        m = c.get_editor_property('static_mesh')
        res['props'].append({'label': a.get_actor_label(), 'lvl': lvl_of(a), 'mesh': m.get_name(), 'lo': [round(v, 1) for v in lo], 'hi': [round(v, 1) for v in hi],
                             'gap': round(gap, 1) if best[0] > -1e8 else None, 'on': best[1], 'sunk': round(sunk[0], 1), 'sunk_in': sunk[1], 'side': side[:4],
                             'coll': str(c.get_collision_enabled()).split('.')[-1].split(':')[0], 'tags': [str(t) for t in a.tags][:5]})
res['props'].sort(key=lambda d: (-(d['sunk'] or 0), -(d['gap'] or 0)))

# the kiosk and what stands around it
k = one('S30Y_Kiosk')
res['kiosk'] = []
if k:
    o, e = k.get_actor_bounds(False)
    for a in acts:
        l = a.get_actor_location()
        if abs(l.x - o.x) < e.x + 260 and abs(l.y - o.y) < e.y + 260 and l.z < 400:
            bo, be = a.get_actor_bounds(False)
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            m = c.get_editor_property('static_mesh') if c else None
            res['kiosk'].append({'label': a.get_actor_label(), 'cls': a.get_class().get_name(), 'loc': [round(l.x, 1), round(l.y, 1), round(l.z, 1)],
                                 'ext': [round(be.x, 1), round(be.y, 1), round(be.z, 1)], 'mesh': m.get_name() if m else None, 'tags': [str(t) for t in a.tags][:6]})

# ground materials
def mat_info(mi):
    d = {'name': mi.get_name(), 'path': mi.get_path_name().split('.')[0], 'cls': mi.get_class().get_name()}
    try:
        if isinstance(mi, unreal.MaterialInstanceConstant):
            d['parent'] = mi.get_editor_property('parent').get_path_name().split('.')[0] if mi.get_editor_property('parent') else None
            d['scalars'] = {str(n): round(MEL.get_material_instance_scalar_parameter_value(mi, n), 4) for n in MEL.get_scalar_parameter_names(mi)}
            d['textures'] = {str(n): (MEL.get_material_instance_texture_parameter_value(mi, n).get_path_name().split('.')[0] if MEL.get_material_instance_texture_parameter_value(mi, n) else None) for n in MEL.get_texture_parameter_names(mi)}
            d['vectors'] = {str(n): [round(v, 3) for v in MEL.get_material_instance_vector_parameter_value(mi, n).to_tuple()] for n in MEL.get_vector_parameter_names(mi)}
        else:
            d['textures'] = [t.get_path_name().split('.')[0] for t in MEL.get_used_textures(mi)]
    except Exception as ex:
        d['err'] = str(ex)[:200]
    return d
res['ground'] = {}
for lb in ('Ground_Asphalt', 'S25_Street', 'S25_CourtWestLane', 'S12_Exit_Driveway', 'S25_ShopWalk', 'S25_ReturnWalk', 'S25_OppositeWalk', 'S27_NorthWalk', 'Street_Asphalt', 'Sidewalk_E', 'Lawn_BlockA', 'Island_Ground', 'Ground_West', 'S21_Garage_Sidewalk'):
    a = one(lb)
    if not a: continue
    c = smc(a); m = c.get_material(0)
    s = a.get_actor_scale3d(); o, e = a.get_actor_bounds(False)
    res['ground'][lb] = {'scale': [round(s.x, 2), round(s.y, 2), round(s.z, 3)], 'size': [round(e.x * 2), round(e.y * 2)], 'top': round(o.z + e.z, 2), 'mat': mat_info(m) if m else None}

# the television set: the mesh in its own space
tv = one('TV_OnDresser')
if tv:
    c = smc(tv); m = c.get_editor_property('static_mesh')
    bb = m.get_bounding_box()
    t = tv.get_actor_transform()
    res['tv'] = {'mesh': m.get_path_name(), 'box_min': [round(v, 2) for v in (bb.min.x, bb.min.y, bb.min.z)], 'box_max': [round(v, 2) for v in (bb.max.x, bb.max.y, bb.max.z)],
                 'loc': [round(v, 2) for v in (t.translation.x, t.translation.y, t.translation.z)], 'rot': [round(v, 2) for v in (t.rotation.rotator().pitch, t.rotation.rotator().yaw, t.rotation.rotator().roll)],
                 'scale': [round(v, 3) for v in (t.scale3d.x, t.scale3d.y, t.scale3d.z)], 'mats': [mat_info(c.get_material(i)) for i in range(c.get_num_materials())],
                 'verts': m.get_num_vertices(0), 'tris': m.get_num_triangles(0)}
json.dump(res, open(r'D:\dvor2007_work\auto\s37c_survey2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {'props': len(res['props']), 'kiosk': len(res['kiosk']), 'ground': len(res['ground']), 'tv': bool(res.get('tv'))}
print('S37C_SURVEY2', result)
