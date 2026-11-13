import bpy,json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='D:/dvor2007_work/auto/s29/generated/sasha29.blend')
m=next(o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)>1000)
pts=[m.matrix_world@v.co for v in m.data.vertices]
rows=[]
for z in [1.39+i*.002 for i in range(67)]:
 p=sorted([v for v in pts if abs(v.x)<.005 and abs(v.z-z)<.0015],key=lambda v:v.y)
 if p:rows.append([round(z,4),[round(float(c),4) for c in p[0]]])
open('D:/dvor2007_work/auto/s31/face_probe.json','w').write(json.dumps(rows,indent=2))
print('FACE_PROBE',json.dumps(rows))
# Neutral portrait with world-height tick marks, useful to place the deformations on actual lips and eyelids.
sc=bpy.context.scene;sc.cycles.samples=8
for i,z in enumerate([1.40,1.42,1.44,1.46,1.48,1.50,1.52,1.54]):
 cu=bpy.data.curves.new('tick','FONT');cu.body=str(z);cu.size=.006
 ob=bpy.data.objects.new('tick',cu);sc.collection.objects.link(ob);ob.location=(.065,-.14,z)
 ob.rotation_euler=(1.570796,0,0)
sc.camera.location=(0,-.72,1.49);sc.camera.rotation_euler=(Vector((0,-.01,1.48))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.camera.data.lens=72;sc.render.filepath='D:/dvor2007_work/auto/s31/face_landmarks.png';bpy.ops.render.render(write_still=True)
