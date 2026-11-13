import bpy,sys,os,math,json,shutil
from mathutils import Vector,Quaternion
sys.path.insert(0,'D:/tools/mpfb_pkg')
bpy.utils.extension_path_user=lambda *a,**kw:'D:/tools/blender42_user/extensions/.user/user_default/mpfb'
import mpfb
mpfb.get_preference=lambda name:None
mpfb.register()
from mpfb.services.humanservice import HumanService as HS
data='D:/tools/blender42_user/extensions/.user/user_default/mpfb/data'
out='D:/dvor2007_work/auto/s29/generated';os.makedirs(out,exist_ok=True)
manifest=[]
def solid(n,c,r=.8):
 m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;return m
def skinmat(n,path,alpha=False):
 m=solid(n,(.6,.5,.4));nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(path,check_existing=True);b=nt.nodes.get('Principled BSDF');nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
 if alpha:nt.links.new(t.outputs['Alpha'],b.inputs['Alpha']);m.surface_render_method='DITHERED'
 dst=out+'/'+n+'.png';shutil.copyfile(path,dst);manifest.append(dict(name=n,texture=dst,alpha=alpha));return m
for kind,gender,age,cloth in [('NeighbourB',0.,1.,'male_casualsuit05'),('MechanicB',1.,.77,'elvs_male_coveralls_1')]:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 macro={'gender':gender,'age':age,'muscle':.32 if gender==0 else .55,'weight':.61,'proportions':.5,'height':.38 if gender==0 else .57,'cupsize':.4,'firmness':.3,'race':{'asian':0.,'african':0.,'caucasian':1.}}
 body=HS.create_human(macro_detail_dict=macro);body.name=kind+'_Body';rig=HS.add_builtin_rig(body,'game_engine');rig.name=kind+'_Rig'
 objects={'body':body}
 for name,sub,typ in [('low-poly','eyes','Eyes'),('eyebrow006','eyebrows','Eyebrows'),('short03','hair','Hair'),(cloth,'clothes','Clothes'),('shoes02','clothes','Clothes')]:
  asset=(data+'/'+sub+'/'+name+'/'+name+'.mhclo') if name!='elvs_male_coveralls_1' else ('D:/asset/hero_outfit/source/makehuman/suits03/clothes/'+name+'/'+name+'.mhclo')
  o=HS.add_mhclo_asset(asset,body,asset_type=typ,subdiv_levels=0,material_type='MAKESKIN');o.name=kind+'_'+name;objects[name]=o
 for key,base,path,alpha in [('body','Skin',data+('/skins/old_caucasian_female/old_lightskinned_female_diffuse.png' if gender==0 else '/skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png'),False),('short03','Hair',data+'/hair/short03/short03_diffuse.png',True),('eyebrow006','Brows',data+'/eyebrows/eyebrow006/eyebrow006.png',True),('low-poly','Eyes',data+'/eyes/materials/brown_eye.png',False)]:
  o=objects[key]
  if not os.path.exists(path):path=bpy.path.abspath(next(n.image.filepath for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image))
  m=skinmat('M_S29_'+kind+'_'+base,path,alpha);o.data.materials.clear();o.data.materials.append(m)
  if base=='Hair':manifest[-1]['tint']=[.68,.65,.60] if gender==0 else [.25,.22,.18]
 # Retain the actual garment UV textures and weave normals.
 clothdir=(data+'/clothes/'+cloth) if gender==0 else ('D:/asset/hero_outfit/source/makehuman/suits03/clothes/'+cloth)
 cp=clothdir+('/'+cloth+'_diffuse.png' if gender==0 else '/overallstexture1.png')
 cm=skinmat('M_S29_'+kind+'_Clothes',cp)
 manifest[-1]['normal']=clothdir+('/'+cloth+'_normal.png' if gender==0 else '/normals.png')
 o=objects[cloth];o.data.materials.clear();o.data.materials.append(cm)
 shoep=data+'/clothes/shoes02/shoes02_diffuse.png'
 sm=skinmat('M_S29_'+kind+'_Shoes',shoep)
 objects['shoes02'].data.materials.clear();objects['shoes02'].data.materials.append(sm)
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 for o in meshes:
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
  if o.data.shape_keys:bpy.ops.object.shape_key_remove(all=True,apply_mix=True)
  for mod in list(o.modifiers):
   if mod.type!='ARMATURE':
    if mod.show_viewport:bpy.ops.object.modifier_apply(modifier=mod.name)
    else:o.modifiers.remove(mod)
  for p in o.data.polygons:p.use_smooth=True
 bpy.ops.object.select_all(action='DESELECT')
 for o in meshes:o.select_set(True)
 bpy.context.view_layer.objects.active=body;bpy.ops.object.join();mesh=bpy.context.object;mesh.name='SK_'+kind
 bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
 exp=dict(use_selection=True,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,use_mesh_modifiers=True)
 bpy.ops.export_scene.fbx(filepath=out+'/SK_'+kind+'.fbx',bake_anim=False,**exp)
 def rotate(name,axis,deg):
  pb=rig.pose.bones[name];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion(pb.bone.matrix_local.to_quaternion().inverted()@Vector(axis),math.radians(deg))
 targets={}
 for side in ['l','r']:
  e=bpy.data.objects.new('Wrist_'+side,None);bpy.context.scene.collection.objects.link(e);con=rig.pose.bones['lowerarm_'+side].constraints.new('IK');con.target=e;con.chain_count=2;con.use_tail=True;targets[side]=e
 sc=bpy.context.scene;sc.render.fps=30
 for anim,length in [('Idle',180),('Sit',180),('Repair',150),('Walk',40)]:
  rig.animation_data_clear()
  for b in rig.pose.bones:
   for c in b.constraints:c.mute=(anim=='Walk')
  samples=[]
  for f in range(1,length+1):
   t=(f-1)/(length-1);w=math.sin(t*math.pi*2)
   for b in rig.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion();b.location=(0,0,0)
   rotate('spine_03',(1,0,0),2+.5*w);rotate('head',(0,0,1),4*w)
   if anim in ['Sit','Repair']:
    # pelvis translation in its local basis; legs retain real segment lengths.
    shift=Vector((0,0,-.40 if anim=='Sit' else -.36));pb=rig.pose.bones['pelvis'];pb.location=pb.bone.matrix_local.to_quaternion().inverted()@shift
    for side in ['l','r']:rotate('thigh_'+side,(1,0,0),-88 if anim=='Sit' else -85);rotate('calf_'+side,(1,0,0),88 if anim=='Sit' else 115)
    if anim=='Repair':rotate('spine_02',(1,0,0),30);rotate('spine_03',(1,0,0),18+2*w);rotate('head',(1,0,0),12)
   if anim=='Walk':
    for side,sgn in [('l',1),('r',-1)]:
     rotate('thigh_'+side,(1,0,0),sgn*w*23);rotate('calf_'+side,(1,0,0),max(0,-sgn*w)*36);rotate('upperarm_'+side,(0,1,0),72 if side=='l' else -72)
     pb=rig.pose.bones['upperarm_'+side];pb.rotation_quaternion=Quaternion(pb.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0)),math.radians(-sgn*w*13))@pb.rotation_quaternion
     rotate('lowerarm_'+side,(1,0,0),-12)
   else:
    for side,sgn in [('l',1),('r',-1)]:targets[side].location=(sgn*(.18 if anim=='Sit' else .20),-.29 if anim=='Sit' else (-.48 if anim=='Repair' else -.12),(.51 if anim=='Sit' else (.54+w*.025 if anim=='Repair' else .95))+.003*w)
   bpy.context.view_layer.update();samples.append({b.name:b.matrix.copy() for b in rig.pose.bones})
  for b in rig.pose.bones:
   for c in b.constraints:c.mute=True
  action=bpy.data.actions.new('A_'+kind+'_'+anim);rig.animation_data_create();rig.animation_data.action=action
  for f,mats in enumerate(samples,1):
   sc.frame_set(f)
   for b in rig.pose.bones:
    b.matrix_basis=(b.bone.matrix_local.inverted()@b.parent.bone.matrix_local@mats[b.parent.name].inverted()@mats[b.name]) if b.parent else b.bone.matrix_local.inverted()@mats[b.name]
    b.keyframe_insert('location',frame=f);b.keyframe_insert('rotation_quaternion',frame=f);b.keyframe_insert('scale',frame=f)
  for fc in action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
  sc.frame_start=1;sc.frame_end=length;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
  bpy.ops.export_scene.fbx(filepath=out+'/A_'+kind+'_'+anim+'.fbx',bake_anim=True,object_types={'ARMATURE'},**exp)
  print('ANIM_DONE',kind,anim,flush=True)
 rig.animation_data.action=bpy.data.actions['A_'+kind+('_Sit' if gender==0 else '_Repair')];sc.frame_set(1)
 bpy.ops.wm.save_as_mainfile(filepath=out+'/'+kind+'.blend')
json.dump(manifest,open(out+'/civiliansB_materials.json','w'),indent=2)
