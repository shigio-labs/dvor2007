import unreal,math,json
EA=unreal.EditorAssetLibrary;ML=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
ES=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);LS=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);V=unreal.Vector;R=unreal.Rotator
aa={a.get_actor_label():a for a in ES.get_all_level_actors()};base='/Game/Dvor2007/Prologue29';owned=[]
def tags(a,*t):a.tags=[unreal.Name(n) for n in sorted(set([str(x) for x in a.tags]+list(t)))]
def actor(n,cls=unreal.StaticMeshActor):
 n='S29_'+n;a=aa.get(n)
 if not a:a=ES.spawn_actor_from_class(cls,V());a.set_actor_label(n);aa[n]=a
 a.modify();a.set_folder_path('Prologue/Stage29');tags(a,'S29Owned','NoKnock');owned.append(n)
 for c in a.get_components_by_class(unreal.BillboardComponent)+a.get_components_by_class(unreal.ArrowComponent):c.set_hidden_in_game(True);c.set_visibility(False)
 return a
def mat(n,col,rough=.7,metal=0,emit=0):
 p=base+'/'+n;m=EA.load_asset(p)
 if m:return m
 m=AT.create_asset(n,base,unreal.Material,unreal.MaterialFactoryNew());e=ML.create_material_expression(m,unreal.MaterialExpressionConstant3Vector);e.constant=unreal.LinearColor(*col,1);ML.connect_material_property(e,'',unreal.MaterialProperty.MP_BASE_COLOR)
 for x,prop in [(rough,unreal.MaterialProperty.MP_ROUGHNESS),(metal,unreal.MaterialProperty.MP_METALLIC)]:
  c=ML.create_material_expression(m,unreal.MaterialExpressionConstant);c.r=x;ML.connect_material_property(c,'',prop)
 if emit:
  c=ML.create_material_expression(m,unreal.MaterialExpressionMultiply);c.set_editor_property('const_b',emit);ML.connect_material_expressions(e,'',c,'A');ML.connect_material_property(c,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
 ML.recompile_material(m);EA.save_loaded_asset(m,False);return m
white=mat('M_Cream',(.55,.54,.47));green=mat('M_PharmacyGreen',(.018,.18,.075),.45,.1);red=mat('M_SignRed',(.42,.012,.025),.5,0,.2);metal=mat('M_BrushedSteel',(.24,.26,.23),.37,.7);dark=mat('M_Dark',(.022,.026,.025));warm=mat('M_WindowRoom',(.45,.32,.19),.8,0,.6)
def mesh(n,path,p,size=None,yaw=0,matl=None,col=False):
 a=actor(n);c=a.static_mesh_component;c.modify();m=EA.load_asset(path);assert m,path;c.set_static_mesh(m);a.set_actor_location(V(*p),False,True);a.set_actor_rotation(R(yaw=yaw),False)
 if size:
  b=m.get_bounding_box();s=b.max-b.min;a.set_actor_scale3d(V(*(size[i]/max(.001,s.to_tuple()[i]) for i in range(3))))
 if matl:
  for i in range(c.get_num_materials()):c.set_material(i,matl)
 c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if col else unreal.CollisionEnabled.NO_COLLISION);a.set_actor_enable_collision(col)
 return a
def box(n,p,s,m=white,col=False):return mesh(n,'/Game/Dvor2007/Geometry/S25/SM_SolidCubeNanite',p,s,matl=m,col=col)
def text(n,s,p,size=14,yaw=0,col=(230,222,199)):
 a=actor(n,unreal.TextRenderActor);a.set_actor_location(V(*p),False,True);a.set_actor_rotation(R(yaw=yaw),False);c=a.text_render;c.set_text(s);c.set_world_size(size);c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER);c.set_text_render_color(unreal.Color(*col,255));return a
def light(n,p,power=100,radius=250,temp=2900):
 a=actor(n,unreal.PointLight);a.set_actor_location(V(*p),False,True);c=a.point_light_component;c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_intensity(power);c.set_attenuation_radius(radius);c.set_temperature(temp);c.set_use_temperature(True);c.set_cast_shadows(True);return a
def skel(n,kind,anim,p,yaw=180,phase=0):
 a=actor(n,unreal.SkeletalMeshActor);a.set_actor_location(V(*p),False,True);a.set_actor_rotation(R(yaw=yaw),False);c=a.skeletal_mesh_component;c.modify();c.set_skeletal_mesh_asset(EA.load_asset(base+'/SK_'+kind));c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION);c.set_mobility(unreal.ComponentMobility.MOVABLE);c.override_animation_data(EA.load_asset(base+'/A_'+kind+'_'+anim),True,True,phase,1);a.set_actor_enable_collision(False);return a
def archive(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_is_temporarily_hidden_in_editor(True);a.set_actor_enable_collision(False);a.set_folder_path('Archive/Stage29');tags(a,'S29Archived','NoKnock')
LS.set_current_level_by_name('L_ShopInterior')
a=aa['S26_Checkout'];a.modify();a.static_mesh_component.modify();a.static_mesh_component.set_static_mesh(EA.load_asset(base+'/SM_S29_Checkout'));a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
t=aa['S26_Till'];t.modify();c=t.get_editor_property('cashier');c.modify();c.set_skeletal_mesh_asset(EA.load_asset(base+'/SK_Sasha29'));c.set_relative_location(V(9,98,0),False,False);c.set_relative_rotation(R(yaw=180),False,False);c.set_material(0,EA.load_asset('/Game/Dvor2007/Characters/Sasha/M_Sasha'));t.set_editor_property('scan',EA.load_asset(base+'/A_Sasha_Checkout29'));t.get_editor_property('customer_display').set_relative_location(V(95,-30,132),False,False)
for x in [-5105,-5021]:
 for y in [-2118,-2092]:box('ImpulsePost_%d_%d'%(x,y),(x,y,83),(2.8,2.8,138),metal,True)
box('ImpulseBase',(-5063,-2105,18),(91,35,8),dark,True);box('ImpulseBack',(-5063,-2090,86),(85,1.5,137),white)
for z in [99,125,148]:box('ImpulsePriceRail%d'%z,(-5063,-2121,z-2),(87,2,4),red)
text('ImpulsePrice','ЧАЙ  18-00',(-5063,-2122,142),3.5,-90)
# Wire baskets, support rails and overhead department labels give the fixtures a real use.
for i,(s,p) in enumerate([('ХЛЕБ',(-5134,-3209,226)),('МОЛОЧНЫЕ ПРОДУКТЫ',(-5834,-2740,239)),('КРУПЫ  •  ЧАЙ',(-5395,-2700,210))]):text('Department%d'%i,s,p,12,0)
for i,(x,y) in enumerate([(-5340,-3158),(-5570,-3158)]):
 box('BasketBase%d'%i,(x,y,27),(45,32,3),green)
 for yy in [-15,15]:box('BasketRim%d_%d'%(i,yy),(x,y+yy,52),(45,2,3),green)
 for j in range(9):
  for yy in [-15,15]:box('BasketWire%d_%d_%d'%(i,j,yy),(x-20+j*5,y+yy,40),(1,1,24),green)
light('SashaSoftKey',(-5200,-2125,228),75,240,3400)
# The old rear-facing monitor sign was embedded in Sasha's shoulder.
for n,a in aa.items():
 if n.startswith('S26_') and ('RegisterScreen' in n or 'TillScreen' in n):archive(a)
LS.set_current_level_by_name('L_Courtyard')
# Match the pharmacy reference: white fascia, red letters and green joinery.
for n in ['S25_PharmacySignFace','S25_PharmacyCrossV','S25_PharmacyCrossH']:
 if n in aa:archive(aa[n])
for n,a in aa.items():
 if n.startswith('S25_Pharmacy') and any(k in n for k in ['Frame','DoorV','DoorH','Handle']):
  a.modify()
  for c in a.get_components_by_class(unreal.StaticMeshComponent):c.modify();c.set_material(0,green)
for n in ['S25_PharmacySign','S25_PharmacyCanopy']:
 a=aa[n];a.modify();a.static_mesh_component.set_material(0,white)
box('PharmacyFascia',(-4914,-3900,334),(3,990,90),white)
text('PharmacyLetters','АПТЕКА',(-4910,-3900,305),62,0,(175,20,38))
for i,y in enumerate([-4280,-3650]):
 box('PharmacyFrameV%dL'%i,(-4934,y-132,184),(13,7,169),green)
 box('PharmacyFrameV%dR'%i,(-4934,y+132,184),(13,7,169),green)
 for z in [100,268]:box('PharmacyFrameH%d_%d'%(i,z),(-4934,y,z),(13,270,7),green)
 for j in range(19):box('PharmacyBlind%d_%d'%(i,j),(-4941,y-122+j*13,185),(1,6,152),white)
for yy in [-4113,-3987]:box('PharmacyDoorFrame%d'%yy,(-4940,yy,124),(15,9,248),green)
box('PharmacyDoorTop',(-4940,-4050,246),(15,135,9),green);box('PharmacyDoorBottom',(-4934,-4050,37),(12,120,74),green)
box('PharmacyDoorMid',(-4934,-4050,188),(12,120,6),green)
for y in [-4380,-3520]:
 mesh('PharmacyBin%d'%y,'/Game/PostSovietWorld/Meshes/Port/SM_Tire_01',(-4820,y,4),(65,65,18),matl=green)
 text('PharmacyHours%d'%y,'9:00 — 21:00',(-4920,y,170),6,0)
# Peaceful courtyard residents, not replacements for any enemy assets.
skel('Neighbour_Nina','Neighbour','Sit',(850,-4285,11),0,0)
skel('Neighbour_Valya','Neighbour','Sit',(945,-4285,11),0,2.5)
light('BenchWarm', (915,-4300,205),100,370,2850)
skel('Mechanic_Wheel','Mechanic','Repair',(-2390,-3590,7),0)
skel('Mechanic_Friend','Mechanic','Idle',(-2210,-3625,7),-35,2)
box('Toolbox',(-2290,-3640,17),(45,25,25),green,True)
box('JackBase',(-2385,-3545,5),(34,30,7),metal)
box('JackScrew',(-2385,-3545,17),(5,5,25),metal)
mesh('SpareTyre','/Game/PostSovietWorld/Meshes/Port/SM_Tire_01',(-2470,-3610,10),(61,61,20))
for j in range(3):box('RepairTools%d'%j,(-2297+j*8,-3660,3),(3,19,2),metal)
light('RepairWarm',(-2290,-3650,200),80,340,2900)
pedcls=unreal.load_class(None,'/Script/Dvor2007.DvorPedestrian')
for i,(kind,points) in enumerate([('Neighbour',[(-3900,-4260,100),(-2050,-4260,100)]),('Mechanic',[(-4650,-1950,100),(-4650,-2900,100)])]):
 a=actor('WalkingNeighbour%d'%i,pedcls);a.set_editor_property('body_mesh',EA.load_asset(base+'/SK_'+kind));a.set_editor_property('idle_anim',EA.load_asset(base+'/A_'+kind+'_Idle'));a.set_editor_property('walk_anim',EA.load_asset(base+'/A_'+kind+'_Walk'));a.set_editor_property('walk_speed',80);a.set_editor_property('anim_walk_speed',80);a.set_editor_property('patrol_points',[V(*p) for p in points]);a.set_actor_location(V(*points[0]),False,True);a.set_editor_property('seed',290+i);tags(a,'S29Civilian')
# Three occupied rooms behind the existing facade openings; never in front of a wall.
wa=aa['S12_Block_C_East_SM_WindowWide01_Glass'];wc=wa.get_components_by_class(unreal.InstancedStaticMeshComponent)[0]
selected=[]
for i in range(wc.get_instance_count()):
 tr=wc.get_instance_transform(i,True);p=tr.translation
 if abs(p.y+51)<1 and abs(p.z-500)<1 and any(abs(p.x-x)<1 for x in [-667.846,492.769,1073.077]):selected.append((i,tr))
# Keep the original window glass. Rooms are geometrically behind it.
for k,(_,tr) in enumerate(selected):
 x=tr.translation.x;z=tr.translation.z
 box('OccupiedRoomBack%d'%k,(x,155,z+70),(168,3,140),warm)
 for dx in [-85,85]:box('OccupiedRoomSide%d_%d'%(k,dx),(x+dx,56,z+70),(3,200,140),white)
 box('OccupiedRoomFloor%d'%k,(x,55,z-2),(172,200,4),dark)
 box('OccupiedRoomCeiling%d'%k,(x,55,z+142),(172,200,4),white)
 a=skel('WindowResident%d'%k,'Mechanic' if k%2 else 'Neighbour','Idle',(x,55,z-68),180,k);tags(a,'S29WindowResident')
 light('OccupiedWindow%d'%k,(x,105,z+110),65,170,2800)
# Story-only staged encounter; remains hidden until the return trigger fires.
LS.set_current_level_by_name('L_Flat')
for n,kind,p,yaw,tag in [('Fox','fox',(500,-4850,2),-65,'S29Fox'),('Cat','cat_v2_fursuit',(705,-4880,2),95,'S29Cat'),('Hyena','hyena',(610,-4905,2),180,'S29Hyena'),('Raccoon','raccoon',(655,-4775,2),165,'S29Raccoon')]:
 a=actor('Encounter_'+n,unreal.SkeletalMeshActor);a.set_actor_location(V(*p),False,True);a.set_actor_rotation(R(yaw=yaw),False);c=a.skeletal_mesh_component;c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_skeletal_mesh_asset(EA.load_asset('/Game/Dvor2007/Characters/Furries/'+kind+'/SK_'+kind));c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION);c.override_animation_data(EA.load_asset('/Game/Dvor2007/Characters/Furries/'+kind+'/S24/A_'+kind+'_idle_anim'),True,True,0,.8);a.set_actor_enable_collision(False);a.set_actor_hidden_in_game(True);tags(a,'S29Encounter',tag)
# External costume gadget, not an anatomical or explicit sexual animation.
opt=unreal.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
if not EA.does_asset_exist(base+'/SM_Spinner'):
 t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/SM_Spinner.fbx';t.destination_path=base;t.destination_name='SM_Spinner';t.automated=True;t.save=True;t.options=opt;AT.import_asset_tasks([t])
sp=mesh('Spinner',base+'/SM_Spinner',(610,-4877,108),yaw=0,matl=mat('M_OrangeGadget',(.5,.12,.015),.4,.2));sp.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE);sp.set_actor_hidden_in_game(True);tags(sp,'S29Spinner')
for n,a in aa.items():
 if n=='S10_Fridge_Door':a.modify();tags(a,'DvorStoryFridge')
 if n.startswith('S12_Food_') or n in ['S10_Fridge_Pot','S10_Fridge_PotLid','S10_Fridge_Bowl','S10_Fridge_FoodBox','S10_Fridge_Box2','S10_Fridge_Coffee','S10_Fridge_Vinegar']:
  a.modify();tags(a,'DvorStoryFridgeFood','NoKnock')
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump({'created':owned,'windows':len(selected),'checkout_clearance_cm':8,'cashier_rel':[9,98,0]},open('D:/dvor2007_work/auto/s29/applied.json','w'),indent=2)
print('SCENE_APPLIED',len(owned),'window rooms',len(selected))
