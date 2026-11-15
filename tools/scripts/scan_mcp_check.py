# Scan trial (read only): did the scan material compile, how heavy is it.
import json
import unreal
MEL = unreal.MaterialEditingLibrary
m = unreal.load_asset('/Game/Dvor2007/Scans/M_Dvor_Scan')
st = MEL.get_statistics(m)
res = {}
for p in ('num_vertex_shader_instructions', 'num_pixel_shader_instructions', 'num_samplers', 'num_vertex_texture_samples', 'num_pixel_texture_samples', 'num_virtual_texture_samples', 'num_uv_scalars', 'num_interpolator_scalars'):
    try:
        res[p] = st.get_editor_property(p)
    except Exception as e:
        res[p] = 'ERR ' + str(e)[:60]
old = unreal.load_asset('/Game/Dvor2007/Materials/Master/M_Dvor_Surface')
st2 = MEL.get_statistics(old)
res['old_pixel_instructions'] = st2.get_editor_property('num_pixel_shader_instructions')
res['old_samplers'] = st2.get_editor_property('num_samplers')
print('SCAN_CHECK', json.dumps(res))
result = res
