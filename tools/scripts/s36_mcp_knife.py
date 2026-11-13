# Stage 36: import the hero's kitchen knife and build its three materials (brushed steel, dark wood, brass rivets).
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': []}
DST = '/Game/Dvor2007/Weapons'


def E(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, ao, b, bi):
    if not MEL.connect_material_expressions(a, ao, b, bi):
        res['errors'].append('link %s.%s->%s.%s' % (a.get_class().get_name(), ao, b.get_class().get_name(), bi))


def new_mat(name):
    p = DST + '/' + name
    if EA.does_asset_exist(p):
        EA.delete_asset(p)
    return AT.create_asset(name, DST, unreal.Material, unreal.MaterialFactoryNew())


def custom(m, code, out, inputs, x=-400, y=0):
    cu = E(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property('code', code)
    cu.set_editor_property('output_type', out)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    return cu


def local_pos(m, x, y):
    pre = E(m, unreal.MaterialExpressionPreSkinnedPosition, x, y)
    P = E(m, unreal.MaterialExpressionVertexInterpolator, x + 220, y)
    link(pre, '', P, '')
    return P


NOISE = """
float2 q = %s;
float2 qi = floor(q), qf = frac(q);
qf = qf * qf * (3.0 - 2.0 * qf);
float h00 = frac(sin(dot(qi, float2(127.1, 311.7))) * 43758.5453);
float h10 = frac(sin(dot(qi + float2(1.0, 0.0), float2(127.1, 311.7))) * 43758.5453);
float h01 = frac(sin(dot(qi + float2(0.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float h11 = frac(sin(dot(qi + float2(1.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float %s = lerp(lerp(h00, h10, qf.x), lerp(h01, h11, qf.x), qf.y);
"""

# ---- steel: brushed across the blade (streaks along Z), a few darker stains, sharp bright bevel comes from the geometry
m = new_mat('M_DvorKnifeSteel')
P = local_pos(m, -900, 0)
STEEL = (NOISE % ('float2(P.x * 0.5, P.z * 16.0 + P.y * 8.0)', 'n1')) + (NOISE.replace('q', 'u').replace('h0', 'j0').replace('h1', 'j1') % ('float2(P.x * 0.22 + 3.0, P.z * 0.5 + 7.0)', 'n2')) + """
return float2(0.20 + 0.11 * n1, smoothstep(0.62, 0.95, n2) * 0.55);
"""
cr = custom(m, STEEL, unreal.CustomMaterialOutputType.CMOT_FLOAT2, ['P'])
link(P, '', cr, 'P')
mr = E(m, unreal.MaterialExpressionComponentMask, -100, 0, r=True, g=False, b=False, a=False); link(cr, '', mr, '')
ms = E(m, unreal.MaterialExpressionComponentMask, -100, 120, r=False, g=True, b=False, a=False); link(cr, '', ms, '')
col = E(m, unreal.MaterialExpressionLinearInterpolate, 150, -200)
ca = E(m, unreal.MaterialExpressionConstant3Vector, -100, -300, constant=unreal.LinearColor(0.60, 0.61, 0.63, 1))
cb = E(m, unreal.MaterialExpressionConstant3Vector, -100, -200, constant=unreal.LinearColor(0.34, 0.31, 0.27, 1))
link(ca, '', col, 'A'); link(cb, '', col, 'B'); link(ms, '', col, 'Alpha')
met = E(m, unreal.MaterialExpressionConstant, 150, 200, r=1.0)
for e, pr in ((col, unreal.MaterialProperty.MP_BASE_COLOR), (met, unreal.MaterialProperty.MP_METALLIC), (mr, unreal.MaterialProperty.MP_ROUGHNESS)):
    if not MEL.connect_material_property(e, '', pr): res['errors'].append('steel %s' % pr)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)

# ---- wood: dark stained beech, grain along the handle, worn lighter in the middle of the grip
m = new_mat('M_DvorKnifeWood')
P = local_pos(m, -900, 0)
WOOD = (NOISE % ('float2(P.x * 0.9 + P.z * 0.3, P.z * 7.0 + P.y * 5.0)', 'g1')) + """
float2 r2 = float2(P.x * 3.0, P.z * 22.0 + P.y * 14.0);
float g2 = frac(sin(dot(floor(r2), float2(269.5, 183.3))) * 43758.5453);
float g = g1 * 0.7 + g2 * 0.3;
float wear = smoothstep(4.5, 0.5, abs(P.x)) * 0.35;
float3 c = lerp(float3(0.055, 0.022, 0.010), float3(0.21, 0.095, 0.040), saturate(g + wear));
return float4(c, 0.62 - 0.22 * wear - 0.12 * g);
"""
cw = custom(m, WOOD, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ['P'])
link(P, '', cw, 'P')
wc = E(m, unreal.MaterialExpressionComponentMask, -100, 0, r=True, g=True, b=True, a=False); link(cw, '', wc, '')
wr = E(m, unreal.MaterialExpressionComponentMask, -100, 120, r=False, g=False, b=False, a=True); link(cw, '', wr, '')
for e, pr in ((wc, unreal.MaterialProperty.MP_BASE_COLOR), (wr, unreal.MaterialProperty.MP_ROUGHNESS)):
    if not MEL.connect_material_property(e, '', pr): res['errors'].append('wood %s' % pr)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)

# ---- brass
m = new_mat('M_DvorKnifeBrass')
c = E(m, unreal.MaterialExpressionConstant3Vector, -300, 0, constant=unreal.LinearColor(0.78, 0.54, 0.20, 1))
me1 = E(m, unreal.MaterialExpressionConstant, -300, 150, r=1.0)
ro = E(m, unreal.MaterialExpressionConstant, -300, 250, r=0.34)
for e, pr in ((c, unreal.MaterialProperty.MP_BASE_COLOR), (me1, unreal.MaterialProperty.MP_METALLIC), (ro, unreal.MaterialProperty.MP_ROUGHNESS)):
    if not MEL.connect_material_property(e, '', pr): res['errors'].append('brass %s' % pr)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)

# ---- mesh
opt = unreal.FbxImportUI()
opt.import_mesh = True; opt.import_as_skeletal = False; opt.import_materials = False; opt.import_textures = False; opt.import_animations = False
opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
sm = opt.static_mesh_import_data
sm.combine_meshes = True; sm.auto_generate_collision = False; sm.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
sm.build_nanite = False
t = unreal.AssetImportTask()
t.filename = 'D:/dvor2007_work/gen/knife/SM_DvorKnife.fbx'; t.destination_path = DST; t.destination_name = 'SM_DvorKnife'
t.automated = True; t.replace_existing = True; t.save = True; t.options = opt
AT.import_asset_tasks([t])
mesh = EA.load_asset(DST + '/SM_DvorKnife')
if mesh:
    names = [str(s.material_slot_name) for s in mesh.static_materials]
    res['slots'] = names
    for i, n in enumerate(names):
        key = 'Steel' if 'Steel' in n else ('Wood' if 'Wood' in n else ('Brass' if 'Brass' in n else None))
        if key: mesh.set_material(i, EA.load_asset(DST + '/M_DvorKnife' + key))
    EA.save_loaded_asset(mesh, False)
    b = mesh.get_bounding_box()
    res['box'] = [round(v, 2) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]
    res['tris'] = mesh.get_num_triangles(0)
else:
    res['errors'].append('mesh import failed')
print('S36_KNIFE', res)
