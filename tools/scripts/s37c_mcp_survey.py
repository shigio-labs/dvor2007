# Stage 37c (editor, through MCP, read-only): facts for the author's second batch of notes, written to
# D:\dvor2007_work\auto\s37c_survey.json - the desk (mouse), things hanging in the air in the flat and on the balcony,
# the kiosk, the pharmacy, the shop front, the road materials, posters and other text that may mention a year.
import json, re, os
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

def brief(a, mats=True):
    o, e = a.get_actor_bounds(False)
    d = {'label': a.get_actor_label(), 'class': a.get_class().get_name(), 'level': lvl_of(a),
         'loc': [round(v, 1) for v in (a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z)],
         'rot': [round(v, 1) for v in (a.get_actor_rotation().pitch, a.get_actor_rotation().yaw, a.get_actor_rotation().roll)],
         'scale': [round(v, 3) for v in (a.get_actor_scale3d().x, a.get_actor_scale3d().y, a.get_actor_scale3d().z)],
         'min': [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)], 'max': [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)],
         'tags': [str(t) for t in a.tags][:8]}
    if a.get_editor_property('hidden'): d['hidden'] = True
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c:
        m = c.get_editor_property('static_mesh')
        d['mesh'] = m.get_name() if m else None
        if mats: d['mats'] = [c.get_material(i).get_name() if c.get_material(i) else None for i in range(c.get_num_materials())][:4]
        d['collision'] = str(c.get_collision_enabled()).split('.')[-1].split(':')[0]
    return d

res = {}
allacts = EAS.get_all_level_actors()
W_ = W()

# 1. the desk top
res['desk'] = [brief(a) for a in allacts if lvl_of(a) == 'L_Flat' and 585 < a.get_actor_location().x < 795 and -4592 < a.get_actor_location().y < -4498 and 740 < a.get_actor_location().z < 830]

# 2. things in the air: small props of the flat and the balcony with nothing under them
def gap_under(a):
    o, e = a.get_actor_bounds(False)
    worst = None
    hits = []
    for dx, dy in ((0, 0), (-0.6, -0.6), (0.6, 0.6), (-0.6, 0.6), (0.6, -0.6)):
        s = V(o.x + dx * e.x, o.y + dy * e.y, o.z - e.z + 1.5)
        h = unreal.SystemLibrary.line_trace_single(W_, s, V(s.x, s.y, s.z - 400), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
        if h:
            t = h.to_tuple()
            # blocking hit, initial overlap, time, distance, location, impact point, ...
            dist = t[3]
            actor = t[9]
            hits.append((round(dist - 1.5, 1), actor.get_actor_label() if actor else '?'))
        else:
            hits.append((400.0, '-'))
    return min(hits), hits

floating = []
for a in allacts:
    if not isinstance(a, unreal.StaticMeshActor): continue
    if a.get_editor_property('hidden'): continue
    l = a.get_actor_location()
    if not (lvl_of(a) == 'L_Flat' or (300 < l.x < 1100 and -5200 < l.y < -4380 and 660 < l.z < 960)): continue
    o, e = a.get_actor_bounds(False)
    if max(e.x, e.y, e.z) > 70 or max(e.x, e.y, e.z) < 0.5: continue
    try:
        best, hits = gap_under(a)
    except Exception as ex:
        continue
    if best[0] > 2.0:
        d = brief(a, False); d['gap'] = best[0]; d['under'] = best[1]; d['all'] = [h[0] for h in hits]
        floating.append(d)
res['floating'] = sorted(floating, key=lambda d: -d['gap'])

# 3-5. the kiosk, the pharmacy, the shop front
def by_words(words, level=None):
    out = []
    for a in allacts:
        lb = a.get_actor_label().lower()
        if any(w in lb for w in words) and (level is None or lvl_of(a) == level): out.append(brief(a))
    return out
res['kiosk'] = by_words(('kiosk', 'larek', 'stall', 'booth', 'kiosk', 'pavil'))
res['pharmacy'] = by_words(('pharm', 'aptek', 'apteka'))
front = []
for a in allacts:
    l = a.get_actor_location()
    if -5000 < l.x < -4700 and -3400 < l.y < -1600 and l.z < 700 and lvl_of(a) != 'L_ShopInterior': front.append(brief(a))
res['shop_front'] = front

# 6. the ground of the yard: big flat actors and their materials
ground = []
for a in allacts:
    if not isinstance(a, unreal.StaticMeshActor) or lvl_of(a) != 'L_Courtyard': continue
    o, e = a.get_actor_bounds(False)
    if e.z < 30 and (e.x > 400 or e.y > 400) and o.z < 60: ground.append(brief(a))
res['ground'] = ground

# 7. text on walls: posters, calendars, newspapers - materials and their textures
posters = []
for a in allacts:
    lb = a.get_actor_label().lower()
    if any(w in lb for w in ('poster', 'calendar', 'newspaper', 'magazine', 'plakat', 'sign', 'banner', 'afisha', 'note', 'paper')):
        d = brief(a)
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        tex = []
        if c:
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if m:
                    try:
                        tex += [t.get_path_name().split('.')[0] for t in unreal.MaterialEditingLibrary.get_used_textures(m)]
                    except Exception:
                        pass
        d['tex'] = tex[:4]
        posters.append(d)
res['posters'] = posters
ar = unreal.AssetRegistryHelpers.get_asset_registry()
names = []
for ad in ar.get_assets_by_path('/Game/Dvor2007', True):
    n = str(ad.asset_name)
    if re.search(r'200[5-9]|19[89]\d', n): names.append(str(ad.package_name))
res['assets_with_year'] = names
json.dump(res, open(r'D:\dvor2007_work\auto\s37c_survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: len(v) for k, v in res.items()}
print('S37C_SURVEY', result)
