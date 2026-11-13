import unreal, json, os
EA=unreal.EditorAssetLibrary
AT=unreal.AssetToolsHelpers.get_asset_tools()
MEL=unreal.MaterialEditingLibrary
BASE='/Game/Dvor2007/Characters/Sasha'
SRC='D:/asset/meshy/npc_sasha/'
OUT='D:/dvor2007_work/auto/s28'
os.makedirs(OUT,exist_ok=True)
def task(file,name,options=None):
    t=unreal.AssetImportTask()
    t.filename=SRC+file;t.destination_path=BASE;t.destination_name=name
    t.automated=True;t.save=True;t.replace_existing=False
    if options:t.options=options;t.factory=unreal.FbxFactory()
    AT.import_asset_tasks([t])
    print('IMPORTED',t.imported_object_paths)
if not EA.does_asset_exist(BASE+'/SK_Sasha'):
    ui=unreal.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH
    ui.import_as_skeletal=True;ui.import_mesh=True;ui.import_animations=False
    ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=False
    task('rigged.fbx','SK_Sasha',ui)
sk=EA.load_asset(BASE+'/SK_Sasha')
assert sk, 'Sasha skeletal mesh was not imported'
for typ in ['base_color','normal','roughness','metallic']:
    if not EA.does_asset_exist(BASE+'/T_Sasha_'+typ):task('tex_'+typ+'.png','T_Sasha_'+typ)
existing=EA.list_assets(BASE,True,False)
for file,n in [('anim_pack.fbx','A_Sasha'),('anim_cashier_checkout.fbx','A_Sasha_Checkout')]:
    if any(p.split('/')[-1].startswith(n+'_') for p in existing) if n=='A_Sasha' else any('A_Sasha_Checkout' in p for p in existing):continue
    ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False
    ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION
    ui.import_mesh=False;ui.import_animations=True;ui.skeleton=sk.skeleton
    ui.import_materials=False;ui.import_textures=False
    task(file,n,ui)
m=EA.load_asset(BASE+'/M_Sasha')
if not m:m=AT.create_asset('M_Sasha',BASE,unreal.Material,unreal.MaterialFactoryNew())
m.modify();MEL.delete_all_material_expressions(m)
for suf,prop in [('base_color',unreal.MaterialProperty.MP_BASE_COLOR),('normal',unreal.MaterialProperty.MP_NORMAL),('roughness',unreal.MaterialProperty.MP_ROUGHNESS),('metallic',unreal.MaterialProperty.MP_METALLIC)]:
    tex=EA.load_asset(BASE+'/T_Sasha_'+suf);tex.modify()
    if suf!='base_color':
        tex.srgb=False
        tex.compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP if suf=='normal' else unreal.TextureCompressionSettings.TC_MASKS
    EA.save_loaded_asset(tex,False)
    sam=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if suf=='base_color' else (unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if suf=='normal' else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    e=MEL.create_material_expression(m,unreal.MaterialExpressionTextureSample)
    e.texture=tex;e.sampler_type=sam
    MEL.connect_material_property(e,'RGB' if suf in ['normal','base_color'] else 'R',prop)
MEL.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
MEL.recompile_material(m);EA.save_loaded_asset(m,False)
sk.modify();slots=[]
for slot in list(sk.materials):slot.material_interface=m;slots.append(slot)
sk.materials=slots;EA.save_loaded_asset(sk,False)
anims=[]
for path in EA.list_assets(BASE,True,False):
    a=EA.load_asset(path)
    if isinstance(a,unreal.AnimSequence):
        a.modify();a.set_editor_property('enable_root_motion',False);a.set_editor_property('force_root_lock',False)
        EA.save_loaded_asset(a,False)
        anims.append({'path':a.get_path_name(),'length':a.get_play_length(),'skeleton':a.get_editor_property('skeleton').get_path_name()})
json.dump({'mesh':sk.get_path_name(),'anims':anims},open(OUT+'/import.json','w'),indent=2)
print('SASHA_IMPORT_DONE',json.dumps(anims))
