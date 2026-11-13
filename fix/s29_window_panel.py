import bpy,bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/wall_window_source.fbx')
for o in list(bpy.context.scene.objects):
 if o.type!='MESH':continue
 if o.name!='SM_WallWindowWide02_LOD0':
  bpy.data.objects.remove(o,do_unlink=True);continue
 print(o.name,[m.name for m in o.data.materials],list(o.dimensions))
 bm=bmesh.new();bm.from_mesh(o.data)
 remove=[f for f in bm.faces if f.material_index!=1]
 print('remove interior',len(remove),'keep exterior',len(bm.faces)-len(remove))
 bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(o.data);bm.free()
 o.name='SM_LiveWindowPanel29'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/SM_LiveWindowPanel29.fbx',use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Y',axis_up='Z')
