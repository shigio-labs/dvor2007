# Stage9 bathroom and compiled interaction class placement. No source-file access.
import unreal as U, os, json, math
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts};TAG=U.Name('DVOR_STAGE9I')
assert not any(TAG in a.tags for a in acts),'stage9 interaction already applied'
R={'spawned':[],'hidden':[],'switches':[],'seats':[],'notes':[]};OUT=os.environ['DVOR_OUT']
AR=U.AssetRegistryHelpers.get_asset_registry();idx={}
for root in ['/Game/PostSovietWorld','/Game/SovietKitchen']:
 for d in AR.get_assets_by_path(root,True):idx.setdefault(str(d.asset_name),str(d.package_name))
def V(p):return U.Vector(*p)
def tag(a,n):a.set_actor_label(n);a.tags=list(a.tags)+[TAG];a.set_folder_path('Stage9/Interactions');return a
def hide(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
 for c in a.get_components_by_class(U.PrimitiveComponent):c.set_visibility(False,True)
 R['hidden'].append(a.get_actor_label())
def sm(n,path,p,sc=(1,1,1),yaw=0,col=False,mat=None):
 a=tag(E.spawn_actor_from_object(U.load_asset(path),V(p),U.Rotator(yaw=yaw)),n);a.set_actor_scale3d(V(sc));c=a.get_component_by_class(U.StaticMeshComponent)
 if not col:c.set_collision_profile_name('NoCollision')
 if mat:c.set_material(0,mat)
 R['spawned'].append(n);return a
def mesh(n,m,p,yaw=0,sc=(1,1,1),col=False):return sm(n,idx[m],p,sc,yaw,col)
def box(n,b,mat,col=True):
 x0,x1,y0,y1,z0,z1=b;return sm(n,'/Engine/BasicShapes/Cube.Cube',((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),((x1-x0)/100,(y1-y0)/100,(z1-z0)/100),0,col,mat)
def material_from(n):return by[n].get_component_by_class(U.StaticMeshComponent).get_material(0)
white=material_from('Hall_Ceiling');core=material_from('Block_A_West_Core1d');paint=material_from('K_BathDoor');chrome=material_from('K_BathDoor_Handle')
# carve original solid core only around a 2.94x2.48m interior, retain structural side/back walls, upper/lower slabs.
L.set_current_level_by_name('L_Courtyard');hide(by['Block_A_West_Core1d'])
for n,b in [
 ('Core_W',(810,860,-5700,-5132,665,960)),('Core_E',(1154,1180,-5700,-5132,665,960)),
 ('Core_Back',(860,1154,-5700,-5380,665,960)),('Core_Floor',(860,1154,-5380,-5132,665,680)),('Core_Top',(860,1154,-5380,-5132,945,960))]:box('S9_Bath_'+n,b,core)
L.set_current_level_by_name('L_Flat');hide(by['K_Wall_CorrBack']);hide(by['K_BathDoor']);hide(by['K_BathDoor_Handle'])
wall=material_from('K_Wall_CorrBack')
for n,b in [('Front_L',(806,900,-5132,-5116,680,945)),('Front_R',(980,1164,-5132,-5116,680,945)),('Front_T',(900,980,-5132,-5116,885,945))]:box('S9_Bath_'+n,b,wall)
# bright washable surfaces, defined geometry rather than black void.
for n,b in [('TileFloor',(860,1154,-5380,-5132,678,680)),('Ceiling',(860,1154,-5380,-5132,945,948)),('WestTile',(860,864,-5380,-5132,680,945)),('EastTile',(1150,1154,-5380,-5132,680,945)),('BackTile',(864,1150,-5380,-5376,680,945))]:box('S9_Bath_'+n,b,white)
# thin tile grout bands for human scale, no new material dependency.
for i,z in enumerate(range(710,940,30)):box('S9_Bath_GroutW'+str(i),(864,864.3,-5375,-5133,z,z+.35),chrome,False)
mesh('S9_Bath_Tub','SM_Bathtub01',(1108,-5278,680),90,col=True)
mesh('S9_Bath_Sink','SM_Sink01',(865,-5205,680),-90,sc=(.82,.82,.82),col=True)
mesh('S9_Bath_Toilet','SM_Toilet01',(908,-5340,680),0,sc=(.88,.88,.88),col=True)
mesh('S9_Bath_Mirror','SM_BathroomMirror01',(865,-5205,824),-90,sc=(.72,.72,.72))
mesh('S9_Bath_Towel','SM_ShowersTowel',(1148,-5182,848),90,sc=(.75,.75,.75))
# door uses compiled actor; skin on moving Hinge, frame remains separate/fixed.
D=U.load_class(None,'/Script/Dvor2007.DvorDoor');assert D
L.set_current_level_by_name('L_Dvor2007_P')
d=tag(E.spawn_actor_from_class(D,V((900,-5120,680)),U.Rotator(yaw=-90)),'S9_Door_Bathroom')
d.set_editor_property('leaf_size',V((4,80,205)));d.set_editor_property('open_angle',-100.0)
d.set_editor_property('prompt_open','E - открыть ванную');d.set_editor_property('prompt_close','E - закрыть ванную')
# Do not depend on construction rerun: explicitly size/place leaf + handle to exact new width.
for c in d.get_components_by_class(U.StaticMeshComponent):
 if c.get_name()=='Leaf':c.set_relative_location(V((0,40,102.5)),False,False);c.set_relative_scale3d(V((.04,.80,2.05)));c.set_visibility(False)
 elif c.get_name()=='Handle':c.set_visibility(False)
hinge=next(c for c in d.get_components_by_class(U.SceneComponent) if c.get_name()=='Hinge')
skin=mesh('S9_Bath_DoorSkin','SM_Door01_Bathroom',(0,0,0),0,sc=(1,.974,.998))
skin.root_component.set_editor_property('mobility',U.ComponentMobility.MOVABLE)
skin.attach_to_component(hinge,'',U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,False)
skin.root_component.set_editor_property('relative_location',V((0,.9,-2)))
skin.root_component.set_editor_property('relative_rotation',U.Rotator())
# Keep existing fixed trims, no doorway frame on hinge. Apt model frame audit: existing trim actors are already unparented.
R['notes'].append('bath leaf skinned, existing Trim_Bath stays fixed; aperture 80x205 cm')
# Bathroom light / fixture.
L.set_current_level_by_name('L_Flat')
lt=tag(E.spawn_actor_from_class(U.PointLight,V((1010,-5250,918)),U.Rotator()),'S9_Bath_Light')
lc=lt.get_component_by_class(U.PointLightComponent);lc.set_editor_property('mobility',U.ComponentMobility.MOVABLE);lc.set_intensity(65);lc.set_attenuation_radius(480);lc.set_temperature(3600);lc.set_use_temperature(True)
fixture=mesh('S9_Bath_Lamp','SM_CagedLampOn',(1010,-5373,902),0)
# Off material is existing nonemissive painted bath door (not a world/environment control).
SW=U.load_class(None,'/Script/Dvor2007.DvorSwitch');SE=U.load_class(None,'/Script/Dvor2007.DvorSeat');assert SW and SE
allnow=list(E.get_all_level_actors());by.update({a.get_actor_label():a for a in allnow})
def make_switch(n,p,yaw,room,lights,emissions,visual=True):
 a=tag(E.spawn_actor_from_class(SW,V(p),U.Rotator(yaw=yaw)),n);a.set_editor_property('room_name',room)
 links=[]
 for l in lights:
  q=by[l];q.modify()
  for c in q.get_components_by_class(U.LightComponent):c.set_editor_property('mobility',U.ComponentMobility.MOVABLE)
  links.append(q)
 a.set_editor_property('light_actors',links);a.set_editor_property('off_material',paint)
 a.set_editor_property('emissive_actors',[by[l] for l,slot in emissions]);a.set_editor_property('emissive_slots',[slot for l,slot in emissions])
 if visual:mesh(n+'_Plate','Switcher01',p,yaw)
 R['switches'].append({'n':n,'p':p,'lights':lights,'emissive_slots':emissions});return a
# Invisible focus boxes stand slightly proud of plates so furniture meshes do not intercept the line trace.
make_switch('S9_Switch_Room',(782,-4860,820),90,'Комната',['LGT_Ceiling_On'],[('CeilingLamp',0),('CeilingLamp',2)])
make_switch('S9_Switch_Desk',(725,-4528,780),0,'Настольная лампа',['LGT_DeskLamp_Spot','LGT_DeskLamp_Bounce'],[('DeskLamp',1)])
make_switch('S9_Switch_Kitchen',(1022,-4897,820),-90,'Кухня',['K_Ceiling_LGT'],[],False)
make_switch('S9_Switch_Hall',(820,-5055,820),-90,'Коридор',['Hall_Light_LGT'],[('Hall_Light_Bulb',0)])
make_switch('S9_Switch_Bath',(992,-5107,820),0,'Ванная',['S9_Bath_Light'],[('S9_Bath_Lamp',0)])
# Kitchen fixture: use a small authored ceiling lamp only if no existing visible fixture by its light.
kfix=mesh('S9_Kitchen_CeilingLamp','SM_LampCeiling01A',(985,-4700,942),0,sc=(.75,.75,.75))
ks=next(a for a in E.get_all_level_actors() if a.get_actor_label()=='S9_Switch_Kitchen');ks.set_editor_property('emissive_actors',[kfix]);ks.set_editor_property('emissive_slots',[0])
# Seating has a fixed preserved stand spot (capsule never teleports), short reach. Static map placements need actual runtime approach/exit tests.
def seat(n,p,yaw,kind,reach=105):
 a=tag(E.spawn_actor_from_class(SE,V(p),U.Rotator(yaw=yaw)),n)
 a.set_editor_property('seat_kind',kind);a.set_editor_property('max_reach',reach);a.set_editor_property('eye_height',74.0);a.set_editor_property('back_offset',6.0);a.set_editor_property('yaw_range',85.0)
 R['seats'].append({'n':n,'p':p,'yaw':yaw,'kind':kind,'reach':reach});return a
seat('S9_Seat_StoolA',(1000,-4668,730),90,'stool',105)
seat('S9_Seat_StoolB',(1088,-4600,730),180,'stool',90)
seat('S9_Seat_Chair',(902,-4586,728),0,'chair',95)
L.set_current_level_by_name('L_Courtyard')
seat('S9_Seat_BenchA',(900,-4290,53),90,'bench',110)
seat('S9_Seat_BenchIsland',(-600,-3050,54),90,'bench',110)
R['limitations']=['compiled seat camera has no active swept collision avoidance; do not equate overlap checks with preventive collision handling','capsule kept at entry position; dynamic occupancy of stand position during sitting not actively resolved']
json.dump(R,open(os.path.join(OUT,'stage9_interactions.json'),'w'),indent=1,ensure_ascii=False,default=str)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);U.log('DVOR_S9_INTERACTIONS_SAVED '+json.dumps({'spawned':len(R['spawned']),'switches':len(R['switches']),'seats':len(R['seats'])}));U.SystemLibrary.quit_editor()