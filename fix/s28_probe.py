import unreal,json
EA=unreal.EditorAssetLibrary
base='/Game/Dvor2007/Characters/Sasha'
sk=EA.load_asset(base+'/SK_Sasha')
o=unreal.AnimPoseEvaluationOptions();o.optional_skeletal_mesh=sk
o.extract_root_motion=False;o.incorporate_root_motion_into_pose=True
data={}
for key in ['Idle','Checkout','Stand_and_Chat','Wave_One_Hand']:
    anim=EA.load_asset(base+'/A_Sasha_'+key)
    frames=[]
    for time in ([0,.4,.8,1.2,1.8,2.4,3,3.6,4.2,4.6,5] if key=='Checkout' else [0,1,2]):
        pose=unreal.AnimPoseExtensions.get_anim_pose_at_time(anim,time,o)
        bones={}
        for name in ['Hips','Head','headfront','LeftHand','RightHand','LeftFoot','RightFoot']:
            b=unreal.AnimPoseExtensions.get_bone_pose(pose,name,unreal.AnimPoseSpaces.WORLD)
            bones[name]=[round(v,2) for v in b.translation.to_tuple()]
        frames.append({'time':time,'bones':bones})
    data[key]={'length':anim.get_play_length(),'frames':frames}
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
for a in actors:
    if a.get_actor_label() in ['S26_Till','S26_CashierBadge','S26_Checkout']:
        print('ACTOR',a.get_actor_label(),a.get_actor_transform())
        if a.get_actor_label()=='S26_Till':print('CASHIER',a.get_editor_property('cashier').get_relative_transform())
json.dump(data,open('D:/dvor2007_work/auto/s28/poses.json','w'),indent=2)
print(json.dumps(data))
