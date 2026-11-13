import unreal, json, os
OUT = os.environ["DVOR_OUT"]
SEL = os.environ.get("DVOR_SEL", "").split(",")
ROOT = os.environ.get("DVOR_ROOT", "/Game/PostSovietWorld/Meshes")
AR = unreal.AssetRegistryHelpers.get_asset_registry()
AR.search_all_assets(True)
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
allm = {str(a.asset_name): str(a.package_name) for a in AR.get_assets_by_path(ROOT, True) if str(a.asset_class_path.asset_name) in ("StaticMesh", "Blueprint")}
res = {"meshes": {}, "packages": []}
seen = set()
def walk(p):
    if p in seen or not p.startswith("/Game/"): return
    seen.add(p)
    for d in (AR.get_dependencies(p, opt) or []):
        walk(str(d))
for n in SEL:
    n = n.strip()
    if not n: continue
    pk = allm.get(n)
    if not pk:
        res["meshes"][n] = "MISSING"; continue
    walk(pk)
    a = unreal.load_asset(pk)
    if isinstance(a, unreal.StaticMesh):
        b = a.get_bounding_box()
        res["meshes"][n] = {"pkg": pk, "min": [round(b.min.x,1), round(b.min.y,1), round(b.min.z,1)], "max": [round(b.max.x,1), round(b.max.y,1), round(b.max.z,1)],
                            "mats": [str(m.material_interface.get_path_name()) if m.material_interface else None for m in a.static_materials],
                            "col": a.get_editor_property("body_setup") is not None and len(a.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("convex_elems")) + len(a.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems"))}
    else:
        res["meshes"][n] = {"pkg": pk, "class": a.get_class().get_name()}
CD = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
def psize(p):
    b = os.path.join(CD, p[6:].replace("/", os.sep))
    return sum(os.path.getsize(b + e) for e in (".uasset", ".ubulk", ".uexp") if os.path.exists(b + e))
for n in list(res["meshes"].keys()):
    v = res["meshes"][n]
    if isinstance(v, dict):
        loc = set(); stack = [v["pkg"]]
        while stack:
            p = stack.pop()
            if p in loc or not p.startswith("/Game/"): continue
            loc.add(p); stack += [str(d) for d in (AR.get_dependencies(p, opt) or [])]
        v["closure_mb"] = round(sum(psize(p) for p in loc) / 1048576.0, 1)
        v["tex"] = sorted(set(p.rsplit("/",1)[1] for p in loc if "/Textures/" in p))
res["sizes"] = {p: psize(p) for p in seen}
res["packages"] = sorted(seen)
json.dump(res, open(os.path.join(OUT, "deps.json"), "w"), indent=0)
unreal.SystemLibrary.quit_editor()


