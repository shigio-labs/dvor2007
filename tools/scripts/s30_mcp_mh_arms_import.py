# Stage 30c (MCP): import the MetaHuman first-person arms (Blender output of s30_mh_fp_arms_blender.py),
# their baked skin maps + knit, and build the skin (subsurface profile) and sleeve (cloth) materials.
import unreal, json, os
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/ThirdParty/Hands/MetaHuman'
SRC = 'D:/asset/metahuman/fp_arms/'
res = {}

# 1) skeletal mesh with its own skeleton
t = unreal.AssetImportTask(); t.filename = SRC + 'SKM_MH_ArmsFP.fbx'; t.destination_path = BASE; t.destination_name = 'SKM_MH_ArmsFP'
t.automated = True; t.save = True; t.replace_existing = True
ui = unreal.FbxImportUI(); ui.automated_import_should_detect_type = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; ui.import_as_skeletal = True; ui.import_mesh = True
ui.import_animations = False; ui.import_materials = False; ui.import_textures = False; ui.create_physics_asset = False
sd = ui.skeletal_mesh_import_data
sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
try: sd.set_editor_property('import_morph_targets', False)
except Exception: pass
t.options = ui
if not globals().get('S30_SKIP_MESH'): AT.import_asset_tasks([t])
sk = EA.load_asset(BASE + '/SKM_MH_ArmsFP'); assert sk, 'arms import failed'
skel = sk.get_editor_property('skeleton')
res['skeleton'] = skel.get_path_name() if skel else None
b = sk.get_bounds(); res['bounds'] = [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1), round(b.origin.z, 1)]
try:
    names = [str(n) for n in unreal.SkeletalMeshEditorSubsystem().get_bone_names(sk)] if hasattr(unreal.SkeletalMeshEditorSubsystem(), 'get_bone_names') else []
except Exception as e:
    names = []
if not names and skel:
    try: names = [str(skel.get_bone_name(i)) for i in range(skel.get_num_bones())] if hasattr(skel, 'get_num_bones') else []
    except Exception: names = []
res['bones'] = len(names); res['first_bones'] = names[:6]
res['missing'] = [n for n in ('root', 'head', 'hand_r', 'hand_l', 'index_03_r', 'thumb_03_l', 'lowerarm_twist_01_r') if names and n not in names]

# 2) textures
def imp(fname, name, kind):
    t = unreal.AssetImportTask(); t.filename = fname; t.destination_path = BASE + '/Textures'; t.destination_name = name
    t.automated = True; t.save = True; t.replace_existing = True; AT.import_asset_tasks([t])
    tx = EA.load_asset(BASE + '/Textures/' + name); tx.modify()
    if kind == 'normal': tx.compression_settings = unreal.TextureCompressionSettings.TC_NORMALMAP; tx.srgb = False
    elif kind == 'masks': tx.compression_settings = unreal.TextureCompressionSettings.TC_MASKS; tx.srgb = False
    else: tx.srgb = True
    EA.save_loaded_asset(tx, False); return tx
bc = imp(SRC + 'T_ArmsMH_BC.png', 'T_ArmsMH_BC', 'color')
nm = imp(SRC + 'T_ArmsMH_N.png', 'T_ArmsMH_N', 'normal')
mk = imp(SRC + 'T_ArmsMH_M.png', 'T_ArmsMH_M', 'masks')
micro = imp('D:/asset/metahuman/T_SkinMicroNormal.png', 'T_MH_SkinMicroNormal', 'normal')
kn = imp(SRC + 'T_Knit_N.png', 'T_Knit_N', 'normal')
kh = imp(SRC + 'T_Knit_H.png', 'T_Knit_H', 'masks')

def tex(m, tx, x, y, st, uv=None):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, x, y); n.texture = tx
    n.set_editor_property('sampler_type', st)
    if uv is not None: MEL.connect_material_expressions(uv, '', n, 'UVs')
    return n
def const(m, v, x, y):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, x, y); n.r = v; return n
def vec(m, c, x, y):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, x, y); n.constant = unreal.LinearColor(c[0], c[1], c[2], 1); return n
def lerp(m, a, b, al, x, y, a_out='', b_out='', al_out=''):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    MEL.connect_material_expressions(a, a_out, n, 'A'); MEL.connect_material_expressions(b, b_out, n, 'B'); MEL.connect_material_expressions(al, al_out, n, 'Alpha'); return n
def mul(m, a, b, x, y, a_out='', b_out=''):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, x, y)
    MEL.connect_material_expressions(a, a_out, n, 'A'); MEL.connect_material_expressions(b, b_out, n, 'B'); return n
def new_mat(name):
    p = BASE + '/' + name
    m = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    m.modify(); MEL.delete_all_material_expressions(m); return m
ST = unreal.MaterialSamplerType

# 3) skin: subsurface profile (default skin profile), baked maps + tiled micro normal
m = new_mat('M_DvorSkinMH')
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)
X = -1400
c = tex(m, bc, X, -300, ST.SAMPLERTYPE_COLOR)
tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, X, -460); tint.set_editor_property('parameter_name', 'SkinTint'); tint.set_editor_property('default_value', unreal.LinearColor(0.98, 0.965, 0.96, 1))
MEL.connect_material_property(mul(m, c, tint, X + 300, -320, 'RGB', ''), '', unreal.MaterialProperty.MP_BASE_COLOR)
mm = tex(m, mk, X, 0, ST.SAMPLERTYPE_MASKS)
n0 = tex(m, nm, X, 300, ST.SAMPLERTYPE_NORMAL)
uvm = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, X - 300, 560); uvm.set_editor_property('u_tiling', 24.0); uvm.set_editor_property('v_tiling', 24.0)
n1 = tex(m, micro, X, 560, ST.SAMPLERTYPE_NORMAL, uvm)
flat = vec(m, (0, 0, 1), X, 760)
ma = MEL.create_material_expression(m, unreal.MaterialExpressionOneMinus, X + 260, 120); MEL.connect_material_expressions(mm, 'G', ma, '')
mamt = mul(m, ma, const(m, 0.7, X + 260, 200), X + 420, 140)
soft = lerp(m, flat, n1, mamt, X + 600, 640, '', 'RGB', '')
fn = EA.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals')
call = MEL.create_material_expression(m, unreal.MaterialExpressionMaterialFunctionCall, X + 860, 420); call.set_editor_property('material_function', fn)
MEL.connect_material_expressions(n0, 'RGB', call, 'BaseNormal'); MEL.connect_material_expressions(soft, '', call, 'AdditionalNormal')
MEL.connect_material_property(call, '', unreal.MaterialProperty.MP_NORMAL)
r_skin = lerp(m, const(m, 0.44, X + 300, -60), const(m, 0.52, X + 300, -20), mm, X + 500, -40, '', '', 'B')
r_nail = lerp(m, r_skin, const(m, 0.24, X + 500, 40), mm, X + 700, -20, '', '', 'G')
r_cav = MEL.create_material_expression(m, unreal.MaterialExpressionAdd, X + 900, -20)
MEL.connect_material_expressions(r_nail, '', r_cav, 'A'); MEL.connect_material_expressions(mul(m, mm, const(m, 0.12, X + 700, 60), X + 760, 40, 'A', ''), '', r_cav, 'B')
MEL.connect_material_property(r_cav, '', unreal.MaterialProperty.MP_ROUGHNESS)   # creases (mask alpha) are rougher
spec = lerp(m, const(m, 0.4, X + 700, 80), const(m, 0.55, X + 700, 120), mm, X + 900, 100, '', '', 'G')
MEL.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
MEL.connect_material_property(mm, 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
sss = lerp(m, const(m, 0.65, X + 900, 200), const(m, 0.2, X + 900, 240), mm, X + 1100, 220, '', '', 'G')
MEL.connect_material_property(sss, '', unreal.MaterialProperty.MP_OPACITY)
MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
skin_m = m

# 4) sleeve: knit cloth (UV in metres from Blender, 8x10 stitches per 4 cm tile)
m = new_mat('M_DvorSleeveMH')
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_CLOTH)
m.set_editor_property('two_sided', True)
X = -1200
uvk = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, X - 300, 100); uvk.set_editor_property('u_tiling', 25.0); uvk.set_editor_property('v_tiling', 25.0)
kh_s = tex(m, kh, X, 0, ST.SAMPLERTYPE_MASKS, uvk)
kn_s = tex(m, kn, X, 300, ST.SAMPLERTYPE_NORMAL, uvk)
col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, X, -300); col.set_editor_property('parameter_name', 'YarnColor'); col.set_editor_property('default_value', unreal.LinearColor(0.03, 0.032, 0.038, 1))
shade = lerp(m, const(m, 0.5, X + 250, -40), const(m, 1.15, X + 250, 0), kh_s, X + 450, -20, '', '', 'R')
# the Cloth input (CustomData0) is only reachable through material attributes from Python
m.set_editor_property('use_material_attributes', True)
ma_ = MEL.create_material_expression(m, unreal.MaterialExpressionMakeMaterialAttributes, X + 900, 0)
MEL.connect_material_expressions(mul(m, col, shade, X + 650, -200), '', ma_, 'BaseColor')
MEL.connect_material_expressions(kn_s, 'RGB', ma_, 'Normal')
MEL.connect_material_expressions(const(m, 0.88, X + 650, 120), '', ma_, 'Roughness')
MEL.connect_material_expressions(vec(m, (0.07, 0.072, 0.08), X + 650, 200), '', ma_, 'SubsurfaceColor')   # fuzz colour
MEL.connect_material_expressions(const(m, 0.8, X + 650, 280), '', ma_, 'CustomData0')                     # cloth amount
MEL.connect_material_expressions(kh_s, 'R', ma_, 'AmbientOcclusion')
MEL.connect_material_property(ma_, '', unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
sleeve_m = m

# 5) slots
mats = list(sk.materials); slots = []
for s in mats:
    n = str(s.material_slot_name).lower()
    s.material_interface = sleeve_m if 'sleeve' in n else skin_m
    slots.append((str(s.material_slot_name), s.material_interface.get_name()))
sk.materials = mats; EA.save_loaded_asset(sk, False)
res['slots'] = slots
print('S30_MH_ARMS', json.dumps(res))
result = res
