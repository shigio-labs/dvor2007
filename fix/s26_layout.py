"""Seamless shop, all dimensions centimetres. Own actors updated in place; originals archived, never deleted."""
import unreal,json,math,random
EA=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
V=unreal.Vector;R=unreal.Rotator;root='/Game/Dvor2007/Shop26';rng=random.Random(2607)
aa={a.get_actor_label():a for a in EAS.get_all_level_actors()};created=[]
def archive(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_is_temporarily_hidden_in_editor(True);a.set_actor_enable_collision(False);a.set_folder_path('Archive/Stage26')
 for c in a.get_components_by_class(unreal.LightComponent):c.modify();c.set_visibility(False)
for a in list(aa.values()):
 n=a.get_actor_label()
 if a.get_outer().get_outer().get_name()=='L_ShopInterior' and not n.startswith('S26_') and (n.startswith(('Floor','Ceiling','Wall','Shelf','Gond','ShopGroc','ShopCig','Counter','CashRegister','Fridge','BreadRack','Fluo','LGT_Fluo','LGT_Fridge','Door_Closed','SO_QueueIn'))):archive(a)
 if n in ['Shop_Body','Shop_DoorInterior','Shop_VitrineInterior','Shop_DoorGlass0','Shop_DoorGlass1','Sign_Schedule','LGT_Shop_Interior'] or n.startswith(('S25_ShopDoorV','S25_ShopDoorH','S25_ShopDoorHandle')):archive(a)
LES.set_current_level_by_name('L_ShopInterior')
def actor(n,cls=unreal.StaticMeshActor):
 key='S26_'+n;a=aa.get(key)
 if not a:a=EAS.spawn_actor_from_class(cls,V());a.set_actor_label(key);aa[key]=a
 a.modify();a.set_folder_path('Shop/Stage26');a.tags=[unreal.Name('S26Owned'),unreal.Name('NoKnock')];a.set_actor_hidden_in_game(False);a.set_is_temporarily_hidden_in_editor(False);created.append(key);return a
cube_path='/Game/Dvor2007/Geometry/S25/SM_SolidCubeNanite'
def mesh(n,path,p,size=None,scale=1,mat=None,col=False,rot=None,ground=False):
 a=actor(n);c=a.static_mesh_component;c.modify();m=EA.load_asset(path);assert m,path;c.set_static_mesh(m);a.set_actor_rotation(rot or R(),False)
 bb=m.get_bounding_box();sz=bb.max-bb.min;s=V(*(size[i]/max(sz.to_tuple()[i],.001) for i in range(3))) if size else V(scale,scale,scale);a.set_actor_scale3d(s)
 pos=V(*p)
 if ground:
  cent=(bb.max+bb.min)*.5;off=V(cent.x*s.x,cent.y*s.y,bb.min.z*s.z);pos-=unreal.MathLibrary.rotate_angle_axis(off,(rot or R()).yaw,V(0,0,1))
 a.set_actor_location(pos,False,True);a.set_actor_enable_collision(col);c.set_collision_profile_name('BlockAll' if col else 'NoCollision');c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if col else unreal.CollisionEnabled.NO_COLLISION)
 if mat:c.set_material(0,EA.load_asset(mat) if isinstance(mat,str) else mat)
 return a
def cube(n,p,s,mat,col=True):return mesh(n,cube_path,p,size=s,mat=mat,col=col)
def const(n,col,rough=.75,metal=0,emit=0):
 path=root+'/Materials/'+n;m=EA.load_asset(path)
 if m:return m
 m=AT.create_asset(n,root+'/Materials',unreal.Material,unreal.MaterialFactoryNew())
 e=MEL.create_material_expression(m,unreal.MaterialExpressionConstant3Vector);e.constant=unreal.LinearColor(*col,1);MEL.connect_material_property(e,'',unreal.MaterialProperty.MP_BASE_COLOR)
 for x,p in [(rough,unreal.MaterialProperty.MP_ROUGHNESS),(metal,unreal.MaterialProperty.MP_METALLIC)]:
  c=MEL.create_material_expression(m,unreal.MaterialExpressionConstant);c.r=x;MEL.connect_material_property(c,'',p)
 if emit:
  c=MEL.create_material_expression(m,unreal.MaterialExpressionConstant3Vector);c.constant=unreal.LinearColor(*(v*emit for v in col),1);MEL.connect_material_property(c,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
 MEL.recompile_material(m);EA.save_loaded_asset(m,False);return m
cream=const('M_ShopCream',(.55,.52,.40));green=const('M_ShopGreen',(.22,.27,.17));white=const('M_ShopShelf',(.62,.64,.60),.62,.25);red=EA.load_asset(root+'/Materials/M_S26_ShopRed');metal=EA.load_asset(root+'/Materials/M_S26_ShopMetal');rubber=EA.load_asset(root+'/Materials/M_S26_ShopRubber')
lamp=const('M_ShopLampSoft',(.78,.85,.75),.7,0,.7);wood='/Game/Dvor2007/Materials/Instances/MI_Col_BreadRackWood'
ext=aa['Shop_Body'].static_mesh_component.get_material(0)
cube('BackWall',(-5930,-2500,210),(20,1600,420),ext)
cube('SouthWall',(-5450,-3290,210),(980,20,420),ext);cube('NorthWall',(-5450,-1710,210),(980,20,420),ext)
for n,p,s in [('BackPaint',(-5917,-2500,170),(4,1560,310)),('SouthPaint',(-5450,-3277,170),(940,4,310)),('NorthPaint',(-5450,-1723,170),(940,4,310))]:cube(n,p,s,cream,False)
for n,p,s in [('BackDado',(-5914,-2500,65),(2,1560,100)),('SouthDado',(-5450,-3274,65),(940,2,100)),('NorthDado',(-5450,-1726,65),(940,2,100))]:cube(n,p,s,green,False)
floor=root+'/Materials/MI_ShopFloor30cm'
if not EA.does_asset_exist(floor):EA.duplicate_asset('/Game/Dvor2007/Materials/Instances/MI_Surf_tiles_shop_in_11p5x11p5',floor)
fm=EA.load_asset(floor);MEL.set_material_instance_vector_parameter_value(fm,'Tiling',unreal.LinearColor(990/480,1580/480,0,0));MEL.set_material_instance_scalar_parameter_value(fm,'RoughMin',.32);MEL.set_material_instance_scalar_parameter_value(fm,'RoughMax',.59);EA.save_loaded_asset(fm,False)
cube('Floor',(-5445,-2500,9),(990,1580,10),floor)
cube('Ceiling',(-5450,-2500,332),(960,1560,8),white)
for i,x in enumerate(range(-5900,-4959,60)):cube('CeilGridX%d'%i,(x,-2500,326),(1.8,1560,2),metal,False)
for i,y in enumerate(range(-3280,-1719,60)):cube('CeilGridY%d'%i,(-5450,y,326),(960,1.8,2),metal,False)
# Interior faces of the existing facade, with the exact same openings.
for k in ['A','B','C','DoorTop','WinBot','WinTop']:
 a=aa['Shop_Facade_'+k];o,e=a.get_actor_bounds(False);cube('FrontPaint'+k,(o.x-12,o.y,o.z),(3,e.y*2,e.z*2),cream,False)
# Floor is level with the pavement. Door frame and handles follow the hinged glass.
for i,(y,yaw,angle) in enumerate([(-2827,0,95),(-2473,180,-95)]):
 a=actor('EntryDoor%d'%i,unreal.load_class(None,'/Script/Dvor2007.DvorShopDoor'))
 for k,value in [('leaf_size',V(2,174,226)),('open_angle',angle),('leaf_material',EA.load_asset('/Game/Dvor2007/Materials/Instances/MI_Glass_ShopDoorIn')),('handle_material',metal)]:a.set_editor_property(k,value)
 a.set_actor_location(V(-4934,y,14),False,True);a.set_actor_rotation(R(yaw=yaw),False);a.set_actor_enable_collision(True)
 a.get_editor_property('leaf').set_material(0,EA.load_asset('/Game/Dvor2007/Materials/Instances/MI_Glass_ShopDoorIn'))
 for c in a.get_editor_property('frame'):c.set_material(0,metal)
cube('EntranceMat',(-5080,-2740,15.2),(220,250,2.4),rubber,False)
def sign(n,tex,p,w,h,yaw=0):
 # Engine plane +Z -> outward +X at yaw=0. Text top is world +Z.
 return mesh(n,'/Engine/BasicShapes/Plane',p,size=(w,h,1),mat=root+'/Materials/M_T_S26_'+tex,rot=R(pitch=0,yaw=yaw-90,roll=90))
sign('Hours','Hours',(-4930,-3040,175),45,57,0)
sign('Welcome','Welcome',(-4970,-2250,290),320,80,180)
sign('CustomerInfo','Notice',(-4970,-3110,180),65,82,180)
sign('CashNumber','Cash1',(-5200,-1910,265),80,40,-90)
# Two gondolas, 140-160 cm clear aisles; low enough to read the store from the entrance.
def shelf(n,x,y,length,depth=86,height=178,backwall=False):
 cube(n+'Base',(x,y,20+14),(depth,length,12),white)
 cube(n+'Back',(x,y,height/2+14),(3,length,height),white)
 for j,yy in enumerate([y-length/2+3,y+length/2-3]):cube(n+'Upright%d'%j,(x,yy,height/2+14),(depth,5,height),white)
 for k,z in enumerate([43,81,119,157]):
  cube(n+'Board%d'%k,(x,y,z+14),(depth,length,2.2),white)
  for side in [-1,1]:cube(n+'Red%d_%d'%(k,side),(x+side*(depth/2+.1),y,z+12.7),(2,length,4),red,False)
for i,x in enumerate([-5400,-5650]):shelf('Gondola%d'%i,x,-2700,620)
# Back refrigerators: open display bays, no opaque cube behind the goods.
for i,y in enumerate([-3070,-2850,-2630]):
 x=-5880;cube('FridgeBack%d'%i,(x-27,y,120),(8,210,210),white);cube('FridgeTop%d'%i,(x+4,y,222),(70,210,9),white)
 cube('FridgeBase%d'%i,(x+4,y,32),(70,210,35),white)
 for d in [-103,103]:cube('FridgeSide%d_%d'%(i,d),(x+3,y+d,126),(70,6,200),white)
 for k,z in enumerate([61,101,141,181]):
  cube('FridgeShelf%d_%d'%(i,k),(x+4,y,z),(63,200,2),metal)
  cube('FridgeRed%d_%d'%(i,k),(x+36,y,z-2),(2,200,4),red,False)
 cube('FridgeStrip%d'%i,(x+18,y,211),(4,195,2),lamp,False)
sign('DrinksSign','Drinks',(-5837,-2850,245),590,65,0)
sign('GrocerySign','Food',(-5400,-3258,255),340,60,90)
# Bread and produce near the entrance, leaving a 180 cm route past them.
shelf('BreadShelf',-5140,-3210,130,70,175)
sign('BreadSign','Bread',(-5100,-3210,204),110,39,0)
cube('ProduceStand',(-5190,-3000,54),(110,130,80),green)
for row in range(2):
 for col in range(2):
  x=-5217+col*55;y=-3030+row*62
  cube('CrateFloor%d%d'%(row,col),(x,y,98),(51,58,5),wood)
  for dx in [-25,25]:cube('CrateSide%d%d%d'%(row,col,dx),(x+dx,y,108),(2,58,20),wood,False)
  for dy in [-28,28]:cube('CrateLip%d%d%d'%(row,col,dy),(x,y+dy,108),(51,2,20),wood,False)
# Stock room at the back, physically separated with a working staff door.
cube('StockSouth',(-5750,-2110,170),(360,10,312),cream)
for n,y,length in [('A',-2080,60),('B',-1765,90)]:cube('StockFront'+n,(-5570,y,170),(10,length,312),cream)
cube('StockHeader',(-5570,-1915,280),(10,270,92),cream)
a=actor('StockDoor',unreal.DvorDoor);a.set_editor_property('leaf_size',V(5,100,208));a.set_editor_property('leaf_material',green);a.set_editor_property('handle_material',metal);a.set_actor_location(V(-5567,-2000,14),False,True)
cube('StockFrontInfill',(-5570,-1828,118),(10,144,208),cream)
sign('StaffSign','Service',(-5562,-1950,180),70,26,0)
boxpath='/Game/Dvor2007/ThirdParty/Wave2/Props/CardboardBox/cardboard_box_01_1k/StaticMeshes/cardboard_box_01_1k'
for i,p in enumerate([(-5840,-1840,14),(-5840,-1840,61),(-5740,-1840,14),(-5830,-1990,14)]):mesh('StockBox%d'%i,boxpath,p,size=(55,50,47),ground=True,col=True)
# Checkout modeled with belt, scanner, customer display, cash drawer, keyboard and receipt printer.
checkout=mesh('Checkout',root+'/Fixtures/SM_S26_Checkout',(-5200,-2000,14),col=True)
# A clean box collision underneath the counter avoids small trim snagging the capsule.
checkout.static_mesh_component.set_collision_profile_name('NoCollision')
cube('CheckoutCollider',(-5200,-2000,58),(300,80,88),rubber,True).set_actor_hidden_in_game(True)
till=actor('Till',unreal.load_class(None,'/Script/Dvor2007.DvorShopTill'));till.set_actor_location(V(-5200,-2000,14),False,True);till.set_actor_enable_collision(True)
till.get_editor_property('cashier').set_skeletal_mesh_asset(EA.load_asset(root+'/Cashier/SK_Cashier'));till.get_editor_property('cashier').set_relative_location(V(0,55,0),False,False);till.get_editor_property('cashier').set_relative_rotation(R(yaw=180),False,False)
till.set_editor_property('idle',EA.load_asset(root+'/Cashier/A_Cashier_Idle'));till.set_editor_property('scan',EA.load_asset(root+'/Cashier/A_Cashier_Checkout'));till.set_editor_property('scanner_sound',EA.load_asset(root+'/Audio/S_Scanner'))
till.get_editor_property('cashier').set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE);till.get_editor_property('cashier').override_animation_data(till.get_editor_property('idle'),True,True,0,1)
sign('Receipt','Receipt',(-5218,-1957,125),9,18,-90)
sign('RegisterScreen','Register',(-5173,-1929,143),30,22,90)
# Basket stack: perforated plastic sides and folding handles.
for k in range(5):
 x,y,z=-5070,-2425,26+k*6
 cube('BasketBase%d'%k,(x,y,z),(38,26,2),red,False)
 for side in [-1,1]:
  for h in [3,8,13]:cube('BasketRail%d_%d_%d'%(k,side,h),(x,y+side*13,z+h),(38,1,1.6),red,False)
  for j in range(7):cube('BasketRib%d_%d_%d'%(k,side,j),(x-18+j*6,y+side*13,z+8),(1,1,15),red,False)
  cube('BasketEnd%d_%d'%(k,side),(x+side*19,y,z+8),(1,26,15),red,False)
cube('BasketStackCollider',(-5070,-2425,44),(42,30,60),red).set_actor_hidden_in_game(True)
# Ceiling fluorescent battens. Warm-white at night, with restrained exposure and no washed-out walls.
for i,(x,y) in enumerate([(x,y) for x in [-5750,-5280] for y in [-3120,-2700,-2300,-1850]]):
 cube('LuminaireBody%d'%i,(x,y,319),(36,122,7),metal,False)
 for dx in [-10,10]:cube('LuminaireTube%d_%d'%(i,dx),(x+dx,y,314),(4,112,4),lamp,False)
 a=actor('Fluorescent%d'%i,unreal.RectLight);a.set_actor_location(V(x,y,309),False,True);a.set_actor_rotation(R(pitch=-90),False)
 c=a.rect_light_component;c.modify();c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_intensity_units(unreal.LightUnits.LUMENS);c.set_intensity(240 if i<6 else 140);c.set_attenuation_radius(520);c.set_temperature(4000);c.set_use_temperature(True);c.set_source_width(34);c.set_source_height(110);c.set_cast_shadows(True);c.set_editor_property('volumetric_scattering_intensity',0)
# Store exposure is bounded; outside courtyard grading remains unchanged.
a=actor('Exposure',unreal.DvorExposureZone);a.set_editor_property('extent',V(470,770,150));a.set_editor_property('ev_min',1.4);a.set_editor_property('ev_max',1.4);a.set_editor_property('exposure_bias',0);a.set_editor_property('priority',12);a.set_editor_property('blend_radius',90);a.set_actor_location(V(-5450,-2500,165),False,True)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump({'actors':created,'floor_cm':[990,1580],'ceiling_cm':312,'aisles_cm':[164,144,166]},open('D:/dvor2007_work/auto/s26/layout.json','w'),indent=2)
print('SHOP SHELL',len(created),'actors, seamless entrance')
