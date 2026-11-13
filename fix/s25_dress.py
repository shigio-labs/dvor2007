"""Stage25 dressing after the walking loop has passed. Seeded; owned names make reruns stable."""
import unreal,random,json,math
EA=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
V=unreal.Vector;R=unreal.Rotator;rng=random.Random(2507)
actors={a.get_actor_label():a for a in EAS.get_all_level_actors()};created=[]
LES.set_current_level_by_name('L_Courtyard')
def actor(n,cls):
 n='S25_'+n;a=actors.get(n)
 if not a:a=EAS.spawn_actor_from_class(cls,V());a.set_actor_label(n);actors[n]=a
 a.modify();a.set_folder_path('Stage25');a.tags=[unreal.Name('S25Owned')];created.append(n);return a
def mesh(n,path,pos,size=None,scale=1,yaw=0,mat=None,col=False,ground=False):
 a=actor(n,unreal.StaticMeshActor);c=a.static_mesh_component;c.modify();m=EA.load_asset(path);assert m,path;c.set_static_mesh(m)
 b=m.get_bounding_box();ext=b.max-b.min
 s=V(*(size[i]/max(ext.to_tuple()[i],.001) for i in range(3))) if size else V(scale,scale,scale)
 a.set_actor_scale3d(s);a.set_actor_rotation(R(yaw=yaw),False)
 p=V(*pos)
 if ground:
  center=(b.min+b.max)*.5;shift=unreal.MathLibrary.rotate_angle_axis(V(center.x*s.x,center.y*s.y,b.min.z*s.z),yaw,V(0,0,1));p-=shift
 a.set_actor_location(p,False,True);c.set_collision_profile_name('BlockAll' if col else 'NoCollision')
 if mat:c.set_material(0,EA.load_asset(mat) if isinstance(mat,str) else mat)
 return a
def cube(n,pos,size,mat,col=False):return mesh(n,'/Engine/BasicShapes/Cube',pos,size=size,mat=mat,col=col)
def decal(n,mat,x,y,z,w,h,yaw=0):
 a=actor(n,unreal.DecalActor);a.set_actor_location(V(x,y,z),False,True);a.set_actor_rotation(R(pitch=-90,yaw=yaw),False)
 c=a.decal;c.modify();c.set_decal_material(EA.load_asset(mat));c.set_editor_property('decal_size',V(22,w/2,h/2));c.set_editor_property('sort_order',3)
 for b in a.get_components_by_class(unreal.BillboardComponent):b.set_visibility(False);b.set_hidden_in_game(True)
 return a
def point(n,p,lumens,radius,temp):
 a=actor(n,unreal.PointLight);a.set_actor_location(V(*p),False,True);c=a.point_light_component;c.modify();c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_intensity_units(unreal.LightUnits.LUMENS);c.set_intensity(lumens);c.set_attenuation_radius(radius);c.set_temperature(temp);c.set_use_temperature(True);c.set_cast_shadows(True);c.set_source_radius(14);return a
def mat_const(n,color,emissive=0,rough=.6):
 path='/Game/Dvor2007/Materials/S25/'+n
 m=EA.load_asset(path) if EA.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(n,'/Game/Dvor2007/Materials/S25',unreal.Material,unreal.MaterialFactoryNew())
 MEL.delete_all_material_expressions(m)
 e=MEL.create_material_expression(m,unreal.MaterialExpressionConstant3Vector);e.constant=unreal.LinearColor(*color,1);MEL.connect_material_property(e,'',unreal.MaterialProperty.MP_BASE_COLOR)
 r=MEL.create_material_expression(m,unreal.MaterialExpressionConstant);r.r=rough;MEL.connect_material_property(r,'',unreal.MaterialProperty.MP_ROUGHNESS)
 if emissive:
  e=MEL.create_material_expression(m,unreal.MaterialExpressionConstant3Vector);e.constant=unreal.LinearColor(*(v*emissive for v in color),1);MEL.connect_material_property(e,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
 MEL.recompile_material(m);EA.save_loaded_asset(m,False);return m
concrete='/Game/Dvor2007/Materials/S20/M_FacadeWeatheredConcrete'
iron='/Game/Dvor2007/Materials/S20/M_BalconyRust'
frame=mat_const('M_PharmacyFrame',(.12,.15,.115),0,.75)
glass=mat_const('M_PharmacyWindow',(.20,.13,.055),.65,.22)
cross=mat_const('M_PharmacyCross',(.12,.52,.08),2.5,.5)
# Correct scale and axis on the four confirmed blank wallpaper surfaces.
for n in ['K_Partition_A','K_Partition_B','K_Partition_Top','K_Wall_E']:
 a=actors[n];a.modify();c=a.static_mesh_component;c.modify();o,e=a.get_actor_bounds(False);axis='YZ' if e.x<e.y else 'XZ'
 c.set_material(0,EA.load_asset('/Game/Dvor2007/Materials/S19/M_S16K_WpBeige_'+axis))
# Pharmacy glazing, mullions, worn canopy, product silhouettes and small practical lights.
for k,y in enumerate([-4280,-3650]):
 cube('PharmacyWindow'+str(k),(-4948,y,184),(8,260,160),glass)
 for dz in [-83,83]:cube('PharmacyWinH%d_%d'%(k,dz),(-4940,y,184+dz),(12,276,6),frame)
 for dy in [-135,0,135]:cube('PharmacyWinV%d_%d'%(k,dy),(-4938,y+dy,184),(12,6,170),frame)
 for row in range(3):
  cube('PharmacyShelf%d_%d'%(k,row),(-4936,y,135+row*44),(6,245,3),frame)
  for j in range(6):
   cube('PharmacyPack%d_%d_%d'%(k,row,j),(-4932,y-108+j*39,148+row*44),(6,rng.uniform(10,23),rng.uniform(16,27)),concrete)
cube('PharmacyCanopy',(-4830,-4050,287),(275,270,14),iron)
cube('PharmacyCrossV',(-4904,-4340,354),(10,18,62),cross);cube('PharmacyCrossH',(-4904,-4340,354),(10,62,18),cross)
point('PharmacyPractical',(-4810,-4050,264),350,650,2900)
point('BusPractical',(-4690,-1150,290),260,650,4100)
point('ShopSignWash',(-4730,-2420,440),220,700,3100)
# Two street lamps, each placed as a complete visible fixture with a matching pool of light.
for i,(x,y,temp) in enumerate([(-3490,-3350,3000),(-3490,-650,4100)]):
 a=mesh('StreetFixture%d'%i,'/Game/PostSovietWorld/Meshes/SM_Streetlight01',(x,y,0),size=(140,150,620),yaw=180,ground=True)
 point('StreetPool%d'%i,(x-45,y,565),2200,1250,temp)
# Bare tree groups along the new retail lane, leaving sidewalks and crossings open.
tree='/Game/Dvor2007/Geometry/S20/SM_DeadMaple'
positions=[(-3330,-900),(-3290,-1950),(-3380,-2850),(-3200,-3500),(-5520,-4850),(-5640,-800),(-3940,70),(-1360,-3400),(900,-1050)]
for i,(x,y) in enumerate(positions):
 sc=rng.uniform(.72,1.02);a=mesh('RetailTree%d'%i,tree,(x,y,5),scale=sc,yaw=rng.uniform(0,360),ground=True)
 a.tags.extend([unreal.Name('NoKnock'),unreal.Name('DvorNoCollide')])
 t=mesh('RetailTrunk%d'%i,'/Engine/BasicShapes/Cylinder',(x,y,90),size=(30,30,170),col=True);t.set_actor_hidden_in_game(True);t.set_is_temporarily_hidden_in_editor(True)
 for j in range(4):
  bx=x+rng.uniform(-170,170);by=y+rng.uniform(-170,170)
  a=mesh('RetailShrub%d_%d'%(i,j),tree,(bx,by,5),scale=rng.uniform(.10,.18),yaw=rng.uniform(0,360),ground=True);a.static_mesh_component.set_cast_shadow(False)
  a.tags.extend([unreal.Name('NoKnock'),unreal.Name('DvorNoCollide')])
for i,(x,y) in enumerate([(-3350,-1300),(-3330,-2400),(-3260,-3100),(-5250,-4730),(-1360,-3420),(800,-1120)]):
 decal('MudGroup%d'%i,'/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_BrownMudLeaves',x,y,16,580,340,rng.uniform(0,360))
 for j in range(5):
  a=mesh('Grass%d_%d'%(i,j),'/Game/PostSovietWorld/Meshes/Trees/SM_Grass_04',(x+rng.uniform(-200,200),y+rng.uniform(-130,130),6),scale=rng.uniform(.5,.9),yaw=rng.uniform(0,360),ground=True)
  a.static_mesh_component.set_cast_shadow(False);a.tags.extend([unreal.Name('NoKnock'),unreal.Name('DvorNoCollide')])
# Scanned autumn litter and muddy wheel tracks collect at edges, not across every square metre.
for i in range(52):
 x=rng.choice([-4840,-4510,-3830])+rng.uniform(-40,40);y=rng.uniform(-4300,-500)
 decal('RetailLeaves%d'%i,'/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_'+rng.choice(['Scatter','DryLitter','Poplar']),x,y,20,rng.uniform(100,210),rng.uniform(90,170),rng.uniform(0,360))
for i,(x,y) in enumerate([(-4300,-3300),(-4050,-1800),(-4250,-900),(-4140,-4100)]):
 decal('RetailTrack%d'%i,'/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_MuddyTracks',x,y,14,230,600,0)
for i in range(16):
 decal('RetailWet%d'%i,'/Game/Dvor2007/Materials/Instances/MI_Puddle_'+str(i%8),rng.uniform(-4440,-3910),rng.uniform(-4300,-350),16,rng.uniform(130,380),rng.uniform(90,250),rng.uniform(0,360))
# Daily clutter clustered by destinations; these are real loose physics objects.
for i,(x,y) in enumerate([(-4830,-3020),(-4810,-4450),(-4840,-775),(-3200,-3510)]):
 mesh('Bin%d'%i,'/Game/PostSovietWorld/Meshes/Park/SM_Trashcan_01',(x,y,14),size=(38,38,75),yaw=i*34,ground=True,col=True)
 for j in range(2):
  a=mesh('Bottle%d_%d'%(i,j),'/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/SM_beer_bottle_empty_nolabel',(x+50+j*24,y+25-j*40,14),size=(7,7,24),ground=True,col=True);a.tags.append(unreal.Name('Breakable'))
for i,(x,y) in enumerate([(-5350,-4570),(-5480,-4600),(-5200,-4690)]):
 mesh('Barrel%d'%i,'/Game/PostSovietWorld/Meshes/Port/SM_Barrel_01',(x,y,0),size=(58,58,87),yaw=33*i,ground=True,col=True)
mesh('RetailBench','/Game/PostSovietWorld/Meshes/Park/SM_Bench_02',(-4850,-650,14),size=(180,60,90),yaw=90,ground=True,col=True)
mesh('RetailPallet','/Game/PostSovietWorld/Meshes/Port/SM_Pallet1',(-5630,-4660,0),size=(120,80,15),yaw=18,ground=True,col=True)
# Expensive small branch shadows are unnecessary; trunks and full trees still cast shadows.
for a in actors.values():
 if any(s in a.get_actor_label() for s in ['DryShrub','_Shrub_','RetailShrub']):
  a.modify()
  for c in a.get_components_by_class(unreal.StaticMeshComponent):c.modify();c.set_cast_shadow(False)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump({'seed':2507,'owned':created,'count':len(created)},open('D:/dvor2007_work/auto/s25/dressing.json','w'),ensure_ascii=False,indent=2)
print('DRESSED',len(created),'owned actors; 9 trees, 36 shrubs, 30 grass groups')
