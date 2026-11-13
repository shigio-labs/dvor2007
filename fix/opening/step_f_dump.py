import unreal, json, os
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []; cars = {}
for a in EAS.get_all_level_actors():
    try:
        lvl = a.get_level().get_outer().get_name()
    except Exception:
        lvl = "?"
    o, e = a.get_actor_bounds(False)
    l = a.get_actor_location()
    r = {"n": a.get_actor_label(), "c": a.get_class().get_name(), "lvl": lvl, "f": str(a.get_folder_path()),
         "loc": [round(l.x), round(l.y), round(l.z)], "bo": [round(o.x), round(o.y), round(o.z)], "be": [round(e.x), round(e.y), round(e.z)],
         "tags": [str(t) for t in a.tags]}
    comps = a.get_components_by_class(unreal.InstancedStaticMeshComponent)
    if comps: r["ism"] = sum(c.get_instance_count() for c in comps)
    rows.append(r)
    lab = a.get_actor_label()
    if lab.startswith("Car_Parked_00") or lab.startswith("Car_Parked_01") or "Walker_00" in lab or "Babushka_0_0" in lab:
        cl = []
        for c in a.get_components_by_class(unreal.SceneComponent):
            d = {"c": c.get_class().get_name(), "n": c.get_name(), "rel": str(c.get_editor_property("relative_location")), "rot": str(c.get_editor_property("relative_rotation")), "w": str(c.get_world_location())}
            if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh: d["mesh"] = c.static_mesh.get_path_name()
            cl.append(d)
        cars[lab] = cl
json.dump({"actors": rows, "detail": cars}, open(os.path.join(OUT, "scene_dump.json"), "w", encoding="utf-8"), ensure_ascii=False)
unreal.log("DVOR_DUMP actors=%d" % len(rows))
unreal.SystemLibrary.quit_editor()

