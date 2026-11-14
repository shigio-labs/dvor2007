# Stage 37b (editor, through MCP): import the rigged animals as skeletal meshes.
#   /Game/Dvor2007/Environment/S37/Animals/Rigged/SK_S37_cat_sit, SK_S37_cat_walk, SK_S37_dog (+ skeletons)
# The material is the stage 37 vertex-colour one (usage with skeletal meshes switched on).
import json, unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
res = {'errors': [], 'meshes': {}}
BASE = '/Game/Dvor2007/Environment/S37'
mat = EA.load_asset(BASE + '/M_S37_VertexColor')
if not mat:
    res['errors'].append('no M_S37_VertexColor')
else:
    try:
        changed = MEL.set_material_usage(mat, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
        res['usage'] = str(changed)
        MEL.recompile_material(mat); EA.save_loaded_asset(mat, False)
    except Exception as ex:
        res['errors'].append('usage %r' % (ex,))
dest = BASE + '/Animals/Rigged'
for name in ('cat_sit', 'cat_walk', 'dog'):
    opt = unreal.FbxImportUI()
    opt.import_mesh = True; opt.import_as_skeletal = True; opt.import_materials = False; opt.import_textures = False; opt.import_animations = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    opt.create_physics_asset = False
    sk = opt.skeletal_mesh_import_data
    sk.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    sk.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    t = unreal.AssetImportTask()
    t.filename = 'D:/dvor2007_work/gen/s37b_rig/SK_S37_%s.fbx' % name
    t.destination_path = dest; t.destination_name = 'SK_S37_' + name
    t.automated = True; t.replace_existing = True; t.save = True; t.options = opt
    try:
        AT.import_asset_tasks([t])
    except Exception as ex:
        res['errors'].append('%s %r' % (name, ex)); continue
    mesh = EA.load_asset(dest + '/SK_S37_' + name)
    if not isinstance(mesh, unreal.SkeletalMesh):
        res['errors'].append('no skeletal mesh for %s (%s)' % (name, type(mesh).__name__)); continue
    mats = mesh.get_editor_property('materials')
    new = []
    for m in mats:
        m.set_editor_property('material_interface', mat); new.append(m)
    mesh.set_editor_property('materials', new)
    EA.save_loaded_asset(mesh, False)
    b = mesh.get_bounds()
    skel = mesh.get_editor_property('skeleton')
    res['meshes'][name] = {'slots': len(new), 'origin': [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)],
                           'extent': [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)],
                           'skeleton': skel.get_name() if skel else None}
print('S37B_RIGS', json.dumps(res))
result = res
