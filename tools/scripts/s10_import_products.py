import unreal as U, os, json, glob
OUT=os.environ["DVOR_OUT"]; res={}
srcs=glob.glob(r"D:\asset\products\nostalgia-25d-asset-pack-snacks-retro-items\source\*.fbx")+glob.glob(r"D:\asset\products\vintage-soviet-baking-soda-pack-low-poly-prop\source\*.fbx")
dests=["/Game/Dvor2007/ThirdParty/Products/Snacks","/Game/Dvor2007/ThirdParty/Products/Soda"]
tasks=[]
for s,d in zip(srcs,dests):
    if U.EditorAssetLibrary.does_directory_exist(d) and U.EditorAssetLibrary.list_assets(d): res[d]="exists"; continue
    t=U.AssetImportTask(); t.filename=s; t.destination_path=d; t.automated=True; t.save=True; t.replace_existing=False
    o=U.FbxImportUI(); o.import_mesh=True; o.import_as_skeletal=False; o.import_materials=True; o.import_textures=True; o.import_animations=False
    o.static_mesh_import_data.combine_meshes=False; o.static_mesh_import_data.generate_lightmap_u_vs=False; o.static_mesh_import_data.auto_generate_collision=True
    t.options=o; tasks.append(t)
U.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for d in dests:
    L=[]
    for p in U.EditorAssetLibrary.list_assets(d,True,False):
        a=U.load_asset(p)
        if isinstance(a,U.StaticMesh):
            b=a.get_bounding_box(); L.append([p.split(".")[-1],round(b.min.x,1),round(b.max.x,1),round(b.min.y,1),round(b.max.y,1),round(b.min.z,1),round(b.max.z,1),a.get_num_triangles(0) if hasattr(a,"get_num_triangles") else 0])
    res[d]=L
json.dump(res,open(os.path.join(OUT,"products.json"),"w"),indent=1,ensure_ascii=False)
U.log("DVOR_PRODUCTS "+json.dumps({k:len(v) for k,v in res.items()}))
U.SystemLibrary.quit_editor()
