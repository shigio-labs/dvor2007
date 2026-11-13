# Stage 30b (MCP): import the first-person arms with their own UV space (same skeleton) + the Meshy skin textures.
import unreal, json, glob
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/ThirdParty/Hands/MH_Male'
SRC = 'D:/asset/meshy/fp_arms/v2/'
res = {}
skel = EA.load_asset(BASE + '/SKM_MH_Male_Skeleton')
# 1) skeletal mesh on the existing skeleton
t = unreal.AssetImportTask(); t.filename = SRC + 'SKM_MH_Male_FP.fbx'; t.destination_path = BASE; t.destination_name = 'SKM_MH_Male_FP'
t.automated = True; t.save = True; t.replace_existing = True
ui = unreal.FbxImportUI(); ui.automated_import_should_detect_type = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; ui.import_as_skeletal = True; ui.import_mesh = True
ui.import_animations = False; ui.import_materials = False; ui.import_textures = False; ui.create_physics_asset = False
ui.skeleton = skel
t.options = ui; AT.import_asset_tasks([t])
sk = EA.load_asset(BASE + '/SKM_MH_Male_FP'); assert sk, 'FP arms import failed'
res['bones'] = sk.get_editor_property('skeleton').get_name() if sk.get_editor_property('skeleton') else None
# 2) textures
def imp(path, name, kind):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = BASE + '/Textures'; t.destination_name = name
    t.automated = True; t.save = True; t.replace_existing = True; AT.import_asset_tasks([t])
    tx = EA.load_asset(BASE + '/Textures/' + name); tx.modify()
    if kind == 'normal': tx.compression_settings = unreal.TextureCompressionSettings.TC_NORMALMAP; tx.srgb = False
    if kind == 'roughness': tx.compression_settings = unreal.TextureCompressionSettings.TC_MASKS; tx.srgb = False
    EA.save_loaded_asset(tx, False); return tx
pick = lambda k: (sorted(glob.glob(SRC + 'arms_%s_*.png' % k)) or [None])[0]
bc = imp(pick('base_color'), 'T_ArmsFP_BC', 'bc'); nm = imp(pick('normal'), 'T_ArmsFP_N', 'normal'); rg = imp(pick('roughness'), 'T_ArmsFP_R', 'roughness')
detail = EA.load_asset(BASE + '/Textures/T_Skin30_DetailN')
# 3) material: Meshy maps + tiled pores, preintegrated skin
p = BASE + '/M_DvorSkinFP'
m = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset('M_DvorSkinFP', BASE, unreal.Material, unreal.MaterialFactoryNew())
m.modify(); MEL.delete_all_material_expressions(m)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_PREINTEGRATED_SKIN)
X = -1000
c = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, -200); c.texture = bc
MEL.connect_material_property(c, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
mn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 300); mn.texture = nm
mn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
uvd = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, X - 300, 520)
uvd.set_editor_property('u_tiling', 24.0); uvd.set_editor_property('v_tiling', 24.0)
dn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 520); dn.texture = detail
dn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); MEL.connect_material_expressions(uvd, '', dn, 'UVs')
flat = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, X, 680); flat.constant = unreal.LinearColor(0, 0, 1, 1)
soft = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, X + 260, 600)
k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 80, 760); k.r = 0.4
MEL.connect_material_expressions(flat, '', soft, 'A'); MEL.connect_material_expressions(dn, 'RGB', soft, 'B'); MEL.connect_material_expressions(k, '', soft, 'Alpha')
fn = EA.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals')
call = MEL.create_material_expression(m, unreal.MaterialExpressionMaterialFunctionCall, X + 520, 420); call.set_editor_property('material_function', fn)
MEL.connect_material_expressions(mn, 'RGB', call, 'BaseNormal'); MEL.connect_material_expressions(soft, '', call, 'AdditionalNormal')
MEL.connect_material_property(call, '', unreal.MaterialProperty.MP_NORMAL)
rs = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, X, 120); rs.texture = rg
rs.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
MEL.connect_material_property(rs, 'R', unreal.MaterialProperty.MP_ROUGHNESS)
sp = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 300, 260); sp.r = 0.38
MEL.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
op = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, X + 300, 860); op.r = 0.3
MEL.connect_material_property(op, '', unreal.MaterialProperty.MP_OPACITY)
ss = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, X + 300, 960); ss.constant = unreal.LinearColor(0.62, 0.14, 0.09, 1)
MEL.connect_material_property(ss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
# 4) slots: skin -> new material, sweater -> the existing sweater instance
sweater = EA.load_asset(BASE + '/MI_MH_Sweater')
mats = list(sk.materials); slots = []
for s in mats:
    n = str(s.material_slot_name).lower()
    s.material_interface = sweater if ('sweater' in n or 'casualsuit' in n) else m
    slots.append((str(s.material_slot_name), s.material_interface.get_name()))
sk.materials = mats; EA.save_loaded_asset(sk, False)
res['slots'] = slots
print('S30_ARMS_FP', json.dumps(res))
