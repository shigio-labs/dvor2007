import unreal,json
EA=unreal.EditorAssetLibrary
m=EA.load_asset('/Game/Dvor2007/Characters/Player/SK_Player')
before=unreal.DvorAssetRepair.inspect_skeleton(m)
assert unreal.DvorAssetRepair.rebuild_skeleton_from_mesh(m)
assert EA.save_loaded_asset(m.skeleton,False)
after=unreal.DvorAssetRepair.inspect_skeleton(m)
json.dump({'before':before,'after':after},open('D:/dvor2007_work/auto/s29/player_skeleton_repair.json','w'),indent=2)
exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
LS.set_current_level_by_name('L_Courtyard')
backmat=mat('M_S29_WindowBackdrop',(.35,.21,.10),.9)
e=ML.create_material_expression(backmat,unreal.MaterialExpressionConstant3Vector);e.constant=unreal.LinearColor(.24,.13,.055,1);ML.connect_material_property(e,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR);ML.recompile_material(backmat);EA.save_loaded_asset(backmat,False)
for k in range(3):
 a=aa['S29_WindowResident%d'%k];a.modify();p=a.get_actor_location();p.y=-8;p.z=465;a.set_actor_location(p,False,True)
 a=aa['S29_OccupiedWindow%d'%k];a.modify();c=a.point_light_component;c.modify();p=a.get_actor_location();p.y=-25;p.z=615;a.set_actor_location(p,False,True);c.set_intensity(450);c.set_attenuation_radius(330);c.set_source_radius(20)
 a=aa['S29_OccupiedRoomBack%d'%k];a.modify();c=a.static_mesh_component;c.modify();c.set_material(0,backmat)
 a=aa['S29_OccupiedRoomFloor%d'%k];a.modify();p=a.get_actor_location();p.z=430;a.set_actor_location(p,False,True)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('ROOT_REPAIRED_WINDOWS_LIT')
