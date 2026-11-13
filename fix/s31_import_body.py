import unreal,json
ea=unreal.EditorAssetLibrary
ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False
ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_as_skeletal=True;ui.import_mesh=False;ui.import_animations=True
ui.import_materials=False;ui.import_textures=False
ui.skeleton=ea.load_asset('/Game/Dvor2007/Characters/Sasha/SK_Sasha_Skeleton')
t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s31/A_Sasha_HelloBody31.fbx';t.destination_path='/Game/Dvor2007/Characters/Sasha31';t.destination_name='A_Sasha_HelloBody31';t.automated=True;t.save=True;t.replace_existing=True;t.options=ui;t.factory=unreal.FbxFactory()
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
a=ea.load_asset('/Game/Dvor2007/Characters/Sasha31/A_Sasha_HelloBody31');assert a
a.set_editor_property('enable_root_motion',False);ea.save_loaded_asset(a,False)
print('HELLO_BODY',a.get_path_name(),a.get_play_length())
