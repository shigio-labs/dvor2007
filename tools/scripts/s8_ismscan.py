import unreal, json, os, re
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
R = []
pat = re.compile(r"_(Door|Canopy|Steps?|Stair|Plinth|Porch|EntranceLamp)", re.I)
for a in EAS.get_all_level_actors():
    l = a.get_actor_label()
    if not pat.search(l) or a.get_level().get_outer().get_name() != "L_Courtyard": continue
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        m = c.static_mesh; bb = m.get_bounding_box() if m else None
        xs = []
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True); p = t.translation; s = t.scale3d; r = t.rotation.rotator()
            ex = [(bb.max.x - bb.min.x) * s.x / 2, (bb.max.y - bb.min.y) * s.y / 2, (bb.max.z - bb.min.z) * s.z / 2] if bb else [0, 0, 0]
            xs.append([round(p.x), round(p.y), round(p.z), round(r.yaw), [round(v) for v in ex]])
        R.append([l, c.get_name(), m.get_name() if m else None, xs])
json.dump(R, open(os.path.join(OUT, "ism.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
