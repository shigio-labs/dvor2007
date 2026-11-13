import unreal
# Run after s28_import_sasha.py has completed. Do not reimport here: that would
# restore the erroneous scale and asynchronously replace the corrected track.
exec(compile(open('E:/dvor2007/fix/s28_normalize_checkout.py',encoding='utf8').read(),'s28_normalize_checkout','exec'))
a=unreal.load_asset('/Game/Dvor2007/Characters/Sasha/A_Sasha_Checkout')
pose=unreal.AnimPoseExtensions.get_anim_pose_at_time(a,0,unreal.AnimPoseEvaluationOptions())
hip=unreal.AnimPoseExtensions.get_bone_pose(pose,'Hips',unreal.AnimPoseSpaces.WORLD)
assert 80<hip.translation.z<100, str(hip)
assert .99<hip.scale3d.x<1.01, str(hip)
unreal.EditorAssetLibrary.save_loaded_asset(a,False);print('CHECKOUT_SCALE_OK',hip)
