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
acts=list(E.get_all_level_actors());FL=[a for a in acts if lvname(a).endswith('L_Flat')];by={a.get_actor_label():a for a in FL}
door=by['S10_Fridge_Door'];hinge=by['S10_Fridge_Vinegar'].root_component.get_attach_parent()
for a in FL:
 l=a.get_actor_label()
 if l.startswith('S12_Food_') and l.split('_')[2] in ('Sausage','D'):
  if l.startswith('S12_Food_D_Vodka') or l.startswith('S12_Food_D_Mayo2') or l.startswith('S12_Food_Sausage'):E.destroy_actor(a)
acts=list(E.get_all_level_actors());FL=[a for a in acts if lvname(a).endswith('L_Flat')];by={a.get_actor_label():a for a in FL}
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
for a in FL:
 if a.get_actor_label().startswith('S12_Food_'):occ.append(bb(a))
F='S12_Food_'
mSaus=cmi('S12_Sausage',(0.72,0.42,0.40),0.55);mSausEnd=cmi('S12_SausageClip',(0.55,0.55,0.55),0.4,0.8);mMayo=cmi('S12_Mayo',(0.90,0.89,0.82),0.3);mBlue=cmi('S12_LabelBlue',(0.08,0.18,0.55),0.5);mLid=cmi('S12_JarLid',(0.62,0.60,0.55),0.35,0.9)
def cyl(l,cx,cy,fz,dia,h,mat,mov=False):return spawn(l,CYL,(cx,cy,fz+h/2),(0,0,0),(dia/100,dia/100,h/100),mat,movable=mov,shadow=False)
def jar(n,cx,cy,fz,dia,h,body,lid,mov=False):return [cyl(n+'_Body',cx,cy,fz,dia,h,body,mov),cyl(n+'_Lid',cx,cy,fz+h,dia*1.04,1.4,lid,mov)]
T1=IN+[s1,s2b-0.3]
sx=[spawn(F+'Sausage',CYL,(851,ym+22,s1+3.3),(0,90,0),(0.066,0.066,0.15),mSaus,shadow=False)]
for e in (-1,1):sx.append(spawn(F+'Sausage_End%d'%(e+1),SPH,(851+e*7.6,ym+22,s1+3.3),(0,0,0),(0.03,0.058,0.058),mSausEnd,shadow=False))
item('sausage_doktorskaya',sx,T1)
dk=[bb(by['S10_Fridge_DoorRack0']),bb(by['S10_Fridge_DoorRack1'])]
rx=(dk[0][0]+dk[0][1])/2
D0=[861.9,870.4,dk[0][2]+1,dk[0][3]-1,dk[0][5],dk[1][4]-0.5];D1=[861.9,870.4,dk[1][2]+1,dk[1][3]-1,dk[1][5],zt+25]
vd=A('SM_BottleOfVodka01');vc=A('SM_BottleOfVodkaCap')
p=[put(F+'D_Vodka',vd,rx,dk[0][3]-6,dk[0][5],0,1.0,movable=True,shadow=False)]
p.append(put(F+'D_VodkaCap',vc,rx,dk[0][3]-6,dk[0][5]+msize(vd)[2]-0.3,0,1.0,movable=True,shadow=False))
item('door_vodka',p,D0,True)
item('door_mayo',jar(F+'D_Mayo2',rx,dk[1][2]+21,dk[1][5],6.2,8,mMayo,mBlue,True),D1,True)
k=by.get('S12_Hall_Keys');bn=bb(by['Hall_Bench']);R['bench']=rb(bn)
if k:
 kb=bb(k);k.add_actor_world_offset(V(0,0,bn[5]+0.05-kb[4]),False,False);R['keys']=rb(bb(k))
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump(R,open(os.path.join(OUT,'s12_flatfix.json'),'w'),indent=1,ensure_ascii=False,default=str)
LOG('FIXDONE '+json.dumps({'food':R['food'],'warn':R['warn'],'bench':R.get('bench'),'keys':R.get('keys')},default=str))
U.SystemLibrary.quit_editor()
