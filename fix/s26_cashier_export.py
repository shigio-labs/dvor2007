import bpy,os,json,math,shutil,sys
from mathutils import Vector,Quaternion
out='D:/dvor2007_work/auto/s26/generated'
bpy.ops.wm.open_mainfile(filepath=out+'/cashier_base.blend')
rig=bpy.data.objects['Cashier_Rig'];rig.animation_data_clear()
def solid(n,col,rough=.7):
 m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;return m
red=solid('M_Cashier_Shirt',(.42,.015,.022));pants=solid('M_Cashier_Trousers',(.023,.027,.032));shoe=solid('M_Cashier_Shoes',(.025,.022,.021),.48)
cl=bpy.data.objects['Cashier_female_casualsuit01'];cl.data.materials.clear();cl.data.materials.append(red);cl.data.materials.append(pants)
for p in cl.data.polygons:p.material_index=0 if sum(cl.data.vertices[i].co.z for i in p.vertices)/len(p.vertices)>.90 else 1
sh=bpy.data.objects['Cashier_shoes02'];sh.data.materials.clear();sh.data.materials.append(shoe)
# Flatten node groups to the existing UV textures; keep image alpha for hair/eyebrows.
data='D:/tools/blender42_user/extensions/.user/user_default/mpfb/data'
spec=[('Cashier_Body','M_Cashier_Skin',data+'/skins/middleage_caucasian_female/middleage_lightskinned_female_diffuse.png',False),('Cashier_short03','M_Cashier_Hair',data+'/hair/short03/short03_diffuse.png',True),('Cashier_eyebrow006','M_Cashier_Brows',data+'/eyebrows/eyebrow006/eyebrow006.png',True)]
manifest=[]
for obj,n,path,alpha in spec:
 o=bpy.data.objects[obj]
 if not os.path.exists(path):
  images=[node.image.filepath for m in o.data.materials if m and m.use_nodes for node in m.node_tree.nodes if node.type=='TEX_IMAGE' and node.image]
  print('IMAGE_FALLBACK',obj,images);path=bpy.path.abspath(images[0])
 m=solid(n,(.6,.5,.4),.7);nt=m.node_tree;b=nt.nodes.get('Principled BSDF');t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(path,check_existing=True);nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
 if alpha:nt.links.new(t.outputs['Alpha'],b.inputs['Alpha']);m.surface_render_method='DITHERED'
 o.data.materials.clear();o.data.materials.append(m)
 dst=out+'/'+n+'.png';shutil.copyfile(path,dst);manifest.append(dict(name=n,texture=dst,alpha=alpha))
# Preserve the real eye UV map, including the iris rather than featureless spheres.
eye=bpy.data.objects['Cashier_low-poly'];ep=data+'/eyes/materials/brown_eye.png'
m=solid('M_Cashier_Eyes',(.7,.65,.58),.25);t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(ep,check_existing=True);m.node_tree.links.new(t.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);eye.data.materials.clear();eye.data.materials.append(m);shutil.copyfile(ep,out+'/M_Cashier_Eyes.png');manifest.append(dict(name='M_Cashier_Eyes',texture=out+'/M_Cashier_Eyes.png',alpha=False))
for o in list(bpy.context.scene.objects):
 if o.type!='MESH':continue
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 if o.data.shape_keys:bpy.ops.object.shape_key_remove(all=True,apply_mix=True)
 for mod in list(o.modifiers):
  if mod.type!='ARMATURE':
   if mod.show_viewport:bpy.ops.object.modifier_apply(modifier=mod.name)
   else:o.modifiers.remove(mod)
 for p in o.data.polygons:p.use_smooth=True
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0];bpy.ops.object.join();mesh=bpy.context.object;mesh.name='SK_Cashier'
manifest += [dict(name='M_Cashier_Shirt',color=[.42,.015,.022]),dict(name='M_Cashier_Trousers',color=[.023,.027,.032]),dict(name='M_Cashier_Shoes',color=[.025,.022,.021])]
json.dump(manifest,open(out+'/cashier_materials.json','w'),indent=2)
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
export=dict(use_selection=True,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,use_mesh_modifiers=True)
bpy.ops.export_scene.fbx(filepath=out+'/SK_Cashier.fbx',bake_anim=False,**export)
# Two-bone wrist targets keep elbows down and the hands above the checkout surface.
targets={}
for side,sgn in [('l',1),('r',-1)]:
 e=bpy.data.objects.new('Wrist_'+side,None);bpy.context.scene.collection.objects.link(e);e.location=(sgn*.21,-.28,1.02)
 con=rig.pose.bones['lowerarm_'+side].constraints.new('IK');con.target=e;con.chain_count=2;con.use_tail=True;targets[side]=e
def rotate(name,axis,deg):
 pb=rig.pose.bones[name];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion(pb.bone.matrix_local.to_quaternion().inverted()@Vector(axis),math.radians(deg))
scene=bpy.context.scene;scene.render.fps=30
for anim,length in [('Idle',120),('Checkout',90)]:
 rig.animation_data_clear()
 for b in rig.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion();b.location=(0,0,0)
 samples=[]
 for f in range(1,length+1):
  t=(f-1)/(length-1);wave=math.sin(t*math.pi*2);scan=math.sin(t*math.pi)**2 if anim=='Checkout' else 0
  rotate('spine_03',(1,0,0),2+.45*wave+2*scan);rotate('head',(0,0,1),wave*(6 if anim=='Checkout' else 2))
  for side,sgn in [('l',1),('r',-1)]:
   targets[side].location=(sgn*.20-(scan*.04 if side=='r' else scan*.32),-.29-scan*.20,1.03+.004*wave+scan*.045)
   for finger in ['index','middle','ring','pinky']:
    for j in range(1,4):rotate(f'{finger}_{j:02d}_{side}',(1,0,0),-12)
  bpy.context.view_layer.update();samples.append({b.name:b.matrix.copy() for b in rig.pose.bones})
 for b in rig.pose.bones:
  for c in b.constraints:c.mute=True
 action=bpy.data.actions.new('A_Cashier_'+anim);rig.animation_data_create();rig.animation_data.action=action
 for f,mats in enumerate(samples,1):
  scene.frame_set(f)
  for b in rig.pose.bones:
   b.matrix_basis=(b.bone.matrix_local.inverted() @ b.parent.bone.matrix_local @ mats[b.parent.name].inverted() @ mats[b.name]) if b.parent else (b.bone.matrix_local.inverted() @ mats[b.name])
   b.keyframe_insert('location',frame=f);b.keyframe_insert('rotation_quaternion',frame=f);b.keyframe_insert('scale',frame=f)
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 scene.frame_start=1;scene.frame_end=length
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
 bpy.ops.export_scene.fbx(filepath=out+'/A_Cashier_'+anim+'.fbx',bake_anim=True,object_types={'ARMATURE'},**export)
 for b in rig.pose.bones:
  for c in b.constraints:c.mute=False
 for e in targets.values():e.animation_data_clear()
for b in rig.pose.bones:
 for c in b.constraints:c.mute=True
rig.animation_data.action=bpy.data.actions['A_Cashier_Idle'];scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out+'/cashier_final.blend')
if '--no-render' in sys.argv:sys.exit(0)
# Inspection render, not a game screenshot.
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=700;scene.render.resolution_y=900;scene.render.resolution_percentage=100
world=bpy.data.worlds.new('Studio');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.25,.25,.25,1);world.node_tree.nodes['Background'].inputs[1].default_value=.6;scene.world=world
for pos,power in [((2,-3,3),450),((-2,-1,2),220)]:
 l=bpy.data.lights.new('Softbox','AREA');l.energy=power;l.size=3;o=bpy.data.objects.new('Softbox',l);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(cam);cam.location=(.3,-3.4,1.4);cam.rotation_euler=(Vector((0,0,.94))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=55;scene.camera=cam
scene.render.filepath=out+'/cashier_preview.png';bpy.ops.render.render(write_still=True)
