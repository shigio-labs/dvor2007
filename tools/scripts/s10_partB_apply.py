# Stage10 part B: E-curtains (ADvorCurtain, procedural gathering), openable fridge with stocked interior, yard small props.
import unreal as U, os, json, math, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
from dvor import materials as M
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');W=U.EditorLevelLibrary.get_editor_world()
acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts};TAG=U.Name('DVOR_STAGE10B')
assert not any(TAG in a.tags for a in acts),'stage10B already applied'
OUT=os.environ['DVOR_OUT'];R={'spawned':0,'hidden':[],'curtains':{},'fridge':{'items':[]},'yard':[],'skipped':[]}
S.index('/Game/PostSovietWorld/Meshes')
for _d in U.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/SovietMisc',True):S._IDX.setdefault(str(_d.asset_name),str(_d.package_name))
def V(p):return U.Vector(*p)
def tag(a,n,folder):a.set_actor_label(n);a.tags=list(a.tags)+[TAG];a.set_folder_path(folder);R['spawned']+=1;return a
def hide(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
 for c in a.get_components_by_class(U.PrimitiveComponent):c.set_visibility(False,True)
 R['hidden'].append(a.get_actor_label())
CUBE=U.load_asset('/Engine/BasicShapes/Cube.Cube');CYL=U.load_asset('/Engine/BasicShapes/Cylinder.Cylinder')
def obj(n,asset,p,rot=None,sc=(1,1,1),col=False,mat=None,folder='Stage10',shadow=True,movable=False):
 a=tag(E.spawn_actor_from_object(asset,V(p),rot or U.Rotator()),n,folder);a.set_actor_scale3d(V(sc));c=a.get_component_by_class(U.StaticMeshComponent)
 if movable:c.set_editor_property('mobility',U.ComponentMobility.MOVABLE)
 c.set_collision_profile_name('BlockAll' if col else 'NoCollision');c.set_cast_shadow(shadow)
 if mat:c.set_material(0,mat)
 return a
def box(n,b,mat,col=False,folder='Stage10',shadow=True,movable=False):
 x0,x1,y0,y1,z0,z1=b;return obj(n,CUBE,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),None,((x1-x0)/100,(y1-y0)/100,(z1-z0)/100),col,mat,folder,shadow,movable)
def mpath(n):
 for p in ('/Game/SovietKitchen/Meshes/Objects/'+n,):
  if U.EditorAssetLibrary.does_asset_exist(p):return p
 return S._IDX.get(n)
def trace(a,b,ign=[]):
 h=U.SystemLibrary.line_trace_single(W,V(a),V(b),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ign,U.DrawDebugTrace.NONE,True)
 if not h:return None
 t=h.to_tuple();vs=[v for v in t if isinstance(v,U.Vector)];act=next((v for v in t if isinstance(v,U.Actor)),None)
 return act,vs[0],vs[2]
def place_fit(n,mesh,center_xy,floor_z,maxdim,yaw=0,folder='Stage10/Fridge',movable=True):
 m=U.load_asset(mesh) if isinstance(mesh,str) else mesh;b=m.get_bounding_box()
 ex=(b.max.x-b.min.x,b.max.y-b.min.y,b.max.z-b.min.z);s=min(maxdim[0]/max(ex[0],.01),maxdim[1]/max(ex[1],.01),maxdim[2]/max(ex[2],.01),1.0 if maxdim[3] else 99)
 cx,cy=(b.min.x+b.max.x)/2*s,(b.min.y+b.max.y)/2*s;yr=math.radians(yaw);rx,ry=cx*math.cos(yr)-cy*math.sin(yr),cx*math.sin(yr)+cy*math.cos(yr)
 a=obj(n,m,(center_xy[0]-rx,center_xy[1]-ry,floor_z-b.min.z*s),U.Rotator(yaw=yaw),(s,s,s),False,None,folder,True,movable)
 o,e=a.get_actor_bounds(False);rec={'n':n,'mesh':m.get_name(),'s':round(s,3),'b':[round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)]};return a,rec
enamel=M.color_mi('MI_S10_FridgeEnamel',(0.80,0.80,0.76),0.28,wet=0);liner=M.color_mi('MI_S10_FridgeLiner',(0.88,0.89,0.87),0.5,wet=0)
wire=M.color_mi('MI_S10_FridgeWire',(0.55,0.56,0.56),0.35,metal=0.85,wet=0);freezer=M.color_mi('MI_S10_FreezerMetal',(0.62,0.64,0.66),0.4,metal=0.7,wet=0)
# ===================== curtains (L_Flat)
L.set_current_level_by_name('L_Flat')
CC=U.load_class(None,'/Script/Dvor2007.DvorCurtain');DC=U.load_class(None,'/Script/Dvor2007.DvorDoor');assert CC and DC
def curtain(n,lp,rp,loc,hitext):
 panels=[];anchors=[];axes=[];rc=[];ro=[]
 for lab,closed in ((lp,1.175),(rp,1.111)):
  p=by[lab];p.modify();p.root_component.set_editor_property('mobility',U.ComponentMobility.MOVABLE)
  o,e=p.get_actor_bounds(False);pl=p.get_actor_location()
  # gather edge = the outer side (farther from window centre)
  if (o.x)>loc[0]:A=(o.x+e.x,pl.y,pl.z);ax=(-1,0,0)
  else:A=(o.x-e.x,pl.y,pl.z);ax=(1,0,0)
  panels.append(p);anchors.append(V(A));axes.append(V(ax));rc.append(closed);ro.append(0.42)
 a=tag(E.spawn_actor_from_class(CC,V(loc),U.Rotator(yaw=90)),n,'Stage10/Curtains')
 a.set_editor_property('leaf_size',V((2,10,10)));a.set_editor_property('open_angle',90.0);a.set_editor_property('ref_angle',90.0)
 a.set_editor_property('prompt_open','E - открыть шторы');a.set_editor_property('prompt_close','E - закрыть шторы')
 a.set_editor_property('panels',panels);a.set_editor_property('anchors',anchors);a.set_editor_property('gather_axes',axes)
 a.set_editor_property('local_axis',[0,0]);a.set_editor_property('ratio_closed',rc);a.set_editor_property('ratio_open',ro)
 hb=a.get_editor_property('curtain_hit');hb.set_box_extent(V(hitext))
 for c in a.get_components_by_class(U.StaticMeshComponent):
  if c.get_name() in('Leaf','Handle'):c.set_visibility(False);c.set_collision_profile_name('NoCollision')
 R['curtains'][n]={'panels':[lp,rp],'anchors':[[round(v.x,1),round(v.y,1)] for v in anchors],'closed':rc,'open':ro}
 return a
curtain('S10_Curtain_Room','F8_RoomCurtain_L','F8_RoomCurtain_R',(540,-4533,850),(5,112,82))
curtain('S10_Curtain_Kitchen','K8_Curtain01_left','K8_Curtain01_right',(1000,-4540,840),(5,112,90))
# ===================== fridge (L_Flat): squashed authored front on the hinge, open carcass, shelves, products
f=by['K8_Refrigerator01'];fo,fe=f.get_actor_bounds(False)
X0,X1,Y0,Y1,Z0,Z1=fo.x-fe.x,fo.x+fe.x,fo.y-fe.y,fo.y+fe.y,fo.z-fe.z,fo.z+fe.z
R['fridge']['orig_bounds']=[round(v,1) for v in (X0,X1,Y0,Y1,Z0,Z1)]
hide(f);hide(by['K8_Refrigerator01_Magnites01'])
DT=8.0;XF=X1-DT  # carcass front plane
for n,b,m,col in [('Back',(X0,X0+3,Y0,Y1,Z0,Z1),enamel,True),('SideL',(X0+3,XF,Y0,Y0+2,Z0,Z1),enamel,True),('SideR',(X0+3,XF,Y1-2,Y1,Z0,Z1),enamel,True),
  ('Top',(X0+3,XF,Y0+2,Y1-2,Z1-2.5,Z1),enamel,True),('Base',(X0+3,XF,Y0+2,Y1-2,Z0,Z0+12),enamel,True),('Liner',(X0+3,X0+3.6,Y0+2,Y1-2,Z0+12,Z1-2.5),liner,False),
  ('Freezer',(X0+4,XF-9.5,Y0+3,Y1-3,Z1-27,Z1-3),freezer,False),('FreezerFlap',(XF-9.5,XF-9,Y0+3,Y1-3,Z1-27,Z1-12),freezer,False),
  ('Shelf1',(X0+4,XF-9.5,Y0+2,Y1-2,Z0+47,Z0+48),wire,False),('Shelf2',(X0+4,XF-9.5,Y0+2,Y1-2,Z0+78,Z0+79),wire,False),
  ('Crisper',(X0+4,XF-9.5,Y0+3,Y1-3,Z0+12,Z0+24),liner,False)]:box('S10_Fridge_'+n,b,m,col,'Stage10/Fridge')
tiers=[Z0+24,Z0+48,Z0+79];th=[23,30,Z1-27-(Z0+79)-1]
R['fridge']['interior']=[X0+3.6,XF-9.5,Y0+2,Y1-2,Z0+12,Z1-2.5]
SN='/Game/Dvor2007/ThirdParty/Products/Snacks/';SO=[p for p in U.EditorAssetLibrary.list_assets('/Game/Dvor2007/ThirdParty/Products/Soda',True,False) if isinstance(U.load_asset(p),U.StaticMesh)]
ym=(Y0+Y1)/2;xin=(X0+XF-9.5)/2
items=[ # (name, mesh, x, y, tier, maxdim(x,y,z,noupscale))
 ('Pot',mpath('Pan02'),X0+25,ym-14,0,(26,26,18,1)),('PotLid',None,0,0,0,None),('Bowl',mpath('Bowl01'),X0+22,ym+15,0,(16,16,8,1)),('FoodBox',mpath('FoodBox01'),X0+45,ym+16,0,(14,14,14,1)),
 ('Snack1',SN+'Cube_001',X0+18,ym-17,1,(6,16,19,0)),('Snack2',SN+'Plane_012',X0+18,ym+2,1,(6,15,19,0)),('Snack3',SN+'Plane_006',X0+18,ym+19,1,(6,15,19,0)),('Box2',mpath('FoodBox01'),X0+42,ym-10,1,(14,14,12,1)),('Cup',mpath('Cup01'),X0+44,ym+14,1,(9,9,9,1)),
 ('Snack4',SN+'Plane_013',X0+18,ym-17,2,(6,15,18,0)),('Snack5',SN+'Plane_002',X0+18,ym,2,(6,15,18,0)),('Coffee',mpath('Coffee01'),X0+40,ym+16,2,(10,10,14,1)),('Snack6',SN+'Cube_002',X0+42,ym-12,2,(6,14,11,0))]
for n,mp,x,y,t,md in items:
 if mp is None or md is None:continue
 a,rec=place_fit('S10_Fridge_'+n,mp,(x,y),tiers[t]+.05,(md[0],md[1],min(md[2],th[t]-1),md[3]));R['fridge']['items'].append(rec)
 if n=='Pot':
  lid=mpath('Pan02_Cap01')
  if lid:
   pa,pe=a.get_actor_bounds(False);a2,rec2=place_fit('S10_Fridge_PotLid',lid,(pa.x,pa.y),pa.z+pe.z-0.5,(27,27,8,1));R['fridge']['items'].append(rec2)
# door: compiled DvorDoor, hinge on the room-side (+Y) front edge; skin = authored fridge mesh compressed to the door depth
L.set_current_level_by_name('L_Flat')
hx=X1-DT/2;d=tag(E.spawn_actor_from_class(DC,V((hx,Y1,Z0)),U.Rotator(yaw=180)),'S10_Fridge_Door','Stage10/Fridge')
d.set_editor_property('leaf_size',V((DT,Y1-Y0,Z1-Z0)));d.set_editor_property('open_angle',100.0)
d.set_editor_property('prompt_open','E - открыть холодильник');d.set_editor_property('prompt_close','E - закрыть холодильник')
for c in d.get_components_by_class(U.StaticMeshComponent):
 if c.get_name()=='Leaf':c.set_relative_location(V((0,(Y1-Y0)/2,(Z1-Z0)/2)),False,False);c.set_relative_scale3d(V((DT/100,(Y1-Y0)/100,(Z1-Z0)/100)));c.set_visibility(False)
 elif c.get_name()=='Handle':c.set_visibility(False)
hinge=next(c for c in d.get_components_by_class(U.SceneComponent) if c.get_name()=='Hinge')
fm=U.load_asset(mpath('Refrigerator01'));fb=fm.get_bounding_box();sx=DT/(fb.max.x-fb.min.x)
skin=obj('S10_Fridge_DoorSkin',fm,(XF,f.get_actor_location().y,Z0),U.Rotator(yaw=180),(sx,1,1),False,None,'Stage10/Fridge',True,True)
# with yaw 180 the mesh local x in [min,0]*sx maps to world [loc.x, loc.x-min*sx]: put its back face on the carcass front plane
skin.set_actor_location(V((XF,f.get_actor_location().y,Z0)),False,False)
dl=box('S10_Fridge_DoorLiner',(XF-1.5,XF,Y0+2.5,Y1-2.5,Z0+4,Z1-4),liner,False,'Stage10/Fridge',True,True)
rk=[]
for i,zr in enumerate((Z0+30,Z0+72)):
 rk.append(box('S10_Fridge_DoorRack%d'%i,(XF-8,XF-1.5,Y0+4,Y1-4,zr,zr+1),liner,False,'Stage10/Fridge',True,True))
 rk.append(box('S10_Fridge_DoorRackLip%d'%i,(XF-8,XF-7.4,Y0+4,Y1-4,zr,zr+7),liner,False,'Stage10/Fridge',True,True))
door_items=[('Bottle1',SN+'Plane_008',XF-4.8,ym-18,Z0+31,(4.5,9,25,0)),('Bottle2',SN+'Plane',XF-4.8,ym-6,Z0+31,(4.5,11,24,0)),('Vinegar',mpath('Vinegar01'),XF-4.8,ym+8,Z0+31,(5,6,24,1)),
 ('Soda',SO[0] if SO else None,XF-4.8,ym+20,Z0+31,(4.5,9,13,0)),('Snack7',SN+'Plane_010',XF-4.8,ym-12,Z0+73,(4.5,16,8,0)),('Snack8',SN+'Plane_011',XF-4.8,ym+10,Z0+73,(4.5,16,10,0))]
dit=[]
for n,mp,x,y,z,md in door_items:
 if not mp:continue
 a,rec=place_fit('S10_Fridge_'+n,mp,(x,y),z+.05,md);dit.append(a);rec['door']=True;R['fridge']['items'].append(rec)
for a in [skin,dl]+rk+dit:
 a.attach_to_component(hinge,'',U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,False)
R['fridge']['door']={'hinge':[round(hx,1),round(Y1,1),round(Z0,1)],'open_angle':100,'skin_scale_x':round(sx,4),'attached':len([skin,dl]+rk+dit)}
# ===================== yard small props (L_Courtyard), grounded with downward traces, skipped if overlapping blockers
L.set_current_level_by_name('L_Courtyard')
gas=M.color_mi('MI_S10_GasPipeYellow',(0.62,0.47,0.06),0.55,metal=0.3,wet=0.6);grey=M.color_mi('MI_S10_UtilityGrey',(0.30,0.31,0.30),0.6,metal=0.4,wet=0.6)
conc=M.color_mi('MI_S10_ConcretePad',(0.33,0.33,0.31),0.9,wet=0.8);hatch=M.color_mi('MI_S10_HatchIron',(0.06,0.06,0.055),0.6,metal=0.7,wet=1.0)
def ground(x,y):
 h=trace((x,y,400),(x,y,-200));return (h[1].z,h[0].get_actor_label()) if h else (0.0,None)
BAD=('Ped_','Bench','Fence','Car','Sandbox','PG_','Tree','Lamp','Seat','Block_','S9_Block','Kiosk','Garage')
def free(c,ext,ign=[]):
 hits=U.SystemLibrary.box_overlap_actors(W,V(c),V(ext),[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2],None,ign) or []
 return [h.get_actor_label() for h in hits if h.get_actor_label().startswith(BAD)]
def yprop(n,mesh,x,y,yaw=0,s=1.0,col=True,check=True):
 m=U.load_asset(S._IDX[mesh]) if not isinstance(mesh,U.StaticMesh) else mesh
 z,gl=ground(x,y);b=m.get_bounding_box();ext=((b.max.x-b.min.x)*s/2,(b.max.y-b.min.y)*s/2,(b.max.z-b.min.z)*s/2)
 bl=free((x,y,z+ext[2]+3),(max(ext[0],ext[1]),max(ext[0],ext[1]),max(ext[2]-3,1))) if check else []
 if bl:R['skipped'].append([n,bl]);return None
 a=obj(n,m,(x,y,z-b.min.z*s),U.Rotator(yaw=yaw),(s,s,s),col,None,'Yard/Stage10')
 o,e=a.get_actor_bounds(False);R['yard'].append({'n':n,'mesh':m.get_name(),'ground':gl,'gz':round(z,1),'b':[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z-e.z,1),round(o.z+e.z,1)]});return a
# container site by the east block, away from walker lane x=3550 and the route end
gz,gl=ground(3790,-3830);box('S10_Yard_BinPad',(3690,3878,-4000,-3660,gz-2,gz+4),conc,True,'Yard/Stage10');R['yard'].append({'n':'S10_Yard_BinPad','ground':gl,'gz':round(gz,1)})
for i,yy in enumerate((-3755,-3905)):yprop('S10_Yard_Dumpster%d'%i,'SM_Dumpster',3800,yy,90,1.0,True,False)
for i,(xx,yy,mm,yw) in enumerate(((3725,-3690,'SM_Trashbag01',20),(3740,-3985,'SM_Trashbag02',-35),(3712,-3830,'SM_Trashbag01',110))):yprop('S10_Yard_Bag%d'%i,mm,xx,yy,yw,1.0,False,False)
yprop('S10_Yard_Canister','SM_Canistre',3855,-3672,15,1.0,True,False)
# trash bag by the bench bins
for i,(xx,yy) in enumerate(((1120,-4292),(3270,-4292))):yprop('S10_Yard_BenchBag%d'%i,'SM_Trashbag02',xx,yy,40*i,0.8,False)
# yellow low-pressure gas pipe along block A facade with wall brackets and two risers into the ground (iconic Soviet facade detail)
GY=-4489.0;GZ=305.0;xs=-2380.0;xe=3820.0
rot=U.Rotator(pitch=0,yaw=0,roll=0)
obj('S10_Yard_GasPipe',CYL,((xs+xe)/2,GY,GZ),U.Rotator(roll=0,pitch=90,yaw=0),(6/100,6/100,(xe-xs)/100),False,gas,'Yard/Stage10/GasPipe')
nb=0
x=xs+40
while x<xe:
 box('S10_Yard_GasBracket_%d'%nb,(x-1.5,x+1.5,-4500,GY,GZ-1.5,GZ+1.5),gas,False,'Yard/Stage10/GasPipe');nb+=1;x+=300
for i,xr in enumerate((-1000.0,2000.0)):
 obj('S10_Yard_GasRiser%d'%i,CYL,(xr,GY,GZ/2),None,(6/100,6/100,GZ/100),False,gas,'Yard/Stage10/GasPipe')
 box('S10_Yard_GasValve%d'%i,(xr-5,xr+5,GY-5,GY+5,95,110),gas,False,'Yard/Stage10/GasPipe')
 box('S10_Yard_GasElbow%d'%i,(xr-4,xr+4,GY-4,GY+4,GZ-4,GZ+4),gas,False,'Yard/Stage10/GasPipe')
R['yard'].append({'n':'S10_Yard_GasPipe','x':[xs,xe],'y':GY,'z':GZ,'brackets':nb})
# electrical distribution cabinet next to the entrance (on the wall, off the entrance pad x 400..640)
box('S10_Yard_ElCabinet',(700,760,-4500,-4478,110,185),grey,True,'Yard/Stage10');box('S10_Yard_ElCabinet_Lock',(752,755,-4478,-4476.5,145,152),hatch,False,'Yard/Stage10')
box('S10_Yard_ElCabinet_Conduit',(728,732,-4500,-4496,185,300),grey,False,'Yard/Stage10')
# cast-iron hatches flush with the asphalt
for i,(xx,yy) in enumerate(((1800,-3700),(-700,-3600),(2500,-950))):
 gz,gl=ground(xx,yy);obj('S10_Yard_Hatch%d'%i,CYL,(xx,yy,gz+.6),None,(.68,.68,.012),False,hatch,'Yard/Stage10');R['yard'].append({'n':'S10_Yard_Hatch%d'%i,'ground':gl,'gz':round(gz,1)})
# bicycle leaning at block A wall left of the entrance pad
yprop('S10_Yard_Bicycle','SM_Bicycle01',300,-4472,0,1.0,True)
json.dump(R,open(os.path.join(OUT,'stage10B.json'),'w'),indent=1,ensure_ascii=False,default=str)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.log('DVOR_S10B_SAVED '+json.dumps({'spawned':R['spawned'],'hidden':R['hidden'],'items':len(R['fridge']['items']),'yard':len(R['yard']),'skipped':R['skipped']},ensure_ascii=False))
U.SystemLibrary.quit_editor()
