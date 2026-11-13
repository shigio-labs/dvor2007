import unreal, os, json
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
out = {}
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "Ped_5":
        a.modify(); a.set_editor_property("patrol_points", [unreal.Vector(-2500, -2650, 92), unreal.Vector(300, -2650, 92)])
        a.set_actor_location(unreal.Vector(-2500, -2650, 92), False, False); out["ped5"] = "ok"
out["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(out, open(os.path.join(os.environ["DVOR_OUT"], "r.json"), "w"))
unreal.SystemLibrary.quit_editor()
