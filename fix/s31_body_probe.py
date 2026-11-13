import bpy,json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/dvor2007_work/auto/s31/UE_Idle.fbx')
r=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
s=bpy.context.scene
print('RIG',r.name, r.matrix_world,flush=True)
print('ACTIONS',[(a.name,list(a.frame_range)) for a in bpy.data.actions],flush=True)
print('BONES',[b.name for b in r.data.bones],flush=True)
for f in [1,13,25,37,49,61,73,85,97,109,121]:
 s.frame_set(f)
 d={}
 for n in ['Hips','Spine','neck','Head','headfront']:
  b=r.pose.bones.get(n)
  if b:d[n]={'loc':list(r.matrix_world@b.head),'rot':list(b.rotation_quaternion)}
 print('FRAME',f,json.dumps(d),flush=True)
bpy.ops.wm.save_as_mainfile(filepath='D:/dvor2007_work/auto/s31/UE_Idle.blend')
