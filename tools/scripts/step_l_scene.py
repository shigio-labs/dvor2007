import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
cars = {}
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label(); fp = str(a.get_folder_path())
    o, e = a.get_actor_bounds(False)
    if not (-6000 < o.x < 9500 and -6000 < o.y < 7000): continue
    if "Leaves" in fp or lab.startswith("Leaf"): continue
    rows.append([lab, fp, a.get_class().get_name(), round(o.x), round(o.y), round(o.z), round(e.x), round(e.y), round(e.z), bool(a.is_hidden_ed()) if hasattr(a, "is_hidden_ed") else None])
    if lab.startswith(("Car_", "Traffic_")):
        cs = []
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            cs.append([c.get_name(), c.static_mesh.get_name() if c.static_mesh else None, [c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]])
        cars[lab] = {"loc": [round(a.get_actor_location().x), round(a.get_actor_location().y), round(a.get_actor_location().z)], "yaw": round(a.get_actor_rotation().yaw), "scale": a.get_actor_scale3d().x, "parent": a.get_attach_parent_actor().get_actor_label() if a.get_attach_parent_actor() else None, "comps": cs}
json.dump({"rows": rows, "cars": cars}, open(os.path.join(OUT, "scene.json"), "w"))
unreal.SystemLibrary.quit_editor()
