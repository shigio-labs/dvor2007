import unreal as U,json,os
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem);L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
R=[]
for a in E.get_all_level_actors():
 if a.get_level().get_outer().get_name() not in ['L_Flat','L_Dvor2007_P']:continue
 o,e=a.get_actor_bounds(True)
 if o.x+e.x>680 and o.x-e.x<800 and o.y-e.y<-4725 and o.y+e.y>-4755 and o.z-e.z<835 and o.z+e.z>810:
  R.append([a.get_actor_label(),[o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z],a.get_editor_property('hidden')])
U.log('DVOR_S9_SWITCH_OBSTACLES '+json.dumps(R));json.dump(R,open(os.path.join(os.environ['DVOR_OUT'],'switch_obstacles.json'),'w'));U.SystemLibrary.quit_editor()