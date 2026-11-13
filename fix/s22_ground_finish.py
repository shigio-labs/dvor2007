exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
exec(open(r'E:\dvor2007\fix\s22_details.py',encoding='utf-8').read().split('# Finish small')[0])
S18_OUT=r'D:\dvor2007_work\auto\s22'
# Move the whole lamp assembly to the edge of the service drive.
for i,dy in [(0,270),(1,210),(2,170)]:
 for stem in ['Pole','Arm','Head','Light']:
  a=one('S21_Service%s_%d'%(stem,i))
  if a and not a.actor_has_tag('S22LampAtCurb'):
   p=a.get_actor_location();a.set_actor_location(V(p.x,p.y+dy,p.z),False,False)
   a.tags=list(a.tags)+['S22LampAtCurb']
# Keep the north bench usable without a tree trunk against its end.
tree=one('S22_Tree_3_1')
if not tree.actor_has_tag('S22BenchClear'):
 p=tree.get_actor_location();dx=-900-p.x;dy=-1000-p.y
 for a in [tree]+find('^S22_Shrub_3_1_'):
  p=a.get_actor_location();a.set_actor_location(V(p.x+dx,p.y+dy,p.z),False,False)
 tree.tags=list(tree.tags)+['S22BenchClear']
rng=random.Random(22207)
def decal(n,x,y,z,w,d,material):
 a=one('S22_'+n)
 if not a:
  LES.set_current_level_by_name('L_Courtyard')
  a=EAS.spawn_actor_from_class(unreal.DecalActor,V(x,y,z),R(-90,rng.uniform(0,360)))
  a.set_actor_label('S22_'+n)
 a.set_folder_path('S22/GroundWear')
 a.decal.set_decal_material(EAL.load_asset(material))
 a.decal.set_editor_property('decal_size',V(20,w/2,d/2))
 return a
leaf='/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_DryLitter'
for row,y in enumerate([1800,1250]):
 for j in range(23):
  x=-1050+j*270+rng.uniform(-60,60)
  decal('ServiceLeaves_%d_%02d'%(row,j),x,y+rng.uniform(-45,45),9,220,130,leaf)
for j,x in enumerate([-850,-350,180,720,1250,1780,2320,2860,3390,3920,4480,5000]):
 decal('GarageDirt_%02d'%j,x,1990+rng.uniform(-70,25),10,180,130,
       '/Game/SovietKitchen/Materials/Decals/Decal_Dirt0%d_Mat'%(1+j%3))
 if j%2==0:
  decal('GarageCrack_%02d'%j,x+110,1915,10,155,100,'/Game/SovietKitchen/Materials/Decals/Decal_Crack01_Mat')
for j,(x,y) in enumerate([(-1200,-3490),(-500,-3490),(950,-3490),(1600,-3490),(500,1660),(1550,1600),(3750,1650)]):
 decal('ParkingWear_%02d'%j,x,y,4,180,135,'/Game/SovietKitchen/Materials/Decals/Decal_Dirt03_Mat')
# Reuse the existing irregular wet patch mesh and material, avoiding opaque rectangles.
src=one('Puddle_034'); c=smc(src)
for j,(x,y) in enumerate([(-400,1640),(790,1550),(1720,1690),(3300,1590),(4600,1630)]):
 n='S22_ServicePuddle_%d'%j
 a=one(n)
 if not a:
  LES.set_current_level_by_name('L_Courtyard');a=EAS.duplicate_actor(src,W(),V(0,0,0));a.set_actor_label(n)
  a.set_actor_scale3d(V(.01,.01,.01))
  lo,hi=mesh_bounds19(a);s=.01*(160+j*13)/max(hi[0]-lo[0],hi[1]-lo[1])
  geom_place19(a,x,y,.3,scale=s,yaw=j*47)
  smc(a).set_collision_profile_name('NoCollision');a.set_actor_enable_collision(False)
for j,(x,y) in enumerate([(-340,2050),(1710,2040),(4040,2045)]):
 if not one('S22_GarageBox_%d'%j):
  put('GarageBox_%d'%j,'/Game/SovietFlat/Meshes/Objects/SM_CardboardBox01A',x,y,8,h=30+j*3,yaw=15+j*17)
for a in all_actors():
 for c in a.get_components_by_class(unreal.ArrowComponent)+a.get_components_by_class(unreal.BillboardComponent):
  c.set_hidden_in_game(True);c.set_visibility(False)
print('Ground finish prepared; save after the running game closes.')
