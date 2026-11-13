import unreal as U
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
for a in E.get_all_level_actors():
 if a.get_actor_label().startswith('F8_Hall_Vacuum'):
  a.modify();a.add_actor_world_offset(U.Vector(108,-91,0),False,False)
  o,e=a.get_actor_bounds(False);U.log('DVOR_VAC %s %s'%(a.get_actor_label(),[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z-e.z),round(o.z+e.z)]))
 if a.get_actor_label()=='Hall_Bench':
  o,e=a.get_actor_bounds(False);U.log('DVOR_VAC bench %s'%[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z-e.z),round(o.z+e.z)])
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.SystemLibrary.quit_editor()
