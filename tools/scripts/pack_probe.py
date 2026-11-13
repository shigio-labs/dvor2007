import unreal, json, os
OUT = os.environ["DVOR_OUT"]
AR = unreal.AssetRegistryHelpers.get_asset_registry()
EAL = unreal.EditorAssetLibrary
ROOT = "D:/dvor2007_work/swmp_proj/Content/"
folders = ["Meshes/Building", "Meshes/Furniture", "Meshes/Park", "Meshes/Trees", "Meshes/Veshicles", "Meshes/Sidewalk", "Blueprint/Light", "Blueprint/Environment", "Blueprint/Buildings"]
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
def pkg_file(p):
    rel = p.replace("/Game/", "")
    for ext in (".uasset", ".umap"):
        f = ROOT + rel + ext
        if os.path.exists(f): return f
    return None
cache = {}
def closure(p):
    seen = set(); st = [p]
    while st:
        x = st.pop()
        if x in seen or not x.startswith("/Game/"): continue
        seen.add(x)
        for d in (AR.get_dependencies(x, opt) or []):
            st.append(str(d))
    return seen
res = []
for fo in folders:
    for a in AR.get_assets_by_path("/Game/PostSovietWorld/" + fo, recursive=True):
        p = str(a.package_name); cls = str(a.asset_class_path.asset_name)
        if cls not in ("StaticMesh", "Blueprint"): continue
        c = closure(p)
        size = sum(os.path.getsize(pkg_file(x)) for x in c if pkg_file(x))
        r = {"pkg": p, "cls": cls, "deps": len(c), "mb": round(size / 1048576, 1)}
        if cls == "StaticMesh":
            for tg in ("ApproxSize", "Triangles", "Vertices", "Materials", "NaniteEnabled", "LODs"):
                v = a.get_tag_value(tg)
                if v: r[tg] = str(v)
        res.append(r)
    unreal.log("DVOR_ folder done " + fo)
json.dump(res, open(os.path.join(OUT, "pack_meshes.json"), "w"), indent=0)
unreal.log("DVOR_ total %d" % len(res))
unreal.SystemLibrary.quit_editor()

