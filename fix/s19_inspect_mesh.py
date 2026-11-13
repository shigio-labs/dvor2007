import bpy, json, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'D:\asset\meshy\cars\gaz24_volga\gaz24_volga.fbx')
rows=[]
for ob in bpy.data.objects:
 if ob.type=='MESH':
  rows.append({'name':ob.name,'uv':[x.name for x in ob.data.uv_layers], 'uv_first':[list(x.uv) for x in list(ob.data.uv_layers.active.data)[:12]],'mats':[x.name for x in ob.data.materials]})
for im in bpy.data.images:
 print('IMAGE',im.name,im.filepath,tuple(im.size),bool(im.packed_file))
 if im.size[0]>100:
  im.filepath_raw=r'D:\dvor2007_work\auto\s19\fbx_'+im.name.split('.')[0]+'.png';im.file_format='PNG';im.save()
print(json.dumps(rows))
