import bpy,numpy as np,os
from mathutils import Vector,Matrix
out='E:/dvor2007/fix/s22_generated'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='D:/asset/1/localyany_cigarette.glb')
o=next(o for o in bpy.context.scene.objects if o.type=='MESH');bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
vs=np.array([v.co[:] for v in o.data.vertices]);mean=vs.mean(axis=0);_,_,vv=np.linalg.svd(vs-mean,full_matrices=False);z=Vector(vv[0]);q=z.rotation_difference(Vector((0,0,1)))
for v in o.data.vertices:v.co=q@(v.co-Vector(mean))
lo=min(v.co.z for v in o.data.vertices);hi=max(v.co.z for v in o.data.vertices);scale=.084/(hi-lo)
for v in o.data.vertices:v.co*=scale
for im in bpy.data.images:
 if im.source!='GENERATED':
  im.filepath_raw=out+'/T_Cig_'+('Normal'if'normal'in im.name.lower()else'Color')+'.png';im.file_format='PNG';im.save();print('TEXTURE',im.name,im.filepath_raw)
bpy.ops.export_scene.fbx(filepath=out+'/SM_Cigarette.fbx',use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Y',axis_up='Z')
