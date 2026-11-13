# Stage12 static checks (no save)
import unreal as U, os, json, math
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem);W=U.EditorLevelLibrary.get_editor_world()
acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts}
OUT=os.environ['DVOR_OUT'];R={'pass':0,'fail':0,'fails':[],'info':{}}
def chk(name,ok,detail=None):
 R['pass' if ok else 'fail']+=1
 if not ok:R['fails'].append([name,detail])
 U.log('DVOR_S12C %s %s'%('PASS' if ok else 'FAIL',name));return ok
def V(*p):return U.Vector(*p)
def bb(a):
 o,e=a.get_actor_bounds(False);return [o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
def rb(b):return [round(x,1) for x in b]
def inside(p,b):return b[0]<=p[0]<=b[1] and b[2]<=p[1]<=b[3] and b[4]<=p[2]<=b[5]
VOL=[a for a in acts if isinstance(a,U.Volume)]
def trace(s,e,ign=None):
 h=U.SystemLibrary.line_trace_single(W,V(*s),V(*e),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,VOL+(ign or []),U.DrawDebugTrace.NONE,True)
 if not h:return None
 t=h.to_tuple()
 if not t[0]:return None
 vs=[x for x in t if isinstance(x,U.Vector)];ac=[x for x in t if isinstance(x,U.Actor)]
 return (ac[0] if ac else None,vs[0],vs[2])
OBJ=[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2]
# ---- 1 fridge mirrored + sweep (hinge on partition side, leaf opens toward room)
d=by['S10_Fridge_Door'];l=d.get_actor_location();s=d.get_actor_scale3d();oa=d.get_editor_property('open_angle')
R['info']['fridge_door']={'loc':[round(l.x,2),round(l.y,2)],'scale':[s.x,s.y,s.z],'open_angle':oa}
chk('fridge door mirrored (hinge at -y side, scale y -1)',abs(l.y+4894.5)<0.2 and s.y<0)
fign=[a for a in acts if a.get_actor_label().startswith(('S10_Fridge_','S12_Food_'))]
res={}
for a in range(0,int(oa)+1,4):
 th=math.radians(a);u=(math.sin(th),math.cos(th));v=(math.cos(th),-math.sin(th));hits=set()
 t=3.0
 while t<=65:
  for lx in (3.5,0,-3.5,-8,-11.5):
   for z in range(686,816,16):
    p=(l.x+u[0]*t+v[0]*lx,l.y+u[1]*t+v[1]*lx,z)
    for o in (U.SystemLibrary.sphere_overlap_actors(W,V(*p),1.0,OBJ,None,fign) or []):
     lb=o.get_actor_label()
     if not lb.startswith(('S10_Fridge','Floor','K_Floor','K8_Floor','EXPO_')) and not isinstance(o,U.Volume):hits.add(lb)
  t+=4.0
 res[a]=sorted(hits)
bad={k:v for k,v in res.items() if v};R['info']['fridge_sweep_hits']=bad
chk('fridge door sweep 0..open_angle clear',not bad,bad)
chk('fridge open angle >= 85',oa>=85,oa)
# ---- 2 no phone/cards, food stocked, inside, resting
gone=[x for x in by if x.startswith(('S10_Fridge_Snack','S10_Fridge_Bottle')) or x in ('S10_Fridge_Cup','S10_Fridge_Soda')]
chk('no Nokia/nostalgia cards left in fridge',not gone,gone)
inter=(811.0,861.6,-4893.0,-4831.0,691.5,817.0);doorb=(861.5,870.8,-4893.0,-4831.0,700,817)
foods=[a for a in acts if a.get_actor_label().startswith('S12_Food_')]
sup=[bb(by[n]) for n in ('S10_Fridge_Crisper','S10_Fridge_Shelf1','S10_Fridge_Shelf2','S10_Fridge_DoorRack0','S10_Fridge_DoorRack1')]
allf=[bb(a) for a in foods]+[bb(by[n]) for n in by if n.startswith('S10_Fridge_') and n.split('_')[2] in ('Pot','PotLid','Bowl','FoodBox','Box2','Coffee','Vinegar')]
groups=set()
fl=[]
for a in foods:
 b=bb(a);lb=a.get_actor_label();door=a.get_attach_parent_actor() is not None
 bx=doorb if door else inter
 ok_in=b[0]>=bx[0]-.2 and b[1]<=bx[1]+.2 and b[2]>=bx[2]-.2 and b[3]<=bx[3]+.2 and b[4]>=bx[4]-.2 and b[5]<=bx[5]+.2
 rest=any(abs(b[4]-s_[5])<0.7 and b[0]<s_[1] and b[1]>s_[0] and b[2]<s_[3] and b[3]>s_[2] for s_ in sup+[o for o in allf if o!=b]) or any(o[4]<b[4]<o[5]-0.1 and o[0]<b[0] and b[1]<o[1]+0.1 and o[2]-0.1<b[2] and b[3]<o[3]+0.1 for o in allf if o!=b)
 if not(ok_in and rest):fl.append([lb,ok_in,rest,rb(b),door])
 groups.add('_'.join(lb.split('_')[2:4]) if lb.split('_')[2]=='D' else lb.split('_')[2])
R['info']['food_groups']=sorted(groups);R['info']['food_bad']=fl
chk('fridge stocked (>=20 food items)',len(groups)>=20,len(groups))
chk('all food inside fridge/door racks and resting on a support',not fl,fl)
chk('door food attached to door hinge',all(a.get_attach_parent_actor()==d for a in foods if a.get_actor_label().startswith('S12_Food_D_')))
# ---- 3 seats (camera code itself is Source -> not checkable here)
st={a.get_actor_label():a.get_editor_property('yaw_range') for a in acts if a.get_actor_label().startswith('S9_Seat_')}
R['info']['seats']=st;chk('kitchen seats yaw_range 70',all(abs(v-70)<.1 for k,v in st.items() if k in ('S9_Seat_StoolA','S9_Seat_StoolB','S9_Seat_Chair')),st)
# ---- 4 corridor
hall=[a for a in acts if a.get_actor_label().startswith('S12_Hall')]
hb={a.get_actor_label():rb(bb(a)) for a in hall};R['info']['hall']=hb
chk('corridor props present (>=8)',len(hall)>=8,list(hb))
inh=[k for k,b in hb.items() if not k.startswith('S12_HallWP') and not (b[0]>=399.5 and b[1]<=800.5 and b[2]>=-5116.5 and b[3]<=-4935.5 and b[4]>=671.5 and b[5]<=945)]
chk('corridor props inside hall volume',not inh,inh)
wd=hb.get('S12_Hall_Wardrobe');dap=by.get('Door_Apartment')
chk('wardrobe clear of entrance door swing (y>-5015)',wd and wd[2]>-5015,wd)
wpok=all(by[n].static_mesh_component.get_material(0).get_name().startswith('MI_S12_HallWP') for n in ('Hall_Wall_R','Hall_Wall_L_A','K_Wall_CorrBack'))
chk('hall walls use new wallpaper',wpok)
chk('room walls use new wallpaper',all(by[n].static_mesh_component.get_material(0).get_name().startswith('MI_S12_RoomWP') for n in ('Wall_Right','Wall_Left_Calendar')))
km=[by[n].static_mesh_component.get_material(0).get_name() for n in by if n.startswith('K_Wall') and n!='K_Wall_CorrBack' and isinstance(by[n],U.StaticMeshActor)]
chk('kitchen wallpaper untouched',not any('S12' in m for m in km),km[:8])
# ---- 5 stair doors
doors=[a for a in acts if a.get_actor_label().startswith('S12_Apt')]
ign=('Op_Stair_Wall','Op_Landing','S7_Dado','S8_LandingEdge','S10_Apt','S12_','Op_Lobby','S7_Stair_Floor')
risk=[a for a in acts if a.get_actor_label().startswith(('S10_Rail','S8_Step','Op_Flight','S8_Flight','S7_Step','S10_Mailbox','S7_Notice','S8_Pipe','S7_Pipe','S7_Radiator','Op_Rail'))]
ov=[]
for a in doors:
 b=bb(a)
 for o in risk:
  c=bb(o)
  if b[0]<c[1]-.3 and b[1]>c[0]+.3 and b[2]<c[3]-.3 and b[3]>c[2]+.3 and b[4]<c[5]-.3 and b[5]>c[4]+.3:ov.append([a.get_actor_label(),o.get_actor_label()])
chk('stair doors no overlap with rails/steps/pipes/mailboxes',not ov,ov[:10])
kinds=set(a.get_actor_label().split('_')[1] for a in doors if a.get_actor_label().endswith(('_Leaf',)))
chk('6 varied landing doors spawned',len(kinds)==6,sorted(kinds))
old=[a.get_actor_label() for a in acts if a.get_actor_label().startswith('S10_Apt') and a.get_actor_label().endswith(('_Frame','_Leaf')) and a.static_mesh_component.is_visible()]
chk('old identical facade doors hidden',not old,old)
# ---- 6 graffiti: flush to wall, not occluded, nothing offensive (own texts list)
gr=[a for a in acts if a.get_actor_label().startswith('S12_Graf_')];gb=[]
for a in gr:
 rot=a.get_actor_rotation();nz=a.get_actor_up_vector();n=(-nz.x,-nz.y);c=a.get_actor_location();sc=a.get_actor_scale3d();r=a.get_actor_forward_vector()
 if a.get_actor_label().endswith('_Yard'):continue
 gaps=[]
 for sx,sz in ((0,0),(-0.45,-0.45),(0.45,-0.45),(-0.45,0.45),(0.45,0.45)):
  p=(c.x+r.x*sx*sc.x*100,c.y+r.y*sx*sc.x*100,c.z+sz*sc.y*100)
  h=trace((p[0]+n[0]*30,p[1]+n[1]*30,p[2]),(p[0]-n[0]*5,p[1]-n[1]*5,p[2]))
  gaps.append(round(((p[0]-h[1].x)*n[0]+(p[1]-h[1].y)*n[1]),2) if h else None)
 front=[g for g in gaps if g is None or g<0.05 or g>1.5]
 if front:gb.append([a.get_actor_label(),gaps])
R['info']['graffiti_count']=len(gr);R['info']['graffiti_bad']=gb
chk('graffiti >= 20 placed',len(gr)>=20,len(gr))
chk('graffiti flush (0.05..1.5cm) and unoccluded',not gb,gb)
# ---- 7 exit gap: free driving lane out of the yard
hits={}
for y in range(-4060,-3640,40):
 for z in (30,60,120):
  h=trace((-2250,y,z),(-6700,y,z))
  if h and h[0]:hits.setdefault(h[0].get_actor_label(),[]).append([y,z,round(h[1].x)])
R['info']['exit_lane_hits']=hits
chk('exit lane y-4060..-3640 clear from x-2250 to -6700',not hits,hits)
gnd=trace((-4500,-3700,200),(-4500,-3700,-100));R['info']['exit_ground']=[gnd[0].get_actor_label(),round(gnd[1].z,1)] if gnd else None
chk('driveway surface under exit',gnd is not None and abs(gnd[1].z)<3,R['info']['exit_ground'])
# ---- 8 facades
f12=[a for a in acts if a.get_actor_label().startswith('S12_') and 'Block' in a.get_actor_label()]
n=sum(c.get_instance_count() for a in f12 for c in a.get_components_by_class(U.InstancedStaticMeshComponent))
R['info']['facade_instances']=n;chk('PSW facade instances >= 5000',n>=5000,n)
em=[]
for p in U.EditorAssetLibrary.list_assets('/Game/Dvor2007/Materials/Instances',False,False):
 if p.split('/')[-1].startswith('MI_Panel_'):
  mi=U.load_asset(p)
  try:
   v=U.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi,'EmissiveMask')
   if v>0:em.append([p,v])
  except Exception:pass
chk('old panel emissive outline disabled',not em,em)
json.dump(R,open(os.path.join(OUT,'checks12.json'),'w'),indent=1,ensure_ascii=False,default=str)
U.log('DVOR_S12C RESULT pass=%d fail=%d'%(R['pass'],R['fail']))
U.SystemLibrary.quit_editor()
