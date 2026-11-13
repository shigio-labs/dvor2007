# Stage9 map metadata only, no source reads.
import unreal as U,os,json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');out=[]
for a in E.get_all_level_actors():
 n=a.get_actor_label();lv=a.get_level().get_outer().get_name()
 if (lv in ['L_Flat','L_Dvor2007_P'] and (a.get_components_by_class(U.LightComponent) or any(s in n for s in ['Bed','Pillow','Blanket','Lamp','Bulb','Ceiling','Switch','Taburet','Chair','Table','Wake','Frame']))) or n in ['Block_A_West_Core1d','K_Wall_CorrBack','Bench_00','Bench_A1','BenchSet_Island0']:
  o,e=a.get_actor_bounds(False);p=a.get_actor_location()
  cs=[]
  for c in a.get_components_by_class(U.StaticMeshComponent):cs.append([c.get_name(),c.static_mesh.get_name() if c.static_mesh else None,[m.get_name() if m else None for m in c.get_materials()]])
  ls=[]
  for c in a.get_components_by_class(U.LightComponent):ls.append([c.get_class().get_name(),c.intensity])
  out.append({'n':n,'lv':lv,'loc':[p.x,p.y,p.z],'b':[o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z],'meshes':cs,'lights':ls,'hidden':a.get_editor_property('hidden')})
json.dump(out,open(os.path.join(os.environ['DVOR_OUT'],'placement_meta.json'),'w'),indent=1)
U.log('DVOR_S9_META '+json.dumps(out,default=str));U.SystemLibrary.quit_editor()