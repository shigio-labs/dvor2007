import bpy,math,json,bmesh
from mathutils import Vector
out='D:/dvor2007_work/auto/s29/generated'
bpy.ops.wm.open_mainfile(filepath=out+'/NeighbourB.blend')
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');rig.animation_data_clear();rig.data.pose_position='REST'
body=bpy.data.objects.get('SK_NeighbourB')
print('HEAD',rig.data.bones['head'].head_local[:],rig.data.bones['head'].tail_local[:])
vs=[body.matrix_world@v.co for v in body.data.vertices if any(g.group==body.vertex_groups['head'].index and g.weight>.7 for g in v.groups)]
print('HEAD_BOUNDS',[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)])
# Keep the face unobstructed; use the original hair envelope for a close-fitting
# cloth shell with a forehead opening and a knot/tails below the chin.
hairslots=[i for i,m in enumerate(body.data.materials) if m and 'Hair' in m.name]
bm=bmesh.new();bm.from_mesh(body.data)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in hairslots],context='FACES');bm.to_mesh(body.data);bm.free()
zhead=rig.data.bones['head'].head_local.z
top=max(v.z for v in vs)+.012
center=Vector((0,-.075,top-.122))
vertices=[];faces=[];segments=48;rings=20
for j in range(rings+1):
 theta=.025+(2.42-.025)*j/rings
 for i in range(segments+1):
  # Front is -Y. The opening widens toward the cheek and neck.
  cut=max(0,math.sin(min(1,(theta-.72)/1.45)*math.pi/2))*.94
  phi=cut+(math.tau-2*cut)*i/segments
  p=center+Vector((.092*math.sin(theta)*math.sin(phi),-.101*math.sin(theta)*math.cos(phi),.129*math.cos(theta)))
  p.y+=.009*math.sin(phi*6)*math.sin(theta)**2
  vertices.append(tuple(p))
for j in range(rings):
 for i in range(segments):
  a=j*(segments+1)+i;faces.append((a,a+1,a+segments+2,a+segments+1))
me=bpy.data.meshes.new('Headscarf');me.from_pydata(vertices,[],faces);me.update();scarf=bpy.data.objects.new('Headscarf',me);bpy.context.collection.objects.link(scarf)
mat=bpy.data.materials.new('M_S29_Headscarf');mat.diffuse_color=(.17,.065,.045,1);scarf.data.materials.append(mat)
pieces=[scarf]
# Soft tied ends at the sides of the lower face.
for sgn in [-1,1]:
 vv=[(sgn*.076,-.047,top-.175),(sgn*.047,-.098,top-.219),(sgn*.018,-.091,top-.230),(sgn*.010,-.085,top-.291),(sgn*.054,-.065,top-.282),(sgn*.062,-.075,top-.230)]
 vv=[(x,y-.075,z) for x,y,z in vv]
 mm=bpy.data.meshes.new('Tail');mm.from_pydata(vv,[],[(0,1,5),(1,2,5),(2,3,4,5)]);mm.update();ob=bpy.data.objects.new('Tail',mm);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat);pieces.append(ob)
for ob in pieces:
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 sub=ob.modifiers.new('ClothSmooth','SUBSURF');sub.levels=2;bpy.ops.object.modifier_apply(modifier=sub.name)
 so=ob.modifiers.new('Thickness','SOLIDIFY');so.thickness=.002;bpy.ops.object.modifier_apply(modifier=so.name)
 for p in ob.data.polygons:p.use_smooth=True
 ob.vertex_groups.new(name='head').add(list(range(len(ob.data.vertices))),1,'REPLACE')
bpy.ops.object.select_all(action='DESELECT');body.select_set(True)
for ob in pieces:ob.select_set(True)
bpy.context.view_layer.objects.active=body;bpy.ops.object.join();body.name='SK_NeighbourC'
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.fbx(filepath=out+'/SK_NeighbourC.fbx',use_selection=True,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',bake_anim=False,use_mesh_modifiers=True)
bpy.ops.wm.save_as_mainfile(filepath=out+'/NeighbourC.blend')
print('SCARF_EXPORTED')
