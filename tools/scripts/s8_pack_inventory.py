import unreal, json, os
OUT = os.environ["DVOR_OUT"]; EAL = unreal.EditorAssetLibrary; AR = unreal.AssetRegistryHelpers.get_asset_registry()
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem) if hasattr(unreal, "SubobjectDataSubsystem") else None
res = {}
for pack in ("SovietKitchen", "SovietFurniture", "SovietMisc", "SovietFlat"):
    d = {"meshes": {}, "bps": {}, "maps": []}
    for p in EAL.list_assets("/Game/" + pack, True, False):
        ad = EAL.find_asset_data(p); cls = str(ad.asset_class_path.asset_name) if hasattr(ad, "asset_class_path") else str(ad.asset_class)
        name = str(ad.asset_name)
        if cls == "StaticMesh":
            m = EAL.load_asset(p); b = m.get_bounding_box()
            d["meshes"][name] = {"p": str(ad.package_name), "size": [round(b.max.x - b.min.x, 1), round(b.max.y - b.min.y, 1), round(b.max.z - b.min.z, 1)],
                                 "min": [round(b.min.x, 1), round(b.min.y, 1), round(b.min.z, 1)], "tris": SMS.get_number_verts(m, 0), "lods": SMS.get_lod_count(m), "mats": len(m.static_materials),
                                 "col": SMS.get_simple_collision_count(m) if hasattr(SMS, "get_simple_collision_count") else -1}
        elif cls == "Blueprint":
            bp = EAL.load_asset(p); comps = []
            try:
                handles = SDS.k2_gather_subobject_data_for_blueprint(bp)
                for h in handles:
                    data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
                    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
                    if isinstance(obj, unreal.StaticMeshComponent) and obj.static_mesh:
                        comps.append([obj.get_name(), obj.static_mesh.get_name(), [round(v, 1) for v in (obj.relative_location.x, obj.relative_location.y, obj.relative_location.z)],
                                      [round(v, 1) for v in (obj.relative_rotation.roll, obj.relative_rotation.pitch, obj.relative_rotation.yaw)], [round(v, 2) for v in (obj.relative_scale3d.x, obj.relative_scale3d.y, obj.relative_scale3d.z)]])
                    elif obj is not None and not isinstance(obj, (unreal.Actor,)):
                        comps.append([obj.get_name(), obj.get_class().get_name()])
            except Exception as e: comps.append(["ERR", str(e)[:200]])
            d["bps"][name] = {"p": str(ad.package_name), "comps": comps}
        elif cls == "World": d["maps"].append(str(ad.package_name))
    res[pack] = d
json.dump(res, open(os.path.join(OUT, "packs.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
