exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s22';os.makedirs(S18_OUT,exist_ok=True)
for n,v in [('LGT_Ceiling_On',65),('K_Ceiling_LGT',60),('LGT_DeskLamp_Spot',38),('LGT_DeskLamp_Bounce',7),('LGT_CRT_Glow',1.8)]:
 a=one(n);a.light_component.set_intensity(v);a.light_component.set_temperature(3000);a.light_component.set_editor_property('use_temperature',True)
for a in find('^Stair_.*Light_LGT'):
 a.light_component.set_intensity(26 if 'N' in label(a) else 20)
# Separate the finish from coincident structural shells, preserving collision enclosure.
for a in find('^S20_BathCore_'):hide21(a,'duplicate bathroom structural shell')
a=one('S9_Bath_Ceiling');a.set_actor_location(V(1007,-5256,946.0),False,False);smc(a).set_material(0,EAL.load_asset('/Game/Dvor2007/Materials/Room/M_S16K_CeilWhitewash'))
for a in find('^S9_Bath_GroutW'):hide21(a,'metal rods over tile grout removed')
for n,lo,hi in [('L',(864,-5133,681),(898,-5132.4,944)),('R',(980,-5133,681),(1150,-5132.4,944)),('T',(898,-5133,885),(980,-5132.4,944))]:
 mesh20('S22_BathFrontTile_'+n,'/Engine/BasicShapes/Cube',tuple((x+y)/2 for x,y in zip(lo,hi)),scale=tuple((y-x)/100 for x,y in zip(lo,hi)),mat=mats(one('S9_Bath_BackTile'))[0],level='L_Flat')
for n in ['F8_Hall_SmoothingIron']:
 a=one(n);geom_place19(a,650,-5065,684)
geom_place19(one('Hall_Suitcases'),772,-5065,735.2)
# The keyboard's space bar must be at the player's edge, not toward the monitor.
a=one('S16K_Mesh_Keyboard');a.set_actor_rotation(R(0,a.get_actor_rotation().yaw+180),False);geom_place19(a,714,-4562,756)
# Reuse generated newspaper and scanned bread/cups. All surfaces placed by visible bounds.
def prop(n,path,x,y,z,h=None,yaw=0,mat=None):
 a=mesh20('S22_'+n,path,(x,y,z),R(0,yaw),mat=mat,level='L_Flat');lo,hi=mesh_bounds19(a);geom_place19(a,x,y,z,scale=h/(hi[2]-lo[2]) if h else None);smc(a).set_collision_profile_name('NoCollision');return a
prop('DeskMagazine','/Game/Dvor2007/ThirdParty/Meshy/Room/newspaper_tv_guide/SM_newspaper_tv_guide',659,-4555,756.2,yaw=8)
prop('KitchenBread','/Game/SovietFlat/Meshes/Objects/SM_Bread01',1000,-4770,755,h=9,yaw=15)
prop('KitchenMug','/Game/SovietKitchen/Meshes/Objects/Cup03',1030,-4768,755,h=9,yaw=-25)
prop('KitchenMug2','/Game/SovietKitchen/Meshes/Objects/Cup02',990,-4805,755,h=8,yaw=60)
# Warm enamel wash tub finish retains textured local age, avoiding a fully abandoned bathroom.
m=projected20('M_S22_BathEnamel',(.69,.66,.56),.42,.06,.03,True);smc(one('S9_Bath_Tub')).set_material(0,m)
# Downloaded desktop rendered into a dedicated screen texture.
t=unreal.AssetImportTask();t.filename=r'E:\dvor2007\fix\s22_generated\T_DesktopXP.png';t.destination_path='/Game/Dvor2007/Textures/Room';t.destination_name='T_DesktopXP';t.automated=True;t.save=True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
m=material21('M_DesktopXP');tex=ex20(m,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset('/Game/Dvor2007/Textures/Room/T_DesktopXP'))
output20(tex,m,MP.MP_BASE_COLOR,'RGB');mul=ex20(m,unreal.MaterialExpressionMultiply,const_b=.22);link20(tex,mul,'A','RGB');output20(mul,m,MP.MP_EMISSIVE_COLOR);output20(constant20(m,.65),m,MP.MP_ROUGHNESS);finish20(m);smc(one('CRT_Monitor')).set_material(0,m)
# Remove freestanding fixture duplicates directly in front of entrances, keep wall fixtures.
for a in all_actors():
 n=label(a)
 if 'EntranceLamp' in n and n.endswith(('_Pole','_Arm','_Head')):hide21(a,'wall lamp retained; pole obstructed entrance')
save20()
