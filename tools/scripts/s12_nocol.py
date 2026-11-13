import unreal as U
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
for a in E.get_all_level_actors():
 l=a.get_actor_label()
 if (l.startswith('S12_Hall_') and l!='S12_Hall_Wardrobe') or l.startswith('S12_Food_') or l.startswith('S12_Graf_') or l.startswith('S12_HallWP') or l.startswith('S12_LandingPaint'):
  for c in a.get_components_by_class(U.StaticMeshComponent):
   before=str(c.get_collision_enabled())
   if 'NO_COLLISION' not in before:
    a.modify();c.modify();c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION);c.set_collision_profile_name('NoCollision');U.log('DVOR_NC %s %s -> %s'%(l,before,c.get_collision_enabled()))
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.SystemLibrary.quit_editor()
