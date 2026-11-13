import unreal,json
EA=unreal.EditorAssetLibrary
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors={a.get_actor_label():a for a in EAS.get_all_level_actors()}
till=actors['S26_Till'];till.modify()
base='/Game/Dvor2007/Characters/Sasha'
cash=till.get_editor_property('cashier');cash.modify()
cash.set_skeletal_mesh_asset(EA.load_asset(base+'/SK_Sasha'))
cash.set_relative_location(unreal.Vector(9,61,0),False,False)
cash.set_relative_rotation(unreal.Rotator(yaw=180),False,False)
cash.set_relative_scale3d(unreal.Vector(1,1,1))
cash.set_material(0,EA.load_asset(base+'/M_Sasha'))
idle=EA.load_asset(base+'/A_Sasha_Short_Breathe_and_Look_Around')
till.set_editor_property('idle',idle)
till.set_editor_property('scan',EA.load_asset(base+'/A_Sasha_Checkout'))
cash.override_animation_data(idle,True,True,0,1)
old=actors.get('S26_CashierBadge')
if old:
    old.modify();old.set_actor_hidden_in_game(True);old.set_actor_enable_collision(False)
    old.set_is_temporarily_hidden_in_editor(True);old.set_folder_path('Archive/Stage28')
    old.tags=list(old.tags)+[unreal.Name('S28Archived')]
    for c in old.get_components_by_class(unreal.PrimitiveComponent):c.modify();c.set_hidden_in_game(True)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('PLACED_SASHA',cash.get_relative_transform(),cash.get_skeletal_mesh_asset().get_bounds())
