import bpy,math,mathutils
from mathutils import Matrix,Vector
out='D:/dvor2007_work/auto/s29/generated'
bpy.ops.wm.open_mainfile(filepath=out+'/cast_hyena.blend')
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');arm.name='Armature'
arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action=bpy.data.actions.new('HyenaAlert29')
helpers=open('E:/dvor2007/fix/s29_checkout_anim.py',encoding='utf8').read().split('def reset_pose():')[1].split('# -------- key poses')[0]
exec('def reset_pose():'+helpers)
def pitch(n,deg):
 pb=arm.pose.bones[n];mw=arm.matrix_world@pb.matrix;p=mw.to_translation()
 set_world_matrix(pb,Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,'X')@Matrix.Translation(-p)@mw)
sc=bpy.context.scene;sc.render.fps=30;sc.frame_start=1;sc.frame_end=91
for f in range(1,92):
 reset_pose();pitch('Spine02',3+math.sin((f-1)/90*math.tau)*.6);pitch('Head',-3)
 arm_ik('Left',(.27,-.12,.87),Vector((.47,.04,1.10)))
 arm_ik('Right',(-.27,-.12,.87),Vector((-.47,.04,1.10)))
 for pb in arm.pose.bones:
  pb.rotation_mode='QUATERNION'
  for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=f)
bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.fbx(filepath=out+'/A_hyena_Alert29.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
print('ALERT_EXPORTED')
