import unreal as U
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem);L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');by={a.get_actor_label():a for a in E.get_all_level_actors()}
for n in ['S9_Switch_Room','S9_Switch_Room_Plate']:
 a=by[n];a.modify();a.set_actor_location(U.Vector(418,-4660,820),False,False);a.set_actor_rotation(U.Rotator(yaw=-90),False)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);U.log('DVOR_S9_ROOM_SWITCH_WEST_CLEAR_OF_TV_AND_DOOR');U.SystemLibrary.quit_editor()