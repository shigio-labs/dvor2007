import bpy,json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'D:\dvor2007_work\auto\s25\model\matiz.fbx')
rows=[]
for ob in bpy.data.objects:
 if ob.type!='MESH':continue
 vs=[ob.matrix_world@Vector(c) for c in ob.bound_box]
 rows.append(dict(name=ob.name,vertices=len(ob.data.vertices),min=[min(v[i] for v in vs) for i in range(3)],max=[max(v[i] for v in vs) for i in range(3)],mats=[m.name for m in ob.data.materials]))
json.dump(rows,open(r'D:\dvor2007_work\auto\s25\model\objects.json','w'),indent=2)
bpy.ops.wm.save_as_mainfile(filepath=r'D:\dvor2007_work\auto\s25\model\source.blend')
