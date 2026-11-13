import unreal
EA=unreal.EditorAssetLibrary;es=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in es.get_all_level_actors():
 if a.get_actor_label().startswith('S29_WindowResident'):
  c=a.skeletal_mesh_component;c.set_update_animation_in_editor(True);print(a.get_actor_label(),c.get_skeletal_mesh_asset().get_path_name(),c.get_editor_property('animation_data'))
ev=unreal.AnimPoseEvaluationOptions();ev.should_retarget=False;ev.evaluation_type=unreal.AnimDataEvalType.RAW
for kind in ['NeighbourB','MechanicB']:
 a=EA.load_asset('/Game/Dvor2007/Prologue29/A_'+kind+'_Walk');p=unreal.AnimPoseExtensions.get_anim_pose_at_time(a,.5,ev)
 print(kind,unreal.AnimPoseExtensions.get_bone_names(p)[:8])
 for b in unreal.AnimPoseExtensions.get_bone_names(p)[:3]:print(b,unreal.AnimPoseExtensions.get_bone_pose(p,b,unreal.AnimPoseSpaces.LOCAL))
