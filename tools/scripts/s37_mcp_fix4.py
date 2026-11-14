# Stage 37 (editor, through MCP): the balcony door swings out further (118 deg): at 88 deg the open leaf stood across the
# view of the yard for somebody standing at the door. Result is printed. Idempotent.
import unreal
import importlib, sys
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *
d = one('S37_Balcony_Door')
before = d.get_editor_property('open_angle')
d.set_editor_property('open_angle', 118.0)
saved = save_levels()
result = {'before': before, 'after': d.get_editor_property('open_angle'), 'saved': saved}
print('S37_FIX4', result)
