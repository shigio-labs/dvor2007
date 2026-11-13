# Stage 34 (MCP): import the chair chunks with the same settings as the Meshy room props (x100, chair_wood material,
# auto collision) so they reassemble at the intact chair's transform (scale 0.01).
import unreal, json, glob, os
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
DEST = '/Game/Dvor2007/Prologue34/ChairChunks'
SRC = 'D:/asset/meshy/room_props/_blender/chair_chunks/'
mat = EA.load_asset('/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable/chair_wood')
res = {}
for f in sorted(glob.glob(SRC + 'SM_ChairChunk_*.fbx')):
    name = os.path.splitext(os.path.basename(f))[0]
    t = unreal.AssetImportTask(); t.filename = f.replace('\\', '/'); t.destination_path = DEST; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    o = unreal.FbxImportUI(); o.import_mesh = True; o.import_as_skeletal = False; o.import_materials = False; o.import_textures = False
    o.import_animations = False; o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    d = o.static_mesh_import_data
    d.combine_meshes = True; d.auto_generate_collision = True; d.import_uniform_scale = 100.0; d.convert_scene = True; d.convert_scene_unit = True
    t.options = o
    AT.import_asset_tasks([t])
    m = EA.load_asset(DEST + '/' + name)
    if not m: res[name] = 'import failed'; continue
    if mat:
        for i in range(len(m.static_materials)): m.set_material(i, mat)
    b = m.get_bounding_box()
    res[name] = [round(b.min.z, 1), round(b.max.z, 1), round((b.max - b.min).x, 1), m.get_num_sections(0) if hasattr(m, 'get_num_sections') else None]
    EA.save_loaded_asset(m, False)
ref = EA.load_asset('/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable/chair_body')
if ref:
    b = ref.get_bounding_box(); res['ref_chair_body'] = [round(b.min.z, 1), round(b.max.z, 1), round((b.max - b.min).x, 1)]
print('S34_CHUNKS', json.dumps(res))
result = res
