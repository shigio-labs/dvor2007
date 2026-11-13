import bpy,json,os,zipfile
from mathutils import Vector,Quaternion
from math import radians
out='E:/dvor2007/fix/s22_generated';os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/asset/meshy/player/rigged.fbx')
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
print('BONES',[(n,list(arm.data.bones[n].head_local),list(arm.data.bones[n].tail_local)) for n in ['Hips','RightUpLeg','RightLeg','RightFoot']])
# Local rotation axes derived from the rig's rest matrices, so the kick bends forward in the sagittal plane.
arm.animation_data_clear();act=bpy.data.actions.new('Kick');arm.animation_data_create();arm.animation_data.action=act
keys=[(1,0,0,0),(6,55,85,-15),(10,126,10,-5),(12,128,4,0),(16,75,72,-10),(22,15,20,0),(27,0,0,0)]
for frame,hip,knee,foot in keys:
 for name,deg in [('RightUpLeg',-hip),('RightLeg',knee),('RightFoot',foot)]:
  pb=arm.pose.bones[name];axis=pb.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0))
  pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion(axis,radians(deg));pb.keyframe_insert('rotation_quaternion',frame=frame)
for fc in act.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='BEZIER'
bpy.context.scene.render.fps=30;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=27
bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.fbx(filepath=out+'/player_kick.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
# Normalize an existing downloaded AK model to centimetres, long axis +X, centred at its bounds.
bpy.ops.wm.read_factory_settings(use_empty=True)
with zipfile.ZipFile('D:/asset/combat/weapon/ak-47.zip') as z:
 for n in ['source/AKM.fbx']:
  open(out+'/AKM_source.fbx','wb').write(z.read(n))
 for n in dict.fromkeys(z.namelist()):
  if n.lower().endswith('.png'):open(out+'/AKM_albedo.png','wb').write(z.read(n))
bpy.ops.import_scene.fbx(filepath=out+'/AKM_source.fbx')
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];print('AK_MESHES',[(o.name,list(o.dimensions)) for o in objs])
bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join();o=bpy.context.object
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
dim=list(o.dimensions);idx=max(range(3),key=lambda i:dim[i])
if idx==1:o.rotation_euler.z=radians(-90)
elif idx==2:o.rotation_euler.y=radians(90)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
o.scale*=.87/max(o.dimensions);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
coords=[o.matrix_world@Vector(c) for c in o.bound_box];lo=Vector([min(v[i] for v in coords) for i in range(3)]);hi=Vector([max(v[i] for v in coords) for i in range(3)])
o.location-=(lo+hi)*.5;bpy.ops.object.transform_apply(location=True,rotation=False,scale=False)
bpy.ops.export_scene.fbx(filepath=out+'/SM_AKM.fbx',use_selection=True,object_types={'MESH'},add_leaf_bones=False,bake_anim=False,axis_forward='-Y',axis_up='Z')
print('DONE',list(o.dimensions))
