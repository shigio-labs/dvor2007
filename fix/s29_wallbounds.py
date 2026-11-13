import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/wall_window_source.fbx')
o=bpy.data.objects['SM_WallWindowWide02_LOD0']
print('LOCAL_BOUNDS',[(min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)) for i in range(3)])
