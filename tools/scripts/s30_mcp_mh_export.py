# Stage 30c (MCP): export the MetaHuman template body (hands with real knuckles/nails) + skin textures from the plugin,
# so the project can use them without keeping the MetaHuman plugins enabled (they invalidate every cached shader).
import unreal, json, os
EA = unreal.EditorAssetLibrary
OUT = 'D:/asset/metahuman/'
os.makedirs(OUT, exist_ok=True)
res = {}
sk = EA.load_asset('/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body')
assert sk, 'no SKM_Body'
skel = sk.get_editor_property('skeleton')
res['skeleton'] = skel.get_path_name() if skel else None
b = sk.get_bounds(); res['bounds'] = [b.box_extent.x, b.box_extent.y, b.box_extent.z, b.origin.z]
res['materials'] = [(str(m.material_slot_name), m.material_interface.get_path_name() if m.material_interface else None) for m in sk.materials]
try:
    names = [str(n) for n in unreal.SkeletalMeshEditorSubsystem().get_bone_names(sk)] if hasattr(unreal.SkeletalMeshEditorSubsystem(), 'get_bone_names') else []
except Exception as e:
    names = ['err ' + str(e)]
want = ['root', 'pelvis', 'head', 'neck_01', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'index_metacarpal_r', 'index_01_r', 'index_02_r', 'index_03_r',
        'middle_01_r', 'ring_01_r', 'ring_02_r', 'pinky_01_r', 'pinky_02_r', 'thumb_01_r', 'thumb_02_r', 'thumb_03_r', 'thigh_l', 'thigh_r']
res['bone_count'] = len(names); res['missing_bones'] = [w for w in want if names and w not in names]
# FBX of the body (skeleton + skin weights)
t = unreal.AssetExportTask(); t.object = sk; t.filename = OUT + 'SKM_MH_Body.fbx'; t.automated = True; t.prompt = False; t.replace_identical = True
t.exporter = unreal.SkeletalMeshExporterFBX()
res['fbx'] = unreal.Exporter.run_asset_export_task(t)
# textures used for the skin (template greys carry pores/creases; the micro normal adds the fine skin grain)
tex = {}
for p in ['/MetaHumanCharacter/Textures/T_Gray_Body_D', '/MetaHumanCharacter/Textures/T_Gray_Body_R', '/MetaHumanCharacter/Textures/T_Gray_N',
          '/MetaHumanCharacter/Textures/T_SkinMicroNormal', '/MetaHumanCharacter/Textures/T_MH_BentNormal_AO']:
    a = EA.load_asset(p)
    if not a: tex[p] = 'missing'; continue
    ok = False
    for ext in ('.png', '.tga'):
        e = unreal.AssetExportTask(); e.object = a; e.filename = OUT + a.get_name() + ext; e.automated = True; e.prompt = False; e.replace_identical = True
        try:
            ok = unreal.Exporter.run_asset_export_task(e)
        except Exception as ex:
            ok = False
        if ok and os.path.exists(e.filename):
            tex[p] = e.filename; break
    if not ok: tex[p] = 'export failed'
res['textures'] = tex
# body material details (which textures/params the template uses)
mi = sk.materials[0].material_interface if sk.materials else None
if mi:
    MEL = unreal.MaterialEditingLibrary
    try:
        res['mat_tex'] = {str(n): (MEL.get_material_instance_texture_parameter_value(mi, n).get_path_name() if MEL.get_material_instance_texture_parameter_value(mi, n) else None)
                          for n in MEL.get_texture_parameter_names(mi)} if isinstance(mi, unreal.MaterialInstance) else 'not an instance'
    except Exception as ex:
        res['mat_tex'] = str(ex)
print('S30_MH_EXPORT', json.dumps(res, ensure_ascii=False))
