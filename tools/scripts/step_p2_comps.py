import unreal, json, os
OUT = os.environ["DVOR_OUT"]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {}
for a in EAS.get_all_level_actors():
    fp = str(a.get_folder_path() or "")
    if "Courtyard" not in fp and "Opening" not in fp: continue
    comps = []
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        n = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1
        sm = c.static_mesh.get_name() if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh else c.get_class().get_name()
        comps.append([round(o.x), round(o.y), round(o.z), round(e.x), round(e.y), round(e.z), n, sm])
    l = a.get_actor_location(); r = a.get_actor_rotation()
    res[a.get_actor_label()] = {"f": fp, "cls": a.get_class().get_name(), "loc": [round(l.x), round(l.y), round(l.z)], "yaw": round(r.yaw), "c": comps}
json.dump(res, open(os.path.join(OUT, "comps.json"), "w"))
unreal.SystemLibrary.quit_editor()

