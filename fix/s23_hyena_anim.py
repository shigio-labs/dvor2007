import bpy,math
from mathutils import Matrix,Vector
out='E:/dvor2007/fix/s23_generated'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/asset/meshy/furries/fox/anim_pack.fbx')
source=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
actions=list(bpy.data.actions)
bpy.ops.import_scene.fbx(filepath='D:/asset/meshy/furries/hyena/rigged.fbx')
target=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE' and o!=source)
source.name='SourceRig';target.name='Armature'
target.animation_data_clear();target.animation_data_create()
for suffix,find in [('Jab','Left_Jab_from_Guard'),('Hit','Hit_Reaction')]:
 act=next(a for a in actions if find.lower() in a.name.lower());source.animation_data.action=act
 new=bpy.data.actions.new('Hyena_'+suffix);target.animation_data.action=new
 start,end=map(int,act.frame_range)
 for frame in range(start,end+1):
  bpy.context.scene.frame_set(frame)
  rotations={}
  for bone in target.data.bones:
   sb=source.data.bones.get(bone.name);sp=source.pose.bones.get(bone.name)
   if not sb or not sp:continue
   desired=sp.matrix.to_quaternion() @ sb.matrix_local.to_quaternion().inverted() @ bone.matrix_local.to_quaternion()
   rotations[bone.name]=desired
   rest=(bone.parent.matrix_local.inverted()@bone.matrix_local) if bone.parent else bone.matrix_local
   rel=(rotations[bone.parent.name].inverted()@desired) if bone.parent else desired
   pb=target.pose.bones[bone.name];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=rest.to_quaternion().inverted()@rel
   pb.keyframe_insert('rotation_quaternion',frame=frame-start+1)
   if not bone.parent:
    pb.location=sp.location*1.12;pb.keyframe_insert('location',frame=frame-start+1)
 bpy.context.scene.render.fps=30;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=end-start+1
 bpy.ops.object.select_all(action='DESELECT');target.select_set(True);bpy.context.view_layer.objects.active=target
 bpy.ops.export_scene.fbx(filepath=out+'/A_Hyena_'+suffix+'.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
 print(suffix,act.name,start,end)
