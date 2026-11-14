# Stage 37c (editor, through MCP): the shop's metal bin stood 14 cm inside the pavement - onto it; a look at the entrance.
import unreal, sys, importlib, json, os
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
res = {}
a = one('Shop_Bin0')
if a:
    lo, hi = bounds(a); move_by(a, dz=14.0 - lo[2]); res['Shop_Bin0'] = [round(lo[2], 1), round(bounds(a)[0][2], 1)]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.save_all_dirty_levels(); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
exec(open(r'D:\dvor2007_work\scripts\s18_lib.py', encoding='utf-8').read())
S18_OUT = r'D:\dvor2007_work\auto\s37c_views\f'
os.makedirs(S18_OUT, exist_ok=True)
out = []
game_view(True)
try:
    out.append(look('apron_door', (-4700, -2900, 150), (-4930, -2650, 20)))
    out.append(look('apron_side', (-4800, -3340, 120), (-4900, -2900, 10)))
    out.append(look('apron_crates', (-4760, -1800, 130), (-4880, -1700, 20)))
finally:
    game_view(False)
result = res
print('FIX_F', json.dumps(res), len(out))
