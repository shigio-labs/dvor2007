import bpy,math
bpy.ops.wm.read_factory_settings(use_empty=True)
for a in [0,120,240]:
 t=math.radians(a);x,z=math.cos(t)*.085,math.sin(t)*.085
 bpy.ops.mesh.primitive_torus_add(major_radius=.034,minor_radius=.009,major_segments=24,minor_segments=8,location=(x,0,z),rotation=(math.pi/2,0,0))
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(x*.5,0,z*.5));o=bpy.context.object;o.scale=(.06,.012,.025);o.rotation_euler.y=-t
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10);bpy.context.object.scale=(.032,.018,.032)
bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=bpy.context.selected_objects[0];bpy.ops.object.join();o=bpy.context.object;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.ops.export_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/SM_Spinner.fbx',use_selection=True,bake_anim=False,axis_forward='-Y',axis_up='Z')
