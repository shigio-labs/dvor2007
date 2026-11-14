# Stage 37 (editor, through MCP): (re)build the graph of M_S37_VertexColor in place (the asset itself is never deleted).
#   BaseColor = VertexColor * Tint, Roughness / Specular parameters.
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {'links': {}}
BASE = '/Game/Dvor2007/Environment/S37'
mp = BASE + '/M_S37_VertexColor'
m = EA.load_asset(mp) if EA.does_asset_exist(mp) else AT.create_asset('M_S37_VertexColor', BASE, unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(m)
vc = MEL.create_material_expression(m, unreal.MaterialExpressionVertexColor, -700, 0)
tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 250); tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 0)
ok = False
for out in ('', 'RGB', 'RGBA'):
    if MEL.connect_material_expressions(vc, out, mul, 'A'):
        res['links']['vc'] = out or '(default)'; ok = True; break
res['links']['tint'] = MEL.connect_material_expressions(tint, '', mul, 'B') or MEL.connect_material_expressions(tint, 'RGB', mul, 'B')
res['links']['base'] = MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
rough = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 300); rough.set_editor_property('parameter_name', 'Roughness'); rough.set_editor_property('default_value', 0.85)
res['links']['rough'] = MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
spec = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 420); spec.set_editor_property('r', 0.25)
res['links']['spec'] = MEL.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
st = MEL.get_statistics(m)
res['stats'] = [st.num_pixel_shader_instructions, st.num_samplers]
print('S37_VCMAT', res)
result = res
