exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
LS.set_current_level_by_name('L_Courtyard')
core=EA.load_asset(base+'/SM_WindowCore29D');ns=core.get_editor_property('nanite_settings');ns.enabled=True;core.set_editor_property('nanite_settings',ns);EA.save_loaded_asset(core,False)
# The prefab window includes opaque back-facing frame geometry. Give the three
# occupied rooms open frames; other facade windows keep their original meshes.
frame=mat('M_OccupiedWindowFrame',(.34,.32,.26),.72)
for k,(idx,x) in enumerate([(15,1073.077),(21,-667.846),(60,492.769)]):
 a=aa['S29_ClearWindow%d'%idx];a.modify();a.set_actor_hidden_in_game(True)
 for side in [-1,1]:box('LiveWindow%d_Side%d'%(k,side),(x+side*87,-76,570),(6,7,140),frame)
 for z in [502,638]:box('LiveWindow%d_Horiz%d'%(k,z),(x,-76,z),(180,7,5),frame)
 for dx in [-30,29]:box('LiveWindow%d_Mullion%d'%(k,dx),(x+dx,-76,570),(5,7,136),frame)
 box('LiveWindow%d_Vent'%k,(x-59,-76,617),(54,7,4),frame)
 box('LiveWindow%d_Sill'%k,(x,-77,500),(188,21,4),frame)
 a=aa['S29_OccupiedWindow%d'%k];a.modify();p=a.get_actor_location();p.y=80;a.set_actor_location(p,False,True);a.point_light_component.modify();a.point_light_component.set_intensity(12)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('OPEN_FRAMES_SAVED')
