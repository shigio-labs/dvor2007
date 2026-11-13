import unreal, json, os
OUT = os.environ["DVOR_OUT"]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {"ism": [], "sm": []}
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if not (lab.startswith("Block_A_West") or "Op_" in lab or "Hall_" in lab or "Wall" in lab): continue
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        mb = c.static_mesh.get_bounding_box() if c.static_mesh else None
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            l = t.translation; s = t.scale3d
            if not (700 < l.x < 1250 and l.z > 550 and l.z < 1100 and l.y > -5800): continue
            # world AABB approx from mesh bounds * scale (yaw-only rotations)
            ext = [(mb.max.x - mb.min.x) * abs(s.x) / 2, (mb.max.y - mb.min.y) * abs(s.y) / 2, (mb.max.z - mb.min.z) * abs(s.z) / 2] if mb else [0, 0, 0]
            res["ism"].append([lab, c.static_mesh.get_name() if c.static_mesh else None, i, [round(l.x), round(l.y), round(l.z)], [round(v) for v in ext], round(t.rotation.rotator().yaw)])
    if not a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        o, e = a.get_actor_bounds(False)
        if o.x + e.x > 780 and o.x - e.x < 1200 and o.z + e.z > 600 and o.z - e.z < 1000 and o.y - e.y < -4400:
            res["sm"].append([lab, a.get_level().get_outer().get_name(), str(a.get_folder_path()), [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)]])
json.dump(res, open(os.path.join(OUT, "kit.json"), "w"), indent=0)
unreal.SystemLibrary.quit_editor()
