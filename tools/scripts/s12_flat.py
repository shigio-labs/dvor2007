# Stage12 flat: fridge mirror + restock, seat tweak, corridor furnishing (SovietFlat), new wallpapers hall/room (kitchen untouched)
import unreal as U, os, json, math
OUT=os.environ['DVOR_OUT'];R={'warn':[],'deleted':[],'fridge':{},'food':[],'corr':[],'wp':{},'seat':{},'overlay':[]}
def LOG(s):U.log('DVOR_S12A '+str(s))
def WARN(s):R['warn'].append(s);LOG('WARN '+s)
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem);LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
LES.set_current_level_by_name('L_Flat')
W=U.EditorLevelLibrary.get_editor_world()
EAL=U.EditorAssetLibrary;MEL=U.MaterialEditingLibrary
from dvor import materials as M
AR=U.AssetRegistryHelpers.get_asset_registry()
IDX={}
for root in ('/Game/SovietFlat','/Game/Dvor2007/ThirdParty/PolyHaven','/Game/PostSovietWorld'):
 for d in AR.get_assets_by_path(root,True):IDX.setdefault(str(d.asset_name),str(d.package_name))
def A(n):
 p=IDX.get(n);return U.load_asset(p) if p else None
acts=list(E.get_all_level_actors())
def lvname(a):
 try:return a.get_level().get_outermost().get_name()
 except Exception:return ''
FL=[a for a in acts if lvname(a).endswith('L_Flat')]
by={a.get_actor_label():a for a in FL}
CUBE=U.load_asset('/Engine/BasicShapes/Cube.Cube');CYL=U.load_asset('/Engine/BasicShapes/Cylinder.Cylinder');SPH=U.load_asset('/Engine/BasicShapes/Sphere.Sphere')
TAG=U.Name('DVOR_STAGE12')
def V(*p):return U.Vector(*p)
def bb(a):
 o,e=a.get_actor_bounds(False);return [o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
def rb(b):return [round(x,1) for x in b]
def spawn(label,mesh,loc,rot=(0,0,0),scale=(1,1,1),mat=None,col=False,shadow=True,folder='Stage12/Flat',movable=False):
 a=E.spawn_actor_from_object(mesh,V(*loc),U.Rotator(roll=rot[0],pitch=rot[1],yaw=rot[2]))
 a.set_actor_label(label);a.set_actor_scale3d(V(*scale));a.set_folder_path(folder);a.tags=[TAG]
 c=a.static_mesh_component
 if movable:c.set_mobility(U.ComponentMobility.MOVABLE)
 if mat:
  for i in range(max(1,c.get_num_materials())):c.set_material(i,mat)
 if not col:c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
 c.set_cast_shadow(shadow);return a
def put(label,mesh,cx,cy,fz,yaw=0,s=(1,1,1),**kw):
 if not isinstance(s,(tuple,list)):s=(s,s,s)
 b=mesh.get_bounding_box();lx=(b.min.x+b.max.x)/2*s[0];ly=(b.min.y+b.max.y)/2*s[1];lz=b.min.z*s[2]
 c,sn=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
 return spawn(label,mesh,(cx-(c*lx-sn*ly),cy-(sn*lx+c*ly),fz-lz),(0,0,yaw),s,**kw)
def msize(m):
 b=m.get_bounding_box();return (b.max.x-b.min.x,b.max.y-b.min.y,b.max.z-b.min.z)
def box(label,b,mat,col=False,shadow=True,folder='Stage12/Flat',movable=False):
 return spawn(label,CUBE,((b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2),(0,0,0),((b[1]-b[0])/100,(b[3]-b[2])/100,(b[5]-b[4])/100),mat,col,shadow,folder,movable)
def cmi(n,rgb,rough,metal=0.0):return M.color_mi(n,rgb,rough,metal=metal,wet=0)
# ====================== 1. FRIDGE
door=by['S10_Fridge_Door'];dl=door.get_actor_location();dr=door.get_actor_rotation();ds=door.get_actor_scale3d()
R['fridge']['before']={'loc':[dl.x,dl.y,dl.z],'yaw':dr.yaw,'scale':[ds.x,ds.y,ds.z],'open_angle':door.get_editor_property('open_angle')}
# remove non-food cards / phone (2.5D nostalgia cards) from fridge + door
fr_b=[811.0-2,878.6+2,-4895.0,-4829.0,680,830]
for a in list(FL):
 l=a.get_actor_label()
 if not l.startswith('S10_Fridge_'):continue
 k=l[len('S10_Fridge_'):]
 if k.startswith('Snack') or k.startswith('Bottle') or k in ('Cup','Soda'):
  mn=''
  try:mn=a.static_mesh_component.static_mesh.get_name()
  except Exception:pass
  R['deleted'].append([l,mn]);E.destroy_actor(a)
for a in list(E.get_all_level_actors()):
 try:
  mn=a.static_mesh_component.static_mesh.get_name().lower()
 except Exception:continue
 if any(t in mn for t in ('nokia','phone','3310','mobile')):
  o=a.get_actor_location()
  if fr_b[0]<=o.x<=fr_b[1] and fr_b[2]<=o.y<=fr_b[3] and fr_b[4]<=o.z<=fr_b[5]:
   R['deleted'].append([a.get_actor_label(),mn]);E.destroy_actor(a)
acts=list(E.get_all_level_actors());FL=[a for a in acts if lvname(a).endswith('L_Flat')];by={a.get_actor_label():a for a in FL}
door=by['S10_Fridge_Door']
skin=by['S10_Fridge_DoorSkin'];sb=bb(skin)
Y1=dl.y;Ymin=sb[2]
if abs(dr.yaw)<170 or ds.y<0:WARN('door already mirrored? yaw %.1f sy %.2f'%(dr.yaw,ds.y))
else:
 door.set_actor_location(V(dl.x,Ymin,dl.z),False,False);door.set_actor_scale3d(V(1,-1,1))
 door.set_editor_property('open_angle',88.0)
sa=bb(by['S10_Fridge_DoorSkin'])
R['fridge']['after']={'loc':[dl.x,Ymin,dl.z],'scale':[1,-1,1],'open_angle':88.0,'skin_before':rb(sb),'skin_after':rb(sa)}
LOG('fridge mirrored skin %s -> %s'%(rb(sb),rb(sa)))
# hinge component used by existing door children
hinge=None
vin=by.get('S10_Fridge_Vinegar')
if vin:hinge=vin.root_component.get_attach_parent()
if not hinge:
 for c in door.get_components_by_class(U.SceneComponent):
  if c.get_name()=='Hinge':hinge=c
R['fridge']['hinge']=hinge.get_name() if hinge else None
def top(n):return bb(by[n])[5]
def bot(n):return bb(by[n])[4]
c0=top('S10_Fridge_Crisper');s1=top('S10_Fridge_Shelf1');s2=top('S10_Fridge_Shelf2')
s1b=bot('S10_Fridge_Shelf1');s2b=bot('S10_Fridge_Shelf2')
zt=bot('S10_Fridge_Freezer') if 'S10_Fridge_Freezer' in by else 790.0
IN=[811.5,861.2,-4892.6,-4831.4]
ym=(IN[2]+IN[3])/2
R['fridge']['tiers']=[c0,s1b,s1,s2b,s2,zt]
occ=[]
for a in FL:
 l=a.get_actor_label()
 if l.startswith('S10_Fridge_') and l.split('_')[2] in ('Pot','PotLid','Bowl','FoodBox','Box2','Coffee','Vinegar'):occ.append(bb(a))
def ovl(b,o,m=0.3):return b[0]<o[1]-m and b[1]>o[0]+m and b[2]<o[3]-m and b[3]>o[2]+m and b[4]<o[5]-m and b[5]>o[4]+m
def fits(b,box_):return b[0]>=box_[0]-.05 and b[1]<=box_[1]+.05 and b[2]>=box_[2]-.05 and b[3]<=box_[3]+.05 and b[5]<=box_[5]+.05
def placed(actors,box_,door_item=False):
 # try y shifts until no overlap + inside
 B=None
 for a in actors:
  b=bb(a);B=b if B is None else [min(B[0],b[0]),max(B[1],b[1]),min(B[2],b[2]),max(B[3],b[3]),min(B[4],b[4]),max(B[5],b[5])]
 for dy in (0,2,-2,4,-4,6,-6,9,-9,12,-12,16,-16,20,-20,25,-25,30,-30):
  nb=[B[0],B[1],B[2]+dy,B[3]+dy,B[4],B[5]]
  if fits(nb,box_) and not any(ovl(nb,o) for o in occ):
   if dy:
    for a in actors:a.add_actor_world_offset(V(0,dy,0),False,False)
   occ.append(nb);return nb
 for a in actors:E.destroy_actor(a)
 return None
def item(name,parts,box_,door_item=False):
 b=placed(parts,box_,door_item)
 if b is None:WARN('food skipped (no space): '+name);return
 if door_item and hinge:
  for a in parts:a.root_component.attach_to_component(hinge,U.Name(''),U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,False)
 R['food'].append([name,rb(b),'door' if door_item else 'shelf'])
# materials
mEgg=cmi('S12_Egg',(0.86,0.76,0.62),0.6);mCarton=cmi('S12_EggCarton',(0.48,0.45,0.40),0.95)
mButter=cmi('S12_ButterFoil',(0.80,0.66,0.18),0.35,0.6);mSaus=cmi('S12_Sausage',(0.72,0.42,0.40),0.55);mSausEnd=cmi('S12_SausageClip',(0.55,0.55,0.55),0.4,0.8)
mMilkGl=cmi('S12_MilkBottle',(0.93,0.93,0.91),0.15);mFoilS=cmi('S12_FoilSilver',(0.80,0.80,0.82),0.25,1.0);mFoilG=cmi('S12_FoilGreen',(0.10,0.45,0.15),0.3,0.9);mFoilY=cmi('S12_FoilGold',(0.75,0.55,0.12),0.3,0.9)
mJar=cmi('S12_PickleJar',(0.20,0.30,0.14),0.08);mLid=cmi('S12_JarLid',(0.62,0.60,0.55),0.35,0.9);mKet=cmi('S12_Ketchup',(0.55,0.05,0.03),0.25);mMust=cmi('S12_Mustard',(0.74,0.58,0.10),0.4)
mMayo=cmi('S12_Mayo',(0.90,0.89,0.82),0.3);mBlue=cmi('S12_LabelBlue',(0.08,0.18,0.55),0.5);mWhiteCap=cmi('S12_CapWhite',(0.9,0.9,0.9),0.4)
def cyl(l,cx,cy,fz,dia,h,mat,mov=False):return spawn(l,CYL,(cx,cy,fz+h/2),(0,0,0),(dia/100,dia/100,h/100),mat,movable=mov,shadow=False)
def bottle(n,cx,cy,fz,dia,h,body,cap,mov=False):
 p=[cyl(n+'_Body',cx,cy,fz,dia,h*0.72,body,mov),cyl(n+'_Neck',cx,cy,fz+h*0.72,dia*0.55,h*0.22,body,mov),cyl(n+'_Cap',cx,cy,fz+h*0.94,dia*0.6,h*0.06,cap,mov)];return p
def jar(n,cx,cy,fz,dia,h,body,lid,mov=False):return [cyl(n+'_Body',cx,cy,fz,dia,h,body,mov),cyl(n+'_Lid',cx,cy,fz+h,dia*1.04,1.4,lid,mov)]
def ph(n,key,cx,cy,fz,target=None,yaw=0,mov=False):
 cands=sorted([k for k in IDX if key in k.lower() and IDX[k].count('/')>4 and 'Textures' not in IDX[k] and 'Material' not in IDX[k]])
 m=None
 for k in cands:
  o=U.load_asset(IDX[k])
  if isinstance(o,U.StaticMesh):m=o;break
 if not m:WARN('mesh not found '+key);return []
 sz=msize(m);s=1.0
 if target:s=target/max(sz)
 return [put(n,m,cx,cy,fz,yaw,s,movable=mov,shadow=False)]
T0=IN+[c0,s1b-0.3];T1=IN+[s1,s2b-0.3];T2=IN+[s2,zt-0.3]
F='S12_Food_'
# tier 0 (crisper top)
item('lemon',ph(F+'Lemon','lemon',853,ym-22,c0,8),T0)
item('onion',ph(F+'Onion','yellow_onion',852,ym-12,c0,8.5),T0)
item('apple1',ph(F+'Apple1','apple',846,ym+26,c0,8),T0)
item('apple2',ph(F+'Apple2','apple',837,ym+27,c0,7.5,yaw=70),T0)
item('onion2',ph(F+'Onion2','yellow_onion',818,ym+26,c0,8,yaw=40),T0)
# tier 1
item('milk_carton',ph(F+'MilkCarton','long_life_food_milk',820,ym-23,s1),T1)
item('kefir1',bottle(F+'Kefir1',821,ym-13,s1,6.5,19,mMilkGl,mFoilG),T1)
item('kefir2',bottle(F+'Kefir2',821,ym-5.5,s1,6.5,19,mMilkGl,mFoilG),T1)
eg=[box(F+'Eggs_Carton',(824.5,834.5,ym+1,ym+29,s1,s1+3.5),mCarton,shadow=False)]
for r in range(5):
 for cc in range(2):
  ex,ey=827+cc*5,ym+3.8+r*5.6
  eg.append(spawn(F+'Eggs_%d%d'%(r,cc),SPH,(ex,ey,s1+3.5+2.6),(0,0,0),(0.044,0.044,0.058),mEgg,shadow=False))
item('eggs10',eg,T1)
item('butter',[box(F+'Butter',(846,856,ym+2,ym+9,s1,s1+4.2),mButter,shadow=False)],T1)
sx=[spawn(F+'Sausage',CYL,(852,ym+20,s1+3.3),(90,0,0),(0.066,0.066,0.19),mSaus,shadow=False)]
for e in (-1,1):sx.append(spawn(F+'Sausage_End%d'%(e+1),SPH,(852,ym+20+e*9.5,s1+3.3),(0,0,0),(0.06,0.03,0.06),mSausEnd,shadow=False))
item('sausage_doktorskaya',sx,T1)
# tier 2
item('pickle_jar_3l',jar(F+'PickleJar',825,ym-21,s2,14,21,mJar,mLid),T2)
item('cond_milk1',ph(F+'CondMilk1','can_cond',846,ym-24,s2,8),T2)
cm2=ph(F+'CondMilk2','can_cond',846,ym-24,s2,8)
if cm2:
 h=bb(cm2[0])[5]-bb(cm2[0])[4];cm2[0].add_actor_world_offset(V(0,0,0),False,False)
item('cond_milk2',cm2,T2)
item('fish_can',ph(F+'FishCan','can_fish',845,ym-12,s2,10),T2)
item('beans',ph(F+'Beans','long_life_food_beans',822,ym+3,s2),T2)
item('tomatoes',ph(F+'Tomatoes','long_life_food_tomato',823,ym+14,s2),T2)
item('sardines',ph(F+'Sardines','long_life_food_sardine',836,ym+24,s2),T2)
item('mayo',jar(F+'Mayo',838,ym-3,s2,7.5,8.5,mMayo,mBlue),T2)
# door racks (closed state): x range of rack, top z
dk=[]
for rn in ('S10_Fridge_DoorRack0','S10_Fridge_DoorRack1'):
 if rn in by:dk.append(bb(by[rn]))
R['fridge']['racks']=[rb(b) for b in dk]
if len(dk)==2:
 rx=(dk[0][0]+dk[0][1])/2;D0=[dk[0][0],dk[0][1],dk[0][2]+1,dk[0][3]-1,dk[0][5],dk[1][4]-0.5];D1=[dk[1][0],dk[1][1],dk[1][2]+1,dk[1][3]-1,dk[1][5],zt+25]
 r0=dk[0][5];r1=dk[1][5];yA=dk[0][2]+5
 item('door_milk_bottle',bottle(F+'D_MilkBottle',rx,yA,r0,6.6,22,mMilkGl,mFoilS,True),D0,True)
 item('door_kefir',bottle(F+'D_Kefir',rx,yA+8,r0,6.6,22,mMilkGl,mFoilG,True),D0,True)
 item('door_ryazhenka',bottle(F+'D_Ryazhenka',rx,yA+16,r0,6.6,22,mMilkGl,mFoilY,True),D0,True)
 vd=A('SM_BottleOfVodka01');vc=A('SM_BottleOfVodkaCap')
 if vd:
  p=[put(F+'D_Vodka',vd,rx,dk[0][3]-6,r0,0,1.0,movable=True,shadow=False)]
  if vc:p.append(put(F+'D_VodkaCap',vc,rx,dk[0][3]-6,r0+msize(vd)[2]-0.3,0,1.0,movable=True,shadow=False))
  item('door_vodka',p,D0,True)
 item('door_ketchup',bottle(F+'D_Ketchup',rx,dk[1][2]+5,r1,5.6,17,mKet,mWhiteCap,True),D1,True)
 item('door_mustard',jar(F+'D_Mustard',rx,dk[1][2]+13,r1,6,7,mMust,mLid,True),D1,True)
 item('door_mayo',jar(F+'D_Mayo2',rx,dk[1][2]+21,r1,6.5,8,mMayo,mBlue,True),D1,True)
 item('door_egg_row',[spawn(F+'D_Egg%d'%i,SPH,(rx,dk[1][2]+30+i*5.2,r1+2.9),(0,0,0),(0.044,0.044,0.058),mEgg,movable=True,shadow=False) for i in range(4)],D1,True)
else:WARN('door racks not found')
LOG('food placed %d'%len(R['food']))
# ====================== 2. SEATS (level-side only; camera code = Source)
for a in FL:
 if a.get_actor_label().startswith('S9_Seat_'):
  try:
   old=a.get_editor_property('yaw_range');a.set_editor_property('yaw_range',70.0);R['seat'][a.get_actor_label()]=[old,70.0]
  except Exception as ex:R['seat'][a.get_actor_label()]=str(ex)
# ====================== 3. CORRIDOR furnishing (SovietFlat)
for a in FL:
 if a.get_actor_label().startswith('F8_Hall_Vacuum'):a.add_actor_world_offset(V(142,0,0),False,False);R['corr'].append(['moved',a.get_actor_label(),rb(bb(a))])
def furn(l,n,cx,cy,fz,yaw=0,s=1.0,col=False,raw=None):
 m=A(n)
 if not m:WARN('asset missing '+n);return None
 if raw:a=spawn(l,m,raw,(0,0,yaw),(s,s,s),col=col)
 else:a=put(l,m,cx,cy,fz,yaw,s,col=col)
 R['corr'].append([l,n,rb(bb(a))]);return a
FZ=672.0
furn('S12_Hall_Wardrobe','SM_WardrobeWall02B',0,0,0,0,1.0,True,raw=(480,-4996,FZ))
furn('S12_Hall_Box1','SM_CardboardBox01A',455,-4968,FZ+250,10)
furn('S12_Hall_Box2','SM_CardboardBox01A',505,-4972,FZ+250,-15)
furn('S12_Hall_Carpet','SM_DoorCarpet01',560,-5062,FZ+0.2,0,0.9)
furn('S12_Hall_Calendar','SM_Calendar02',0,0,0,-90,1.0,raw=(792,-5085,852))
furn('S12_Hall_Clock','SM_Clock04',0,0,0,0,1.0,raw=(600,-4939,880))
furn('S12_Hall_Broom','SM_Broom01',0,0,0,0,1.0,raw=(641,-4960,FZ+1))
furn('S12_Hall_Keys','SM_Keys01A',790,-5042,734.3,0)
# overlap check corridor props vs other flat actors
ign=('Hall_Wall','Hall_Floor','Hall_Ceiling','Floor','RoomWall_Back','S12_Hall','K_Wall','Hall_Plinth','S7_Plinth','Trim','Hall_Skirting')
for l,n,b in [c for c in R['corr'] if c[0].startswith('S12_Hall')]:
 hits=[]
 for a in FL:
  al=a.get_actor_label()
  if al.startswith(ign) or not isinstance(a,U.StaticMeshActor) or a.is_hidden_ed():continue
  if ovl(b,bb(a),0.5):hits.append(al)
 if hits:WARN('corridor %s overlaps %s'%(l,hits[:6]))
# ====================== 4. WALLPAPERS
TEX={'hall':None,'room':None}
for k,n in (('hall','T_Wallpaper04_BC'),('room','T_Wallpaper01_BC')):
 TEX[k]=A(n)
 if TEX[k]:R['wp'][k+'_tex']=[IDX[n],TEX[k].blueprint_get_size_x(),TEX[k].blueprint_get_size_y()]
 else:WARN('texture missing '+n)
FAC=1.6
DST='/Game/Dvor2007/Materials/Instances/S12'
def wp_copy(src,newname,tex,tiling=None):
 dp=DST+'/'+newname
 if EAL.does_asset_exist(dp):EAL.delete_asset(dp)
 mi=EAL.duplicate_asset(src.get_path_name().split('.')[0],dp)
 MEL.set_material_instance_texture_parameter_value(mi,'BaseTex',tex)
 t=MEL.get_material_instance_vector_parameter_value(mi,'Tiling')
 nt=U.LinearColor(t.r*FAC,t.g*FAC,t.b,t.a) if tiling is None else U.LinearColor(tiling[0],tiling[1],t.b,t.a)
 MEL.set_material_instance_vector_parameter_value(mi,'Tiling',nt)
 MEL.update_material_instance(mi);return mi,[t.r,t.g],[nt.r,nt.g]
cache={}
def retex(prefix,kind,newpre):
 for a in FL:
  if not isinstance(a,U.StaticMeshActor):continue
  c=a.static_mesh_component
  for i in range(c.get_num_materials()):
   m=c.get_material(i)
   if not m or not m.get_name().startswith(prefix):continue
   key=m.get_name()
   if key not in cache:
    mi,o,n=wp_copy(m,newpre+key[len(prefix):],TEX[kind]);cache[key]=mi;R['wp'][key]=[mi.get_name(),o,n]
   c.set_material(i,cache[key]);R['wp'].setdefault('actors_'+kind,[]).append(a.get_actor_label())
if TEX['hall']:retex('MI_S7_WPH_','hall','MI_S12_HallWP_')
if TEX['room']:retex('MI_S7_WP_','room','MI_S12_RoomWP_')
# hall-side overlays on the room/hall wall (its hall face showed room wallpaper)
basehall=[v for k,v in cache.items() if k.startswith('MI_S7_WPH_')]
if basehall and TEX['hall']:
 rwA=bb(by['RoomWall_Back_A']);yface=rwA[2];R['wp']['room_back_hall_face_y']=yface
 for nm,(x0,x1,z0,z1) in {'A':(400.5,652,FZ,944),'B':(752,799.5,FZ,944),'Top':(652,752,890,944)}.items():
  mi,o,n=wp_copy(basehall[0],'MI_S12_HallWP_Ov'+nm,TEX['hall'],((x1-x0)/100*FAC,(z1-z0)/100*FAC))
  a=box('S12_HallWP_Overlay_'+nm,(x0,x1,yface-0.6,yface-0.2,z0,z1),mi,shadow=False);R['overlay'].append([nm,rb(bb(a))])
# landing side of the entrance wall: what does the landing see?
h=U.SystemLibrary.line_trace_single(W,V(450,-5170,900),V(450,-5000,900),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],U.DrawDebugTrace.NONE,True)
if h:
 t=h.to_tuple();act=[x for x in t if isinstance(x,U.Actor)];R['wp']['landing_trace_hit']=act[0].get_actor_label() if act else None
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump(R,open(os.path.join(OUT,'s12_flat.json'),'w'),indent=1,ensure_ascii=False,default=str)
LOG('DONE '+json.dumps({'deleted':len(R['deleted']),'food':len(R['food']),'warn':R['warn'],'seat':R['seat'],'wp':{k:v for k,v in R['wp'].items() if not k.startswith('actors')}},ensure_ascii=False,default=str))
U.SystemLibrary.quit_editor()
