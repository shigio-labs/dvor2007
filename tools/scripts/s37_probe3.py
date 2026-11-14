# Stage 37: read-only probe of the vertex-colour material and the animal meshes.
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
res = {}
m = EA.load_asset('/Game/Dvor2007/Environment/S37/M_S37_VertexColor')
res['mat'] = str(m)
if m:
    res['num_expr'] = MEL.get_num_material_expressions(m)
    st = MEL.get_statistics(m)
    res['stats'] = [st.num_pixel_shader_instructions, st.num_vertex_shader_instructions, st.num_samplers]
    res['bc_node'] = str(MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR))
for n in ('cat_sit', 'doghouse'):
    for p in EA.list_assets('/Game/Dvor2007/Environment/S37/Animals/' + n, True, False) or []:
        a = EA.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            res[n] = [s.material_interface.get_path_name() if s.material_interface else None for s in a.static_materials]
            res[n + '_lodmat'] = str(a.get_material(0).get_path_name()) if a.get_material(0) else None
print('S37_PROBE3', res)
result = res
