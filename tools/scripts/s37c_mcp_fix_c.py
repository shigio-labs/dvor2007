# Stage 37c (editor, through MCP): after the first look in the game - the television sheet the right way up, a calmer
# plaster relief, the shop's door lamp moved out from under the header.
import unreal, sys, importlib, json
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
res = {}
res['tv'] = fbx_static('D:/dvor2007_work/gen/s37c_props/SM_S37C_TvScreen.fbx', BASE + '/Mesh')
set_slots(EA.load_asset(BASE + '/Mesh/SM_S37C_TvScreen'), {'*': EA.load_asset(BASE + '/M_S37C_TvScreen')})
t = tex_import('D:/dvor2007_work/gen/s37c_facade/tex/T_S37C_Plaster_N.png', BASE + '/Tex', normal=True)
res['plaster_n'] = bool(t)
a = one('LGT_Shop_Entrance')
if a:
    a.set_actor_location(V(-4822.0, -2650.0, 256.0), False, False)
    c = a.get_component_by_class(unreal.LightComponent)
    if unreal.Name('S37CDimmed') not in list(a.tags):
        c.set_intensity(c.get_editor_property('intensity') * 0.7); tags(a, 'S37CDimmed')
    res['shop_light'] = c.get_editor_property('intensity')
tv = one('S37C_TvScreen')
res['tv_actor'] = bool(tv)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.save_all_dirty_levels(); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
result = res
print('FIX_C', json.dumps(res))
