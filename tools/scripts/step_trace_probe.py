import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
w = unreal.EditorLevelLibrary.get_editor_world()
r = {}
for lab, s, e in (("apt", (560, -5045, 835), (560, -5112, 775)), ("ent", (520, -4600, 155), (520, -4495, 105))):
    hits = unreal.SystemLibrary.line_trace_multi(w, unreal.Vector(*s), unreal.Vector(*e), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    r[lab] = [[h.to_tuple()[9].get_actor_label() if h.to_tuple()[9] else None, h.to_tuple()[10].get_name() if h.to_tuple()[10] else None, h.to_tuple()[2] if False else round(h.to_tuple()[3], 1)] for h in hits]
for a in EAS.get_all_level_actors():
    if a.get_attach_parent_actor() is not None and a.get_attach_parent_actor().get_actor_label() in ("Door_Apartment", "Door_Entrance"):
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        r.setdefault("att", {})[str(c.get_collision_enabled())] = r.get("att", {}).get(str(c.get_collision_enabled()), 0) + 1
json.dump(r, open(os.path.join(OUT, "tr.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()
