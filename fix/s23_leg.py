import bpy,bmesh,json,os,math
from mathutils import Vector,Quaternion
out='E:/dvor2007/fix/s23_generated';os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/asset/meshy/player/rigged.fbx')
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
for o in meshes:
    groups={g.index for g in o.vertex_groups if g.name in ('RightUpLeg','RightLeg','RightFoot','RightToeBase')}
    keep={v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.65}
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
    bm.to_mesh(o.data);bm.free()
arm.animation_data_clear()
bpy.ops.object.select_all(action='DESELECT');arm.select_set(True)
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.fbx(filepath=out+'/SK_KickLeg.fbx',use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,axis_forward='-Z',axis_up='Y')
act=bpy.data.actions.new('KickFP');arm.animation_data_create();arm.animation_data.action=act
# Plant, chamber the knee, extend through contact, fold back, lower. No torso geometry in this mesh.
keys=[(1,0,0,0),(4,20,40,-5),(7,65,100,-12),(10,112,12,-4),(12,114,5,0),(15,90,65,-8),(20,42,65,-12),(25,0,0,0)]
for frame,hip,knee,foot in keys:
    for name,deg in [('RightUpLeg',-hip),('RightLeg',knee),('RightFoot',foot)]:
        pb=arm.pose.bones[name];axis=pb.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0))
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion(axis,math.radians(deg));pb.keyframe_insert('rotation_quaternion',frame=frame)
for fc in act.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='BEZIER';kp.handle_left_type='AUTO_CLAMPED';kp.handle_right_type='AUTO_CLAMPED'
bpy.context.scene.render.fps=30;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=25
bpy.ops.object.select_all(action='DESELECT');arm.select_set(True)
bpy.ops.export_scene.fbx(filepath=out+'/A_KickFP.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
print('S23_LEG',[(o.name,len(o.data.vertices)) for o in meshes])
low=bpy.data.actions.new('KickLow');arm.animation_data.action=low
for frame,hip,knee,foot in [(1,0,0,0),(4,10,25,-5),(7,35,60,-10),(10,62,5,0),(12,62,5,0),(15,45,45,-5),(20,20,35,-8),(25,0,0,0)]:
    for name,deg in [('RightUpLeg',-hip),('RightLeg',knee),('RightFoot',foot)]:
        pb=arm.pose.bones[name];axis=pb.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0))
        pb.rotation_quaternion=Quaternion(axis,math.radians(deg));pb.keyframe_insert('rotation_quaternion',frame=frame)
for fc in low.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='BEZIER';kp.handle_left_type='AUTO_CLAMPED';kp.handle_right_type='AUTO_CLAMPED'
bpy.ops.export_scene.fbx(filepath=out+'/A_KickLow.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
