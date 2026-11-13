exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
AT=unreal.AssetToolsHelpers.get_asset_tools()
dest='/Game/Dvor2007/Characters/Player';src='D:/asset/meshy/player/'
def task(file,name,options=None):
 t=unreal.AssetImportTask();t.filename=src+file;t.destination_path=dest;t.destination_name=name;t.automated=True;t.save=True;t.replace_existing=False
 if options:t.options=options;t.factory=unreal.FbxFactory()
 AT.import_asset_tasks([t]);print(t.imported_object_paths)
if not EAL.does_asset_exist(dest+'/SK_Player'):
 ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;ui.import_as_skeletal=True;ui.import_mesh=True;ui.import_animations=False;ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=True
 task('rigged.fbx','SK_Player',ui)
sk=EAL.load_asset(dest+'/SK_Player')
for typ in ['base_color','normal','roughness','metallic']:task('tex_'+typ+'.png','T_Player_'+typ)
for file,n in [('anim_pack.fbx','A_Player'),('basic_walking.fbx','A_Walk'),('basic_running.fbx','A_Run')]:
 ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.skeleton=sk.skeleton;ui.import_materials=False;ui.import_textures=False
 task(file,n,ui)
m=material21('M_Player')
for suf,prop in [('base_color',MP.MP_BASE_COLOR),('normal',MP.MP_NORMAL),('roughness',MP.MP_ROUGHNESS),('metallic',MP.MP_METALLIC)]:
 tex=EAL.load_asset(dest+'/T_Player_'+suf)
 if suf!='base_color':tex.srgb=False;tex.compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP if suf=='normal' else unreal.TextureCompressionSettings.TC_MASKS
 EAL.save_loaded_asset(tex,False)
 sam=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if suf=='base_color' else (unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if suf=='normal' else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
 e=ex20(m,unreal.MaterialExpressionTextureSample,texture=tex,sampler_type=sam);output20(e,m,prop,'RGB' if suf in ['normal','base_color'] else 'R')
finish20(m)
slots=[]
for slot in list(sk.materials):slot.material_interface=m;slots.append(slot)
sk.materials=slots;EAL.save_loaded_asset(sk,False)
for path in EAL.list_assets(dest,True,False):
 a=EAL.load_asset(path)
 if isinstance(a,unreal.AnimSequence):a.force_root_lock=True;a.enable_root_motion=False;EAL.save_loaded_asset(a,False)
print('PLAYER_ASSETS',list(EAL.list_assets(dest,True,False)))
