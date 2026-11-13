import bpy,json,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='D:/asset/meshy/npc_sasha/rigged.glb')
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
arm.animation_data_clear()
arm.data.pose_position='REST'
for o in list(bpy.context.scene.objects):
 if o.type=='MESH' and len(o.data.vertices)<100:bpy.data.objects.remove(o,do_unlink=True)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
data=[]
for o in meshes:
 pts=[o.matrix_world@v.co for v in o.data.vertices]
 data.append(dict(name=o.name,verts=len(pts),min=[min(p[i] for p in pts) for i in range(3)],max=[max(p[i] for p in pts) for i in range(3)],matrix=[list(r) for r in o.matrix_world]))
print('GEOMETRY',json.dumps(data))
print('BONES',[(b.name,tuple(arm.matrix_world@b.head_local)) for b in arm.data.bones if b.name in ['Head','headfront','neck']])
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=20
sc.render.resolution_x=700;sc.render.resolution_y=850;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.16,.16,.16)
def lamp(p,power,size):
 d=bpy.data.lights.new('Softbox','AREA');d.energy=power;d.shape='DISK';d.size=size
 o=bpy.data.objects.new('Softbox',d);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,1.50))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-.7,-1.2,2.1),65,1.1);lamp((.7,-.5,1.65),14,.7)
camd=bpy.data.cameras.new('Portrait');cam=bpy.data.objects.new('Portrait',camd);sc.collection.objects.link(cam);sc.camera=cam;camd.lens=76
for name,pos in [('front',(0,-.95,1.53)),('profile',(.85,-.32,1.53))]:
 cam.location=pos;cam.rotation_euler=(Vector((0,-.01,1.49))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath='D:/dvor2007_work/auto/s29/face_'+name+'_before.png';bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath='D:/dvor2007_work/auto/s29/sasha_inspect.blend')
