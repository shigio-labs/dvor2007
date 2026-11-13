import unreal
a=unreal.load_asset('/Game/Dvor2007/Characters/Sasha/A_Sasha_Checkout')
opts=unreal.AnimPoseEvaluationOptions()
opts.should_retarget=False
opts.evaluation_type=unreal.AnimDataEvalType.RAW
poses=[unreal.AnimPoseExtensions.get_anim_pose_at_time(a,i/30,opts) for i in range(151)]
for bone in ['Armature','Hips']:
    keys=[unreal.AnimPoseExtensions.get_bone_pose(p,bone,unreal.AnimPoseSpaces.LOCAL) for p in poses]
    print('BEFORE',bone,keys[0])
    if keys[0].scale3d.x<.02:
        a.controller.open_bracket('Normalize cashier exported root units')
        assert a.controller.set_bone_track_keys(bone,[k.translation*100 for k in keys],[k.rotation for k in keys],[k.scale3d*100 for k in keys])
        a.controller.close_bracket()
a.set_editor_property('enable_root_motion',False)
a.set_editor_property('force_root_lock',False)
unreal.EditorAssetLibrary.save_loaded_asset(a,False)
print('Saved normalized checkout')
