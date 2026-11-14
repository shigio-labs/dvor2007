# Stage 37c (editor, through MCP): the sign sheet always at full size, the pharmacy door lamp calmer.
import unreal, sys, importlib, json
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib; importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
res = {}
t = EA.load_asset(BASE + '/Tex/T_S37C_SignAtlas')
t.set_editor_property('never_stream', True)
try: t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
except Exception as ex: res['lod_err'] = repr(ex)[:100]
EA.save_loaded_asset(t, False)
for lb, k in (('S25_PharmacyPractical', 0.5),):
    a = one(lb)
    c = a.get_component_by_class(unreal.LightComponent)
    if unreal.Name('S37CDimmed') not in list(a.tags):
        c.set_intensity(c.get_editor_property('intensity') * k); tags(a, 'S37CDimmed')
    res[lb] = [c.get_editor_property('intensity'), str(c.get_editor_property('intensity_units')) if hasattr(c, 'intensity_units') else '', c.get_editor_property('attenuation_radius')]
a = one('LGT_Shop_Entrance'); c = a.get_component_by_class(unreal.LightComponent)
res['LGT_Shop_Entrance'] = [c.get_editor_property('intensity'), c.get_editor_property('attenuation_radius')]
result = res
print('FIX_B2', json.dumps(res))
