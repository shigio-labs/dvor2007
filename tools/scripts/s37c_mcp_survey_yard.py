# Stage 37c (editor, through MCP, read-only): things of the yard that hang a little above what is under them
# (the same fault the author showed in the flat). For every visible small mesh actor near the ground of the walkable
# yard: the gap between the bottom of its bounds and the first surface below (collision trace, plus the tops of other
# actors' bounds under it). Written to D:\dvor2007_work\auto\s37c_survey_yard.json.
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *
W_ = W()
rows = []
for a in EAS.get_all_level_actors():
    if lvl_of(a) != 'L_Courtyard' or a.get_editor_property('hidden'): continue
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if not c or not c.get_editor_property('static_mesh') or not c.is_visible(): continue
    o, e = a.get_actor_bounds(False)
    rows.append((a, (o.x - e.x, o.y - e.y, o.z - e.z), (o.x + e.x, o.y + e.y, o.z + e.z), c))
res = []
for a, lo, hi, c in rows:
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    if not (-6300 < cx < 3600 and -4520 < cy < -300): continue
    ext = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
    if max(ext) > 220 or max(ext) < 2.0 or lo[2] > 150 or lo[2] < -40: continue
    lb = a.get_actor_label()
    # the best support under the middle: collision, then tops of other actors' bounds
    best = -1e9; on = '-'
    for dx, dy in ((0, 0), (0.35, 0.35), (-0.35, -0.35), (0.35, -0.35), (-0.35, 0.35)):
        px, py = cx + dx * ext[0], cy + dy * ext[1]
        h = unreal.SystemLibrary.line_trace_single(W_, V(px, py, (lo[2] + hi[2]) / 2), V(px, py, lo[2] - 300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
        if h:
            t = h.to_tuple()
            if t[4].z > best: best = t[4].z; on = (t[9].get_actor_label() if t[9] else '?') + ' (trace)'
    area = max(ext[0] * ext[1], 1e-3)
    for b, blo, bhi, bc in rows:
        if b is a: continue
        ox = min(hi[0], bhi[0]) - max(lo[0], blo[0]); oy = min(hi[1], bhi[1]) - max(lo[1], blo[1])
        if ox <= 0.2 or oy <= 0.2 or ox * oy < 0.15 * area: continue
        if max(bhi[0] - blo[0], bhi[1] - blo[1]) > 400 and (bhi[2] - blo[2]) > 40: continue      # a shell: its bounds mean nothing
        if bhi[2] <= lo[2] + 3.0 and bhi[2] > best: best = bhi[2]; on = b.get_actor_label()
    gap = lo[2] - best
    if 3.0 < gap < 60.0:
        m = c.get_editor_property('static_mesh')
        res.append({'label': lb, 'mesh': m.get_name(), 'lo': [round(v, 1) for v in lo], 'hi': [round(v, 1) for v in hi], 'gap': round(gap, 1), 'on': on,
                    'coll': str(c.get_collision_enabled()).split('.')[-1].split(':')[0], 'tags': [str(t) for t in a.tags][:5]})
res.sort(key=lambda d: -d['gap'])
json.dump(res, open(r'D:\dvor2007_work\auto\s37c_survey_yard.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {'candidates': len(res), 'checked': len(rows)}
print('S37C_SURVEY_YARD', result)
