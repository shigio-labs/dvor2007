import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1)
core=bpy.context.object;core.name='SM_WindowCore29C';core.dimensions=(74.784,11.2,26.4)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
# Recesses behind three real window openings. Full building dimensions remain unchanged.
for x in [-667.846,492.769,1073.077]:
 bpy.ops.mesh.primitive_cube_add(size=1,location=((x-928)/100,(520-70)/100,(570-1320)/100))
 cut=bpy.context.object;cut.dimensions=(1.78,2.8,1.50);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 bpy.context.view_layer.objects.active=core;mod=core.modifiers.new('Window recess','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cut;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT');core.select_set(True);bpy.context.view_layer.objects.active=core
bpy.ops.export_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/SM_WindowCore29C.fbx',use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Y',axis_up='Z')


