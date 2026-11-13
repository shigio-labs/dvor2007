# Stage9 final structural checks. Map objects only; no project source access.
import unreal as U,os,json,math
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem);L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');A=list(E.get_all_level_actors());by={a.get_actor_label():a for a in A};R={'checks':[],'entrances':[],'poster_axes':[],'kitchen':[]}
def rec(n,b,d):R['checks'].append({'n':n,'pass':bool(b),'detail':d})
def bd(a):
 o,e=a.get_actor_bounds(False);return [o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
def hidden(a):return bool(a.get_editor_property('hidden'))
# No dynamic cars; five actual pedestrians, not primitive seated actors.
peds=[a for a in A if a.get_class().get_name()=='DvorPedestrian'];cars=[a for a in A if a.get_class().get_name()=='DvorTrafficCar']
rec('walkers_5',len(peds)==5,[a.get_actor_label() for a in peds]);rec('moving_cars_0',len(cars)==0,len(cars))
laundry=[a for a in A if a.get_actor_label().startswith('Laundry_') or ('_Laundry' in a.get_actor_label() and a.get_actor_label().startswith(('Block_','S9_Block_')))]
dummies=[a for a in A if a.get_actor_label().startswith('Babushka_')]
rec('all_laundry_hidden',all(hidden(a) for a in laundry),len(laundry));rec('all_seated_primitives_hidden',all(hidden(a) for a in dummies),len(dummies))
# Actual closure core bounds; copy maintains native collision profile.
d=by['S9_Block_D_West_Core0'];b=bd(d);c=d.get_component_by_class(U.StaticMeshComponent)
rec('closure_dimensions',abs(b[1]+2450)<1 and abs(b[2]+3950)<1 and b[5]>2500,b)
rec('closure_collision',str(c.get_collision_enabled())!='CollisionEnabled.NO_COLLISION',str(c.get_collision_enabled()))
# Check clear human-scale capsules at entrances/passages, above floor to avoid intentional floor overlap.
W=d.get_world();obs=[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2,U.ObjectTypeQuery.OBJECT_TYPE_QUERY3]
pts=[('player_entrance',520,-4410,90),('A_west_entrance',-2500,-4410,90),('A_east_entrance',3500,-4410,90),('C_west_entrance',-2000,-120,90),('C_east_entrance',2000,-120,90),('SW_passage',-2450,-4200,90),('SE_passage',3600,-4250,90),('D_approach',-2300,-1950,90),('bath_aisle',990,-5240,770)]
for n,x,y,z in pts:
 aa=U.SystemLibrary.capsule_overlap_actors(W,U.Vector(x,y,z),32,84,obs,U.StaticMeshActor,[])
 # Align test capsule to actual thin terrain/pad top (old hard-coded z=90 put its feet 6 cm into lawns).
 floor=[]
 for q in (aa or []):
  bb=bd(q);nn=q.get_actor_label()
  if not hidden(q) and bb[5]-bb[4]<60 and abs(bb[5]-(z-90))<40 and any(k in nn for k in ['Lawn','Ground','Pad','Sidewalk','Road','Path','Asphalt']):floor.append([nn,bb[5]])
 if floor:
  z=max(t[1] for t in floor)+90
  aa=U.SystemLibrary.capsule_overlap_actors(W,U.Vector(x,y,z),32,84,obs,U.StaticMeshActor,[])
 blockers=[]
 for a in (aa or []):
  if hidden(a):continue
  cs=a.get_components_by_class(U.PrimitiveComponent)
  if any('BLOCK' in str(cc.get_collision_response_to_channel(U.CollisionChannel.ECC_PAWN)).upper() for cc in cs):blockers.append(a.get_actor_label())
 R['entrances'].append([n,[x,y,z],blockers]);rec('clear_'+n,not blockers,blockers)
# U horizontal, V down, normal perpendicular to wall for every fixed poster.
for a in A:
 if not any('MI_Sign_' in m.get_name() for c in a.get_components_by_class(U.StaticMeshComponent) if c.static_mesh and c.static_mesh.get_name()=='Plane' for m in c.get_materials() if m):continue
 if hidden(a):continue
 rot=a.get_actor_rotation();ux=U.MathLibrary.get_forward_vector(rot);vy=U.MathLibrary.get_right_vector(rot);normal=U.MathLibrary.get_up_vector(rot)
 ok=abs(ux.z)<.02 and vy.z<-.98 and abs(normal.z)<.02
 R['poster_axes'].append([a.get_actor_label(),ok,[ux.x,ux.y,ux.z],[vy.x,vy.y,vy.z],[normal.x,normal.y,normal.z]])
rec('poster_axes_u_horizontal_v_down',all(x[1] for x in R['poster_axes']),len(R['poster_axes']))
# Preserve exact furniture transforms from original known layout. No kitchen rearrangement.
for n,p in [('K8_Table01',(1000,-4600,680)),('K8_Taburet_A',(1000,-4668,680)),('K8_Taburet_B',(1088,-4600,680)),('K_Chair_A',(902,-4586,680))]:
 a=by[n];q=a.get_actor_location();err=(q-U.Vector(*p)).length();rec('kitchen_preserved_'+n,err<.1,err)
# Frames stationary: trim actors must never have a door hinge parent.
trims=[a for a in A if a.get_actor_label().startswith(('AptDoorTrim','Trim_Bath'))]
rec('frames_unparented',all(a.get_attach_parent_actor() is None for a in trims),len(trims))
# Explicitly record the two disabled interaction spots, never quietly count them as successful.
active=[];disabled=[]
for a in A:
 if a.get_class().get_name()!='DvorSeat':continue
 (disabled if U.Name('DVOR_STAGE9_DISABLEDSEAT') in a.tags else active).append(a.get_actor_label())
R['seats']={'active':active,'disabled':disabled,'active_swept_collision_guard':False,'dynamic_stand_revalidation':False}
R['counts']={'pass':sum(x['pass'] for x in R['checks']),'fail':sum(not x['pass'] for x in R['checks']),'walkers':len(peds),'traffic_cars':len(cars),'laundry_hidden':len(laundry),'dummies_hidden':len(dummies),'poster_planes':len(R['poster_axes'])}
json.dump(R,open(os.path.join(os.environ['DVOR_OUT'],'stage9_checks.json'),'w'),indent=1,default=str)
for q in R['checks']:U.log('DVOR_S9_CHECK '+json.dumps(q))
U.log('DVOR_S9_CHECK_SUMMARY '+json.dumps(R['counts']));U.SystemLibrary.quit_editor()