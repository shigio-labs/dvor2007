import unreal as U, os, json
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
for a in E.get_all_level_actors():
 if a.get_actor_label()=='S12_Graf_TsoiZhiv_Lobby':
  a.modify();l=a.get_actor_location();a.set_actor_location(U.Vector(l.x,-4860.0,232.0),False,False);U.log('DVOR_S12L moved %s'%a.get_actor_location())
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.SystemLibrary.quit_editor()


