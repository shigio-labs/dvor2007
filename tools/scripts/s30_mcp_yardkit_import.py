# Stage 30 (MCP): import the courtyard kit (Blender, procedural) + flat materials; carpet uses the flat's wall-carpet material if found.
import unreal, json, os
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/Yard30'
SRC = 'D:/dvor2007_work/auto/s30/generated/yardkit'
res = {'meshes': {}}

COLS = {'PaintBlue': ((.16, .30, .45), .65, 0), 'PaintGreen': ((.12, .26, .14), .7, 0), 'PaintWhite': ((.80, .80, .76), .6, 0), 'PaintRed': ((.50, .05, .035), .55, 0),
        'PaintYellow': ((.72, .55, .07), .6, 0), 'Rust': ((.26, .12, .06), .85, .2), 'Rubber': ((.03, .03, .03), .9, 0), 'Wood': ((.28, .19, .11), .8, 0),
        'Sand': ((.50, .43, .30), .95, 0), 'Metal': ((.42, .42, .40), .45, .9), 'Glass': ((.04, .05, .06), .08, 0), 'Carpet': ((.40, .05, .04), .95, 0),
        'Cloth1': ((.66, .62, .55), .9, 0), 'Cloth2': ((.22, .30, .50), .9, 0), 'Cloth3': ((.58, .18, .20), .9, 0), 'Asphalt': ((.09, .09, .09), .9, 0),
        'Iron': ((.06, .06, .06), .6, .6), 'KioskSign': ((.62, .08, .06), .5, 0), 'Concrete': ((.40, .39, .37), .9, 0)}

def mat(key):
    name = 'M_Y30_' + key; path = BASE + '/' + name
    if EA.does_asset_exist(path): return EA.load_asset(path)
    col, rough, metal = COLS[key]
    m = AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 0); c.constant = unreal.LinearColor(col[0], col[1], col[2], 1)
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 150); r.r = rough
    MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if metal:
        mt = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 250); mt.r = metal
        MEL.connect_material_property(mt, '', unreal.MaterialProperty.MP_METALLIC)
    MEL.recompile_material(m); EA.save_loaded_asset(m, False); return m

# reuse a real carpet / rust / asphalt look where the project already has one
def find_mat(words):
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in ar.get_assets_by_path('/Game/Dvor2007', recursive=True):
        n = str(a.asset_name).lower()
        if str(a.asset_class_path.asset_name) in ('Material', 'MaterialInstanceConstant') and all(w in n for w in words):
            return a.get_asset()
    return None
carpet = find_mat(['carpet']) or find_mat(['kovr']) or find_mat(['kover'])
res['carpet_material'] = carpet.get_path_name() if carpet else None

for f in sorted(os.listdir(SRC)):
    if not f.endswith('.fbx'): continue
    name = f[:-4]
    t = unreal.AssetImportTask(); t.filename = SRC + '/' + f; t.destination_path = BASE; t.destination_name = name
    t.automated = True; t.save = True; t.replace_existing = True
    ui = unreal.FbxImportUI(); ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_mesh = True; ui.import_as_skeletal = False
    ui.import_materials = False; ui.import_textures = False
    ui.static_mesh_import_data.combine_meshes = True; ui.static_mesh_import_data.auto_generate_collision = True
    ui.static_mesh_import_data.generate_lightmap_u_vs = False
    t.options = ui; AT.import_asset_tasks([t])
    sm = EA.load_asset(BASE + '/' + name)
    if not sm: res['meshes'][name] = 'FAILED'; continue
    slots = []
    for i, s in enumerate(sm.static_materials):
        n = str(s.material_slot_name); key = next((k for k in sorted(COLS, key=len, reverse=True) if k.lower() in n.lower()), None)
        if key:
            sm.set_material(i, carpet if (key == 'Carpet' and carpet) else mat(key))
        slots.append(key)
    EA.save_loaded_asset(sm, False)
    b = sm.get_bounding_box()
    res['meshes'][name] = {'slots': slots, 'size': [round(b.max.x - b.min.x), round(b.max.y - b.min.y), round(b.max.z - b.min.z)]}
print('S30_YARDKIT', json.dumps(res))
