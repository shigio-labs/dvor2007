import unreal
EA=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();base='/Game/Dvor2007/Prologue29'
ES=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);aa={a.get_actor_label():a for a in ES.get_all_level_actors()}
for kind in ['hyena','fox']:
 sk=EA.load_asset('/Game/Dvor2007/Characters/Furries/'+kind+'/SK_'+kind)
 opt=unreal.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;opt.import_mesh=False;opt.import_animations=True;opt.import_as_skeletal=True;opt.import_materials=False;opt.import_textures=False;opt.skeleton=sk.skeleton
 t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/A_'+kind+'_Gadget29.fbx';t.destination_path=base;t.destination_name='A_'+kind+'_Gadget29';t.automated=True;t.save=True;t.options=opt;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
 a=EA.load_asset(base+'/'+t.destination_name)
 ev=unreal.AnimPoseEvaluationOptions();ev.should_retarget=False;ev.evaluation_type=unreal.AnimDataEvalType.RAW
 poses=[unreal.AnimPoseExtensions.get_anim_pose_at_time(a,i/30,ev) for i in range(121)]
 for bone in ['Armature','Hips']:
  keys=[unreal.AnimPoseExtensions.get_bone_pose(p,bone,unreal.AnimPoseSpaces.LOCAL) for p in poses]
  if keys[0].scale3d.x<.02:
   a.controller.open_bracket('Normalize units');a.controller.set_bone_track_keys(bone,[k.translation*100 for k in keys],[k.rotation for k in keys],[k.scale3d*100 for k in keys]);a.controller.close_bracket()
 a.set_editor_property('enable_root_motion',False);EA.save_loaded_asset(a,False);EA.save_loaded_asset(sk.skeleton,False)
for n,p,yaw in [('Fox',(550,-4887,2),-90),('Hyena',(600,-4915,2),180),('Cat',(475,-4820,2),-55),('Raccoon',(708,-4780,2),155)]:
 a=aa['S29_Encounter_'+n];a.modify();a.set_actor_location(unreal.Vector(*p),False,True);a.set_actor_rotation(unreal.Rotator(yaw=yaw),False)
for n,a in aa.items():
 if 'S29Spinner' in [str(t) for t in a.tags]:a.modify();a.set_actor_location(unreal.Vector(600,-4887,106),False,True)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('CAST_READY')
