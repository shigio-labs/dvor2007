import unreal,os,json
AT=unreal.AssetToolsHelpers.get_asset_tools();EA=unreal.EditorAssetLibrary
role21=globals().get('role21','fox')
dest='/Game/Dvor2007/Characters/Furries/'+role21
tasks=[]
if not EA.does_asset_exist(dest+'/SK_'+role21):
    t=unreal.AssetImportTask();t.filename='D:/asset/meshy/furries/'+role21+'/rigged.fbx';t.destination_path=dest;t.destination_name='SK_'+role21;t.automated=True;t.save=True;t.replace_existing=False
    ui=unreal.FbxImportUI();ui.set_editor_property('automated_import_should_detect_type',False);ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;ui.import_as_skeletal=True;ui.import_mesh=True;ui.import_animations=False;ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=True
    t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t]);print('mesh',t.imported_object_paths)
mesh=EA.load_asset(dest+'/SK_'+role21)
for s in ['base_color','normal','roughness','metallic']:
    t=unreal.AssetImportTask();t.filename='D:/asset/meshy/furries/'+role21+'/tex_'+s+'.png';t.destination_path=dest;t.destination_name='T_'+role21+'_'+s;t.automated=True;t.save=True;tasks.append(t)
AT.import_asset_tasks(tasks)
t=unreal.AssetImportTask();t.filename='D:/asset/meshy/furries/'+role21+'/anim_pack.fbx';t.destination_path=dest+'/Anims';t.destination_name='A_'+role21;t.automated=True;t.save=True
ui=unreal.FbxImportUI();ui.set_editor_property('automated_import_should_detect_type',False);ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.skeleton=mesh.skeleton;ui.import_materials=False;ui.import_textures=False
t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t]);print('anims',t.imported_object_paths)

