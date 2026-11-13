import unreal as U, os, json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');by={a.get_actor_label():a for a in E.get_all_level_actors()};out={}
for n,(x,y) in {'S10_Yard_Bag1':(3742,-3955),'S10_Yard_Bag2':(3722,-3830),'S10_Yard_Canister':(3852,-3692)}.items():
 a=by[n];o,e=a.get_actor_bounds(False);l=a.get_actor_location();a.modify();a.set_actor_location(U.Vector(l.x+(x-o.x),l.y+(y-o.y),l.z),False,False);o2,e2=a.get_actor_bounds(False);out[n]=[round(o2.x-e2.x),round(o2.x+e2.x),round(o2.y-e2.y),round(o2.y+e2.y)]
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);U.log('DVOR_S10_YARDFIX '+json.dumps(out));U.SystemLibrary.quit_editor()
