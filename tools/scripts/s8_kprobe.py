import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
lvn = lambda a: a.get_level().get_outer().get_name()
R = {"kitchen": [], "bp": {}}
for a in EAS.get_all_level_actors():
    o, e = a.get_actor_bounds(False)
    if 800 <= o.x <= 1170 and -4910 <= o.y <= -4495 and 675 <= o.z <= 950:
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        R["kitchen"].append([a.get_actor_label(), lvn(a), [str(t) for t in a.tags][:3], c.static_mesh.get_name() if c and c.static_mesh else a.get_class().get_name(),
            [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)], c.get_collision_profile_name() if c else ""])
for bp in ("BP_FurnitureKicthen01", "BP_FurnitureKicthen02", "BP_FurnitureKicthen03", "BP_Breadbasket01"):
    cls = unreal.load_class(None, "/Game/SovietKitchen/Blueprints/%s.%s_C" % (bp, bp))
    if cls is None:
        R["bp"][bp] = "noclass"; continue
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(0, 0, -20000))
    L = []
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        rl = c.get_editor_property("relative_location"); rr = c.get_editor_property("relative_rotation")
        L.append([c.get_name(), c.static_mesh.get_name() if c.static_mesh else None, [round(rl.x,1), round(rl.y,1), round(rl.z,1)], [round(rr.roll), round(rr.pitch), round(rr.yaw)],
                  [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z + 20000), round(o.z + e.z + 20000)], c.get_collision_profile_name(), c.get_attach_parent().get_name() if c.get_attach_parent() else None])
    R["bp"][bp] = L
    EAS.destroy_actor(a)
json.dump(R, open(os.path.join(OUT, "kprobe.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()



