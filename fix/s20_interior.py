"""Repair complete assemblies, bathroom opening, and furnish kitchen."""
# Body and screen are two exports of the same model; keep their transforms equal.
lcd=one('S16K_Mesh_LCD');screen=one('CRT_Monitor')
screen.set_actor_transform(lcd.get_actor_transform(),False,False)
smc(screen).set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
# Chair's native back is +Y. At yaw=0 it faces -Y; yaw=180 faces the desk (+Y).
for n in ['S16K_Mesh_Chair','S16K_Mesh_ChairLeg']:
    a=one(n);a.set_actor_rotation(R(0,180),False);a.set_actor_location(V(714,-4610,680),False,False)
geom_place19(one('S16K_Mesh_DeskLamp'),620,-4535,756,yaw=155)
one('LGT_DeskLamp_Spot').set_actor_location(V(622,-4545,791),False,False)
one('LGT_DeskLamp_Spot').set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(622,-4545,791),V(670,-4560,756)),False)
# Core originally filled the entire already-modelled bathroom. Split its volume
# around the room (x 864..1150, y -5376..-5132, z 680..945), preserving other floors.
core=one('Block_A_West_Core1d');coremat=mats(core)[0]
hide20(core,'solid building core filled the bathroom')
for name,lo,hi in [('Back',(810,-5700,665),(1180,-5390,960)),('West',(810,-5390,665),(850,-5132,960)),('East',(1164,-5390,665),(1180,-5132,960)),('Floor',(850,-5390,665),(1164,-5132,680)),('Ceiling',(850,-5390,945),(1164,-5132,960))]:
    mesh20('S20_BathCore_'+name,'/Engine/BasicShapes/Cube',tuple((a+b)/2 for a,b in zip(lo,hi)),scale=tuple((b-a)/100 for a,b in zip(lo,hi)),mat=coremat,collision=True)
# Move entrance skin into its controller's streaming level so the hinge survives save.
door=one('Door_Entrance');skin=one('S18_DoorSkin_Entrance')
skin.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD,unreal.DetachmentRule.KEEP_WORLD,unreal.DetachmentRule.KEEP_WORLD)
if lvl_name(skin)!=lvl_name(door):
    assert unreal.EditorLevelUtils.move_actors_to_level([skin],unreal.GameplayStatics.get_streaming_level(W(),lvl_name(door)),False,False)==1
    skin=one('S18_DoorSkin_Entrance')
skin.set_actor_rotation(R(0,0),False);skin.set_actor_location(V(520,-4508,0),False,False)
hinge=next(c for c in door.get_components_by_class(unreal.SceneComponent) if c.get_name()=='Hinge')
assert skin.attach_to_component(hinge,'',unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
# Food uses existing scanned, textured models and the actual two interior shelves.
for n,x,y,z in [('MilkCarton',851,-4879,743.3),('CondMilk1',851,-4843,743.3),('FishCan',837,-4843,743.3),('Beans',834,-4860,743.3),('Lemon',852,-4844,716.3),('Onion',832,-4846,716.3),('Apple1',851,-4862,716.3),('Apple2',837,-4878,716.3),('Butter',852,-4880,716.3)]:
    a=one('S12_Food_'+n);show20(a);geom_place19(a,x,y,z)
# Retain the jar toward the rear and put labelled cans on the buffet.
for n,x,y in [('S12_Food_CondMilk2',851,-4702),('S12_Food_Tomatoes',851,-4688),('S12_Food_Sardines',850,-4750)]:
    a=one(n);show20(a);geom_place19(a,x,y,776)
note('monitor aligned; lamp aimed at desk; chair faces computer; bathroom core split; entrance skin reversed and attached; scanned food restored')
