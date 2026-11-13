exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'common','exec'))
import os,json
S18_OUT=r'D:\dvor2007_work\auto\s23'
for role21 in ['hare','skunk','cat_v1','cat_v2_fursuit','bear_v1']:
    exec(compile(open(r'E:\dvor2007\fix\s21_import_enemies.py',encoding='utf-8-sig').read(),'import','exec'))
src=open(r'E:\dvor2007\fix\s21_character_materials.py',encoding='utf-8-sig').read().replace("['fox','raccoon','hyena','bear_v2_fursuit']","['hare','skunk','cat_v1','cat_v2_fursuit','bear_v1']")
exec(compile(src,'materials','exec'))
base='/Game/Dvor2007/Characters/Player'
ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;ui.import_as_skeletal=True;ui.import_mesh=True;ui.import_animations=False;ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=False;ui.skeleton=EAL.load_asset(base+'/SK_Player').skeleton
t=unreal.AssetImportTask();t.filename='E:/dvor2007/fix/s23_generated/SK_KickLeg.fbx';t.destination_path=base;t.destination_name='SK_KickLeg';t.automated=True;t.save=True;t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
leg=EAL.load_asset(base+'/SK_KickLeg');leg.set_editor_property('materials',EAL.load_asset(base+'/SK_Player').get_editor_property('materials'));EAL.save_loaded_asset(leg,False)
ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.skeleton=leg.skeleton
t=unreal.AssetImportTask();t.filename='E:/dvor2007/fix/s23_generated/A_KickFP.fbx';t.destination_path=base;t.destination_name='A_KickFP';t.automated=True;t.save=True;t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
print('S23_IMPORT_DONE')
