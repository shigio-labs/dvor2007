"""Reversible Sasha derivative: modest speech/emotion shapes on the existing weighted mesh."""
import bpy,bmesh,math,json,os
from mathutils import Vector
OUT='D:/dvor2007_work/auto/s31'
bpy.ops.wm.open_mainfile(filepath='D:/dvor2007_work/auto/s29/generated/sasha29.blend')
sc=bpy.context.scene;rig=next(o for o in sc.objects if o.type=='ARMATURE')
rig.animation_data_clear();rig.data.pose_position='REST'
m=next(o for o in sc.objects if o.type=='MESH' and len(o.data.vertices)>1000)
M=m.matrix_world;Inv=M.inverted()
def seam(p):return p.z-1.433-.20*p.x
# Cut only the lip line. Duplicated seam vertices retain the original UVs and skin weights.
bm=bmesh.new();bm.from_mesh(m.data)
faces=[f for f in bm.faces if all(abs((M@v.co).x)<.030 and 1.414<(M@v.co).z<1.453 and -.17<(M@v.co).y<-.07 for v in f.verts)]
geom=set(faces)
for f in faces:geom.update(f.edges);geom.update(f.verts)
n=(M.to_3x3().transposed()@Vector((-.20,0,1))).normalized()
cut=bmesh.ops.bisect_plane(bm,geom=list(geom),dist=.000001,plane_co=Inv@Vector((0,0,1.433)),plane_no=n,clear_inner=False,clear_outer=False)
edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and len(e.link_faces)==2]
bmesh.ops.split_edges(bm,edges=edges)
bm.to_mesh(m.data);bm.free();m.data.update()
pts=[M@v.co for v in m.data.vertices]
adj=[[] for _ in pts]
for p in m.data.polygons:
 avg=sum(seam(pts[i]) for i in p.vertices)/len(p.vertices)
 for i in p.vertices:adj[i].append(avg)
lower=[sum(a)/max(len(a),1)<0 for a in adj]
def g(p,x,z,wx,wz):return math.exp(-((p.x-x)/wx)**2-((p.z-z)/wz)**2)
def face(p):return -.17<p.y<-.072 and abs(p.x)<.070 and 1.39<p.z<1.55
m.shape_key_add(name='Basis')
counts={}
for name in ['SpeechOpen','SpeechRound','SpeechWide','Smile','BrowRaise','BrowWorry','Blink']:
 key=m.shape_key_add(name=name);count=0
 for i,p in enumerate(pts):
  q=p.copy()
  if face(p):
   if name=='SpeechOpen':
    width=max(0,1-(abs(p.x)/.028)**2)**1.4
    dz=seam(p)
    if lower[i] and dz<.001:
     w=width*math.exp(-(dz/.035)**2);q.z-=.0085*w;q.y+=.0015*w
    elif dz>-.001:
     w=width*math.exp(-(dz/.008)**2);q.z+=.0012*w
   elif name=='SpeechRound':
    w=g(p,0,1.431,.032,.016);q.x*=1-.17*w;q.y-=.0028*w
   elif name=='SpeechWide':
    w=g(p,0,1.431,.034,.016);q.x*=1+.09*w
   elif name=='Smile':
    w=g(p,-.023,1.429,.012,.014)+g(p,.022,1.438,.012,.014)
    q.x+=math.copysign(.0015*w,p.x);q.z+=.0018*w
   elif name=='BrowRaise':
    w=g(p,-.028,1.510,.020,.009)+g(p,.029,1.521,.020,.009);q.z+=.0026*w
   elif name=='BrowWorry':
    w=g(p,-.014,1.514,.013,.010)+g(p,.015,1.521,.013,.010);q.z+=.002*w;q.x-=math.copysign(.0008*w,p.x)
   elif name=='Blink':
    for x,z in [(-.030,1.493),(.031,1.505)]:
     w=math.exp(-((p.x-x)/.021)**4)*math.exp(-((p.z-z)/.011)**4);q.z+=(z-p.z)*.985*w
  if (q-p).length>.00001:count+=1
  key.data[i].co=Inv@q
 counts[name]=count
# A dark inset behind the lips prevents an opened mouth from showing the back of the head.
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=(0,-.097,1.431))
cavity=bpy.context.object;cavity.name='MouthInterior31';cavity.scale=(.027,.014,.017)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
mat=bpy.data.materials.new('MouthInterior31');mat.diffuse_color=(.026,.006,.009,1);mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.026,.006,.009,1);bs.inputs['Roughness'].default_value=.82
cavity.data.materials.append(mat)
group=cavity.vertex_groups.new(name='Head');group.add(list(range(len(cavity.data.vertices))),1,'REPLACE')
mod=cavity.modifiers.new('Armature','ARMATURE');mod.object=rig
cavity.parent=rig;cavity.matrix_parent_inverse=rig.matrix_world.inverted()
inner=[cavity]
teeth=bpy.data.materials.new('Teeth31');teeth.diffuse_color=(.58,.54,.44,1);teeth.use_nodes=True
tb=teeth.node_tree.nodes.get('Principled BSDF');tb.inputs['Base Color'].default_value=(.58,.54,.44,1);tb.inputs['Roughness'].default_value=.45
for i in range(6):
 x=(i-2.5)*.0047
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,-.132+abs(x)*.12,1.433+.2*x-.0019))
 t=bpy.context.object;t.name='UpperTooth31';t.scale=(.0045,.003,.0046)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 b=t.modifiers.new('Rounded','BEVEL');b.width=.00065;b.segments=2;bpy.ops.object.modifier_apply(modifier=b.name)
 t.data.materials.append(teeth);vg=t.vertex_groups.new(name='Head');vg.add(list(range(len(t.data.vertices))),1,'REPLACE')
 mod=t.modifiers.new('Armature','ARMATURE');mod.object=rig;t.parent=rig;t.matrix_parent_inverse=rig.matrix_world.inverted();inner.append(t)
bpy.ops.object.select_all(action='DESELECT');m.select_set(True)
for o in inner:o.select_set(True)
bpy.context.view_layer.objects.active=m
bpy.ops.object.join()
rig.select_set(True);bpy.context.view_layer.objects.active=rig
rig.data.pose_position='POSE'
bpy.ops.export_scene.fbx(filepath=OUT+'/SK_Sasha31.fbx',use_selection=True,object_types={'MESH','ARMATURE'},add_leaf_bones=False,bake_anim=False,axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False)
print('SHAPES',json.dumps(counts),'CUT_EDGES',len(edges),flush=True)
rig.data.pose_position='REST';sc.cycles.samples=12;sc.render.resolution_x=700;sc.render.resolution_y=850
sc.camera.location=(0,-.95,1.53);sc.camera.rotation_euler=(Vector((0,-.01,1.49))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
for name,weights in [('neutral',{}),('hello',{'SpeechOpen':.7,'Smile':.7,'BrowRaise':.4}),('rain',{'SpeechOpen':.6,'SpeechRound':.8,'BrowRaise':.8}),('umbrella',{'SpeechOpen':.65,'BrowWorry':.7}),('blink',{'Blink':1})]:
 for k in m.data.shape_keys.key_blocks:k.value=weights.get(k.name,0)
 sc.render.filepath=OUT+'/face_'+name+'.png';bpy.ops.render.render(write_still=True)
for k in m.data.shape_keys.key_blocks:k.value=0
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/sasha31.blend')
open(OUT+'/morphs.json','w').write(json.dumps(dict(shapes=counts,cut_edges=len(edges)),indent=2))
