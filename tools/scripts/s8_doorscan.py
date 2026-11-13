import unreal, json, os, re
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
R = {"doors": [], "ism": []}
pat = re.compile(os.environ.get("DVOR_PAT", "door|entr|porch|canopy|podezd|entrance|Door|Entr|Porch|Canopy"), re.I)
for a in EAS.get_all_level_actors():
    lv = a.get_level().get_outer().get_name()
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        m = c.static_mesh.get_name() if c.static_mesh else ""
        if pat.search(m) or pat.search(c.get_name()):
            n = c.get_instance_count(); xs = []
            for i in range(n):
                t = c.get_instance_transform(i, True); l = t.translation; r = t.rotation.rotator()
                xs.append([round(l.x), round(l.y), round(l.z), round(r.yaw)])
            R["ism"].append([a.get_actor_label(), lv, c.get_name(), m, xs])
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    m = c.static_mesh.get_name() if c and c.static_mesh else a.get_class().get_name()
    if pat.search(a.get_actor_label()) or pat.search(m):
        o, e = a.get_actor_bounds(False)
        R["doors"].append([a.get_actor_label(), lv, m, [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)]])
json.dump(R, open(os.path.join(OUT, "doors.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
