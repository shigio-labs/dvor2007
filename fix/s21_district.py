# Executed inside editor after stage21 module build.
exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
# Corrugated, weathered garage paint; retain existing scanned surface detail.
steel21=projected20('M_GarageWeatheredSteel',(.15,.19,.17),.73,.5,.018,False)
roof21=projected20('M_GarageRoof',(.12,.125,.12),.9,.35,.025,False)
brick21=EAL.load_asset('/Game/Dvor2007/Materials/S20/M_FacadeWeatheredConcrete')
cube='/Engine/BasicShapes/Cube'
def box21(n,pos,size,mat,coll=True):
 a=mesh20(n,cube,pos,scale=tuple(v/100 for v in size),mat=mat,collision=coll);a.set_folder_path('S21/District');a.set_editor_property('tags',[unreal.Name('NoKnock')]);return a
# Two short garage rows, separated by a pedestrian passage and facing a 6m service lane.
for i,x in enumerate([-900,-540,-180,180,540,900,1260,1620,3500,3860,4220,4580]):
 y=3260
 box21('S21_Garage_%02d_Back'%i,(x,y+300,136),(360,18,272),brick21)
 for side in [-1,1]:box21('S21_Garage_%02d_Side%d'%(i,side),(x+side*175,y,136),(10,600,272),brick21)
 box21('S21_Garage_%02d_Roof'%i,(x,y,278),(378,628,16),roof21)
 box21('S21_Garage_%02d_Lintel'%i,(x,y-300,259),(358,16,26),brick21)
 for j in [-1,1]:
  door=box21('S21_Garage_%02d_Door%d'%(i,j),(x+j*83,y-306,124),(162,7,244),steel21)
  for r in range(6):box21('S21_Garage_%02d_Rib%d_%d'%(i,j,r),(x+j*83-65+r*26,y-311,124),(3,3,236),steel21,False)
  box21('S21_Garage_%02d_Handle%d'%(i,j),(x+j*12,y-318,112),(3,7,21),roof21,False)
  for h in [40,210]:box21('S21_Garage_%02d_Hinge%d_%d'%(i,j,h),(x+j*161,y-314,h),(5,6,12),roof21,False)
 n='S21_Garage_Number%02d'%i;a=one(n)
 if not a:a=EAS.spawn_actor_from_class(unreal.TextRenderActor,V(x,y-316,226),R(0,-90));a.set_actor_label(n)
 a.text_render.set_text(str(31+i));a.text_render.set_world_size(17);a.text_render.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER);a.text_render.set_text_render_color(unreal.Color(165,162,140,255))
# Raised service sidewalk. Access from the east stays 6m wide.
box21('S21_Garage_Sidewalk',(1950,2805,4),(6250,180,8),brick21)
for x in [-1400,2200,5100]:
 box21('S21_Service_Planter_%d'%x,(x,3350,13),(160,540,26),brick21)
# Reuse textured transformer equipment with actual mesh bounds.
for i,(x,y) in enumerate([(5800,3300),(6050,3300)]):
 p='/Game/Dvor2007/ThirdParty/modular_electricity_poles/transformer_01'
 a=mesh20('S21_Transformer_%d'%i,p,(x,y,0),collision=True)
 lo,hi=mesh_bounds19(a);sc=180/(hi[2]-lo[2]);a.set_actor_scale3d(V(sc,sc,sc));geom_place19(a,x,y,12)
 box21('S21_Transformer_Plinth%d'%i,(x,y,6),(210,210,12),brick21)
# Weathered utility enclosure, independent from the residential route.
box21('S21_UtilityRear',(5900,3550,140),(720,20,280),brick21)
for x in [5550,6250]:box21('S21_UtilitySide%d'%x,(x,3400,140),(18,300,280),brick21)
box21('S21_UtilityRoof',(5900,3400,285),(740,340,16),roof21)
# Dry vegetation outlines edges, never the driveable lane.
rng=random.Random(212007)
for i,(x,y) in enumerate([(-1900,2800),(-1900,3700),(2450,3300),(2850,3550),(5350,3700),(6700,3400),(7300,3100),(8300,2800),(-4200,2200),(-4200,3300),(7200,1400),(8000,600)]):
 sc=rng.uniform(.9,1.25);a=mesh20('S21_DistrictTree_%02d'%i,'/Game/Dvor2007/Geometry/S20/SM_DeadMaple',(x,y,0),R(0,rng.uniform(0,360)),(sc,sc,sc),collision=True);geom_place19(a,x,y,0)
 for j in range(3):
  a=mesh20('S21_DistrictShrub_%02d_%d'%(i,j),'/Game/Dvor2007/Geometry/S20/SM_DeadMaple',(x+rng.uniform(-150,150),y+rng.uniform(-150,150),0),R(0,rng.uniform(0,360)),(.2,.2,.2),collision=False)
  lo,hi=mesh_bounds19(a);a.set_actor_location(a.get_actor_location()+V(0,0,-lo[2]),False,False)
 for j in range(4):
  n='S21_DistrictLitter_%02d_%d'%(i,j);a=one(n)
  if not a:a=EAS.spawn_actor_from_class(unreal.DecalActor,V(x+rng.uniform(-200,200),y+rng.uniform(-160,160),14),R(-90,rng.uniform(0,360)));a.set_actor_label(n)
  a.decal.set_decal_material(EAL.load_asset('/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_DryLitter'));a.decal.set_editor_property('decal_size',V(20,110,90))
# Deliberately sparse, warm fixtures in the service court.
for i,(x,y) in enumerate([(-1600,2400),(2600,2400),(6500,2500)]):
 box21('S21_ServicePole_%d'%i,(x,y,260),(12,12,520),roof21)
 box21('S21_ServiceArm_%d'%i,(x,y+45,515),(8,100,8),roof21,False)
 box21('S21_ServiceHead_%d'%i,(x,y+90,510),(35,48,12),roof21,False)
 n='S21_ServiceLight_%d'%i;a=one(n)
 if not a:a=EAS.spawn_actor_from_class(unreal.PointLight,V(x,y+90,491));a.set_actor_label(n)
 c=a.point_light_component;c.set_intensity(1100);c.set_light_color(unreal.LinearColor(1,.55,.22));c.set_attenuation_radius(1600);c.set_cast_shadows(True)
# Compact the duplicated playground and enable appropriate physical props.
if one('PG_Slide'):hide21(one('PG_Slide'),'retain one slide, clear second playground approach')
for a in all_actors():
 n=label(a)
 if a.get_editor_property('hidden'):continue
 if re.match(r'Bench_[ABC][0-9]$',n):
  a.set_editor_property('tags',[unreal.Name('Knockable'),unreal.Name('Breakable')])
 if re.match(r'Fence[A-C][01]_\d+$',n):a.set_editor_property('tags',[unreal.Name('Knockable')])
 for c in a.get_components_by_class(unreal.ArrowComponent)+a.get_components_by_class(unreal.BillboardComponent):c.set_visibility(False);c.set_hidden_in_game(True)
# New fight stays away from the apartment exit. Two attackers at a time, four distinct timings.
roles=[('fox','Alert','Lean_Forward_Sprint','Left_Jab_from_Guard','Hit_Reaction',70,330,10,.6,1.7),('raccoon','Boxing_Warmup','ForwardLeft_Run_Fight','Elbow_Strike','Face_Punch_Reaction',85,265,14,.75,2),('hyena','CrouchLookAroundBow','Male_Head_Down_Charge','Grip_and_Throw_Down','Hit_Reaction_to_Waist',95,285,16,.85,2.4),('bear_v2_fursuit','Chest_Pound_Taunt','Slow_Orc_Walk','Heavy_Hammer_Swing','Gunshot_Reaction',155,155,25,1.15,3)]
for i,(role,idle,walk,attack,hit,hp,speed,damage,wind,cool) in enumerate(roles):
 n='S21_Enemy_'+role;a=one(n)
 if not a:a=EAS.spawn_actor_from_class(unreal.DvorEnemy,V(6500+(i%2)*350,1900+(i//2)*450,95));a.set_actor_label(n)
 base='/Game/Dvor2007/Characters/Furries/'+role
 a.set_editor_property('body_mesh',EAL.load_asset(base+'/SK_'+role))
 for key,anim in [('idle_anim',idle),('walk_anim',walk),('attack_anim',attack),('hit_anim',hit)]:a.set_editor_property(key,EAL.load_asset(base+'/Anims/A_'+role+'_'+anim))
 for key,val in [('max_health',hp),('walk_speed',speed),('attack_damage',damage),('windup',wind),('attack_cooldown',cool),('enemy_role',i),('seed',210+i),('aggro_range',1100)]:a.set_editor_property(key,val)
 c=a.get_component_by_class(unreal.SkeletalMeshComponent);c.set_skeletal_mesh_asset(a.get_editor_property('body_mesh'));a.set_folder_path('S21/Encounter')
car=one('S14_DrivableCar_Matiz')
if car:car.set_editor_property('hit_slow_mo',False)
note('S21 district: 12 textured garages, utility enclosure, 12 bare trees, 36 shrubs, service road, four animated melee enemies')
save20()
