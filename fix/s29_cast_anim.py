import bpy,math,mathutils
from mathutils import Matrix,Vector
out='D:/dvor2007_work/auto/s29/generated'
helpers=open('E:/dvor2007/fix/s29_checkout_anim.py',encoding='utf8').read().split('def reset_pose():')[1].split('# -------- key poses')[0]
for kind in ['hyena','fox']:
 bpy.ops.wm.open_mainfile(filepath=out+'/cast_'+kind+'.blend')
 arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 arm.name='Armature';arm.animation_data_clear();arm.animation_data_create()
 arm.animation_data.action=bpy.data.actions.new('S29_'+kind+'_Gadget')
 exec('def reset_pose():'+helpers)
 sc=bpy.context.scene;sc.render.fps=30;sc.frame_start=1;sc.frame_end=121
 def pitch(n,deg):
  pb=arm.pose.bones[n];mw=arm.matrix_world @ pb.matrix;p=mw.to_translation()
  set_world_matrix(pb,Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg),4,'X') @ Matrix.Translation(-p) @ mw)
 for f in range(1,122):
  reset_pose();phase=(f-1)/120*math.tau
  if kind=='hyena':
   pitch('Spine02',19+math.sin(phase)*.7);pitch('Spine01',12);pitch('Spine',5);pitch('Head',-12)
   arm_ik('Left',(.18,-.23,.86),Vector((.48,.02,1.05)))
   arm_ik('Right',(-.19,-.23,.86),Vector((-.48,.02,1.05)))
  else:
   pitch('Spine02',7);pitch('Spine01',7);pitch('Head',9)
   arm_ik('Left',(.08,-.48,1.01),Vector((.37,.03,1.02)))
   arm_ik('Right',(-.08+math.sin(phase*2)*.035,-.45,1.02+math.cos(phase*2)*.025),Vector((-.35,.04,1.01)))
  for pb in arm.pose.bones:
   pb.rotation_mode='QUATERNION'
   for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=f)
 for fc in arm.animation_data.action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
 bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);bpy.context.view_layer.objects.active=arm
 bpy.ops.export_scene.fbx(filepath=out+'/A_'+kind+'_Gadget29.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
 bpy.ops.wm.save_as_mainfile(filepath=out+'/cast_'+kind+'_posed.blend')
 print('EXPORTED_GADGET',kind)
