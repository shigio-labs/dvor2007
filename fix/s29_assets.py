import unreal,os,json
EA=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();ML=unreal.MaterialEditingLibrary
src='D:/dvor2007_work/auto/s29/generated';base='/Game/Dvor2007/Prologue29'
def imp(file,name,opt=None):
 if EA.does_asset_exist(base+'/'+name):return EA.load_asset(base+'/'+name)
 t=unreal.AssetImportTask();t.filename=src+'/'+file;t.destination_path=base;t.destination_name=name;t.automated=True;t.save=True;t.replace_existing=False
 if opt:t.options=opt;t.factory=unreal.FbxFactory()
 AT.import_asset_tasks([t]);print('IMPORTED',name,t.imported_object_paths);return EA.load_asset(base+'/'+name)
def opts(typ,sk=None):
 o=unreal.FbxImportUI();o.automated_import_should_detect_type=False;o.mesh_type_to_import=typ;o.import_mesh=typ!=unreal.FBXImportType.FBXIT_ANIMATION;o.import_as_skeletal=typ!=unreal.FBXImportType.FBXIT_STATIC_MESH;o.import_animations=typ==unreal.FBXImportType.FBXIT_ANIMATION;o.import_materials=False;o.import_textures=False;o.create_physics_asset=False
 if sk:o.skeleton=sk
 if typ==unreal.FBXImportType.FBXIT_STATIC_MESH:o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=False
 return o
checkout=imp('SM_S29_Checkout.fbx','SM_S29_Checkout',opts(unreal.FBXImportType.FBXIT_STATIC_MESH));assert checkout
for i,s in enumerate(checkout.static_materials):checkout.set_material(i,EA.load_asset('/Game/Dvor2007/Shop26/Materials/'+str(s.material_slot_name)))
EA.save_loaded_asset(checkout,False)
sasha0=EA.load_asset('/Game/Dvor2007/Characters/Sasha/SK_Sasha')
sasha=imp('SK_Sasha29.fbx','SK_Sasha29',opts(unreal.FBXImportType.FBXIT_SKELETAL_MESH,sasha0.skeleton));assert sasha
slots=list(sasha.materials)
for i,s in enumerate(slots):s.material_interface=EA.load_asset('/Game/Dvor2007/Characters/Sasha/M_Sasha');slots[i]=s
sasha.materials=slots;EA.save_loaded_asset(sasha,False)
anim=imp('anim_cashier_checkout.fbx','A_Sasha_Checkout29',opts(unreal.FBXImportType.FBXIT_ANIMATION,sasha0.skeleton));assert anim
opt=unreal.AnimPoseEvaluationOptions();opt.should_retarget=False;opt.evaluation_type=unreal.AnimDataEvalType.RAW
poses=[unreal.AnimPoseExtensions.get_anim_pose_at_time(anim,i/30,opt) for i in range(151)]
for bone in ['Armature','Hips']:
 keys=[unreal.AnimPoseExtensions.get_bone_pose(p,bone,unreal.AnimPoseSpaces.LOCAL) for p in poses]
 if keys[0].scale3d.x<.02:
  anim.controller.open_bracket('Normalize root units');assert anim.controller.set_bone_track_keys(bone,[k.translation*100 for k in keys],[k.rotation for k in keys],[k.scale3d*100 for k in keys]);anim.controller.close_bracket()
anim.set_editor_property('enable_root_motion',False);anim.set_editor_property('force_root_lock',False);EA.save_loaded_asset(anim,False)
def material(row):
 n=row['name'];m=EA.load_asset(base+'/'+n)
 if not m:m=AT.create_asset(n,base,unreal.Material,unreal.MaterialFactoryNew())
 m.modify();ML.delete_all_material_expressions(m)
 def ex(c):return ML.create_material_expression(m,c)
 if row.get('texture'):
  tex=imp(os.path.basename(row['texture']),'T_'+n);t=ex(unreal.MaterialExpressionTextureSample);t.texture=tex
  ML.connect_material_property(t,'RGB',unreal.MaterialProperty.MP_BASE_COLOR)
  if row.get('alpha'):m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);m.set_editor_property('two_sided',True);ML.connect_material_property(t,'A',unreal.MaterialProperty.MP_OPACITY_MASK)
 else:
  t=ex(unreal.MaterialExpressionConstant3Vector);t.constant=unreal.LinearColor(*row['color'],1);ML.connect_material_property(t,'',unreal.MaterialProperty.MP_BASE_COLOR)
 c=ex(unreal.MaterialExpressionConstant);c.r=.78;ML.connect_material_property(c,'',unreal.MaterialProperty.MP_ROUGHNESS)
 ML.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH);ML.recompile_material(m);EA.save_loaded_asset(m,False);return m
mats={r['name']:material(r) for r in json.load(open(src+'/civilians_materials.json'))}
for kind in ['Neighbour','Mechanic']:
 sk=imp('SK_'+kind+'.fbx','SK_'+kind,opts(unreal.FBXImportType.FBXIT_SKELETAL_MESH));assert sk
 slots=list(sk.materials)
 for i,s in enumerate(slots):s.material_interface=mats[str(s.material_slot_name)];slots[i]=s
 sk.materials=slots;EA.save_loaded_asset(sk,False)
 for n in ['Idle','Sit','Repair','Walk']:
  a=imp('A_'+kind+'_'+n+'.fbx','A_'+kind+'_'+n,opts(unreal.FBXImportType.FBXIT_ANIMATION,sk.skeleton));a.set_editor_property('enable_root_motion',False);a.set_editor_property('force_root_lock',False);EA.save_loaded_asset(a,False)
print('BOUND_SASHA',sasha.get_bounds(),'CIVILIANS',[EA.load_asset(base+'/SK_'+k).get_bounds() for k in ['Neighbour','Mechanic']])
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
