# -*- coding: utf-8 -*-
"""Stage 18 / yard scan: find floating / sunk / interpenetrating props in L_Courtyard (outdoor part)."""
import json
import unreal

SKIP_FOLDERS = ('Buildings', 'Facades', 'FarFacades', 'Windows', 'Ground', 'Leaves', 'Puddles', 'Decals', 'Curbs',
                'Stairwell', 'Opening', 'Stage7', 'Stage8S', 'Lobby', 'Graffiti', 'WinGlow', 'Bushes', 'Volumes',
                'Wires', 'GasPipe', 'Podyezd', 'Street', 'PackDecor', 'OldPlaceholderLeaves', 'Balcony', 'Exit')
W_ = W()
rows = []
props = []
for a in all_actors('L_Courtyard'):
    if a.get_class().get_name() not in ('StaticMeshActor',) and not a.get_class().get_name().startswith('BP_'):
        continue
    if a.is_hidden_ed() or a.hidden:
        continue
    f = str(a.get_folder_path())
    if any(s in f for s in SKIP_FOLDERS):
        continue
    c = smc(a)
    if c and not c.is_visible():
        continue
    o, e = a.get_actor_bounds(False, False)
    if max(e.x, e.y) > 700 or e.z > 600:
        continue
    if o.x < -11000 or o.x > 11000:
        continue
    props.append((a, o, e, f))


def ground_below(a, o, e):
    start = V(o.x, o.y, o.z + e.z + 50)
    end = V(o.x, o.y, o.z - e.z - 400)
    hits = unreal.SystemLibrary.line_trace_multi(W_, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
    best = None
    for h in hits:
        t = h.to_tuple()
        hit_actor = t[9] if len(t) > 9 else None
        imp = t[4]
        if best is None or imp.z > best[0]:
            best = (imp.z, hit_actor.get_actor_label() if hit_actor else '?')
    return best


for a, o, e, f in props:
    bottom = o.z - e.z
    # trace from slightly above the bottom so the prop's own support is found, not things on top of it
    start = V(o.x, o.y, bottom + 30)
    end = V(o.x, o.y, bottom - 400)
    hit = unreal.SystemLibrary.line_trace_single(W_, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
    gz = None; gl = None
    if hit:
        t = hit.to_tuple()
        # HitResult tuple: (blocking_hit, initial_overlap, time, distance, location, impact_point, normal, impact_normal, phys_mat, hit_actor, ...)
        try:
            gz = t[5].z; act = t[9]; gl = act.get_actor_label() if act else None
        except Exception:
            gz = None
    rows.append({'label': label(a), 'folder': f, 'cls': a.get_class().get_name(), 'o': r1(o), 'e': r1(e), 'bottom': round(bottom, 1),
                 'ground': None if gz is None else round(gz, 1), 'on': gl, 'mesh': (mesh_path(a) or '').split('/')[-1].split('.')[0],
                 'rot': rot3(a.get_actor_rotation())})

# pairwise overlaps between props
ov = []
for i in range(len(props)):
    a, o, e, f = props[i]
    for j in range(i + 1, len(props)):
        b, p, q, g = props[j]
        dx = min(o.x + e.x, p.x + q.x) - max(o.x - e.x, p.x - q.x)
        dy = min(o.y + e.y, p.y + q.y) - max(o.y - e.y, p.y - q.y)
        dz = min(o.z + e.z, p.z + q.z) - max(o.z - e.z, p.z - q.z)
        if dx <= 5 or dy <= 5 or dz <= 5:
            continue
        va = 8 * e.x * e.y * e.z; vb = 8 * q.x * q.y * q.z
        frac = (dx * dy * dz) / max(1.0, min(va, vb))
        if frac > 0.25:
            ov.append((round(frac, 2), label(a), label(b), f[-24:], g[-24:]))
ov.sort(reverse=True)
out = {'props': rows, 'overlaps': ov}
with open(S18_OUT + '\\yard_scan.json', 'w', encoding='utf-8') as fh:
    json.dump(out, fh, ensure_ascii=False, default=str)
print('props', len(rows), 'overlaps', len(ov))
result = {'n': len(rows), 'ov': len(ov)}
