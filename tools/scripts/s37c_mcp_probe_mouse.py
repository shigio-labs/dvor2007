import unreal, sys, importlib
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib; importlib.reload(s37_lib)
from s37_lib import *
a = one('S16K_Mesh_Mouse')
c = smc(a)
res = {'loc': str(a.get_actor_location()), 'scale': str(a.get_actor_scale3d()), 'rot': str(a.get_actor_rotation()),
       'hidden': a.get_editor_property('hidden'), 'hidden_ed_temp': a.is_temporarily_hidden_in_editor(), 'hidden_ed': a.is_hidden_ed(),
       'comp_visible': c.get_editor_property('visible'), 'comp_hidden_in_game': c.get_editor_property('hidden_in_game'), 'mesh': c.get_editor_property('static_mesh').get_path_name(),
       'mats': [c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())], 'level': lvl_of(a),
       'tags': [str(t) for t in a.tags], 'layers': [str(l) for l in a.get_editor_property('layers')], 'folder': str(a.get_folder_path()),
       'is_editor_only': a.get_editor_property('is_editor_only_actor')}
try: res['render_in_main'] = c.get_editor_property('render_in_main_pass')
except Exception as ex: res['e1'] = repr(ex)[:80]
try: res['never_distance_cull'] = c.get_editor_property('never_distance_cull'); res['min_draw'] = c.get_editor_property('min_draw_distance'); res['max_draw'] = c.get_editor_property('ld_max_draw_distance')
except Exception as ex: res['e2'] = repr(ex)[:80]
result = res
print('PROBE', res)
