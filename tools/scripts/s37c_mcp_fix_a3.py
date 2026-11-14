import unreal, sys, importlib
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
a = one('S16K_Mesh_Mouse'); c = smc(a)
c.set_hidden_in_game(False); c.set_visibility(True); a.set_folder_path('Stage37c'); tags(a, 'S37CShown')
c.set_cast_shadow(True)
T_pad = tex_import('D:/dvor2007_work/gen/s37c_tex/T_S37C_MousePad.png', BASE + '/Tex')
result = {'hidden_in_game': c.get_editor_property('hidden_in_game')}
print('FIX_A3', result)
