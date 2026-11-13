import unreal as U
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
for a in E.get_all_level_actors():
 if a.get_actor_label().startswith('F8_Hall_Vacuum'):
  a.modify();a.add_actor_world_offset(U.Vector(39,-2,0),False,False)
  for c in a.get_components_by_class(U.StaticMeshComponent):c.modify();c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
  o,e=a.get_actor_bounds(False);U.log('DVOR_VAC %s %s'%(a.get_actor_label(),[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y)]))
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.SystemLibrary.quit_editor()
