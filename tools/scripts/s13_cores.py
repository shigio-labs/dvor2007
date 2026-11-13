import unreal as U, json, os
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
out=[]
for a in E.get_all_level_actors():
 l=a.get_actor_label()
 if '_Core' in l and isinstance(a,U.StaticMeshActor):
  o,e=a.get_actor_bounds(False);m=a.static_mesh_component.get_material(0)
  out.append([l,[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z+e.z)],m.get_name() if m else None])
json.dump(out,open(os.path.join(os.environ['DVOR_OUT'],'cores.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()
