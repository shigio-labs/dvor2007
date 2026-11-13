# Stage 30 (MCP): import the fluffy encounter tail + 3 fur-ish materials.
import unreal, json
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/Prologue30'
SRC = 'D:/dvor2007_work/auto/s30/generated/SM_S30_FluffyTail.fbx'
res = {}

def mat(name, col, rough, rim):
    path = BASE + '/' + name
    m = EA.load_asset(path) if EA.does_asset_exist(path) else AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    m.modify(); MEL.delete_all_material_expressions(m)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 0); c.constant = unreal.LinearColor(col[0], col[1], col[2], 1)
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 200); r.r = rough
    MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    s = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 300); s.r = 0.22
    MEL.connect_material_property(s, '', unreal.MaterialProperty.MP_SPECULAR)
    # soft fur rim under the harsh flash: fresnel * colour (small emissive)
    f = MEL.create_material_expression(m, unreal.MaterialExpressionFresnel, -600, 420); f.set_editor_property('exponent', 2.5)
    k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 560); k.constant = unreal.LinearColor(col[0] * rim, col[1] * rim, col[2] * rim, 1)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 480)
    MEL.connect_material_expressions(f, '', mul, 'A'); MEL.connect_material_expressions(k, '', mul, 'B')
    MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); EA.save_loaded_asset(m, False)
    return m

mats = {'TailRed': mat('M_S30_TailRed', (0.50, 0.035, 0.025), 0.9, 0.35),
        'TailBlack': mat('M_S30_TailBlack', (0.02, 0.018, 0.018), 0.95, 0.6),
        'TailWhite': mat('M_S30_TailWhite', (0.80, 0.78, 0.74), 0.88, 0.12)}

t = unreal.AssetImportTask(); t.filename = SRC; t.destination_path = BASE; t.destination_name = 'SM_S30_FluffyTail'
t.automated = True; t.save = True; t.replace_existing = True
ui = unreal.FbxImportUI(); ui.automated_import_should_detect_type = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_mesh = True; ui.import_as_skeletal = False
ui.import_materials = False; ui.import_textures = False
ui.static_mesh_import_data.combine_meshes = True
ui.static_mesh_import_data.auto_generate_collision = False
ui.static_mesh_import_data.generate_lightmap_u_vs = False
t.options = ui
AT.import_asset_tasks([t])
res['imported'] = list(t.imported_object_paths)
sm = EA.load_asset(BASE + '/SM_S30_FluffyTail')
assert sm, 'tail not imported'
slots = []
for i, s in enumerate(sm.static_materials):
    n = str(s.material_slot_name)
    key = next((k for k in mats if k.lower() in n.lower()), None)
    if key: sm.set_material(i, mats[key])
    slots.append((i, n, key))
EA.save_loaded_asset(sm, False)
b = sm.get_bounding_box()
res['slots'] = slots
res['bounds_min'] = [b.min.x, b.min.y, b.min.z]; res['bounds_max'] = [b.max.x, b.max.y, b.max.z]
res['tris'] = sm.get_num_triangles(0) if hasattr(sm, 'get_num_triangles') else None
print('S30_TAIL', json.dumps(res))
