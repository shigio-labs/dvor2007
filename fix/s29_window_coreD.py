import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
# A solid wall assembled around the three openings: no concave boolean n-gons.
parts=[]
def box(x0,x1,y0,y1,z0,z1):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(((x0+x1)/2-928)/100,(520-(y0+y1)/2)/100,((z0+z1)/2-1320)/100))
    obj=bpy.context.object;obj.dimensions=((x1-x0)/100,(y1-y0)/100,(z1-z0)/100)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);parts.append(obj)
xmin,xmax=928-3739.2,928+3739.2
box(xmin,xmax,210,1080,0,2640)
box(xmin,xmax,-40,210,0,495)
box(xmin,xmax,-40,210,645,2640)
left=xmin
for x in [-667.846,492.769,1073.077]:
    box(left,x-89,-40,210,495,645);left=x+89
box(left,xmax,-40,210,495,645)
bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join()
obj=bpy.context.object;obj.name='SM_WindowCore29D'
bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
mod=obj.modifiers.new('Explicit triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.export_scene.fbx(filepath='D:/dvor2007_work/auto/s29/generated/SM_WindowCore29D.fbx',use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Y',axis_up='Z')
