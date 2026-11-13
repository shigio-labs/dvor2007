import unreal as U, json, os, sys
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
jobs=json.load(open("D:/dvor2007_work/cars/ue_jobs.json"))
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary
res={}
for j in jobs:
    dest=j["dest"]
    if j.get("reimport_clean") and EAL.does_directory_exist(dest):
        EAL.delete_directory(dest)
    t=U.AssetImportTask(); t.filename=j["file"]; t.destination_path=dest; t.automated=True; t.replace_existing=True; t.save=False
    AT.import_asset_tasks([t])
    paths=EAL.list_assets(dest, recursive=True, include_folder=False)
    info={"imported":list(t.imported_object_paths),"meshes":{},"mats":{}}
    for p in paths:
        a=EAL.load_asset(p)
        if isinstance(a,U.StaticMesh):
            ns=a.get_editor_property("nanite_settings")
            if ns.enabled:
                ns.enabled=False; a.set_editor_property("nanite_settings",ns)
            b=a.get_bounding_box()
            info["meshes"][a.get_name()]={"min":[round(b.min.x,1),round(b.min.y,1),round(b.min.z,1)],"max":[round(b.max.x,1),round(b.max.y,1),round(b.max.z,1)],"tris":a.get_num_triangles(0),"mats":[ (s.material_slot_name and str(s.material_slot_name), s.material_interface.get_path_name() if s.material_interface else None) for s in a.static_materials]}
        elif isinstance(a,U.MaterialInstanceConstant):
            tex=[[str(v.parameter_info.name), v.parameter_value.get_name() if v.parameter_value else None] for v in a.texture_parameter_values]
            vec=[[str(v.parameter_info.name),[round(v.parameter_value.r,2),round(v.parameter_value.g,2),round(v.parameter_value.b,2),round(v.parameter_value.a,2)]] for v in a.vector_parameter_values]
            info["mats"][a.get_name()]={"parent":a.parent.get_path_name() if a.parent else None,"tex":tex,"vec":vec}
        elif isinstance(a,U.Material):
            info["mats"][a.get_name()]={"parent":"(Material)"}
    EAL.save_directory(dest, only_if_is_dirty=False, recursive=True)
    res[j["name"]]=info
json.dump(res,open(os.path.join(OUT,"import_result.json"),"w"),indent=1)
