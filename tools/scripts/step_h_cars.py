import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAL = unreal.EditorAssetLibrary
res = {"meshes": {}, "cars": {}}
for folder in ["/Game/Dvor2007/ThirdParty/car_vaz2104", "/Game/Dvor2007/ThirdParty/car_volga24", "/Game/Dvor2007/ThirdParty/car_vaz2107", "/Game/Dvor2007/ThirdParty/bus_paz3205"]:
    for p in EAL.list_assets(folder, recursive=False):
        a = EAL.load_asset(p.split(".")[0])
        if isinstance(a, unreal.StaticMesh):
            b = a.get_bounding_box()
            res["meshes"][a.get_path_name()] = {"min": [round(b.min.x,1), round(b.min.y,1), round(b.min.z,1)], "max": [round(b.max.x,1), round(b.max.y,1), round(b.max.z,1)],
                "mats": [m.material_interface.get_path_name() if m.material_interface else None for m in a.static_materials][:4], "nanite": a.get_editor_property("nanite_settings").enabled}
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for act in EAS.get_all_level_actors():
    lab = act.get_actor_label()
    if lab.startswith(("Car_Parked_0", "Car_Shop")) and "_" not in lab.replace("Car_Parked_", "").replace("Car_Shop_", "")[1:] or lab in ("Car_Parked_00", "Car_Parked_02", "Car_Parked_03", "Car_Parked_05", "Car_Parked_06", "Car_Shop_Beige"):
        comps = []
        for c in act.get_components_by_class(unreal.StaticMeshComponent):
            comps.append({"mesh": c.static_mesh.get_path_name() if c.static_mesh else None, "w": str(c.get_world_location()), "rot": str(c.get_world_rotation()), "scale": str(c.get_world_scale())})
        att = [x.get_actor_label() for x in act.get_attached_actors()]
        res["cars"][lab] = {"loc": str(act.get_actor_location()), "rot": str(act.get_actor_rotation()), "scale": str(act.get_actor_scale3d()), "comps": comps, "attached": att}
json.dump(res, open(os.path.join(OUT, "cars.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
