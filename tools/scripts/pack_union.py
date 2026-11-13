import unreal, json, os
OUT = os.environ["DVOR_OUT"]
AR = unreal.AssetRegistryHelpers.get_asset_registry()
ROOT = "D:/dvor2007_work/swmp_proj/Content/"
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
M = "/Game/PostSovietWorld/Meshes/"
sets = {
 "houseB": [M+"Building/SM_House_B_V1_Center_Dn", M+"Building/SM_House_B_V1_Center_Mid", M+"Building/SM_House_B_V1_Center_Up", M+"Building/SM_House_B_V1_Mid", M+"Building/SM_House_B_V1_Up", M+"Building/SM_House_B_Dn_V1"],
 "houseA": [M+"Building/SM_House_A_Center_Dn", M+"Building/SM_House_A_Center_Mid", M+"Building/SM_House_A_Center_Roof", M+"Building/SM_House_A_Dn", M+"Building/SM_House_A_Mid", M+"Building/SM_House_A_Roof"],
 "props": [M+"Furniture/SM_Bench_01", M+"Park/SM_Bench_02", M+"Furniture/SM_Playground_Basket", M+"Furniture/SM_Playground_Slide", M+"Furniture/SM_Sandbox", M+"Furniture/SM_Teeterboard", M+"Furniture/SM_Vertical_Stair", M+"Park/SM_Trashcan_01", M+"Park/SM_Old_Lamp_01", M+"Park/SM_PilarLight_Black", M+"Furniture/SM_Fence_01", M+"Furniture/SM_Fence_02", M+"Building/SM_Transformator_01", M+"Furniture/SM_Flowerbed_01", M+"Furniture/SM_Gaz_Ballone_02"],
 "lights": ["/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight1", "/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight2", "/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight3"],
 "trees": [M+"Trees/SM_Birch_02", M+"Trees/SM_Maple_04", M+"Trees/SM_Maple_06", M+"Trees/SM_Trees_Small_01", M+"Trees/SM_Trees_Small_02", M+"Trees/SM_Grass_Field_02"],
 "cars": [M+"Veshicles/SM_Luaz_01", M+"Park/SM_Auto"],
 "walk": [M+"Sidewalk/SM_SideWalk_S_Mid", M+"Sidewalk/SM_SideWalk_S_End", M+"Sidewalk/SM_Sidewalk_Mid"],
}
def f(p):
    for ext in (".uasset", ".umap"):
        x = ROOT + p.replace("/Game/", "") + ext
        if os.path.exists(x): return x
def closure(roots):
    seen = set(); st = list(roots)
    while st:
        x = st.pop()
        if x in seen or not x.startswith("/Game/"): continue
        seen.add(x)
        st += [str(d) for d in (AR.get_dependencies(x, opt) or [])]
    return seen
res = {}; allp = set()
for k, v in sets.items():
    c = closure(v); allp |= c
    res[k] = round(sum(os.path.getsize(f(x)) for x in c if f(x)) / 1048576, 1)
tex = []
for p in allp:
    for a in AR.get_assets_by_package_name(p):
        if str(a.asset_class_path.asset_name).startswith("Texture"):
            tex.append([p, str(a.get_tag_value("Dimensions")), round(os.path.getsize(f(p)) / 1048576, 1) if f(p) else 0])
tex.sort(key=lambda t: -t[2])
res["union_mb"] = round(sum(os.path.getsize(f(x)) for x in allp if f(x)) / 1048576, 1)
res["union_n"] = len(allp)
res["tex_top"] = tex[:40]
res["tex_n"] = len(tex)
# who references the largest textures
res["refs_top"] = {t[0]: [str(r) for r in (AR.get_referencers(t[0], opt) or [])][:6] for t in tex[:12]}
json.dump(res, open(os.path.join(OUT, "union.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
