import unreal,json
EA=unreal.EditorAssetLibrary;ML=unreal.MaterialEditingLibrary
base='/Game/Dvor2007/Prologue29'
def node(m,c):return ML.create_material_expression(m,c)
for kind,tint in [('NeighbourB',(.58,.53,.46)),('MechanicB',(.09,.07,.05))]:
 m=EA.load_asset(base+'/M_S29_'+kind+'_Hair');m.modify();ML.delete_all_material_expressions(m)
 t=node(m,unreal.MaterialExpressionTextureSample);t.texture=EA.load_asset(base+'/T_M_S29_'+kind+'_Hair')
 dot=node(m,unreal.MaterialExpressionDotProduct);w=node(m,unreal.MaterialExpressionConstant3Vector);w.constant=unreal.LinearColor(.299,.587,.114,1)
 assert ML.connect_material_expressions(t,'RGB',dot,'A')
 assert ML.connect_material_expressions(w,'',dot,'B')
 c=node(m,unreal.MaterialExpressionConstant3Vector);c.constant=unreal.LinearColor(*tint,1)
 mul=node(m,unreal.MaterialExpressionMultiply)
 assert ML.connect_material_expressions(dot,'',mul,'A');assert ML.connect_material_expressions(c,'',mul,'B')
 assert ML.connect_material_property(mul,'',unreal.MaterialProperty.MP_BASE_COLOR)
 assert ML.connect_material_property(t,'A',unreal.MaterialProperty.MP_OPACITY_MASK)
 r=node(m,unreal.MaterialExpressionConstant);r.r=.85;ML.connect_material_property(r,'',unreal.MaterialProperty.MP_ROUGHNESS)
 m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);m.set_editor_property('two_sided',True)
 ML.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH);ML.recompile_material(m);EA.save_loaded_asset(m,False)
ES=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);aa={a.get_actor_label():a for a in ES.get_all_level_actors()}
a=aa['S29_Encounter_Cat'];a.modify();a.set_actor_rotation(unreal.Rotator(yaw=-135),False)
# Load both source and revised meshes first, then persist their actual skeletons.
# Loading an earlier mesh can extend a skeleton which a later save must include.
skels={}
for p in ['/Game/Dvor2007/Characters/Player/SK_Player','/Game/Dvor2007/Characters/Sasha/SK_Sasha',base+'/SK_Sasha29']:
 m=EA.load_asset(p)
 if m:skels[m.skeleton.get_path_name()]=m.skeleton
for p,s in skels.items():s.modify();EA.save_loaded_asset(s,False);print('SAVED_SKELETON',p)
ev=unreal.AnimPoseEvaluationOptions();ev.should_retarget=False;ev.evaluation_type=unreal.AnimDataEvalType.RAW
for path in ['/Game/Dvor2007/Characters/Furries/hyena/S24/A_hyena_idle_anim',base+'/A_hyena_Gadget29']:
 a=EA.load_asset(path);pose=unreal.AnimPoseExtensions.get_anim_pose_at_time(a,0.,ev)
 print('HYENA',path)
 for b in ['Armature','Hips','Spine02','Head']:
  print(b,unreal.AnimPoseExtensions.get_bone_pose(pose,b,unreal.AnimPoseSpaces.WORLD).export_text())
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('FINISH_D_SAVED')
