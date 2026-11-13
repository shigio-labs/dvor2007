# Stage 7: import the six CC-BY 4.0 Sketchfab props from D:\asset\stage7 (verified SHA256) + notice textures. Grok Bot 2026-11-08
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
SRC = r"D:\asset\stage7"; DST = "/Game/Dvor2007/ThirdParty/Stage7"
items = {"metal_door": "metal_door.glb", "mailboxes": "apartment_mailboxes.glb", "radiator": r"radiator_gltf\scene.gltf",
         "kitchen_cabinet": r"kitchen_cabinet_gltf\scene.gltf", "gas_stove": "gas_stove.glb", "soviet_table": "soviet_table.glb"}
res = {}
def imp(fn, dest):
    t = unreal.AssetImportTask(); t.filename = fn; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t]); return list(t.imported_object_paths or [])
for k, fn in items.items():
    dest = DST + "/" + k
    if EAL.does_directory_exist(dest) and EAL.list_assets(dest, True, False):
        res[k] = {"skipped": "exists"}
    else:
        res[k] = {"imported": imp(os.path.join(SRC, fn), dest)}
    meshes = {}
    for p in EAL.list_assets(dest, True, False):
        a = EAL.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            b = a.get_bounding_box(); sm = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            meshes[a.get_name()] = {"path": a.get_path_name(), "min": [round(v, 1) for v in (b.min.x, b.min.y, b.min.z)], "max": [round(v, 1) for v in (b.max.x, b.max.y, b.max.z)],
                                    "tris": sm.get_number_verts(a, 0), "mats": [str(m.material_interface.get_name()) if m.material_interface else None for m in a.static_materials]}
    res[k]["meshes"] = meshes
    res[k]["all"] = [str(p) for p in EAL.list_assets(dest, True, False)]
# notice / number textures
texd = r"D:\dvor2007_work\s7_tex"
if os.path.isdir(texd):
    for f in os.listdir(texd):
        if f.endswith(".png") and not EAL.does_asset_exist("/Game/Dvor2007/Textures/Generated/" + f[:-4]):
            imp(os.path.join(texd, f), "/Game/Dvor2007/Textures/Generated")
json.dump(res, open(os.path.join(OUT, "imp.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
