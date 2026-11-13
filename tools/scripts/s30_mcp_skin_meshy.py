# Stage 30b (MCP): plug the Meshy retexture of the first-person arms into M_DvorSkin30 (original UVs kept).
# BaseColor / Normal / Roughness from Meshy; the tiled pore normal stays on top as micro detail.
import unreal, json, os, glob
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/ThirdParty/Hands/MH_Male'
SRC = 'D:/asset/meshy/fp_arms/'
res = {'textures': {}}

def pick(kind):
    fs = sorted(glob.glob(SRC + 'arms_%s_*.png' % kind))
    return fs[0] if fs else None

def imp(path, name, kind):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = BASE + '/Textures'; t.destination_name = name
    t.automated = True; t.save = True; t.replace_existing = True
    AT.import_asset_tasks([t])
    tx = EA.load_asset(BASE + '/Textures/' + name); tx.modify()
    if kind == 'normal':
        tx.compression_settings = unreal.TextureCompressionSettings.TC_NORMALMAP; tx.srgb = False
    elif kind == 'roughness':
        tx.compression_settings = unreal.TextureCompressionSettings.TC_MASKS; tx.srgb = False
    EA.save_loaded_asset(tx, False); res['textures'][kind] = path; return tx

bc_p, n_p, r_p = pick('base_color'), pick('normal'), pick('roughness')
assert bc_p, 'no Meshy base colour found'
bc = imp(bc_p, 'T_Arms_Meshy_BC', 'base_color')
nm = imp(n_p, 'T_Arms_Meshy_N', 'normal') if n_p else None
rg = imp(r_p, 'T_Arms_Meshy_R', 'roughness') if r_p else None
detail = EA.load_asset(BASE + '/Textures/T_Skin30_DetailN')

m = EA.load_asset(BASE + '/M_DvorSkin30'); m.modify(); MEL.delete_all_material_expressions(m)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_PREINTEGRATED_SKIN)
X = -1000
c = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, X, -200)
c.set_editor_property('parameter_name', 'BaseColorTex'); c.texture = bc
tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, X, -40)
tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, X + 300, -150)
MEL.connect_material_expressions(c, 'RGB', mul, 'A'); MEL.connect_material_expressions(tint, '', mul, 'B')
MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
# normals: Meshy (UV0) + tiled pores (whiteout-style blend via the engine function)
uvd = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, X - 300, 500)
uvd.set_editor_property('u_tiling', 64.0); uvd.set_editor_property('v_tiling', 64.0)
dn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 520); dn.texture = detail
dn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); MEL.connect_material_expressions(uvd, '', dn, 'UVs')
flat = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, X, 680); flat.constant = unreal.LinearColor(0, 0, 1, 1)
soft = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, X + 260, 600)
k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 760); k.r = 0.5
MEL.connect_material_expressions(flat, '', soft, 'A'); MEL.connect_material_expressions(dn, 'RGB', soft, 'B'); MEL.connect_material_expressions(k, '', soft, 'Alpha')
normal_out = soft
if nm:
    mn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 300); mn.texture = nm
    mn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    fn = EA.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals')
    if fn:
        call = MEL.create_material_expression(m, unreal.MaterialExpressionMaterialFunctionCall, X + 520, 420)
        call.set_editor_property('material_function', fn)
        MEL.connect_material_expressions(mn, 'RGB', call, 'BaseNormal'); MEL.connect_material_expressions(soft, '', call, 'AdditionalNormal')
        normal_out = call
    else:
        normal_out = mn
MEL.connect_material_property(normal_out, '', unreal.MaterialProperty.MP_NORMAL)
if rg:
    rs = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 120); rs.texture = rg
    rs.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    rmul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, X + 300, 140)
    rk = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 120, 220); rk.r = 1.05
    MEL.connect_material_expressions(rs, 'R', rmul, 'A'); MEL.connect_material_expressions(rk, '', rmul, 'B')
    MEL.connect_material_property(rmul, '', unreal.MaterialProperty.MP_ROUGHNESS)
else:
    r0 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 300, 140); r0.r = 0.55
    MEL.connect_material_property(r0, '', unreal.MaterialProperty.MP_ROUGHNESS)
sp = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 300, 260); sp.r = 0.38
MEL.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
op = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 300, 860); op.r = 0.3
MEL.connect_material_property(op, '', unreal.MaterialProperty.MP_OPACITY)
ss = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, X + 300, 960); ss.constant = unreal.LinearColor(0.62, 0.14, 0.09, 1)
MEL.connect_material_property(ss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
res['normal_mode'] = 'blend' if (nm and normal_out is not mn and normal_out is not soft) else ('meshy' if nm else 'detail')
print('S30_SKIN_MESHY', json.dumps(res))
