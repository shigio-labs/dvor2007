import bpy,json
from mathutils import Vector
for kind in ['hyena','fox']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath='D:/asset/meshy/furries/'+kind+'/rigged.fbx')
 arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 print('CAST',kind,'matrix',arm.matrix_world)
 for n in ['Hips','Spine02','Spine01','Spine','neck','Head','LeftArm','LeftForeArm','LeftHand','RightHand','LeftUpLeg','LeftLeg','LeftFoot','headfront']:
  if n in arm.pose.bones:print('BONE',n,tuple(arm.matrix_world @ arm.pose.bones[n].head))
 print('NAMES',list(arm.pose.bones.keys()))
 bpy.ops.wm.save_as_mainfile(filepath='D:/dvor2007_work/auto/s29/generated/cast_'+kind+'.blend')
