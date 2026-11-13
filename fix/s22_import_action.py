exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
AT=unreal.AssetToolsHelpers.get_asset_tools();src='E:/dvor2007/fix/s22_generated/'
def imp(file,path,name,opts=None):
 t=unreal.AssetImportTask();t.filename=src+file;t.destination_path=path;t.destination_name=name;t.automated=True;t.save=True;t.replace_existing=True
 if opts:t.options=opts;t.factory=unreal.FbxFactory()
 AT.import_asset_tasks([t]);print(t.imported_object_paths)
ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.skeleton=EAL.load_asset('/Game/Dvor2007/Characters/Player/SK_Player').skeleton
imp('player_kick.fbx','/Game/Dvor2007/Characters/Player','A_Kick',ui)
a=EAL.load_asset('/Game/Dvor2007/Characters/Player/A_Kick');a.set_editor_property('force_root_lock',True);a.set_editor_property('enable_root_motion',False);EAL.save_loaded_asset(a,False)
for name,file in [('SM_AKM','SM_AKM.fbx'),('SM_Cigarette','SM_Cigarette.fbx')]:
 ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;ui.import_mesh=True;ui.import_materials=False;ui.import_textures=False;ui.static_mesh_import_data.combine_meshes=True
 imp(file,'/Game/Dvor2007/Weapons',name,ui)
for name,file in [('M_AKM','AKM_albedo.png'),('M_Cigarette','T_Cig_Color.png')]:
 imp(file,'/Game/Dvor2007/Weapons','T_'+name)
 m=material21(name);t=ex20(m,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset('/Game/Dvor2007/Weapons/T_'+name));output20(t,m,MP.MP_BASE_COLOR,'RGB');output20(constant20(m,.72),m,MP.MP_ROUGHNESS);finish20(m)
 mesh=EAL.load_asset('/Game/Dvor2007/Weapons/'+('SM_AKM'if name=='M_AKM'else'SM_Cigarette'))
 for i in range(len(mesh.static_materials)):mesh.set_material(i,m)
 EAL.save_loaded_asset(mesh,False);print(mesh.get_name(),mesh.get_bounds())
imp('AKM_shot.wav','/Game/Dvor2007/Weapons','S_AKM')
