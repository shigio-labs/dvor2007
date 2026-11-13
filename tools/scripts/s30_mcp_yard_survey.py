# Stage 30 (MCP): what the courtyard already has (labels by keyword), plus top-down captures for planning.
import unreal, json, os, sys, math, re
sys.path.insert(0, 'D:/dvor2007_work/scripts')
import s18_lib
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
OUT = 'D:/dvor2007_work/auto/s30/editor'; os.makedirs(OUT, exist_ok=True); s18_lib.S18_OUT = OUT
X0, X1, Y0, Y1 = -2200, 4200, -4700, -300
kw = re.compile(r'(swing|kachel|slide|gorka|carousel|karusel|sandbox|pesoch|gribok|bench|lavk|garage|rakush|bin|dumpster|container|musor|tree|bush|shrub|car|vaz|zhig|moskv|izh|gaz|lamp|light|pole|fence|zabor|kiosk|lar|beater|vybiv|turnik|swan|tire|shin|clothes|bel|playground|ploshch|hedge|curb|bord)', re.I)
counts = {}; items = []
for a in EAS.get_all_level_actors():
    L = a.get_actor_location()
    if not (X0 < L.x < X1 and Y0 < L.y < Y1 and -100 < L.z < 600): continue
    lab = a.get_actor_label(); m = ''
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh: m = a.static_mesh_component.static_mesh.get_name()
    key = (lab.split('_')[0] + '_' + (lab.split('_')[1] if '_' in lab else '')).rstrip('_0123456789')
    hit = kw.search(lab + ' ' + m)
    if hit:
        k = hit.group(1).lower(); counts[k] = counts.get(k, 0) + 1
        if len(items) < 400: items.append([lab, m, round(L.x), round(L.y), round(L.z), a.is_hidden_ed()])
print('S30_YARD_COUNTS', json.dumps(counts, sort_keys=True))
for it in sorted(items, key=lambda r: (r[3], r[2]))[:400]: print('S30_YARD_ITEM', json.dumps(it, ensure_ascii=False))
# top-down plan views (orthographic-ish: high camera looking straight down)
for name, cx, cy in (('yard_top_south', 600, -3700), ('yard_top_mid', 900, -2300), ('yard_top_west', -1200, -3700)):
    s18_lib.cap('s30_' + name, cx, cy, 3800, -89.9, 90, labels=40, label_dist=6000, grid=500, grid_h=0.0, grid_ext=6000)
print('S30_YARD_CAPS done')
