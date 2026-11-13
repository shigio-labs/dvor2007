import unreal as U, json, os
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
ELL=U.EditorLevelLibrary
ELL.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
LES=U.get_editor_subsystem(U.LevelEditorSubsystem); LES.set_current_level_by_name("L_Courtyard")
car=[a for a in ELL.get_all_level_actors() if a.get_class().get_name()=="DvorDrivableCar"][0]
r={}
for n in ("wheels_in_body_space","b_wheels_in_body_space","bWheelsInBodySpace"):
    try: car.set_editor_property(n,True); r["set"]=n; break
    except Exception as e: r[n]=str(e)[:80]
r["comps"]=[]
for c in car.get_components_by_class(U.StaticMeshComponent):
    sm=c.static_mesh
    if sm: 
        l=c.get_world_location(); r["comps"].append([c.get_name(),sm.get_name(),round(l.x),round(l.y),round(l.z)])
r["labels"]=sorted(a.get_actor_label() for a in ELL.get_all_level_actors() if a.get_actor_label().startswith("S15_"))
LES.save_current_level()
json.dump(r,open(os.path.join(OUT,"fix.json"),"w"),indent=0)
