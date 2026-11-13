import unreal, json, os
OUT = os.environ["DVOR_OUT"]
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {}
for mp in ("/Game/SovietKitchen/Levels/Kitchen",):
    LES.load_level(mp); L = []
    for a in EAS.get_all_level_actors():
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        if a.get_class().get_name() in ("StaticMeshActor",) or "BP_" in a.get_class().get_name():
            o, e = a.get_actor_bounds(False); l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
            L.append([a.get_actor_label(), a.get_class().get_name(), c.static_mesh.get_name() if c and c.static_mesh else "", [round(l.x), round(l.y), round(l.z)], [round(r.roll), round(r.pitch), round(r.yaw)], [round(s.x, 2), round(s.y, 2), round(s.z, 2)],
                      [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)]])
        elif "Light" in a.get_class().get_name():
            lc = a.get_component_by_class(unreal.LightComponent); l = a.get_actor_location()
            L.append([a.get_actor_label(), a.get_class().get_name(), "", [round(l.x), round(l.y), round(l.z)], round(lc.intensity, 1) if lc else 0, str(lc.get_editor_property("intensity_units")) if lc and hasattr(lc, "intensity_units") else ""])
    res[mp] = L
json.dump(res, open(os.path.join(OUT, "kitmap.json"), "w"), indent=0)
unreal.SystemLibrary.quit_editor()
