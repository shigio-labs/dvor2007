import unreal,math
EA=unreal.EditorAssetLibrary;AP=unreal.AnimPoseExtensions;V=unreal.Vector
src=EA.load_asset('/Game/Dvor2007/Characters/Player/A_Player_Idle')
dest='/Game/Dvor2007/Characters/Player/S25/A_Driver'
clip=EA.load_asset(dest) if EA.does_asset_exist(dest) else EA.duplicate_asset(src.get_path_name(),dest)
pose=AP.get_anim_pose_at_time(src,0,unreal.AnimPoseEvaluationOptions())
def get(n):return AP.get_bone_pose(pose,n,unreal.AnimPoseSpaces.WORLD)
t=get('hips');t.translation=V(0,0,57);pose=AP.set_bone_pose(pose,t,'hips',unreal.AnimPoseSpaces.WORLD)
def point(bone,child,target):
 global pose
 t=get(bone);a=get(child).translation-t.translation;b=V(*target)-t.translation;a=a/a.length();b=b/b.length()
 c=a.cross(b);q=unreal.Quat(c.x,c.y,c.z,1+a.dot(b));q.normalize();t.rotation=q*t.rotation
 pose=AP.set_bone_pose(pose,t,bone,unreal.AnimPoseSpaces.WORLD)
for side,x in [('left',10),('right',-10)]:
 point(side+'upleg',side+'leg',(x,37,46))
 point(side+'leg',side+'foot',(x,61,12))
 point(side+'foot',side+'toebase',(x,78,11))
 point(side+'arm',side+'forearm',(x*2.6,8,91))
 point(side+'forearm',side+'hand',(x*2.3,45,100))
clip.controller.open_bracket('Seated driver pose',False)
for b in src.data_model_interface.get_bone_track_names():
 t=AP.get_bone_pose(pose,b,unreal.AnimPoseSpaces.LOCAL)
 N=src.data_model_interface.get_number_of_keys()
 clip.controller.set_bone_track_keys(b,[t.translation]*N,[t.rotation]*N,[t.scale3d]*N,False)
clip.controller.close_bracket(False)
clip.set_editor_property('enable_root_motion',False);clip.set_editor_property('compression_error_threshold_scale',1.001);EA.save_loaded_asset(clip,False)
print('Driver pose',[(n,str(get(n).translation)) for n in ['hips','head','lefthand','leftfoot']])
