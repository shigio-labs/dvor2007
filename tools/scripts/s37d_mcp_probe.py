# Stage 37d (editor, through MCP, read-only): facts for the author's third batch of notes.
#   - the cigarette model: which end of its own Z axis carries the filter (by material section and by vertex spread);
#   - the lamp post by the former kiosk: its mesh, scale and how thick the post is at chest height;
#   - other lamp posts of the same mesh (to keep them alike).
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *
res = {}
EA = unreal.EditorAssetLibrary
cig = EA.load_asset('/Game/Dvor2007/Weapons/SM_Cigarette')
if cig:
    bb = cig.get_bounding_box()
    info = {'box_min': [round(v, 3) for v in (bb.min.x, bb.min.y, bb.min.z)], 'box_max': [round(v, 3) for v in (bb.max.x, bb.max.y, bb.max.z)],
            'slots': [str(s.material_slot_name) + ':' + (s.material_interface.get_name() if s.material_interface else '-') for s in cig.static_materials]}
    try:
        d = cig.get_static_mesh_description(0)
        groups = {}
        for pg in d.get_polygon_groups():
            zs = []
            for poly in d.get_polygon_group_polygons(pg):
                for v in d.get_polygon_vertices(poly):
                    p = d.get_vertex_position(v); zs.append(p.z)
            if zs: groups[str(pg.id_value)] = [round(min(zs), 3), round(max(zs), 3), len(zs)]
        info['groups_z'] = groups
        # radius profile along Z: where the model is cut flat, where it tapers
        prof = {}
        n = d.get_vertex_count()
        for i in range(n):
            vid = unreal.VertexID(i)
            if not d.is_vertex_valid(vid): continue
            p = d.get_vertex_position(vid)
            k = round(p.z * 2) / 2.0
            r = (p.x * p.x + p.y * p.y) ** 0.5
            a = prof.setdefault(k, [0, 0.0]); a[0] += 1; a[1] = max(a[1], r)
        info['profile'] = {str(k): [v[0], round(v[1], 3)] for k, v in sorted(prof.items())}
    except Exception as ex:
        info['err'] = repr(ex)[:300]
    try:
        tex = [t.get_path_name().split('.')[0] for m in cig.static_materials if m.material_interface for t in unreal.MaterialEditingLibrary.get_used_textures(m.material_interface)]
        info['textures'] = tex
    except Exception as ex:
        info['tex_err'] = repr(ex)[:200]
    res['cigarette'] = info
posts = []
for a in EAS.get_all_level_actors():
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    m = c.get_editor_property('static_mesh') if c else None
    if not m or 'treetlight' not in m.get_name(): continue
    o, e = a.get_actor_bounds(False); s = a.get_actor_scale3d(); l = a.get_actor_location(); r = a.get_actor_rotation()
    bb = m.get_bounding_box()
    posts.append({'label': a.get_actor_label(), 'mesh': m.get_name(), 'loc': [round(l.x), round(l.y), round(l.z)], 'yaw': round(r.yaw), 'scale': [round(s.x, 2), round(s.y, 2), round(s.z, 2)],
                  'ext': [round(e.x), round(e.y), round(e.z)], 'mesh_box': [round(v, 1) for v in (bb.min.x, bb.min.y, bb.min.z, bb.max.x, bb.max.y, bb.max.z)], 'hidden': bool(a.get_editor_property('hidden'))})
res['posts'] = posts
# the post by the former kiosk: thickness at 120 cm above its foot (rays from four sides)
p = one('S25_StreetFixture0')
if p:
    W_ = W(); l = p.get_actor_location()
    o, e = p.get_actor_bounds(False)
    hit = {}
    z = o.z - e.z + 120.0
    c = smc(p); m = c.get_editor_property('static_mesh')
    try:
        d = m.get_static_mesh_description(0); t = p.get_actor_transform()
        xs = []; ys = []
        for i in range(d.get_vertex_count()):
            vid = unreal.VertexID(i)
            if not d.is_vertex_valid(vid): continue
            w = t.transform_location(d.get_vertex_position(vid))
            if abs(w.z - z) < 25.0: xs.append(w.x); ys.append(w.y)
        if xs: hit = {'x': [round(min(xs), 1), round(max(xs), 1)], 'y': [round(min(ys), 1), round(max(ys), 1)], 'n': len(xs)}
    except Exception as ex:
        hit = {'err': repr(ex)[:200]}
    res['kiosk_post'] = {'z': round(z, 1), 'section': hit, 'mats': [c.get_material(i).get_name() if c.get_material(i) else None for i in range(c.get_num_materials())]}
json.dump(res, open(r'D:\dvor2007_work\auto\s37d_probe.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = res
print('S37D_PROBE', json.dumps(res, ensure_ascii=False)[:3500])
