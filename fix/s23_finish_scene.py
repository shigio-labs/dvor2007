exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'common','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s23'
# Clip times are measured from the generated animation tracks, not stretched to an arbitrary cooldown.
profiles={
 'fox':('Left_Jab_from_Guard',.10,1.30,.50,1.05,110),
 'raccoon':('Elbow_Strike',.15,1.05,.60,1.,100),
 'hyena':('SPECIAL',.08,1.35,.50,.95,115),
 'hare':('Rising_Flying_Kick',0,1.5,.50,1.,125),
 'skunk':('Step_Forward_and_Push',.10,1.20,.60,1.,120),
 'cat_v1':('Kick_a_Soccer_Ball',.05,1.50,.64,1.,112),
 'cat_v2_fursuit':('Kick_a_Soccer_Ball',.05,1.50,.64,1.07,112),
 'bear_v1':('Push_and_Walk_Forward',.12,1.5,.82,.9,125),
 'bear_v2_fursuit':('Push_and_Walk_Forward',.12,1.5,.82,.95,125)}
for a in all_actors():
 if not isinstance(a,unreal.DvorEnemy):continue
 role=label(a).split('_Enemy_')[-1];clip,start,end,contact,rate,reach=profiles[role];base='/Game/Dvor2007/Characters/Furries/'+role
 attack=EAL.load_asset(base+'/Anims/'+('A_Hyena_Jab' if role=='hyena' else 'A_'+role+'_'+clip))
 a.set_editor_property('attack_anim',attack)
 if role=='hyena':a.set_editor_property('hit_anim',EAL.load_asset(base+'/Anims/A_Hyena_Hit'));a.set_editor_property('idle_anim',EAL.load_asset(base+'/Anims/A_hyena_CrouchLookAroundBow'))
 for prop,val in [('attack_start_time',start),('attack_end_time',end),('attack_contact_time',contact),('attack_play_rate',rate),('attack_range',reach)]:a.set_editor_property(prop,val)
 if role=='skunk':a.set_editor_property('retreat_anim',EAL.load_asset(base+'/Anims/A_skunk_Walk_Backward'))
 if role.startswith('cat'):a.set_editor_property('retreat_anim',EAL.load_asset(base+'/Anims/A_'+role+'_Cautious_Crouch_Walk_Backward'))
 print(role,attack.get_name(),start,end,contact)
save20()
# Measure the actual imported foot in camera coordinates for visual/contact validation.
a=EAL.load_asset('/Game/Dvor2007/Characters/Player/A_KickFP')
for t in [0,.2,.26,.30,.34,.4,.55,.75]:
 pose=unreal.AnimPoseExtensions.get_anim_pose_at_time(a,t,unreal.AnimPoseEvaluationOptions())
 pt=unreal.AnimPoseExtensions.get_bone_pose(pose,'RightFoot',unreal.AnimPoseSpaces.WORLD).translation
 print('foot',t,tuple(round(v,1) for v in [pt.y+27,-pt.x,pt.z-142]))
print('S23_FINAL_SCENE_OK')
