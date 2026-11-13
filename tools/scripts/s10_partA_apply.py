# Stage10 part A: wall-flush switches, bath door re-hinge + lining, tub/shower to wall, continuous stair rails, landing apartment doors + numbers.
# Map/asset edits only (no source access). Guard tag DVOR_STAGE10A.
import unreal as U, os, json, math, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');W=U.EditorLevelLibrary.get_editor_world()
acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts};TAG=U.Name('DVOR_STAGE10A')
assert not any(TAG in a.tags for a in acts),'stage10A already applied'
OUT=os.environ['DVOR_OUT'];R={'spawned':0,'hidden':[],'moved':[],'switches':{},'notes':[],'doors':[],'rail':{}}
S.index('/Game/PostSovietWorld/Meshes')
def V(p):return U.Vector(*p)
def tag(a,n,folder):a.set_actor_label(n);a.tags=list(a.tags)+[TAG];a.set_folder_path(folder);R['spawned']+=1;return a
def hide(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
 for c in a.get_components_by_class(U.PrimitiveComponent):c.set_visibility(False,True)
 R['hidden'].append(a.get_actor_label())
CUBE=U.load_asset('/Engine/BasicShapes/Cube.Cube')
def obj(n,asset,p,rot=None,sc=(1,1,1),col=False,mat=None,folder='Stage10',shadow=True):
 a=tag(E.spawn_actor_from_object(asset,V(p),rot or U.Rotator()),n,folder);a.set_actor_scale3d(V(sc));c=a.get_component_by_class(U.StaticMeshComponent)
 c.set_collision_profile_name('BlockAll' if col else 'NoCollision');c.set_cast_shadow(shadow)
 if mat:c.set_material(0,mat)
 return a
def box(n,b,mat,col=False,folder='Stage10',shadow=True):
 x0,x1,y0,y1,z0,z1=b;return obj(n,CUBE,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),None,((x1-x0)/100,(y1-y0)/100,(z1-z0)/100),col,mat,folder,shadow)
def matof(n,slot=0):return by[n].get_component_by_class(U.StaticMeshComponent).get_material(slot)
def trace(a,b,ign):
 h=U.SystemLibrary.line_trace_single(W,V(a),V(b),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ign,U.DrawDebugTrace.NONE,True)
 if not h:return None
 t=h.to_tuple();vs=[v for v in t if isinstance(v,U.Vector)];act=next((v for v in t if isinstance(v,U.Actor)),None)
 return act,vs[0],vs[2]
white=matof('Hall_Ceiling');chrome=matof('K_BathDoor_Handle');wood=matof('Op_FlightA1_Handrail');metal=matof('S7_RailBar_A1_0') if 'S7_RailBar_A1_0' in by else matof([k for k in by if k.startswith('S7_RailBar_A1')][0])
# ---------------- 1. switches flush on wall, facing wall normal, 150 cm above floor (desk switch stays at desk height)
L.set_current_level_by_name('L_Flat')
ign=[a for a in acts if a.get_actor_label().startswith('S9_Switch')]
SPEC={'S9_Switch_Room':((600,-4880,830),(0,-1,0)),'S9_Switch_Desk':((725,-4528,780),(0,1,0)),'S9_Switch_Hall':((770,-5045,830),(1,0,0)),'S9_Switch_Bath':((992,-5090,830),(0,-1,0))}
for n,(st,d) in SPEC.items():
 h=trace(st,(st[0]+d[0]*80,st[1]+d[1]*80,st[2]),ign)
 if not h:R['notes'].append('NO WALL for '+n);continue
 act,hp,nr=h;yaw=math.degrees(math.atan2(-nr.y,-nr.x))
 sw=by[n];sw.modify();sw.set_actor_location_and_rotation(V((hp.x+nr.x*3,hp.y+nr.y*3,hp.z)),U.Rotator(yaw=yaw),False,False)
 pl=by.get(n+'_Plate')
 if pl:pl.modify();pl.set_actor_location_and_rotation(V((hp.x+nr.x*.05,hp.y+nr.y*.05,hp.z)),U.Rotator(yaw=yaw),False,False)
 R['switches'][n]={'wall':act.get_actor_label(),'hit':[round(hp.x,1),round(hp.y,1),round(hp.z,1)],'n':[round(nr.x,2),round(nr.y,2)],'yaw':round(yaw,1)}
# ---------------- 2. bathroom door: hinge on the east jamb, swings toward the free east side (sink stays on the west wall)
L.set_current_level_by_name('L_Dvor2007_P')
d=by['S9_Door_Bathroom'];d.modify();d.set_actor_location_and_rotation(V((978,-5120,680)),U.Rotator(yaw=90),False,False);d.set_editor_property('open_angle',90.0)
R['moved'].append('S9_Door_Bathroom hinge (900,-5120) yaw-90 open-100 -> (978,-5120) yaw90 open+90')
# bathroom-side lining (no corridor wallpaper visible inside the bathroom), jamb returns
L.set_current_level_by_name('L_Flat')
for n,b in [('TileFrontL',(864,898,-5134,-5132,680,945)),('TileFrontR',(980,1150,-5134,-5132,680,945)),('TileFrontT',(898,980,-5134,-5132,885,945)),
            ('JambL',(897,898,-5132,-5116,680,885)),('JambR',(980,981,-5132,-5116,680,885)),('JambHead',(898,980,-5132,-5116,884,885))]:box('S10_Bath_'+n,b,white,folder='Stage10/Bath',shadow=False)
# ---------------- 3. tub turned so the authored shower riser/faucet end sits against the back wall + chrome wall brackets
t=by['S9_Bath_Tub'];t.modify();t.set_actor_location_and_rotation(V((1112.5,-5284.1,680)),U.Rotator(yaw=-90),False,False)
R['moved'].append('S9_Bath_Tub (1108,-5278) yaw90 -> (1112.5,-5284.1) yaw-90 (riser end on back wall y=-5376)')
for i,z in enumerate((800,845)):box('S10_Bath_ShowerBracket%d'%i,(1110.8,1114.2,-5376,-5371.5,z,z+2.2),chrome,folder='Stage10/Bath')
box('S10_Bath_ShowerRose',(1109.5,1115.5,-5376,-5375.2,796.5,805.5),chrome,folder='Stage10/Bath')
# ---------------- 4. stair railing: one continuous polyline, posts welded under the bar
L.set_current_level_by_name('L_Courtyard')
for a in acts:
 l=a.get_actor_label()
 if a.get_level().get_outer().get_name()!='L_Courtyard':continue
 if (l.startswith('Op_Flight') and ('_Handrail' in l or '_Baluster' in l)) or l.startswith('Op_N680_Baluster') or l=='Op_N680_Handrail' or l.startswith('S7_RailBar_') or (l.startswith('S8_Flight') and '_Anchor' in l):hide(a)
SL=140.0/244.0
P=[(402,-5236,770),(612,-5236,770),(612,-5480,630),(612,-5490,630),(588,-5490,630),(588,-5480,630),(588,-5236,490),(588,-5226,490),(612,-5226,490),(612,-5236,490),(612,-5480,350),(612,-5490,350),(588,-5490,350),(588,-5480,350),(588,-5236,210),(588,-5226,210)]
def segbox(n,p,q,w,hv,zoff,mat,e0,e1):
 dx,dy,dz=q[0]-p[0],q[1]-p[1],q[2]-p[2];Ln=math.sqrt(dx*dx+dy*dy+dz*dz);hz=math.sqrt(dx*dx+dy*dy);cs=hz/Ln
 ux,uy,uz=dx/Ln,dy/Ln,dz/Ln;mid=((p[0]+q[0])/2+ux*(e1-e0)/2,(p[1]+q[1])/2+uy*(e1-e0)/2,(p[2]+q[2])/2+uz*(e1-e0)/2+zoff-hv/2)
 rot=U.MathLibrary.make_rot_from_xz(V((dx,dy,dz)),V((0,0,1)))
 return obj(n,CUBE,mid,rot,((Ln+e0+e1)/100,w/100,hv*cs/100),False,mat,'Stairwell/Stage10Rail')
segs=[]
for i in range(len(P)-1):
 p,q=P[i],P[i+1]
 def ext(j,prev):
  if j<0 or j>=len(P):return 3.0
  a=P[j];horiz=abs(a[2]-(p[2] if prev else q[2]))<.01 and abs(p[2]-q[2])<.01
  return 3.0 if horiz else .4
 e0=ext(i-1,True);e1=ext(i+2,False)
 segbox('S10_Rail_Cap%02d'%i,p,q,6.0,4.0,0.0,wood,e0,e1);segbox('S10_Rail_Bar%02d'%i,p,q,4.0,1.6,-4.0,metal,e0,e1);segs.append([p,q])
for i,p in enumerate(P):
 box('S10_Rail_Knuckle%02d'%i,(p[0]-3.1,p[0]+3.1,p[1]-3.1,p[1]+3.1,p[2]-4.1,p[2]+.05),wood,folder='Stairwell/Stage10Rail')
posts=[]
def post(n,x,y,base,rail):
 top=rail-5.6+.3;box(n,(x-.8,x+.8,y-.8,y+.8,base,top),metal,folder='Stairwell/Stage10Rail');box(n+'_Plate',(x-1.6,x+1.6,y-1.6,y+1.6,base,base+.6),metal,folder='Stairwell/Stage10Rail')
 posts.append({'n':n,'x':x,'y':y,'base':base,'top':round(top,2),'rail':round(rail,2)})
def flight(tagn,x,ztop,neg):
 ys=-5236.0 if neg else -5480.0;sg=-1.0 if neg else 1.0
 for k in range(8):
  top=ztop-17.5*(k+1)
  for f in (7.6,22.9):
   y=ys+sg*(30.5*k+f);dist=abs(y-ys);rail=ztop+90-SL*dist;post('S10_Rail_Post_%s_%d_%d'%(tagn,k,int(f)),x,y,top,rail)
 # lower flat bar parallel to the handrail, 12 cm above the nosing line, joining all posts of the flight
 y0=ys;y1=ys+sg*244;segbox('S10_Rail_Low_'+tagn,(x,y0,ztop+12),(x,y1,ztop-140+12),1.6,1.2,0.0,metal,0,0)
flight('A1',612,680,True);flight('B1',588,540,False);flight('A2',612,400,True);flight('B2',588,260,False)
for i,xx in enumerate(range(404,600,12)):post('S10_Rail_Post_N680_%d'%i,xx,-5236,680,770)
for n,(x,y,base,rail) in {'Start':(402,-5236,680,770),'A1top':(612,-5236,680,770),'F540a':(612,-5490,540,630),'F540b':(588,-5490,540,630),'N400a':(588,-5226,400,490),'N400b':(612,-5226,400,490),
  'F260a':(612,-5490,260,350),'F260b':(588,-5490,260,350),'End':(588,-5226,120,210)}.items():post('S10_Rail_Newel_'+n,x,y,base,rail)
R['rail']={'polyline':P,'segments':len(segs),'posts':len(posts),'post_list':posts}
# ---------------- 5. more apartments: landing doors (facade = not enterable), numbers, floor signs, lobby mailboxes
dw=U.load_asset(S._IDX['SM_Door02_Enterance_Doorway']);dr=U.load_asset(S._IDX['SM_Door02_Enterance'])
def bbc(m):
 b=m.get_bounding_box();return ((b.min.x+b.max.x)/2,(b.min.y+b.max.y)/2,b.min.z)
enamel=U.load_asset('/Game/Dvor2007/Materials/Instances/MI_S10_Enamel') if U.EditorAssetLibrary.does_asset_exist('/Game/Dvor2007/Materials/Instances/MI_S10_Enamel') else None
if not enamel:
 from dvor import materials as M
 enamel=M.color_mi('MI_S10_Enamel',(0.04,0.09,0.22),0.35,wet=0)
 boxpaint=M.color_mi('MI_S10_MailboxPaint',(0.20,0.27,0.22),0.7,metal=0.2,wet=0)
def text(n,p,yaw,s,size,col=(235,235,225)):
 a=tag(E.spawn_actor_from_class(U.TextRenderActor,V(p),U.Rotator(yaw=yaw)),n,'Stairwell/Stage10Apartments');c=a.text_render
 c.set_text(s);c.set_world_size(size);c.set_editor_property('horizontal_alignment',U.HorizTextAligment.EHTA_CENTER);c.set_editor_property('vertical_alignment',U.VerticalTextAligment.EVRTA_TEXT_CENTER)
 c.set_editor_property('text_render_color',U.Color(r=col[0],g=col[1],b=col[2],a=255));c.set_cast_shadow(False);return a
def number_plate(n,cx,cy,z,nx,ny,num):
 tx,ty=-ny,nx
 x0,x1=sorted((cx-tx*7.5,cx+tx*7.5+nx*1.0));y0,y1=sorted((cy-ty*7.5,cy+ty*7.5+ny*1.0))
 if abs(nx)>.5:x0,x1=sorted((cx,cx+nx*1.0));y0,y1=cy-7.5,cy+7.5
 else:y0,y1=sorted((cy,cy+ny*1.0));x0,x1=cx-7.5,cx+7.5
 box(n+'_Plate',(x0,x1,y0,y1,z-5,z+5),enamel,folder='Stairwell/Stage10Apartments',shadow=False)
 text(n+'_Txt',(cx+nx*1.25,cy+ny*1.25,z),math.degrees(math.atan2(ny,nx)),str(num),8.0)
def facade_door(n,wx,wy,z,nx,ny,num):
 yaw=math.degrees(math.atan2(-nx,ny));ex=(math.cos(math.radians(yaw)),math.sin(math.radians(yaw)))
 out=[]
 for m,part,sx in ((dw,'Frame',.85),(dr,'Leaf',.85)):
  cx,cy,mz=bbc(m);lx=wx+nx*2-sx*cx*ex[0]-cy*nx;ly=wy+ny*2-sx*cx*ex[1]-cy*ny
  a=obj(n+'_'+part,m,(lx,ly,z),U.Rotator(yaw=yaw),(sx,1,1),True,None,'Stairwell/Stage10Apartments')
  out.append(a)
 number_plate(n+'_No',wx,wy,z+224,nx,ny,num)
 o,e=out[0].get_actor_bounds(False);R['doors'].append({'n':n,'num':num,'kind':'facade (not enterable)','frame_b':[round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)]})
for z,(w,e) in {120:(1,2),400:(3,5),680:(6,8)}.items():
 facade_door('S10_Apt%d_W'%w,400,-5176,z,1,0,w);facade_door('S10_Apt%d_E'%e,800,-5176,z,-1,0,e)
number_plate('S10_Apt4_N400',560,-5116,400+224,0,-1,4);R['doors'].append({'n':'S8_N400_Door','num':4,'kind':'existing static neighbour door (not enterable)'})
number_plate('S10_Apt7_N680',560,-5116,680+224,0,-1,7);R['doors'].append({'n':'Door_Apartment','num':7,'kind':'player flat, enterable (DvorDoor)'})
for z,f in ((680,3),(400,2)):text('S10_FloorSign_%d'%f,(455,-5117.2,z+165),-90,'%d этаж'%f,13.0,(28,40,70))
# lobby mailbox bank on the first west wall found from the lobby
h=trace((600,-4760,130),(300,-4760,130),[])
if h and h[2].x>.9:
 act,hp,nr=h;x=hp.x
 box('S10_Mailbox_Back',(x,x+1,-4800,-4718,104,166),boxpaint,True,'Lobby/Stage10',False)
 for r in range(3):
  for c in range(3):
   num=r*3+c+1;y0=-4798+c*26.5;z0=146-r*20
   box('S10_Mailbox_%d'%num,(x+1,x+11,y0,y0+25,z0,z0+19),boxpaint,False,'Lobby/Stage10')
   text('S10_Mailbox_%d_Txt'%num,(x+11.3,y0+12.5,z0+14),0,str(num),5.0)
 R['notes'].append('mailboxes 1-9 on wall %s at x=%.1f'%(act.get_actor_label(),x))
else:R['notes'].append('mailboxes skipped: no west lobby wall hit %s'%(str(h[0].get_actor_label()) if h else None))
json.dump(R,open(os.path.join(OUT,'stage10A.json'),'w'),indent=1,ensure_ascii=False,default=str)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.log('DVOR_S10A_SAVED '+json.dumps({'spawned':R['spawned'],'hidden':len(R['hidden']),'doors':len(R['doors']),'posts':len(posts),'notes':R['notes']},ensure_ascii=False))
U.SystemLibrary.quit_editor()
