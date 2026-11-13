"""A dedicated quiet torso clip; speech gestures and face follow the audio clock in UE."""
import bpy,math
from mathutils import Vector,Matrix,Quaternion
OUT='D:/dvor2007_work/auto/s31'
bpy.ops.wm.open_mainfile(filepath=OUT+'/sasha31.blend')
sc=bpy.context.scene;rig=next(o for o in sc.objects if o.type=='ARMATURE')
rig.animation_data_clear();rig.data.pose_position='POSE'
for b in rig.pose.bones:b.rotation_mode='QUATERNION'
def reset():
 for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update()
def wh(n):return (rig.matrix_world@rig.pose.bones[n].matrix).translation.copy()
def rotate(n,axis,angle):
 b=rig.pose.bones[n];m=rig.matrix_world@b.matrix;p=m.translation.copy()
 b.matrix=rig.matrix_world.inverted()@Matrix.Translation(p)@Quaternion(axis,math.radians(angle)).to_matrix().to_4x4()@Matrix.Translation(-p)@m
 bpy.context.view_layer.update()
def swing(n,child,target):
 b=rig.pose.bones[n];m=rig.matrix_world@b.matrix;p=m.translation.copy()
 q=(wh(child)-p).normalized().rotation_difference((target-p).normalized())
 b.matrix=rig.matrix_world.inverted()@Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@m
 bpy.context.view_layer.update()
reset();lengths={}
for side in ['Left','Right']:
 s,e,w=[wh(side+n) for n in ['Arm','ForeArm','Hand']];lengths[side]=((e-s).length,(w-e).length)
def arm(side,target,pole):
 s=wh(side+'Arm');target=Vector(target);d=(target-s).length;n=(target-s).normalized();l1,l2=lengths[side]
 d=min(max(d,abs(l1-l2)+.0001),l1+l2-.0001);a=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(max(0,l1*l1-a*a))
 v=Vector(pole)-s;v=(v-n*v.dot(n)).normalized()
 swing(side+'Arm',side+'ForeArm',s+n*a+v*h);swing(side+'ForeArm',side+'Hand',s+n*d)
def pulse(t,a,b,c):
 def sm(v):v=max(0,min(1,v));return v*v*(3-2*v)
 return sm((t-a)/(b-a)) if t<b else 1-sm((t-b)/(c-b))
sc.render.fps=30;sc.frame_start=1;sc.frame_end=175
rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Sasha_HelloBody31')
for f in range(1,176):
 sc.frame_set(f);t=(f-1)/30;reset()
 breath=math.sin(t*1.3)*.30
 rotate('Spine02',(1,0,0),1.3+breath)
 rotate('Spine',(0,1,0),.55*math.sin(t*1.1))
 rotate('Head',(1,0,0),1.6*pulse(t,.02,.42,1.1)+2.0*pulse(t,3.01,3.34,4.4))
 rotate('Head',(0,1,0),1.3*pulse(t,.12,.65,1.5)-1.2*pulse(t,3.05,3.7,5.35))
 arm('Left',(.18,-.28,.995),(.40,.14,1.02));arm('Right',(-.14,-.28,.995),(-.40,.14,1.02))
 for b in rig.pose.bones:
  b.keyframe_insert(data_path='location',frame=f);b.keyframe_insert(data_path='rotation_quaternion',frame=f);b.keyframe_insert(data_path='scale',frame=f)
for fc in rig.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.fbx(filepath=OUT+'/A_Sasha_HelloBody31.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/sasha_hello_body31.blend')
print('HELLO_BODY_EXPORTED',flush=True)
