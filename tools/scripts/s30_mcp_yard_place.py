# Stage 30 (MCP): place the courtyard kit. Each prop: ground trace, footprint overlap test (static/dynamic only),
# keep-out from the walk routes used by the story/route tests, NoKnock tag, folder Yard/Stage30, in L_Courtyard.
# PLAN entries are filled after the survey (see s30_mcp_yard_survey.py). Re-running replaces earlier S30Y_ actors.
import unreal, json, math
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EA = unreal.EditorAssetLibrary
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
BASE = '/Game/Dvor2007/Yard30/'
# Route polylines from the route / story tests (x, y): props must keep >= 140 cm from them.
ROUTES = [[(560, -4508), (560, -4320), (560, -4150), (900, -4110)], [(560, -4150), (300, -4150), (-1490, -4150), (-1490, -3890)],
          [(-1490, -4150), (-4310, -4150)], [(560, -4150), (640, -3780), (700, -3300), (700, -2500), (700, -1550), (250, -1550), (250, -900)],
          [(250, -900), (2000, -900), (3550, -900), (3550, -3700), (700, -3900), (560, -4150)],
          [(-4310, -4150), (-4650, -4050), (-4650, -2740), (-4760, -2740)]]
def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def route_clear(x, y, r):
    return min(seg_dist((x, y), a, b) for line in ROUTES for a, b in zip(line, line[1:])) >= r

PLAN = globals().get('PLAN', [])
res = {'placed': [], 'skipped': []}
LES.set_current_level_by_name('L_Courtyard')
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith('S30Y_'): EAS.destroy_actor(a)
for it in PLAN:
    name, mesh, x, y, yaw = it['label'], it['mesh'], it['x'], it['y'], it.get('yaw', 0)
    half = it.get('half', (60, 60)); keep = it.get('keep', 140)
    sm = EA.load_asset(BASE + mesh)
    if not sm: res['skipped'].append([name, 'no mesh']); continue
    if it.get('route', True) and not route_clear(x, y, keep + max(half)):
        res['skipped'].append([name, 'route']); continue
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 200), unreal.Vector(x, y, -300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    if not hit: res['skipped'].append([name, 'no ground']); continue
    h = hit.to_tuple(); z = h[4].z if hasattr(h[4], 'z') else h[5].z
    # footprint test: a box slightly above the ground, rotated with the prop
    q = unreal.Rotator(0, 0, yaw)
    over = unreal.SystemLibrary.box_overlap_actors(world, unreal.Vector(x, y, z + 60 + it.get('lift', 0)), unreal.Vector(half[0], half[1], 50), [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY3, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY6], None, []) or []
    blockers = [b.get_actor_label() for b in over if not b.get_actor_label().startswith(('Landscape', 'S30Y_')) and 'Ground' not in b.get_actor_label() and 'Asphalt' not in b.get_actor_label() and 'Grass' not in b.get_actor_label() and 'Soil' not in b.get_actor_label() and 'Decal' not in b.get_actor_label()]
    if blockers and not it.get('force'):
        res['skipped'].append([name, 'blocked by ' + ','.join(blockers[:4])]); continue
    a = EAS.spawn_actor_from_object(sm, unreal.Vector(x, y, z + it.get('sink', 0)), q)
    a.set_actor_label(name); a.set_folder_path('Yard/Stage30'); a.tags = [unreal.Name('NoKnock'), unreal.Name('S30Yard')]
    a.set_actor_scale3d(unreal.Vector(*it.get('scale', (1, 1, 1))))
    a.static_mesh_component.set_collision_profile_name('BlockAll' if it.get('collide', True) else 'NoCollision')
    res['placed'].append([name, round(x), round(y), round(z), a.get_level().get_outer().get_name()])
res['saved'] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print('S30_YARD_PLACE', json.dumps(res, ensure_ascii=False))
