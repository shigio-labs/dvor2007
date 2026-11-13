"""Apply after s25_layout and s25_dress. Reversible archive; stable owned names."""
import unreal,json
EA=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).set_current_level_by_name('L_Courtyard')
aa={a.get_actor_label():a for a in EAS.get_all_level_actors()}
V=unreal.Vector;R=unreal.Rotator
def owned(n):
 a=aa.get(n)
 if not a:a=EAS.spawn_actor_from_class(unreal.StaticMeshActor,V());a.set_actor_label(n);aa[n]=a
 a.modify();a.set_folder_path('Stage25');a.tags=[unreal.Name('S25Owned'),unreal.Name('NoKnock')]
 return a
def mesh(n,p,sz,material,plane=False,rotation=None):
 a=owned(n);c=a.static_mesh_component;c.modify();c.set_static_mesh(EA.load_asset('/Engine/BasicShapes/'+('Plane' if plane else 'Cube')))
 a.set_actor_location(V(*p),False,True);a.set_actor_rotation(rotation or R(),False);a.set_actor_scale3d(V(*(s/100 for s in sz)))
 c.set_material(0,material if not isinstance(material,str) else EA.load_asset(material));c.set_collision_profile_name('NoCollision');c.set_cast_shadow(False)
 return a
def archive(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_is_temporarily_hidden_in_editor(True);a.set_actor_enable_collision(False);a.set_folder_path('Archive/S25')
for n in ['S25_ShopName','S25_ShopMotto','S25_Pharmacy','S25_PharmacyHours','Shop_DoorFrame0','Shop_DoorFrame1','Shop_VitrineFrame']:
 archive(aa[n])
# These planes reuse the verified readable rotation of the original project signs.
rotation=aa['Sign_Shesterochka'].get_actor_rotation()
for tex,n,p,size in [
 ('T_Siksenovochka','S25_ShopSignFace',(-4893,-2420,430),(1280,205,100)),
 ('T_Pharmacy','S25_PharmacySignFace',(-4917,-3900,334),(980,80,100)),
 ('T_PharmacyHours','S25_PharmacyHoursFace',(-4947,-4050,170),(55,30,100))]:
 task=unreal.AssetImportTask();task.filename='D:/dvor2007_work/auto/s25/signs/'+tex+'.png';task.destination_path='/Game/Dvor2007/Textures/S25';task.automated=True;task.replace_existing=True;task.save=True
 unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);t=EA.load_asset('/Game/Dvor2007/Textures/S25/'+tex);assert t
 path='/Game/Dvor2007/Materials/S25/MI_'+tex
 m=EA.load_asset(path) if EA.does_asset_exist(path) else EA.duplicate_asset('/Game/Dvor2007/Materials/Instances/MI_Sign_Sign_Shesterochka',path)
 MEL.set_material_instance_texture_parameter_value(m,'BaseTex',t);MEL.set_material_instance_scalar_parameter_value(m,'SelfIllum',.12)
 MEL.set_material_instance_scalar_parameter_value(m,'WetResponse',.1);MEL.set_material_instance_scalar_parameter_value(m,'RoughMin',.65);MEL.set_material_instance_scalar_parameter_value(m,'RoughMax',.75)
 EA.save_loaded_asset(m,False);mesh(n,p,size,m,True,rotation)
# Replace filled 'frames' with actual perimeter bars and glazing. Keep the original actors archived.
frame='/Game/Dvor2007/Materials/Instances/MI_Col_ShopDoorFrame'
for k,y in enumerate([-2740,-2560]):
 for dy in [-86,86]:mesh('S25_ShopDoorV%d_%d'%(k,dy),(-4929,y+dy,120),(10,6,240),frame)
 for z in [7,43,237]:mesh('S25_ShopDoorH%d_%d'%(k,z),(-4929,y,z),(10,175,6),frame)
 mesh('S25_ShopDoorHandle%d'%k,(-4921,y+(65 if k==0 else -65),112),(8,4,38),frame)
for dy in [-237,0,237]:mesh('S25_ShopWindowV%d'%dy,(-4930,-2100+dy,195),(9,6,210),frame)
for z in [93,297]:mesh('S25_ShopWindowH%d'%z,(-4930,-2100,z),(9,480,6),frame)
for n,x in [('Shop_DoorInterior',-4937),('Shop_VitrineInterior',-4938)]:
 a=aa[n];a.modify();p=a.get_actor_location();p.x=x;a.set_actor_location(p,False,True)
 c=a.static_mesh_component;c.modify();c.set_collision_profile_name('NoCollision')
# Candela values used as if they were lumens caused white clipping over the entire facade.
for n,intensity,radius in [('LGT_Shop_Entrance',420,650),('LGT_Shop_Interior',330,850)]:
 a=aa[n];a.modify();c=a.get_component_by_class(unreal.LightComponent);c.modify();c.set_intensity_units(unreal.LightUnits.LUMENS);c.set_intensity(intensity);c.set_temperature(3200);c.set_use_temperature(True);c.set_editor_property('volumetric_scattering_intensity',.15);c.set_attenuation_radius(radius)
# A Surface material cannot be drawn as a deferred decal. Use its intended masked plane.
for i in range(16):
 a=aa['S25_RetailWet%d'%i];p=a.get_actor_location();ds=a.decal.decal_size;yaw=a.get_actor_rotation().yaw
 archive(a)
 mesh('S25_RetailPuddle%d'%i,(p.x,p.y,4.35),(ds.y*2,ds.z*2,100),'/Game/Dvor2007/Materials/Instances/MI_Puddle_'+str(i%8),True,R(yaw=yaw))
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('POLISH APPLIED: Cyrillic signs, framed glazing, photometric light fix, 16 masked puddles')
# Shelter now sits on the opposite side of the old road: its opening must face the new lane.
a=aa['BusShelter'];a.modify();a.set_actor_rotation(R(yaw=0),False)
for n,p in [('BusStop_SignPole',(-4560,-1530,160)),('BusStop_Sign',(-4555,-1530,270)),('BusStop_Sign_Back',(-4557,-1530,270)),('BusStop_Raspisanie',(-4555,-1530,175)),('BusStop_Raspisanie_Back',(-4557,-1530,175)),('BusStop_Pamyatka',(-4896,-1150,209))]:
 a=aa[n];a.modify();a.set_actor_location(V(*p),False,True)
 if n!='BusStop_SignPole':a.set_actor_rotation(rotation,False)
a=aa['ERRAND_EntranceC1'];a.modify();a.set_actor_location(V(1748,-353,10),False,True)
# Dirty planting strips separate the shorter road from the old broad asphalt area.
soil='/Game/Dvor2007/Materials/S11/MI_S11_Soil'
for i,(x,y,w,h) in enumerate([(-3290,-1410,420,1460),(-3280,-2720,440,1020),(-3270,-3500,440,380),(-5520,-4700,1200,360)]):
 mesh('S25_SoilBed%d'%i,(x,y,3),(w,h,5),soil)
# Small paper packaging faces make the pharmacy display read as everyday stock.
packmats=[]
for i in range(4):
 tex='T_PharmaPack%d'%i;t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s25/signs/'+tex+'.png';t.destination_path='/Game/Dvor2007/Textures/S25';t.automated=True;t.replace_existing=True;t.save=True
 unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);texture=EA.load_asset('/Game/Dvor2007/Textures/S25/'+tex)
 path='/Game/Dvor2007/Materials/S25/MI_'+tex
 m=EA.load_asset(path) if EA.does_asset_exist(path) else EA.duplicate_asset('/Game/Dvor2007/Materials/Instances/MI_Sign_Sign_Shesterochka',path)
 MEL.set_material_instance_texture_parameter_value(m,'BaseTex',texture);MEL.set_material_instance_scalar_parameter_value(m,'SelfIllum',.05);MEL.set_material_instance_scalar_parameter_value(m,'RoughMin',.8);MEL.set_material_instance_scalar_parameter_value(m,'RoughMax',.8)
 EA.save_loaded_asset(m,False);packmats.append(m)
for n,a in list(aa.items()):
 if n.startswith('S25_PharmacyPack'):
  p=a.get_actor_location();_,e=a.get_actor_bounds(False);idx=sum(ord(c) for c in n)%4
  mesh('S25_PackLabel'+n.removeprefix('S25_PharmacyPack'),(p.x+3.2,p.y,p.z),(e.y*2,e.z*2,100),packmats[idx],True,rotation)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
