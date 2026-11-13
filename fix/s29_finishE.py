exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
def imp(n,sk,anim=False):
 opt=unreal.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION if anim else unreal.FBXImportType.FBXIT_SKELETAL_MESH
 opt.import_mesh=not anim;opt.import_animations=anim;opt.import_as_skeletal=True;opt.import_materials=False;opt.import_textures=False;opt.create_physics_asset=False;opt.skeleton=sk
 t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/'+n+'.fbx';t.destination_path=base;t.destination_name=n;t.automated=True;t.save=True;t.options=opt;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t]);return EA.load_asset(base+'/'+n)
sk=EA.load_asset('/Game/Dvor2007/Characters/Furries/hyena/SK_hyena')
a=imp('A_hyena_Alert29',sk.skeleton,True)
ev=unreal.AnimPoseEvaluationOptions();ev.should_retarget=False;ev.evaluation_type=unreal.AnimDataEvalType.RAW
poses=[unreal.AnimPoseExtensions.get_anim_pose_at_time(a,i/30,ev) for i in range(91)]
for bone in ['Armature','Hips']:
 keys=[unreal.AnimPoseExtensions.get_bone_pose(p,bone,unreal.AnimPoseSpaces.LOCAL) for p in poses]
 if keys[0].scale3d.x<.02:
  a.controller.open_bracket('Normalize units');a.controller.set_bone_track_keys(bone,[k.translation*100 for k in keys],[k.rotation for k in keys],[k.scale3d*100 for k in keys]);a.controller.close_bracket()
a.set_editor_property('enable_root_motion',False);EA.save_loaded_asset(a,False);EA.save_loaded_asset(sk.skeleton,False)
old=EA.load_asset(base+'/SK_NeighbourB');new=imp('SK_NeighbourC',old.skeleton)
scarf=mat('M_S29_Headscarf',(.17,.045,.026),.95)
ML.set_material_usage(scarf,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH);scarf.set_editor_property('two_sided',True);ML.recompile_material(scarf);EA.save_loaded_asset(scarf,False)
slots=list(new.materials)
for i,s in enumerate(slots):
 path=base+'/'+str(s.material_slot_name);s.material_interface=EA.load_asset(path);assert s.material_interface,path;slots[i]=s
new.materials=slots;EA.save_loaded_asset(new,False);EA.save_loaded_asset(old.skeleton,False)
for n in ['S29_Neighbour_Nina','S29_Neighbour_Valya']:
 a=aa[n];a.modify();c=a.skeletal_mesh_component;c.modify();c.set_skeletal_mesh_asset(new)
 c.override_animation_data(EA.load_asset(base+'/A_NeighbourB_Sit'),True,True,2.5 if 'Valya' in n else 0,1)
 if 'Valya' in n:
  for i,s in enumerate(new.materials):
   if 'Clothes' in str(s.material_slot_name):c.set_material(i,EA.load_asset(base+'/M_ValyaJacket'))
   if 'Headscarf' in str(s.material_slot_name):c.set_material(i,mat('M_S29_ScarfOlive',(.12,.15,.09),.95))
for p in ['/Game/Dvor2007/Characters/Player/SK_Player','/Game/Dvor2007/Characters/Sasha/SK_Sasha',base+'/SK_Sasha29']:
 m=EA.load_asset(p);m.skeleton.modify();EA.save_loaded_asset(m.skeleton,False)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('FINISH_E_SAVED')
