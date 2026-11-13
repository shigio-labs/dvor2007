import bpy,json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r'D:\dvor2007_work\auto\s25\model\source.blend')
obs=list(bpy.data.objects)
wheels=[o for o in obs if o.name.startswith('wheel ')]
floor=min((o.matrix_world@Vector(v)).z for o in wheels for v in o.bound_box)
groups={'MatizShell':[o for o in obs if o.type=='MESH' and o.name in ['car body','daewoo_logo','door LB','door RB','door RF','engineblock','hood','lights','trunk']], 'MatizDoor':[bpy.data.objects['door LF']]}
for name,objects in groups.items():
 bpy.ops.object.select_all(action='DESELECT')
 for ob in objects:
  for v in ob.data.vertices:v.co=ob.matrix_world@v.co-Vector((0,0,floor))
  ob.matrix_world.identity();ob.select_set(True)
 bpy.context.view_layer.objects.active=objects[0];bpy.ops.object.join();ob=bpy.context.object;ob.name=name
 bpy.ops.export_scene.fbx(filepath='D:/dvor2007_work/auto/s25/model/'+name+'.fbx',use_selection=True,object_types={'MESH'},add_leaf_bones=False,bake_anim=False,axis_forward='-Y',axis_up='Z')
 print(name,len(ob.data.vertices),floor)
