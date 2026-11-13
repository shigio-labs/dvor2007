import bpy,json
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='E:/dvor2007/fix/s22_generated/player_kick.fbx')
a=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
for f in [1,6,11,16,27]:
 bpy.context.scene.frame_set(f)
 print('FRAME',f,{n:[list(a.matrix_world@a.pose.bones[n].head),list(a.matrix_world@a.pose.bones[n].tail)] for n in ['Hips','RightUpLeg','RightLeg','RightFoot','RightToeBase'] if n in a.pose.bones})
