import unreal, json, os
OUT = os.environ["DVOR_OUT"]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
for a in EAS.get_all_level_actors():
    o, e = a.get_actor_bounds(False)
    lvl = a.get_level().get_outer().get_name() if a.get_level() else ""
    sm = ""
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c and c.static_mesh: sm = c.static_mesh.get_path_name().split(".")[0]
    rows.append([lvl, a.get_actor_label(), a.get_class().get_name(), [round(o.x), round(o.y), round(o.z)], [round(e.x), round(e.y), round(e.z)], sm, a.get_folder_path() and str(a.get_folder_path())])
json.dump(rows, open(os.path.join(OUT, "actors.json"), "w"))
unreal.log("DVOR_ actors %d" % len(rows))
unreal.SystemLibrary.quit_editor()
