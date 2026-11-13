# Stage 30b (MCP): first-person arms skin. The old MI used FlatNormal and plain DefaultLit -> "plasticine".
# New: preintegrated skin shading, tiled pore/wrinkle detail normal, cavity-driven roughness and slight darkening.
import unreal, json
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/ThirdParty/Hands/MH_Male'
SRC = 'D:/dvor2007_work/auto/s30/generated/skin/'
res = {}

def imp(file, name, normal):
    t = unreal.AssetImportTask(); t.filename = SRC + file; t.destination_path = BASE + '/Textures'; t.destination_name = name
    t.automated = True; t.save = True; t.replace_existing = True
    AT.import_asset_tasks([t])
    tx = EA.load_asset(BASE + '/Textures/' + name); tx.modify()
    if normal:
        tx.compression_settings = unreal.TextureCompressionSettings.TC_NORMALMAP; tx.srgb = False
    else:
        tx.compression_settings = unreal.TextureCompressionSettings.TC_GRAYSCALE; tx.srgb = False
    EA.save_loaded_asset(tx, False); return tx

detail = imp('T_Skin30_DetailN.png', 'T_Skin30_DetailN', True)
cavity = imp('T_Skin30_Cavity.png', 'T_Skin30_Cavity', False)
diffuse = EA.load_asset(BASE + '/Textures/middleage_lightskinned_male_diffuse')

p = BASE + '/M_DvorSkin30'
m = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset('M_DvorSkin30', BASE, unreal.Material, unreal.MaterialFactoryNew())
m.modify(); MEL.delete_all_material_expressions(m)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_PREINTEGRATED_SKIN)
X = -900
uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, X - 300, 300)
uv.set_editor_property('u_tiling', 64.0); uv.set_editor_property('v_tiling', 64.0)
# base colour
bc = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, X, -200)
bc.set_editor_property('parameter_name', 'BaseColorTex'); bc.texture = diffuse
tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, X, -40)
tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(0.90, 0.78, 0.70, 1))
cav = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 300)
cav.texture = cavity; cav.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
MEL.connect_material_expressions(uv, '', cav, 'UVs')
dark = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, X + 260, 120)
c1 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 80); c1.r = 0.70
c2 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 160); c2.r = 1.0
MEL.connect_material_expressions(c1, '', dark, 'A'); MEL.connect_material_expressions(c2, '', dark, 'B'); MEL.connect_material_expressions(cav, 'R', dark, 'Alpha')
mul1 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, X + 260, -160)
MEL.connect_material_expressions(bc, 'RGB', mul1, 'A'); MEL.connect_material_expressions(tint, '', mul1, 'B')
mul2 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, X + 460, -100)
MEL.connect_material_expressions(mul1, '', mul2, 'A'); MEL.connect_material_expressions(dark, '', mul2, 'B')
MEL.connect_material_property(mul2, '', unreal.MaterialProperty.MP_BASE_COLOR)
# normal: tiled detail, softened toward flat
dn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 520)
dn.texture = detail; dn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
MEL.connect_material_expressions(uv, '', dn, 'UVs')
flat = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, X, 700); flat.constant = unreal.LinearColor(0, 0, 1, 1)
nl = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, X + 260, 600)
na = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 760); na.r = 0.95
MEL.connect_material_expressions(flat, '', nl, 'A'); MEL.connect_material_expressions(dn, 'RGB', nl, 'B'); MEL.connect_material_expressions(na, '', nl, 'Alpha')
nn = MEL.create_material_expression(m, unreal.MaterialExpressionNormalize, X + 460, 600)
MEL.connect_material_expressions(nl, '', nn, 'VectorInput')
MEL.connect_material_property(nn, '', unreal.MaterialProperty.MP_NORMAL)
# roughness from cavity, specular
rl = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, X + 260, 380)
r1 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 360); r1.r = 0.74
r2 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 440); r2.r = 0.50
MEL.connect_material_expressions(r1, '', rl, 'A'); MEL.connect_material_expressions(r2, '', rl, 'B'); MEL.connect_material_expressions(cav, 'R', rl, 'Alpha')
MEL.connect_material_property(rl, '', unreal.MaterialProperty.MP_ROUGHNESS)
sp = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 460, 460); sp.r = 0.38
MEL.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
# preintegrated skin: opacity = scatter strength, subsurface colour = flesh
op = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 460, 860); op.r = 0.28
MEL.connect_material_property(op, '', unreal.MaterialProperty.MP_OPACITY)
ss = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, X + 460, 960); ss.constant = unreal.LinearColor(0.62, 0.14, 0.09, 1)
MEL.connect_material_property(ss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
# apply to the skin slots of the first-person arms (sweater keeps its material)
sk = EA.load_asset(BASE + '/SKM_MH_Male'); sk.modify()
mats = list(sk.materials); changed = []
for slot in mats:
    if str(slot.material_slot_name) != 'Human_male_casualsuit02':
        slot.material_interface = m; changed.append(str(slot.material_slot_name))
sk.materials = mats; EA.save_loaded_asset(sk, False)
res['changed'] = changed
print('S30_SKIN', json.dumps(res))
