"""Run in UE. APPLY=False writes a dry run. Transforms always derive from immutable Stage25 audit."""
import unreal,json,math,random,re,os
OUT='D:/dvor2007_work/auto/s25';EA=unreal.EditorAssetLibrary
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
V=unreal.Vector;R=unreal.Rotator
base=json.load(open(OUT+'/scene_before.json',encoding='utf8'));baseline={a['name']:a for a in base}
actors={a.get_actor_label():a for a in EAS.get_all_level_actors()}
plan=[]
shop_extra=['Sign_Shesterochka','Poster_HlebMoloko','Poster_Akciya','Sign_Schedule','ERRAND_Shop']
for a in base:
 n=a['name'];delta=None
 if a['level']!='L_Courtyard':continue
 if n.startswith(('Shop_','LGT_Shop_','SO_Queue_')) or n in shop_extra:delta=(4260,-2500,0)
 elif n.startswith(('BusShelter','BusStop_','BUS_StopPoint')) or n=='ERRAND_BusStop':delta=(1850,4850,0)
 elif 'Block_Street_S' in n:delta=(5800,6500,0)
 elif 'Block_C_' in n:delta=(0,800,0)
 if delta and not a['parent']:plan.append(dict(name=n,delta=delta,instances=sum(len(c.get('instances',[])) for c in a['components'])))
json.dump(dict(seed=2507,moves=plan,courtyard_open_m=[52.6,45],walk_speed=3.2),open(OUT+'/layout_dry_run.json','w'),ensure_ascii=False,indent=2)
print('DRY RUN',len(plan),'actors',sum(a['instances'] for a in plan),'instances; scale unchanged')
if globals().get('APPLY',False):
 for item in plan:
  a=actors[item['name']];b=baseline[item['name']];d=V(*item['delta']);a.modify()
  ics=a.get_components_by_class(unreal.InstancedStaticMeshComponent)
  if ics:
   for c in ics:
    bc=next(c0 for c0 in b['components'] if c0['name']==c.get_name());c.modify()
    for i,old in enumerate(bc.get('instances',[])):
     rr=old['rot'];t=unreal.Transform(V(*old['loc'])+d,R(roll=rr[0],pitch=rr[1],yaw=rr[2]),V(*old['scale']))
     c.update_instance_transform(i,t,True,i==c.get_instance_count()-1,True)
  else:a.set_actor_location(V(*b['loc'])+d,False,True)
  a.tags=list(a.tags)+([unreal.Name('S25Moved')] if 'S25Moved' not in [str(t) for t in a.tags] else [])
 def mesh(name,path,pos,size=None,scale=(1,1,1),yaw=0,mat=None,collision=False,level='L_Courtyard'):
  name='S25_'+name;LES.set_current_level_by_name(level);a=actors.get(name)
  if not a:a=EAS.spawn_actor_from_class(unreal.StaticMeshActor,V(*pos));a.set_actor_label(name);actors[name]=a
  a.modify();c=a.static_mesh_component;c.modify();m=EA.load_asset(path);assert m,path;c.set_static_mesh(m)
  a.set_actor_location(V(*pos),False,True);a.set_actor_rotation(R(yaw=yaw),False)
  if size:
   b=m.get_bounding_box();ext=b.max-b.min;scale=tuple(size[i]/max(ext.to_tuple()[i],.01) for i in range(3))
  a.set_actor_scale3d(V(*scale));c.set_collision_profile_name('BlockAll' if collision else 'NoCollision');c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collision else unreal.CollisionEnabled.NO_COLLISION)
  if mat:c.set_material(0,EA.load_asset(mat) if isinstance(mat,str) else mat)
  a.tags=[unreal.Name('S25Owned')];a.set_folder_path('Stage25');return a
 def cube(n,p,size,mat,col=True):return mesh(n,'/Engine/BasicShapes/Cube',p,size=size,mat=mat,collision=col)
 def archive(a):
  a.modify();a.set_actor_hidden_in_game(True);a.set_is_temporarily_hidden_in_editor(True);a.set_actor_enable_collision(False);a.set_folder_path('Archive/S25')
 # Confirmed missing wallpaper on the kitchenette/corridor partition and east wall.
 wp='/Game/Dvor2007/Materials/Room/M_S16K_WpBeige'
 for n in ['K_Partition_A','K_Partition_B','K_Partition_Top','K_Wall_E']:
  a=actors[n];a.modify();a.static_mesh_component.modify();a.static_mesh_component.set_material(0,EA.load_asset(wp))
 # Old sign is retained in the archive, replaced by editable text below.
 archive(actors['Sign_Shesterochka'])
 def text(n,value,pos,size,color=(225,215,185,255)):
  key='S25_'+n;a=actors.get(key)
  if not a:a=EAS.spawn_actor_from_class(unreal.TextRenderActor,V(*pos));a.set_actor_label(key);actors[key]=a
  a.modify();a.set_actor_location(V(*pos),False,True);a.set_actor_rotation(R(yaw=0),False)
  c=a.get_component_by_class(unreal.TextRenderComponent);c.modify();c.set_text(value);c.set_world_size(size);c.set_text_render_color(unreal.Color(*color));c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
  a.tags=[unreal.Name('S25Owned')];a.set_folder_path('Stage25');return a
 LES.set_current_level_by_name('L_Courtyard')
 text('ShopName','Сиксеновочка',(-4888,-2420,455),72)
 text('ShopMotto','могнем всех!',(-4886,-2420,383),29)
 # Pavement dimensions are in centimetres; no building or character rescale.
 asphalt='/Game/Dvor2007/ThirdParty/Wave2/MI_W2_Asphalt03'
 paving='/Game/Dvor2007/Materials/Instances/MI_Surf_asphalt_old_33p5x133p5'
 concrete='/Game/Dvor2007/Materials/S20/M_FacadeWeatheredConcrete'
 # The retail lane ends before Block A; do not imply a drivable road through the house.
 cube('Street',(-4180,-2225,0),(620,4350,8),asphalt)
 cube('ShopWalk',(-4720,-2225,7),(240,4350,14),paving)
 cube('OppositeWalk',(-3650,-2225,7),(240,4350,14),paving)
 cube('ReturnWalk',(-1640,-4260,7),(5960,210,14),paving)
 # Make the south/west gap a readable lane; the entrance and its door stay in place.
 cube('CourtWestLane',(-2000,-3800,1),(4200,600,10),asphalt)
 # Pharmacy 14 m from the shop entrance. Solid building with an inset glazed door.
 cube('PharmacyBody',(-5450,-3900,180),(980,1120,360),concrete)
 cube('PharmacyRoof',(-5450,-3900,370),(1030,1180,25),concrete)
 cube('PharmacyDoor',(-4954,-4050,120),(10,120,240),'/Game/Dvor2007/Materials/Instances/MI_Col_SignBox')
 cube('PharmacySign',(-4933,-3900,334),(28,1000,85),concrete)
 text('Pharmacy','+ АПТЕКА',(-4915,-3900,350),60,(132,205,116,255))
 text('PharmacyHours','8:00 — 22:00',(-4945,-4050,160),12)
 # Keep loose shop items off the entrance path and queue points outside the wall.
 for i in range(4):
  a=actors['SO_Queue_'+str(i)];a.modify();a.set_actor_location(V(-4750,-2740-i*75,15),False,True)
 for n,p in [('ERRAND_Shop',(-4750,-2650,15)),('ERRAND_BusStop',(-4590,-1100,15)),('BUS_StopPoint',(-4180,-1100,30))]:
  if n in actors:actors[n].modify();actors[n].set_actor_location(V(*p),False,True)
 # Shelter imported around its centre: restore a usable height and ground contact.
 a=actors['BusShelter'];a.modify();m=a.static_mesh_component.static_mesh;bb=m.get_bounding_box();sz=bb.max-bb.min
 sc=V(200/sz.x,500/sz.y,270/sz.z);a.set_actor_scale3d(sc);a.set_actor_location(V(-4800,-1150,14-bb.min.z*sc.z),False,True)
 # Relocate the complete bench and its interaction away from the return footpath.
 for n,a in actors.items():
  if n.startswith('Bench_00_') or n=='SO_Bench_00':
   a.modify();p=baseline[n]['loc'];a.set_actor_location(V(p[0],p[1]-170,p[2]),False,True)
 # Remove full-volume branch collision. Only tight trunk proxies block movement.
 treefix=[]
 for a in list(actors.values()):
  if a.get_editor_property('hidden') or a.get_outer().get_outer().get_name()!='L_Courtyard':continue
  n=a.get_actor_label();cs=a.get_components_by_class(unreal.StaticMeshComponent)
  if n not in baseline:continue # New trees have their own explicit trunk proxies.
  if not any(c.static_mesh and ('/Trees/' in c.static_mesh.get_path_name() or 'DeadMaple' in c.static_mesh.get_path_name() or 'TreeMapleDead' in c.static_mesh.get_path_name()) for c in cs):continue
  a.modify()
  for c in cs:c.modify();c.set_collision_profile_name('NoCollision');c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
  a.tags=[unreal.Name(t) for t in sorted(set([str(t) for t in a.tags]+['DvorNoCollide','NoKnock']))]
  # No colliders on grass cards and shrub-sized plant models.
  c=cs[0];m=c.static_mesh;bb=m.get_bounding_box();height=(bb.max.z-bb.min.z)*abs(c.get_world_scale().z)
  if height>320 and not isinstance(c,unreal.InstancedStaticMeshComponent):
   p=c.get_world_location();proxy=mesh('Trunk_'+n,'/Engine/BasicShapes/Cylinder',(p.x,p.y,p.z+85),size=(34,34,170),collision=True)
   proxy.set_actor_hidden_in_game(True);proxy.set_is_temporarily_hidden_in_editor(True)
  treefix.append(n)
 # Large ground slabs should not consume the non-Nanite shadow marking queue.
 no_shadow=[]
 for a in actors.values():
  if a.get_outer().get_outer().get_name()!='L_Courtyard':continue
  for c in a.get_components_by_class(unreal.StaticMeshComponent):
   if c.static_mesh and c.static_mesh.get_name()=='Cube' and a.get_actor_scale3d().z<.5 and max(abs(a.get_actor_scale3d().x),abs(a.get_actor_scale3d().y))>20:
    a.modify();c.modify();c.set_cast_shadow(False);no_shadow.append(a.get_actor_label())
 json.dump(dict(moves=plan,tree_collision=treefix,ground_shadow=no_shadow),open(OUT+'/layout_applied.json','w'),ensure_ascii=False,indent=2)
 assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
 print('APPLIED',len(plan),'tree collisions',len(treefix),'ground shadows',len(no_shadow))
