# Stage13 world: lit/flickering windows + silhouettes + smokers on all PSW facades, apartment 2007 props, desk lamp.
import unreal as U, json, os, re, math, random, collections
OUT=os.environ['DVOR_OUT']; R={'warn':[],'cats':collections.Counter(),'sil':collections.Counter()}
def W(s): R['warn'].append(s); U.log('DVOR_S13W WARN '+s)
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem); LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
EAL=U.EditorAssetLibrary; AR=U.AssetRegistryHelpers.get_asset_registry()
from dvor import materials as M
PIDX={str(d.asset_name):str(d.package_name) for root in ['/Game/PostSovietWorld','/Game/SovietKitchen','/Game/SovietFlat','/Game/SovietMisc'] for d in AR.get_assets_by_path(root,True)}
def PM(n): return U.load_asset(PIDX[n])
def L(p): return U.load_asset(p)
def V(*p): return U.Vector(*p)
CUBE=L('/Engine/BasicShapes/Cube.Cube'); PLANE=L('/Engine/BasicShapes/Plane.Plane'); SPH=L('/Engine/BasicShapes/Sphere.Sphere'); CYL=L('/Engine/BasicShapes/Cylinder.Cylinder')
MD='/Game/Dvor2007/Materials/S13/'
GL={k:L(MD+'MI_S13_Win_'+k) for k in ['warm','warmc','tulle','tv','fluor','dim','red','ember','tvscreen']}
SIL={k:L(MD+'MI_S13_Sil_'+k) for k in ['Armchair','Babushka','Cat','Couple','Eared','Man','Profile','Smoker','WomanBun']}
TAG=U.Name('DVOR_STAGE13')
acts=list(E.get_all_level_actors()); by={a.get_actor_label():a for a in acts}
LES.set_current_level_by_name('L_Courtyard')
acts=list(E.get_all_level_actors()); by={}
for a in acts:
    if a.get_level() and 'L_Flat' in a.get_level().get_outermost().get_name(): by[a.get_actor_label()]=a
# ---------------- 2. apartment (L_Flat)
LES.set_current_level_by_name('L_Flat')
fl=by['DeskLamp'].get_level().get_outermost(); R['flat_pkg']=fl.get_name()
def box(label,b,mat,col=False,folder='Stage13/Flat',shadow=True):
    a=E.spawn_actor_from_object(CUBE,V((b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2)); a.set_actor_label(label); a.set_folder_path(folder); a.tags=[TAG]
    a.set_actor_scale3d(V((b[1]-b[0])/100,(b[3]-b[2])/100,(b[5]-b[4])/100)); c=a.static_mesh_component; c.set_material(0,mat)
    c.set_collision_profile_name('BlockAll' if col else 'NoCollision'); c.set_cast_shadow(shadow); return a
def mesh_at(label,mesh,loc,yaw=0,scale=1.0,mat=None,folder='Stage13/Flat',bottom=None,shadow=True):
    a=E.spawn_actor_from_object(mesh,V(*loc)); a.set_actor_label(label); a.set_folder_path(folder); a.tags=[TAG]
    a.set_actor_rotation(U.Rotator(roll=0,pitch=0,yaw=yaw),False); a.set_actor_scale3d(V(scale,scale,scale)); c=a.static_mesh_component
    if mat:
        for i in range(c.get_num_materials()): c.set_material(i,mat)
    c.set_collision_profile_name('NoCollision'); c.set_cast_shadow(shadow)
    if bottom is not None:
        o,e=a.get_actor_bounds(False); a.set_actor_location(V(loc[0]+(loc[0]-o.x),loc[1]+(loc[1]-o.y),loc[2]+(bottom-(o.z-e.z))),False,False)
    return a
def bnd(a):
    o,e=a.get_actor_bounds(False); return [round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)]
MI=lambda n: L('/Game/Dvor2007/Materials/Instances/MI_'+n)
LAQ=MI('Col_S13_Lacquer'); LAQD=MI('Col_S13_LacquerDark'); BRASS=MI('Col_S13_Brass'); MIRR=MI('Col_S13_Mirror'); CRY=MI('S13_Crystal')
# linoleum
R['floors']={}
for a in acts:
    l=a.get_actor_label()
    if a.get_level() is None or a.get_level().get_outermost().get_name()!=fl.get_name() or 'Floor' not in l or not isinstance(a,U.StaticMeshActor): continue
    b=bnd(a)
    if not (660<b[5]<690): continue
    R['floors'][l]=b
    if l=='Floor' or l=='Room_Floor': a.modify(); a.static_mesh_component.modify(); a.static_mesh_component.set_material(0,MI('S13_Linoleum'))
    elif re.search(r'^(K8_|K_|Kitchen|S9_Kitchen|F8_Kitchen)',l) and 'Tile' not in l: a.modify(); a.static_mesh_component.modify(); a.static_mesh_component.set_material(0,MI('S13_LinoleumK')); R.setdefault('lino_k',[]).append(l)
# wall carpet over the bed (west wall face x=410)
box('S13_Room_WallCarpet',[410.3,411.5,-4905,-4730,748,888],MI('S13_CarpetWall'))
# stenka replacing the bookshelf (x 411..467, y -4706..-4566)
bs=by['Bookshelf']; bs.modify(); bs.set_actor_hidden_in_game(True); bs.set_is_temporarily_hidden_in_editor(False)
for c in bs.get_components_by_class(U.PrimitiveComponent): c.modify(); c.set_collision_profile_name('NoCollision'); c.set_visibility(False)
X0,X1,Y0,Y1,Z0,Z1=411,467,-4706,-4566,680,924
box('S13_Stenka_Back',[X0,X0+2,Y0,Y1,Z0,Z1],LAQD,True)
box('S13_Stenka_SideL',[X0,X1,Y0,Y0+2,Z0,Z1],LAQ,True); box('S13_Stenka_SideR',[X0,X1,Y1-2,Y1,Z0,Z1],LAQ,True)
box('S13_Stenka_Top',[X0,X1+1,Y0,Y1,Z1-2,Z1],LAQ); box('S13_Stenka_Plinth',[X0+2,X1-2,Y0+2,Y1-2,Z0,Z0+8],LAQD)
for nm,z in (('ShelfA',774),('ShelfB',806),('ShelfD',878)): box('S13_Stenka_'+nm,[X0+2,X1-1,Y0+2,Y1-2,z,z+2],LAQ)
box('S13_Stenka_ShelfC_Glass',[X0+2,X1-2,Y0+2,Y1-2,840,840.8],CRY,shadow=False)
box('S13_Stenka_Mirror',[X0+2,X0+2.4,Y0+2,Y1-2,808,878],MIRR)
ym=(Y0+Y1)/2
for nm,(ya,yb) in (('L',(Y0+2,ym-0.3)),('R',(ym+0.3,Y1-2))):
    box('S13_Stenka_DoorLow'+nm,[X1-2,X1,ya,yb,Z0+9,773],LAQ)
    box('S13_Stenka_DoorTop'+nm,[X1-2,X1,ya,yb,880,Z1-2.5],LAQ)
    box('S13_Stenka_Glass'+nm,[X1-0.8,X1,ya,yb,776,877.5],CRY,shadow=False)
    for zk in (740,900):
        k=E.spawn_actor_from_object(SPH,V(X1+1,(yb-2.5) if nm=='L' else (ya+2.5),zk)); k.set_actor_label('S13_Stenka_Knob%s%d'%(nm,zk)); k.set_folder_path('Stage13/Flat'); k.tags=[TAG]
        k.set_actor_scale3d(V(0.018,0.018,0.018)); k.static_mesh_component.set_material(0,BRASS); k.static_mesh_component.set_collision_profile_name('NoCollision')
# crystal: vases + glasses + bowls
vase=PM('SM_Vase01'); bowl=PM('Bowl01'); plate=PM('Plate02')
cr=[]
cr.append(mesh_at('S13_Crystal_VaseL',vase,(438,-4690,0),0,1.0,CRY,bottom=808))
cr.append(mesh_at('S13_Crystal_VaseR',vase,(438,-4585,0),0,0.8,CRY,bottom=808))
for i in range(7):
    g=E.spawn_actor_from_object(CYL,V(440,-4695+i*20,841+5)); g.set_actor_label('S13_Crystal_Glass%d'%i); g.set_folder_path('Stage13/Flat'); g.tags=[TAG]
    g.set_actor_scale3d(V(0.05,0.05,0.10)); g.static_mesh_component.set_material(0,CRY); g.static_mesh_component.set_collision_profile_name('NoCollision'); g.static_mesh_component.set_cast_shadow(False)
cr.append(mesh_at('S13_Crystal_Bowl',bowl,(440,-4600,0),0,1.0,CRY,bottom=776))
for i,y in enumerate((-4694,-4588)):
    pl=mesh_at('S13_Stenka_Plate%d'%i,plate,(420,y,0),0,1.0,None,bottom=776)
    pl.set_actor_rotation(U.Rotator(roll=0,pitch=70,yaw=0),False)
R['crystal_bounds']=[bnd(a) for a in cr]
# suitcase on the stenka top
sc=by.get('F8_Room_Suitcase')
if sc:
    b=bnd(sc); sc.modify(); l0=sc.get_actor_location(); sc.set_actor_location(V(l0.x,l0.y,l0.z+(Z1+0.2-b[4])),False,False); R['suitcase']=bnd(sc)
# lace napkin on the TV
tvb=bnd(by['TV_OnDresser']); lace=PM('SM_TV_Lace')
la=mesh_at('S13_TV_Lace',lace,((tvb[0]+tvb[1])/2,(tvb[2]+tvb[3])/2,0),0,1.0,None,bottom=tvb[5]+0.1)
lb=bnd(la); f=min(1.0,0.8*min(tvb[1]-tvb[0],tvb[3]-tvb[2])/max(1,max(lb[1]-lb[0],lb[3]-lb[2])))
if f<0.98:
    la.set_actor_scale3d(V(f,f,f)); o,e=la.get_actor_bounds(False); la.set_actor_location(V((tvb[0]+tvb[1])/2+(la.get_actor_location().x-o.x),(tvb[2]+tvb[3])/2+(la.get_actor_location().y-o.y),la.get_actor_location().z+(tvb[5]+0.1-(o.z-e.z))),False,False)
R['tv']=tvb; R['lace']=bnd(la)
# chandelier instead of the modern ceiling lamp (light actors unchanged)
cl0=by['CeilingLamp']; cb=bnd(cl0)
ch=mesh_at('S13_Room_Chandelier',PM('Chandelier01'),(600,-4710,0),0,1.0,None,shadow=False)
chb=bnd(ch); sz=max(chb[1]-chb[0],chb[3]-chb[2]); f=min(1.0,62.0/max(1,sz)) if sz>70 else 1.0
ch.set_actor_scale3d(V(f,f,f)); o,e=ch.get_actor_bounds(False); ch.set_actor_location(V(600+(ch.get_actor_location().x-o.x),-4710+(ch.get_actor_location().y-o.y),ch.get_actor_location().z+(944.5-(o.z+e.z))),False,False)
try:
    ad=mesh_at('S13_Room_Chandelier_add',PM('Chandelier01_add01'),(0,0,0),0,1.0,None,shadow=False); ad.set_actor_transform(ch.get_actor_transform(),False,False)
except Exception as ex: W('chandelier add %s'%ex)
R['chandelier']=bnd(ch); R['ceilinglamp_old']=cb
cl0.modify(); cl0.set_actor_hidden_in_game(True)
for c in cl0.get_components_by_class(U.PrimitiveComponent): c.modify(); c.set_visibility(False)
# corridor phone on a wall shelf (south wall, hall side face y=-5100)
box('S13_Hall_PhoneShelf',[682,718,-5100,-5080,818,820],MI('Col_S13_ShelfWood'))
box('S13_Hall_PhoneShelfBr',[698,702,-5100,-5086,806,818],MI('Col_S13_ShelfWood'))
box('S13_Hall_Phone_Body',[690,710,-5098,-5083,820,827],MI('Col_S13_PhoneRed'))
box('S13_Hall_Phone_Top',[692,708,-5096,-5085,827,829],MI('Col_S13_PhoneRed'))
dial=E.spawn_actor_from_object(CYL,V(700,-5083.2,824)); dial.set_actor_label('S13_Hall_Phone_Dial'); dial.set_folder_path('Stage13/Flat'); dial.tags=[TAG]
dial.set_actor_rotation(U.Rotator(roll=90,pitch=0,yaw=0),False); dial.set_actor_scale3d(V(0.07,0.07,0.006)); dial.static_mesh_component.set_material(0,MI('Col_S13_PhoneBlack')); dial.static_mesh_component.set_collision_profile_name('NoCollision')
box('S13_Hall_Phone_Handset',[688,712,-5094,-5087,829,832],MI('Col_S13_PhoneRed'))
for x in (688.5,711.5): box('S13_Hall_Phone_Cup%d'%int(x),[x-3,x+3,-5095,-5086,829,834],MI('Col_S13_PhoneRed'))
for i in range(9): box('S13_Hall_Phone_Cord%d'%i,[709.5+math.sin(i*1.4)*0.6,710.5+math.sin(i*1.4)*0.6,-5090,-5089,818-i*3.2,820.5-i*3.2],MI('Col_S13_PhoneBlack'))
box('S13_Hall_Phone_Notebook',[683,689,-5096,-5086,820,821.2],MI('Col_S13_Notebook'))
# kitchen radio-point on the sill
try:
    rad=mesh_at('S13_Kitchen_Radio',PM('Radio01'),(1003,-4518,0),180,1.0,None,bottom=765.5); R['radio']=bnd(rad)
except Exception as ex: W('radio %s'%ex)
# kitchen radiator if missing
has=[a.get_actor_label() for a in acts if a.get_level() is not None and 'Radiator' in a.get_actor_label() and a.get_actor_location().x>820]
R['kitchen_radiators']=has
if not has:
    rr=by['F8_RoomRadiator']; t=rr.get_actor_transform()
    k=E.spawn_actor_from_object(rr.static_mesh_component.static_mesh,V(1000,t.translation.y,t.translation.z)); k.set_actor_label('S13_Kitchen_Radiator'); k.set_folder_path('Stage13/Flat'); k.tags=[TAG]
    k.set_actor_rotation(t.rotation.rotator(),False); k.set_actor_scale3d(t.scale3d); k.static_mesh_component.set_collision_profile_name('NoCollision'); R['kitchen_radiator_new']=bnd(k)
# ---------------- 3. desk lamp: light from the shade
sp_=by['LGT_DeskLamp_Spot']; bo=by['LGT_DeskLamp_Bounce']
src=V(763.5,-4529.0,821.0); tgt=V(712.0,-4542.0,756.0); d=tgt-src
rot=U.MathLibrary.make_rot_from_x(d)
sp_.modify(); sc_=sp_.get_component_by_class(U.SpotLightComponent); sc_.modify()
sp_.set_actor_location(src,False,False); sp_.set_actor_rotation(rot,False)
sc_.set_editor_property('inner_cone_angle',18.0); sc_.set_editor_property('outer_cone_angle',48.0); sc_.set_editor_property('attenuation_radius',350.0)
sc_.set_editor_property('source_radius',1.2); sc_.set_editor_property('soft_source_radius',0.0); sc_.set_intensity(900.0); sc_.set_editor_property('cast_shadows',True)
bo.modify(); bc_=bo.get_component_by_class(U.PointLightComponent); bc_.modify()
bo.set_actor_location(V(763.0,-4529.0,817.0),False,False); bc_.set_intensity(25.0); bc_.set_editor_property('attenuation_radius',250.0); bc_.set_editor_property('cast_shadows',False); bc_.set_editor_property('source_radius',6.0)
R['lamp']={'spot':[str(sp_.get_actor_location()),str(sp_.get_actor_rotation())],'bounce':str(bo.get_actor_location())}
R['saved']=U.EditorLoadingAndSavingUtils.save_packages([fl],False)
R['cats']=dict(R['cats']); R['sil']=dict(R['sil'])
json.dump(R,open(os.path.join(OUT,'s13_flat.json'),'w'),indent=1,default=str)
U.log('DVOR_S13W DONE saved=%s'%R['saved'])
U.SystemLibrary.quit_editor()


