exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s22';os.makedirs(S18_OUT,exist_ok=True)
def put(n,path,x,y,z,h=None,yaw=0,mat=None,level='L_Courtyard',collision=False):
 a=mesh20('S22_'+n,path,(x,y,z),R(0,yaw),mat=mat,level=level,collision=collision)
 lo,hi=mesh_bounds19(a);geom_place19(a,x,y,z,scale=h/max(.01,hi[2]-lo[2]) if h else None)
 smc(a).set_collision_profile_name('BlockAll'if collision else'NoCollision');a.set_actor_enable_collision(collision);a.set_folder_path('S22/'+level);return a
def box(n,loc,size,mat,level='L_Courtyard',collision=False):
 a=mesh20('S22_'+n,'/Engine/BasicShapes/Cube',loc,scale=tuple(v/100 for v in size),mat=mat,level=level,collision=collision);smc(a).set_collision_profile_name('BlockAll'if collision else'NoCollision');a.set_actor_enable_collision(collision);return a
def rod(n,start,end,diam,mat,level='L_Flat'):
 v=V(*end)-V(*start);a=mesh20('S22_'+n,'/Engine/BasicShapes/Cylinder',tuple((x+y)/2 for x,y in zip(start,end)),unreal.MathLibrary.make_rot_from_z(v),scale=(diam/100,diam/100,v.length()/100),mat=mat,level=level);smc(a).set_collision_profile_name('NoCollision');return a
# Finish small domestic activities on the actual top surface.
for n,x,y in [('S22_KitchenBread',1004,-4625),('S22_KitchenMug',1040,-4617),('S22_KitchenMug2',985,-4580)]:geom_place19(one(n),x,y,763.6)
dark='/Game/Dvor2007/Materials/Instances/MI_Col_S13_PhoneBlack'
charge=[(743,-4576,757),(749,-4567,756.3),(760,-4550,756.3),(780,-4552,756.3),(795,-4541,755),(799,-4530,718)]
for i in range(len(charge)-1):rod('PhoneCharge_%d'%i,charge[i],charge[i+1],.18,dark)
box('PhoneCharger',(799,-4529,720),(3.2,2.5,4.8),dark,'L_Flat')
put('BathroomTowel','/Game/PostSovietWorld/Meshes/SM_ShowersTowel',868,-5303,793,h=61,yaw=90,level='L_Flat')
box('BathShelf',(870,-5265,827),(11,38,2),'/Game/Dvor2007/Materials/S20/M_FridgeAgedEnamel','L_Flat')
# Use available textured household bottles, reducing their dimensions to toiletries.
put('BathBottle1','/Game/SovietKitchen/Meshes/Objects/Coffee01',871,-5276,828.2,h=14,level='L_Flat')
put('BathBottle2','/Game/SovietKitchen/Meshes/Objects/Coffee01',871,-5255,828.2,h=10,level='L_Flat')
box('BathMat',(981,-5280,682),(65,105,1.5),mats(one('Rug'))[0],'L_Flat')
# Keep the scanned bathtub UVs/normal map, soften dark grime instead of flattening the whole assembly.
m=material21('M_S22_BathRestored');bc=ex20(m,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset('/Game/PostSovietWorld/Textures/T_Bathtub01_BC'))
mix=ex20(m,unreal.MaterialExpressionLinearInterpolate,const_alpha=.24);link20(bc,mix,'A','RGB');link20(color20(m,(.58,.55,.48)),mix,'B');output20(mix,m,MP.MP_BASE_COLOR)
nor=ex20(m,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset('/Game/PostSovietWorld/Textures/T_Bathtub01_Norm'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL);output20(nor,m,MP.MP_NORMAL,'RGB');output20(constant20(m,.51),m,MP.MP_ROUGHNESS);finish20(m);smc(one('S9_Bath_Tub')).set_material(0,m)
# Repair plain architectural infill with the existing weathered finish.
facade=EAL.load_asset('/Game/Dvor2007/Materials/S20/M_FacadeWeatheredConcrete');fixed=[]
for a in all_actors():
 n=label(a)
 if a.get_editor_property('hidden')or not any(k in n for k in ['Block_','Facade','Balcony']):continue
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  for i in range(c.get_num_materials()):
   ma=c.get_material(i);s=ma.get_name() if ma else ''
   if not ma or s=='WorldGridMaterial' or any(k in s for k in ['Col_Panel','Col_White','Col_CanopyConcrete']):c.set_material(i,facade);fixed.append(n)
# Cluster garage clutter, leaving a 5.5m driveway and door swing space.
for i,(x,y) in enumerate([(-950,2010),(-400,2065),(850,2050),(1780,2180),(3020,2060),(4030,2110),(4940,2090)]):
 put('GarageTire_%02d'%i,'/Game/PostSovietWorld/Meshes/Port/SM_Tire_01',x,y,0,h=35,yaw=17*i,collision=True)
 if i%2==0:
  a=put('GarageBarrel_%02d'%i,'/Game/PostSovietWorld/Meshes/Port/SM_Barrel_01',x+80,y+18,0,h=87,yaw=23*i,collision=True);a.tags=[unreal.Name('Knockable')]
 if i%3==0:put('GaragePallet_%02d'%i,'/Game/PostSovietWorld/Meshes/Port/SM_Pallet1',x-110,y,0,h=15,yaw=8,collision=True)
for i,(x,y)in enumerate([(-1650,850),(2300,950),(4650,-1500),(4780,-3400)]):
 put('Bin_%d'%i,'/Game/PostSovietWorld/Meshes/Park/SM_Trashcan_01',x,y,0,h=90,yaw=i*70,collision=True)
 for j in range(2):put('Bag_%d_%d'%(i,j),'/Game/PostSovietWorld/Meshes/SM_Trashbag01',x+65+j*45,y+15,0,h=32+j*8,yaw=j*100)
# Planted strips replace featureless asphalt; crossings and driving lane remain clear.
soil=mats(one('Lawn_BlockC'))[0];bark='/Game/PostSovietWorld/Materials/M_Bark03';tree='/Game/Dvor2007/Geometry/S20/SM_DeadMaple'
gardens=[(-1000,1020,2500,420),(2700,1020,1750,420),(4700,-2000,420,2600),(-1520,-1370,950,420),(1800,-1370,1300,420)]
rng=random.Random(2207)
for g,(cx,cy,w,d) in enumerate(gardens):
 box('Garden_%d'%g,(cx,cy,1),(w,d,2),soil)
 count=max(2,round(max(w,d)/540))
 for j in range(count):
  x=cx+(j/(count-1)-.5)*(w-180) if w>d else cx+rng.uniform(-90,90)
  y=cy+(j/(count-1)-.5)*(d-180) if d>w else cy+rng.uniform(-65,65)
  a=put('Tree_%d_%d'%(g,j),tree,x,y,2,h=rng.uniform(620,880),yaw=rng.uniform(0,360),mat=bark,collision=True)
  for k in range(smc(a).get_num_materials()):smc(a).set_material(k,EAL.load_asset(bark))
  for k in range(3):
   a=put('Shrub_%d_%d_%d'%(g,j,k),tree,x+rng.uniform(-150,150),y+rng.uniform(-100,100),2,h=rng.uniform(100,190),yaw=rng.uniform(0,360),mat=bark)
   for slot in range(smc(a).get_num_materials()):smc(a).set_material(slot,EAL.load_asset(bark))
 for k in range(12):
  LES.set_current_level_by_name('L_Courtyard');a=EAS.spawn_actor_from_class(unreal.DecalActor,V(cx+rng.uniform(-w*.48,w*.48),cy+rng.uniform(-d*.48,d*.48),4),R(-90,rng.uniform(0,360)))
  a.set_actor_label('S22_GardenLeaves_%d_%d'%(g,k));a.decal.set_decal_material(EAL.load_asset('/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_DryLitter'));a.decal.set_editor_property('decal_size',V(8,90,75))
# Existing bystanders now wear the supplied period outfit and walk on its own rig.
for a in find('^Ped_[1-5]$'):
 a.set_editor_property('body_mesh',EAL.load_asset('/Game/Dvor2007/Characters/Player/SK_Player'));a.set_editor_property('walk_anim',EAL.load_asset('/Game/Dvor2007/Characters/Player/A_Walk'));a.set_editor_property('idle_anim',EAL.load_asset('/Game/Dvor2007/Characters/Player/A_Player_Idle'));a.set_editor_property('anim_walk_speed',170)
 c=a.get_component_by_class(unreal.SkeletalMeshComponent);c.set_skeletal_mesh_asset(EAL.load_asset('/Game/Dvor2007/Characters/Player/SK_Player'));c.set_material(0,EAL.load_asset('/Game/Dvor2007/Materials/S21/M_Player'))
# Weapon is acquired in-world, not silently given on waking.
a=put('WeaponPickup','/Game/Dvor2007/Weapons/SM_AKM',5210,2350,92,yaw=15);a.tags=[unreal.Name('DvorWeaponPickup')]
put('WeaponPallet','/Game/PostSovietWorld/Meshes/Port/SM_Pallet_Barrel',5210,2350,0,h=92,collision=True)
for a in all_actors():
 for c in a.get_components_by_class(unreal.ArrowComponent)+a.get_components_by_class(unreal.BillboardComponent):c.set_hidden_in_game(True);c.set_visibility(False)
json.dump({'facade_repairs':fixed,'gardens':gardens},open(S18_OUT+'/details.json','w'),ensure_ascii=False,indent=2)
save20()
