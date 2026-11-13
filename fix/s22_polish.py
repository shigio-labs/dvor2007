exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
exec(open(r'E:\dvor2007\fix\s22_details.py',encoding='utf-8').read().split('# Finish small')[0])
geom_place19(one('S22_DeskMagazine'),659,-4555,756.2,scale=.008)
for n in ['S22_BathBottle1','S22_BathBottle2']:hide21(one(n),'replace coffee tins with bathroom toiletries')
ivory=projected20('M_S22_ToiletryIvory',(.66,.63,.53),.38,0,.015,True)
green=projected20('M_S22_ToiletryGreen',(.13,.26,.17),.36,0,.01,True)
blue=projected20('M_S22_ToiletryBlue',(.09,.18,.25),.38,0,.01,True)
white=ivory.get_path_name();cap=blue.get_path_name()
for i,(x,y,h,d,col) in enumerate([(871,-5276,14,4.5,white),(871,-5255,10,3.5,green.get_path_name())]):
 z=828.2
 a=mesh20('S22_ToiletryBody'+str(i),'/Engine/BasicShapes/Cylinder',(x,y,z+h*.38),scale=(d/100,d/100,h*.76/100),mat=col,level='L_Flat')
 a=mesh20('S22_ToiletryShoulder'+str(i),'/Engine/BasicShapes/Sphere',(x,y,z+h*.76),scale=(d/100,d/100,d*.5/100),mat=col,level='L_Flat')
 a=mesh20('S22_ToiletryCap'+str(i),'/Engine/BasicShapes/Cylinder',(x,y,z+h*.85),scale=(d*.65/100,d*.65/100,h*.16/100),mat=cap,level='L_Flat')
 box('ToiletryLabel'+str(i),(x+d*.5+.025,y,z+h*.39),(.05,d*.68,h*.31),white,'L_Flat')
 for a in find('^S22_Toiletry'):smc(a).set_collision_profile_name('NoCollision');a.set_actor_enable_collision(False)
# Domestic soap dish on the shelf, distinct from the two upright containers.
mesh20('S22_SoapDish','/Engine/BasicShapes/Sphere',(871,-5265,829),scale=(.075,.095,.018),mat=cap,level='L_Flat')
mesh20('S22_Soap','/Engine/BasicShapes/Sphere',(871,-5265,830),scale=(.05,.07,.019),mat=white,level='L_Flat')
for a in find('^S22_Soap'):smc(a).set_collision_profile_name('NoCollision')
# Low, warm pools on selected garage doors, with real wall fixtures.
for i,(x,y) in enumerate([(-680,2070),(400,2070),(1480,2070),(3880,2070),(4960,2070)]):
 put('GarageLamp'+str(i),'/Game/PostSovietWorld/Meshes/SM_CagedLampOn',x,y,235,h=20,yaw=0)
 n='S22_GarageLight'+str(i);a=one(n)
 if not a:
  LES.set_current_level_by_name('L_Courtyard');a=EAS.spawn_actor_from_class(unreal.PointLight,V(x,y-25,244),R(0,0));a.set_actor_label(n)
 c=a.light_component;c.set_intensity(38);c.set_temperature(2700);c.set_editor_property('use_temperature',True);c.set_attenuation_radius(440);c.set_editor_property('source_radius',9);c.set_editor_property('indirect_lighting_intensity',.5)
 c.set_editor_property('cast_shadows',True)
for a in all_actors():
 for c in a.get_components_by_class(unreal.ArrowComponent)+a.get_components_by_class(unreal.BillboardComponent):c.set_hidden_in_game(True);c.set_visibility(False)
save20()
