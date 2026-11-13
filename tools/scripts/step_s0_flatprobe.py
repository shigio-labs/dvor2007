import unreal, json, os
OUT = os.environ["DVOR_OUT"]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {}
for a in EAS.get_all_level_actors():
    lv = a.get_level().get_outer().get_name() if a.get_level() else "?"
    fp = str(a.get_folder_path() or "")
    if lv == "L_Courtyard" and "Opening" not in fp:
        o, e = a.get_actor_bounds(False)
        if not (-200 < o.x < 1400 and -5800 < o.y < -4000): continue
    comps = []
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        if e.x < 0.5 and e.y < 0.5 and e.z < 0.5: continue
        sm = c.static_mesh.get_path_name().split(".")[-1] if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh else c.get_class().get_name()
        mats = []
        try: mats = [m.get_name() for m in c.get_materials() if m]
        except Exception: pass
        n = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1
        comps.append([round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z), sm, mats[:3], n])
    l = a.get_actor_location()
    res["%s|%s" % (lv, a.get_actor_label())] = {"f": fp, "cls": a.get_class().get_name(), "loc": [round(l.x), round(l.y), round(l.z)], "c": comps}
json.dump(res, open(os.path.join(OUT, "flat.json"), "w"), indent=0)
unreal.SystemLibrary.quit_editor()
