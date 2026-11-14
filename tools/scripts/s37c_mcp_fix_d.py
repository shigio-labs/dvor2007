# Stage 37c (editor, through MCP): the yard's own things that hung a few centimetres above the ground (found by
# s37c_mcp_survey_yard.py): the litter bin by the former kiosk, four shrubs at the far corner, the bin by the pharmacy.
# Also reports the ground height in front of the shop door (the new door mat lies at 14 cm).
import unreal, sys, importlib, json
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
W_ = W()
res = {'moved': {}, 'ground': {}}
def ground_under(a, x=None, y=None):
    lo, hi = bounds(a)
    px = (lo[0] + hi[0]) / 2 if x is None else x; py = (lo[1] + hi[1]) / 2 if y is None else y
    h = unreal.SystemLibrary.line_trace_single(W_, V(px, py, hi[2] + 5), V(px, py, lo[2] - 300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h else None
for lb, sink in (('S25_Bin3', 0.0), ('S29_PharmacyWasteBin-3540', 0.0), ('S25_RetailShrub5_0', 2.0), ('S25_RetailShrub5_1', 2.0), ('S25_RetailShrub5_2', 2.0), ('S25_RetailShrub5_3', 2.0)):
    a = one(lb)
    if not a: res['moved'][lb] = 'missing'; continue
    g = ground_under(a)
    if g is None: res['moved'][lb] = 'no ground'; continue
    lo, hi = bounds(a)
    move_by(a, dz=g - sink - lo[2])
    res['moved'][lb] = [round(lo[2], 1), round(g, 1), round(bounds(a)[0][2], 1)]
for name, (x, y) in {'door_near_wall': (-4905.0, -2650.0), 'door_mid': (-4870.0, -2650.0), 'door_walk': (-4800.0, -2650.0), 'pharm_porch': (-4900.0, -4050.0), 'pharm_front': (-4800.0, -4050.0)}.items():
    h = unreal.SystemLibrary.line_trace_single(W_, V(x, y, 120), V(x, y, -50), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    if h:
        t = h.to_tuple(); res['ground'][name] = [round(t[4].z, 1), t[9].get_actor_label() if t[9] else '?']
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.save_all_dirty_levels(); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
result = res
print('FIX_D', json.dumps(res, ensure_ascii=False))
