import unreal, sys, importlib
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
r = fbx_static('D:/dvor2007_work/gen/s37c_props/SM_S37C_TvScreen.fbx', BASE + '/Mesh') + fbx_static('D:/dvor2007_work/gen/s37c_props/SM_S37C_MousePad.fbx', BASE + '/Mesh')
set_slots(EA.load_asset(BASE + '/Mesh/SM_S37C_TvScreen'), {'*': EA.load_asset(BASE + '/M_S37C_TvScreen')})
set_slots(EA.load_asset(BASE + '/Mesh/SM_S37C_MousePad'), {'*': EA.load_asset(BASE + '/M_S37C_MousePad')})
result = r
print('REIMPORT', r)
