import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='D:/asset/1/localyany_cigarette.glb')
for o in bpy.context.scene.objects:
 if o.type=='MESH':print(o.name,list(o.dimensions),[(m.name if m else '')for m in o.data.materials])
