# Stage 37c (editor, through MCP): the strip between the shop's wall and the pavement lay 14 cm lower than both the
# pavement and the shop floor (a ditch in front of the doors; the new door mat would hang over it). A paving slab at the
# pavement's height now runs along the whole shop front; the bin that stood in the ditch is lifted onto it.
import unreal, sys, importlib, json
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
res = {}
set_level('L_Courtyard')
for a in owned('L_Courtyard', 'S37C_ShopApron'): EAS.destroy_actor(a)
reindex()
LO, HI = (-4931.5, -3300.0, 0.0), (-4840.0, -1700.0, 14.0)
src = BASE + '/MI_S37C_Ground_S25_ShopWalk'
path = BASE + '/MI_S37C_Ground_ShopApron'
if not EA.does_asset_exist(path): EA.duplicate_asset(src, path)
mi = EA.load_asset(path)
MEL.set_material_instance_vector_parameter_value(mi, 'Tiling', unreal.LinearColor((HI[0] - LO[0]) / 250.0, (HI[1] - LO[1]) / 250.0, 0, 0))
MEL.update_material_instance(mi); EA.save_loaded_asset(mi, False)
a = s37_lib.box('S37C_ShopApron', LO, HI, mat=mi, folder='Stage37c')
tags(a, TAG)
res['apron'] = [[round(v, 1) for v in bounds(a)[0]], [round(v, 1) for v in bounds(a)[1]]]
moved = {}
for b in actors('L_Courtyard'):
    if b is a or not isinstance(b, unreal.StaticMeshActor) or b.get_editor_property('hidden'): continue
    lb = b.get_actor_label()
    if lb.startswith('S37C_Shop') or lb.startswith('Shop_Facade') or lb.startswith('S26_') or lb.startswith('Ground') or lb.startswith('S25_ShopWalk'): continue
    lo, hi = bounds(b)
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    if LO[0] < cx < HI[0] and LO[1] < cy < HI[1] and -1.0 <= lo[2] < 13.0 and (hi[2] - lo[2]) < 200 and max(hi[0] - lo[0], hi[1] - lo[1]) < 200:
        move_by(b, dz=14.0 - lo[2]); moved[lb] = [round(lo[2], 1), round(bounds(b)[0][2], 1)]
res['lifted'] = moved
W_ = W()
for name, (x, y) in {'door_near_wall': (-4905.0, -2650.0), 'door_mid': (-4870.0, -2650.0)}.items():
    h = unreal.SystemLibrary.line_trace_single(W_, V(x, y, 120), V(x, y, -50), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    if h:
        t = h.to_tuple(); res[name] = [round(t[4].z, 1), t[9].get_actor_label() if t[9] else '?']
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.save_all_dirty_levels(); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
result = res
print('FIX_E', json.dumps(res, ensure_ascii=False))
