import unreal as U, os
EAL=U.EditorAssetLibrary; AT=U.AssetToolsHelpers.get_asset_tools()
# import polyhaven gltf
tasks=[]
for n in ["russian_food_cans_01","long_life_food","food_apple_01","lemon","yellow_onion","sweet_potato"]:
    dst="/Game/Dvor2007/ThirdParty/PolyHaven/"+n
    if EAL.does_directory_exist(dst) and len(EAL.list_assets(dst))>0: continue
    t=U.AssetImportTask(); t.filename=r"D:\dvor2007_work\downloads\polyhaven\%s\%s_1k.gltf"%(n,n); t.destination_path=dst; t.automated=True; t.save=True; t.replace_existing=True
    tasks.append(t)
if tasks: AT.import_asset_tasks(tasks)
for t in tasks: U.log("DVOR_IMP %s -> %s"%(t.filename, list(t.imported_object_paths)[:6]))
def info(p):
    m=U.load_asset(p)
    if m is None: U.log("DVOR_MB MISSING %s"%p); return
    b=m.get_bounding_box(); sz=b.max-b.min
    mats=[(str(s.material_slot_name), s.material_interface.get_name() if s.material_interface else None) for s in m.static_materials]
    U.log("DVOR_MB %s min=(%.0f,%.0f,%.0f) size=(%.0f,%.0f,%.0f) nanite=%s mats=%s"%(p.split('/')[-1],b.min.x,b.min.y,b.min.z,sz.x,sz.y,sz.z,m.get_editor_property("nanite_settings").enabled,mats))
for d in ["/Game/PostSovietWorld/Meshes","/Game/SovietFlat/Meshes/Objects","/Game/Dvor2007/ThirdParty/PolyHaven"]:
    for a in EAL.list_assets(d,True,False):
        o=U.load_asset(a)
        if isinstance(o,U.StaticMesh): info(a.split('.')[0])
for p in ["/Game/SovietFlat/Materials/Walls/M_Wallpaper01","/Game/SovietFlat/Materials/Walls/M_Wallpaper04"]:
    m=U.load_asset(p); U.log("DVOR_MB mat %s %s"%(p, m.get_class().get_name() if m else None))
U.SystemLibrary.quit_editor()
