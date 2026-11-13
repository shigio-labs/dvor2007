"""Repair the fridge's actual assembly and cross-level door attachment.
The imported FBX has front=-Y and exports the door in cabinet coordinates.
"""
import unreal
body=one('S17B_Fridge_Body');door=one('S10_Fridge_Door');skin=one('S17B_Fridge_DoorSkin')
# Unreal drops cross-streaming-level parent links when saving; put the skin in Flat.
if lvl_name(skin)!='L_Flat':
    dest=unreal.GameplayStatics.get_streaming_level(W(),'L_Flat')
    assert dest
    assert unreal.EditorLevelUtils.move_actors_to_level([skin],dest,False,False)==1
    skin=one('S17B_Fridge_DoorSkin')
skin.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD,unreal.DetachmentRule.KEEP_WORLD,unreal.DetachmentRule.KEEP_WORLD)
body.set_actor_rotation(R(0,90),False);body.set_actor_scale3d(V(1,1,1));body.set_actor_location(V(845,-4862,680),False,False)
door.set_actor_scale3d(V(1,1,1));door.set_actor_rotation(R(0,0),False);door.set_actor_location(V(869,-4892,688),False,False)
door.set_editor_property('start_open',False);door.set_editor_property('open_angle',-100.0)
skin.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
skin.set_actor_rotation(R(0,90),False);skin.set_actor_scale3d(V(1,1,1));skin.set_actor_location(V(845,-4862,680),False,False)
hinge=next(c for c in door.get_components_by_class(unreal.SceneComponent) if c.get_name()=='Hinge')
assert skin.attach_to_component(hinge,'',unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
for c in door.get_components_by_class(unreal.StaticMeshComponent):c.set_visibility(False);c.set_hidden_in_game(True)
# Old door food had been placed outside the door and had no visible supporting rack.
# Keep a small selection of food on the two actual inner shelves.
keep=['S12_Food_MilkCarton','S12_Food_PickleJar_Body','S12_Food_PickleJar_Lid','S12_Food_Butter','S12_Food_Apple1']
for a in find('^S12_Food_'):
    if label(a) not in keep:archive19(a,'old fridge food or duplicate not supported by the rebuilt interior')
geom_place19(one('S12_Food_MilkCarton'),824,-4880,716.3)
geom_place19(one('S12_Food_Butter'),847,-4847,716.3)
geom_place19(one('S12_Food_Apple1'),830,-4863,716.3)
jar=one('S12_Food_PickleJar_Body');lid=one('S12_Food_PickleJar_Lid')
old=jar.get_actor_location();geom_place19(jar,827,-4876,743.3);lid.set_actor_location(lid.get_actor_location()+jar.get_actor_location()-old,False,False)
geom_place19(one('K8_Breadbasket01'),831,-4853,825.1)
geom_place19(one('K8_FoodBox2'),852,-4880,825.1)
packages={a.get_level().get_outer().get_outer().get_path_name():a.get_level().get_outer().get_outer() for a in all_actors()}
assert unreal.EditorLoadingAndSavingUtils.save_packages(list(packages.values()),False)
print('fridge skin after save',lvl_name(skin),r1(skin.get_actor_location()),skin.root_component.get_attach_parent().get_name())
