# Stage10 checks (no save): static geometry tests + PIE dynamic curtain/fridge test.
import unreal as U, os, json, math, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');W=U.EditorLevelLibrary.get_editor_world()
acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts}
OUT=os.environ['DVOR_OUT'];R={'pass':0,'fail':0,'fails':[],'info':{}}
def chk(name,ok,detail=None):
 R['pass' if ok else 'fail']+=1
 if not ok:R['fails'].append([name,detail])
 return ok
def V(p):return U.Vector(*p)
def bb(a):
 o,e=a.get_actor_bounds(False);return (o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z)
def inside(p,b,m=0):return b[0]-m<=p[0]<=b[1]+m and b[2]-m<=p[1]<=b[3]+m and b[4]-m<=p[2]<=b[5]+m
OBJ=[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2]
def sweep(H,yaw,angles,length,xs,zs,fixtures,ign_prefix,ign_actors):
 res={}
 for a in angles:
  th=math.radians(yaw+a);u=(-math.sin(th),math.cos(th));v=(math.cos(th),math.sin(th));hits=set()
  t=3.0
  while t<=length:
   for lx in xs:
    for z in zs:
     p=(H[0]+u[0]*t+v[0]*lx,H[1]+u[1]*t+v[1]*lx,z)
     for fn,fb in fixtures.items():
      if inside(p,fb):hits.add(fn)
     ov=U.SystemLibrary.sphere_overlap_actors(W,V(p),1.0,OBJ,None,ign_actors) or []
     for o in ov:
      l=o.get_actor_label()
      if not l.startswith(ign_prefix) and not l.startswith('EXPO_') and not isinstance(o,U.Volume):hits.add(l)
   t+=4.0
  res[a]=sorted(hits)
 return res
# ---- 1. bathroom door sweep (new) vs previous config (validation that the test sees the sink)
fixt={n:bb(by[n]) for n in ('S9_Bath_Sink','S9_Bath_Toilet','S9_Bath_Tub','S9_Bath_Mirror','S9_Bath_Towel','S9_Bath_Lamp')}
ign=[by['S9_Door_Bathroom'],by['S9_Bath_DoorSkin']]
IGP=('S9_Bath_Front','Trim_Bath','S10_Bath_Jamb','S10_Bath_TileFront','S9_Bath_TileFloor','S9_Bath_Ceiling','S9_Bath_Core_Floor','S9_Bath_Core_Top','Hall_','K_Partition','S9_Switch_Bath')
new=sweep((978,-5120),90,list(range(0,91,5)),78,(-9,-4,0,4,6.5),list(range(690,881,19)),fixt,IGP,ign)
old=sweep((900,-5120),-90,[-x for x in range(0,101,5)],80,(-9,-4,0,4,6.5),list(range(690,881,19)),fixt,IGP,ign)
R['info']['bath_sweep_new']={k:v for k,v in new.items() if v};R['info']['bath_sweep_old_hits']={k:v for k,v in old.items() if v}
chk('bath door sweep 0..90 clear',all(not v for v in new.values()),R['info']['bath_sweep_new'])
chk('sweep test detects old sink clash',any('S9_Bath_Sink' in v for v in old.values()))
# ---- 2. fridge door sweep
fign=[by['S10_Fridge_Door']]+[a for a in acts if a.get_actor_label().startswith('S10_Fridge_')]
fz=list(range(686,816,16))
fr=sweep((874.6,-4829.5),180,list(range(0,101,5)),65,(-3.5,0,3.5,8,11.5),fz,{},('S10_Fridge','Floor','K_Floor','K8_Floor','Fllor','K_Ceiling'),fign)
R['info']['fridge_sweep']={k:v for k,v in fr.items() if v}
maxclear=max([a for a in range(0,101,5) if all(not fr[b] for b in range(0,a+1,5))] or [0])
R['info']['fridge_clear_to']=maxclear
chk('fridge door sweep clear to >=90',maxclear>=90,R['info']['fridge_sweep'])
# ---- 3. fridge food bounds inside interior / door rack, not floating
inter=(811.0,861.6,-4893.0,-4831.0,691.5,817.0)
food=[a for a in acts if a.get_actor_label().startswith('S10_Fridge_') and a.get_actor_label().split('_')[2] in ('Pot','PotLid','Bowl','FoodBox','Box2','Cup','Coffee') or a.get_actor_label().startswith('S10_Fridge_Snack') or a.get_actor_label().startswith('S10_Fridge_Bottle') or a.get_actor_label() in ('S10_Fridge_Vinegar','S10_Fridge_Soda')]
supports=[bb(by[n]) for n in ('S10_Fridge_Crisper','S10_Fridge_Shelf1','S10_Fridge_Shelf2','S10_Fridge_DoorRack0','S10_Fridge_DoorRack1')]
fl=[]
for a in food:
 b=bb(a);door=a.get_attach_parent_actor() is not None
 box_=(862.0,870.6,-4893.0,-4831.0,700,817) if door else inter
 ok_in=b[0]>=box_[0]-.2 and b[1]<=box_[1]+.2 and b[2]>=box_[2] and b[3]<=box_[3] and b[4]>=box_[4] and b[5]<=box_[5]
 rest=any(abs(b[4]-s[5])<0.6 and b[0]<s[1] and b[1]>s[0] and b[2]<s[3] and b[3]>s[2] for s in supports) or a.get_actor_label()=='S10_Fridge_PotLid'
 fl.append([a.get_actor_label(),ok_in,rest,[round(x,1) for x in b]])
 chk('food inside '+a.get_actor_label(),ok_in and rest,fl[-1])
R['info']['food']=fl
# ---- 4. switches flush and facing wall
sw={}
for n in ('S9_Switch_Room','S9_Switch_Desk','S9_Switch_Hall','S9_Switch_Bath'):
 p=by[n+'_Plate'];loc=p.get_actor_location();rot=p.get_actor_rotation();fx=U.MathLibrary.get_forward_vector(rot);face=(-fx.x,-fx.y)
 st=(loc.x+face[0]*6,loc.y+face[1]*6,loc.z);en=(loc.x-face[0]*6,loc.y-face[1]*6,loc.z)
 ig=[a for a in acts if a.get_actor_label().startswith('S9_Switch')]
 h=U.SystemLibrary.line_trace_single(W,V(st),V(en),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ig,U.DrawDebugTrace.NONE,True)
 if h:
  t=h.to_tuple();vs=[x for x in t if isinstance(x,U.Vector)];hp,nr=vs[0],vs[2]
  gap=(loc.x-hp.x)*nr.x+(loc.y-hp.y)*nr.y;dot=face[0]*nr.x+face[1]*nr.y
  sw[n]={'gap_cm':round(gap,2),'normal_dot':round(dot,3),'z_above_floor':round(loc.z-680,1)}
  chk('switch flush '+n,abs(gap)<0.5 and dot>0.99,sw[n])
 else:chk('switch wall found '+n,False)
R['info']['switches']=sw
# ---- 5. shower riser against back wall (vertex test on the placed tub)
PML=U.ProceduralMeshLibrary;t=by['S9_Bath_Tub'];m=t.get_component_by_class(U.StaticMeshComponent).static_mesh;xf=t.get_actor_transform()
r=PML.get_section_from_static_mesh(m,0,0);hi=[U.MathLibrary.transform_location(xf,p) for p in r[0] if p.z>95]
dmin=min(p.y+5376 for p in hi);dmax=max(p.y+5376 for p in hi)
R['info']['shower_riser_gap_to_backwall_cm']=[round(dmin,1),round(dmax,1)]
chk('shower riser within 16cm of wall, not inside',dmin>=-0.1 and dmax<=16.5,[dmin,dmax])
tb=bb(t);chk('tub inside bathroom',tb[0]>=864 and tb[1]<=1150.5 and tb[2]>=-5376.5 and tb[3]<=-5132,tb)
for n in ('S9_Bath_Toilet','S9_Bath_Sink','S9_Bath_Towel'):
 o=bb(by[n]);ov=not(o[1]<tb[0] or o[0]>tb[1] or o[3]<tb[2] or o[2]>tb[3]);chk('tub vs '+n+' no overlap',not ov,[o,tb])
# ---- 6. stair rail: continuity, posts below cap, no stubs, old rail hidden
j=json.load(open(sorted([os.path.join(d,'stage10A.json') for d in [os.path.join(r'D:\dvor2007_work\auto',x) for x in os.listdir(r'D:\dvor2007_work\auto') if x.startswith('ed_s10A_')]])[-1]))
P=j['rail']['polyline'];gaps=[0.0 for i in range(len(P)-1)]
def railz(x,y):
 best=None
 for i in range(len(P)-1):
  p,q=P[i],P[i+1];dx,dy=q[0]-p[0],q[1]-p[1];L2=dx*dx+dy*dy;s=max(0,min(1,((x-p[0])*dx+(y-p[1])*dy)/L2));cx,cy=p[0]+dx*s,p[1]+dy*s;d=math.hypot(x-cx,y-cy)
  zz=p[2]+(q[2]-p[2])*s;sc=d+abs(zz-6-PT[0])*0.01+(0 if zz>PT[0] else 1000)
  if d<1.0 and (best is None or sc<best[2]):best=(d,zz,sc)
  elif best is None:best=(d,zz,1e9)
 return best
bad=[];stub=0;hmin=999;hmax=0;PT=[0.0]
for a in acts:
 l=a.get_actor_label()
 if not(l.startswith('S10_Rail_Post') or l.startswith('S10_Rail_Newel')) or l.endswith('_Plate'):continue
 b=bb(a);x,y=(b[0]+b[1])/2,(b[2]+b[3])/2;PT[0]=b[5];d,rz,_s=railz(x,y);h=b[5]-b[4];hmin=min(hmin,h);hmax=max(hmax,h)
 if h<20:stub+=1
 if d>1.0 or b[5]>rz-5.6+0.35 or b[5]<rz-6.5:bad.append([l,round(d,2),round(b[5],2),round(rz,2)])
caps=[a for a in acts if a.get_actor_label().startswith('S10_Rail_Cap')]
R['info']['rail']={'segments':len(caps),'posts_checked':len([a for a in acts if a.get_actor_label().startswith(('S10_Rail_Post','S10_Rail_Newel')) and not a.get_actor_label().endswith('_Plate')]),'post_height_range':[round(hmin,1),round(hmax,1)],'stubs':stub,'bad':bad[:10],'rail_height_above_walk_cm':90}
chk('rail posts welded under bar (none above cap)',not bad,bad[:5]);chk('no stub posts',stub==0)
chk('rail polyline continuous',all(P[i+1]!=P[i] for i in range(len(P)-1)) and len(caps)==len(P)-1)
oldvis=[a.get_actor_label() for a in acts if (('_Handrail' in a.get_actor_label() and a.get_actor_label().startswith('Op_')) or '_Baluster' in a.get_actor_label() or a.get_actor_label().startswith('S7_RailBar')) and not a.get_editor_property('hidden')]
chk('old rails hidden',not oldvis,oldvis)
# ---- 7. apartments
fr_=[a for a in acts if a.get_actor_label().startswith('S10_Apt') and a.get_actor_label().endswith('_Frame')];tx=[a for a in acts if a.get_actor_label().startswith('S10_Apt') and a.get_actor_label().endswith('_Txt')]
R['info']['apartments']={'facade_doors_new':len(fr_),'number_plates':len(tx),'mailboxes':len([a for a in acts if a.get_actor_label().startswith('S10_Mailbox_') and a.get_actor_label().endswith('_Txt')])}
chk('6 new landing doors + 8 numbers',len(fr_)==6 and len(tx)==8,R['info']['apartments'])
# ---- 8. yard props grounded
gr=[]
for a in acts:
 l=a.get_actor_label()
 if not l.startswith('S10_Yard_') or 'Gas' in l or 'ElCabinet' in l:continue
 b=bb(a);cx,cy=(b[0]+b[1])/2,(b[2]+b[3])/2;worst=0
 for px,py in ((cx,cy),(b[0]+3,b[2]+3),(b[1]-3,b[3]-3),(b[0]+3,b[3]-3),(b[1]-3,b[2]+3)):
  h=U.SystemLibrary.line_trace_single(W,V((px,py,b[4]+60)),V((px,py,b[4]-60)),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[a],U.DrawDebugTrace.NONE,True)
  if h:
   vs=[x for x in h.to_tuple() if isinstance(x,U.Vector)];worst=max(worst,b[4]-vs[0].z)
 gr.append([l,round(worst,1)])
R['info']['yard_float_max_cm']=gr
chk('yard props grounded (<=2.5cm gap at centre/corners)',all(g[1]<=2.5 for g in gr if 'Hatch' not in g[0]),[g for g in gr if g[1]>2.5])
# ---- 9. curtains configured
for n in ('S10_Curtain_Room','S10_Curtain_Kitchen'):
 c=by[n];chk('curtain cfg '+n,len(c.get_editor_property('panels'))==2 and c.get_editor_property('open_angle')==90.0)
json.dump(R,open(os.path.join(OUT,'checks10.json'),'w'),indent=1,ensure_ascii=False,default=str)
U.log('DVOR_S10_STATIC pass=%d fail=%d'%(R['pass'],R['fail']))
U.SystemLibrary.quit_editor()
