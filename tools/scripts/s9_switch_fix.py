import unreal as U,os,json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');by={a.get_actor_label():a for a in E.get_all_level_actors()}
# Avoid open room-door swing corridor. Leave kitchen layout unchanged.
for n in ['S9_Switch_Room','S9_Switch_Room_Plate']:
 a=by[n];a.modify();a.set_actor_location(U.Vector(782,-4740,820),False,False)
# Bench front escape is along X, not the fence line north of its stand point.
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);U.log('DVOR_S9_ROOM_SWITCH_MOVED_CLEAR_OF_OPEN_DOOR');U.SystemLibrary.quit_editor()