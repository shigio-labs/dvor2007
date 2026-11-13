exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
rng=random.Random(270711)
baseline={a['name']:a for a in json.load(open(OUT+'/scene_before.json',encoding='utf8'))}
changes={'new_trees':[],'replaced_trees':[],'moved_trees':[],'zones':[],'ground_rejected':[]}
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
soil='/Game/Dvor2007/Materials/S11/MI_S11_Soil'
concrete='/Game/Dvor2007/Materials/S20/M_FacadeWeatheredConcrete'
rust='/Game/Dvor2007/Materials/S20/M_BalconyRust'
sheet='/Game/Dvor2007/Materials/S20/M_BalconyCorrugated'
bare='/Game/Dvor2007/Geometry/S20/SM_DeadMaple'
birch='/Game/PostSovietWorld/Meshes/Trees/SM_Birch_02'
maple='/Game/PostSovietWorld/Meshes/Trees/SM_Maple_04'
leafroot='/Game/Dvor2007/ThirdParty/Megascans/Autumn/'
# Use the supplied leaf atlas and bark, with an autumn palette rather than flat colour.
m=material('M_BirchYellowLeaves');m.set_editor_property('two_sided',True);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED)
m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
m.set_editor_property('opacity_mask_clip_value',.42)
bc=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset('/Game/PostSovietWorld/Textures/Trees/T_Birch_Leaf_01_G'))
q=custom(m,['Tex'],'float v=dot(Tex,float3(.30,.59,.11));return lerp(float3(.12,.065,.012),float3(.61,.36,.045),saturate(v*1.35));')
link(bc,q,'Tex','RGB');out(q,m,MP.MP_BASE_COLOR)
op=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset('/Game/PostSovietWorld/Textures/Trees/T_Birch_Leaf_01_Alpha_01'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
out(op,m,MP.MP_OPACITY_MASK,'R')
nm=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset('/Game/PostSovietWorld/Textures/Trees/T_Birch_Leaf_01_normal'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL);out(nm,m,MP.MP_NORMAL,'RGB')
out(color(m,(.19,.115,.02)),m,MP.MP_SUBSURFACE_COLOR);out(const(m,.88),m,MP.MP_ROUGHNESS);out(const(m,.22),m,MP.MP_SPECULAR)
wind=custom(m,['P','T'],'float a=saturate((P.z-160)/500);return float3(sin(T*.85+P.x*.004+P.z*.007)*2.1,cos(T*.67+P.y*.006)*1.4,0)*a;')
link(ex(m,unreal.MaterialExpressionWorldPosition),wind,'P');link(ex(m,unreal.MaterialExpressionTime),wind,'T');out(wind,m,MP.MP_WORLD_POSITION_OFFSET);finish(m)
birchleaf=m
def no_branch_collision(a):
 a.modify();tags(a,'NoKnock','DvorNoCollide');a.set_actor_enable_collision(False)
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  c.modify();c.set_collision_profile_name('NoCollision');c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
def trunk(n,p,diam=30):
 t=mesh(n,'/Engine/BasicShapes/Cylinder',(p[0],p[1],p[2]+90),size=(diam,diam,180),ground=False,col=True,shadow=False)
 t.set_actor_hidden_in_game(True);t.set_is_temporarily_hidden_in_editor(True);tags(t,'S27Trunk','NoKnock')
 return t
def tree(n,p,path,height):
 a=mesh(n,path,p,height=height,yaw=rng.uniform(0,360),pivot=True)
 if path==birch:a.static_mesh_component.set_material(1,birchleaf)
 no_branch_collision(a);trunk(n+'_Trunk',p,28 if path==birch else 34)
 changes['new_trees'].append({'actor':a.get_actor_label(),'pos':p,'height_cm':height,'mesh':path})
 return a
# A mix of bare limbs and yellow trees at existing planting points, retaining human scale.
replacements=['S20_BareTree_%02d'%i for i in [0,2,4,6,9,10,12,14]]+['S25_RetailTree%d'%i for i in [1,4,6,8]]
for i,n in enumerate(replacements):
 a=actors[n];b=baseline[n];p=b['loc'];height=(b['bounds'][1][2]*2)*(.92 if i%2 else 1)
 target=birch if i%3!=1 else maple;sm=EA.load_asset(target);bb=sm.get_bounding_box();sc=height/(bb.max.z-bb.min.z)
 a.modify();c=a.static_mesh_component;c.modify();c.set_static_mesh(sm);c.set_editor_property('override_materials',[])
 a.set_actor_scale3d(V(sc,sc,sc));a.set_actor_location(V(p[0],p[1],max(0,b['bounds'][0][2]-b['bounds'][1][2])-bb.min.z*sc),False,True)
 if target==birch:c.set_material(1,birchleaf)
 no_branch_collision(a);changes['replaced_trees'].append(n)
# Two inherited tree roots were inside Block B. Move their narrow proxies with them.
for i,n in enumerate(['S20_BareTree_16','S20_BareTree_17']):
 a=actors[n];old=baseline[n]['loc'];delta=V(1200,0,0)
 a.modify();a.set_actor_location(V(*old)+delta,False,True)
 pn='S25_Trunk_'+n
 if pn in actors:
  actors[pn].modify();actors[pn].set_actor_location(V(*baseline[pn]['loc'])+delta,False,True)
 changes['moved_trees'].append(n)
# Correct three old instanced door panels, one of which was rotated into the upper floors.
a=actors['Block_A_West_Door'];a.modify()
for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
 c.modify()
 for i,x in enumerate([-2500,3500,6500]):
  c.update_instance_transform(i,unreal.Transform(V(x,-4496,110),R(),V(1.2,.08,2.2)),True,True,True)
 c.set_material(0,EA.load_asset(rust))
tags(a,'NoKnock','S27DoorRepaired')
# North-facing garden pockets: 2.15 m pavement along the house; wide gaps at both entrances.
beds=[('North0',-2350,-430,650,350),('North1',-700,-430,1200,350),('North2',750,-430,1200,350),('North3',2550,-430,1000,350),
 ('GarageWest',-2480,1940,1120,680),('ServiceEast',5700,-2550,700,1900),('RetailEnd',-5330,120,950,640)]
for name,x,y,w,d in beds:
 cube('Bed_'+name,(x,y,3),(w,d,6),soil,False,False)
 # Low broken kerb edges, not tall walls across an open route.
 for side in [-1,1]:
  cube('Kerb_'+name+str(side),(x,y+side*(d/2+4),5),(w,8,10),concrete,False,False)
 changes['zones'].append({'name':name,'centre':[x,y],'size':[w,d]})
 for j in range(max(6,int(w*d/55000))):
  dx=rng.uniform(-w*.43,w*.43);dy=rng.uniform(-d*.39,d*.39)
  a=mesh('Shrub_'+name+'_%02d'%j,bare,(x+dx,y+dy,6),height=rng.uniform(65,145),yaw=rng.uniform(0,360),shadow=False,pivot=True)
  no_branch_collision(a)
  mesh('Grass_'+name+'_%02d'%j,'/Game/PostSovietWorld/Meshes/Trees/SM_Grass_04',(x+dx+30,y+dy-25,6),height=rng.uniform(22,43),yaw=rng.uniform(0,360),shadow=False)
  decal('Litter_'+name+'_%02d'%j,leafroot+'MI_LeafDecal_'+['Scatter','DryLitter','Poplar'][j%3],(x+dx,y+dy,15),rng.uniform(85,170),rng.uniform(70,145),rng.uniform(0,360),12)
newtrees=[(-2370,-440,800,birch),(-1130,-430,810,bare),(-430,-425,900,maple),(480,-440,850,birch),(1080,-420,760,bare),(2270,-410,920,birch),(2820,-455,770,bare),
 (-2780,1760,870,birch),(-2280,2040,740,bare),(-3540,950,940,bare),(-3820,2220,860,birch),
 (5740,-1900,850,birch),(5670,-2800,780,bare),(5750,-3340,950,birch),(6410,-1450,890,bare),
 (-5520,150,870,bare),(-5090,210,800,birch),(6500,1680,950,bare),(5430,2050,790,birch)]
for i,(x,y,h,path) in enumerate(newtrees):tree('Tree_%02d'%i,(x,y,6),path,h)
# Worn sitting places beside the entrances. Walkways remain between these and the house.
for i,(x,y,yaw) in enumerate([(-2200,-200,0),(-730,-200,0),(2420,-200,0),(-2430,1550,0),(-5350,-275,0)]):
 mesh('Bench_%02d'%i,'/Game/PostSovietWorld/Meshes/Park/SM_Bench_02',(x,y,8),size=(178,57,88),yaw=yaw,col=True)
 mesh('Bin_%02d'%i,'/Game/PostSovietWorld/Meshes/Park/SM_Trashcan_01',(x+125,y+6,8),height=74,yaw=23*i,col=True,loose=True)
 mesh('Bottle_%02d'%i,'/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/SM_beer_bottle_empty_nolabel',(x+154,y+39,8),height=24,yaw=37*i,col=True,loose=True)
for i,(x,y,yaw) in enumerate([(-1850,-170,0),(-1710,-170,0),(2020,-170,0)]):
 mesh('Bicycle_%d'%i,'/Game/SovietMisc/Meshes/Objects/SM_Bicycle0'+str(1+i%2),(x,y,8),height=105,yaw=yaw,col=True,loose=True)
# A service area behind the eastern block, not in front of a residential entrance.
cube('WastePad',(5600,-820,3),(640,700,6),concrete,False,False)
cube('WasteScreenBack',(5320,-820,110),(12,700,220),sheet,True)
cube('WasteScreenSide',(5600,-1170,110),(570,12,220),sheet,True)
for i,y in enumerate([-665,-960]):
 mesh('WasteDumpster_%d'%i,'/Game/PostSovietWorld/Meshes/SM_Dumpster',(5540,y,6),height=120,yaw=90,col=True)
 for j in range(2):mesh('WasteBag_%d_%d'%(i,j),'/Game/PostSovietWorld/Meshes/SM_Trashbag0'+str(1+j),(5800+j*45,y+45,6),height=33+j*8,yaw=54*j,loose=True,col=True)
decal('WasteMud','/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_BrownMudLeaves',(5700,-820,15),410,500,15)
# Garage work corners: stored wood, cans, wheels and stacked boxes beside the door jambs.
for i,(x,y) in enumerate([(-1240,2260),(1820,2480),(4190,2310)]):
 mesh('WorkPallet_%d'%i,'/Game/PostSovietWorld/Meshes/Port/SM_Pallet1',(x,y,0),size=(115,78,14),yaw=5+i*7,col=True,loose=True)
 mesh('WorkCrate_%d'%i,'/Game/Dvor2007/ThirdParty/Wave2/Props/CardboardBox/cardboard_box_01_1k/StaticMeshes/cardboard_box_01_1k',(x+8,y+4,14),height=46,yaw=17*i,col=True,loose=True)
 mesh('WorkCan_%d'%i,'/Game/PostSovietWorld/Meshes/Furniture/SM_Canistre',(x-75,y+20,0),height=44,yaw=i*43,col=True,loose=True)
 for j in range(2):mesh('WorkTyre_%d_%d'%(i,j),'/Game/PostSovietWorld/Meshes/Port/SM_Tire_01',(x+95,y+28,j*19),size=(63,63,19),yaw=i*23+j*31,col=True,loose=True)
# Irregular litter at edges and around the rear planting, with bare asphalt in the wheel tracks.
for i in range(44):
 if i<18:x=rng.uniform(-2700,3000);y=rng.choice([-670,-220])+rng.uniform(-23,23)
 elif i<30:x=rng.uniform(-1900,4300);y=rng.uniform(1160,1320)
 else:x=rng.uniform(5100,6000);y=rng.uniform(-3600,-1300)
 decal('EdgeLeaves_%02d'%i,leafroot+'MI_LeafDecal_'+['Scatter','Poplar','DryLitter'][i%3],(x,y,17),rng.uniform(110,200),rng.uniform(80,160),rng.uniform(0,360),20)
# Small material offsets in soil bands prevent coplanar surfaces flickering.
for a in list(actors.values()):
 for c in a.get_components_by_class(unreal.BillboardComponent)+a.get_components_by_class(unreal.ArrowComponent):
  if not c.get_editor_property('hidden_in_game'):a.modify();c.modify();c.set_hidden_in_game(True);c.set_visibility(False)
changes['owned']=owned;save();json.dump(changes,open(OUT+'/dressing.json','w'),ensure_ascii=False,indent=2)
print('DRESSED',len(owned),'owned actors;',len(changes['new_trees']),'new trees;',len(changes['replaced_trees']),'existing trees changed to autumn foliage')
