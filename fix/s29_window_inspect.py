import bpy,json
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/window_source.fbx')
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 print(o.name,'MATS',[m.name for m in o.data.materials],'dims',list(o.dimensions),'loc',list(o.location),'rot',list(o.rotation_euler))
 for i,m in enumerate(o.data.materials):
  polys=[p for p in o.data.polygons if p.material_index==i];vs=[o.data.vertices[v].co for p in polys for v in p.vertices]
  print(m.name,'polys',len(polys),'bbox',[[min(v[k] for v in vs),max(v[k] for v in vs)] for k in range(3)])
  for p in sorted(polys,key=lambda x:x.area,reverse=True)[:12]:print('FACE',p.index,'area',p.area,'normal',list(p.normal),'center',list(p.center))
