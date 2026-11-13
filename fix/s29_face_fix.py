import bpy,math,json,os
from mathutils import Vector
out='D:/dvor2007_work/auto/s29/generated';os.makedirs(out,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath='D:/dvor2007_work/auto/s29/sasha_inspect.blend')
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');rig.data.pose_position='REST'
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)>1000)
pts=[mesh.matrix_world@v.co for v in mesh.data.vertices]
for z in [1.40+i*.01 for i in range(16)]:
 p=[p for p in pts if abs(p.x)<.018 and abs(p.z-z)<.005]
 if p:print('NOSE_PROFILE',round(z,3),round(min(a.y for a in p),4))
# Local anatomical correction only, preserving all weights, UVs and expressions.
# Forward is -Y; skin selection excludes hair/back/head silhouette.
changed=0;inv=mesh.matrix_world.inverted()
for v,p in zip(mesh.data.vertices,pts):
 if p.y>-.064 or p.y<-.160 or abs(p.x)>.038 or not 1.425<p.z<1.515:continue
 tip=math.exp(-((p.x+.002)/.013)**2-((p.z-1.460)/.014)**2)
 bridge=math.exp(-((p.x+.002)/.010)**2-((p.z-1.482)/.020)**2)
 amount=.0055*tip+.0025*bridge
 if amount>.00008:p.y-=amount;v.co=inv@p;changed+=1
print('SCULPT_VERTICES',changed)
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.fbx(filepath=out+'/SK_Sasha29.fbx',use_selection=True,object_types={'MESH','ARMATURE'},add_leaf_bones=False,bake_anim=False,axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True)
sc=bpy.context.scene;cam=sc.camera
for name,pos in [('front',(0,-.95,1.53)),('profile',(.85,-.32,1.53))]:
 cam.location=pos;cam.rotation_euler=(Vector((0,-.01,1.49))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=out+'/face_'+name+'_after.png';bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out+'/sasha29.blend')
