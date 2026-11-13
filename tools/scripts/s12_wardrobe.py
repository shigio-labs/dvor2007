import unreal as U
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
for a in E.get_all_level_actors():
 l=a.get_actor_label()
 if l=='S12_Hall_Wardrobe':
  a.modify();p=a.get_actor_location();a.set_actor_scale3d(U.Vector(0.8,1,1));a.set_actor_location(U.Vector(468,p.y,p.z),False,False)
 elif l=='S12_Hall_Box2':
  a.modify();a.add_actor_world_offset(U.Vector(-12,0,0),False,False)
 else:continue
 o,e=a.get_actor_bounds(False);U.log('DVOR_WR %s %s'%(l,[round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)]))
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.SystemLibrary.quit_editor()
