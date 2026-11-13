import unreal as U, json, os
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
out=[]
for a in U.EditorLevelLibrary.get_all_level_actors():
    if a.get_class().get_name()=="DvorDrivableCar":
        before={}
        for p in ["handbrake_grip","grip","max_speed","engine_accel"]:
            try: before[p]=a.get_editor_property(p)
            except Exception as e: before[p]=str(e)
        a.set_editor_property("handbrake_grip",0.6)
        out.append([a.get_name(),before,a.get_editor_property("handbrake_grip")])
les=U.get_editor_subsystem(U.LevelEditorSubsystem)
les.set_current_level_by_name('L_Courtyard'); ok=les.save_current_level()
out.append(["saved",ok])
open(os.path.join(os.environ.get("DVOR_OUT","D:/dvor2007_work/auto"),"s14_tune.json"),"w").write(json.dumps(out,default=str))
