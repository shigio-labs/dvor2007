import unreal, json, os
OUT = os.environ["DVOR_OUT"]
AR = unreal.AssetRegistryHelpers.get_asset_registry()
EAL = unreal.EditorAssetLibrary
TA = unreal.TextureAssetActionsBlueprintFns
ROOT = "D:/dvor2007_work/swmp_proj/Content/"
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
M = "/Game/PostSovietWorld/Meshes/"
roots = [M+"Furniture/SM_Bench_01", M+"Park/SM_Bench_02", M+"Furniture/SM_Playground_Basket", M+"Furniture/SM_Playground_Slide", M+"Furniture/SM_Sandbox",
 M+"Furniture/SM_Teeterboard", M+"Furniture/SM_Teeterboard_B", M+"Furniture/SM_Vertical_Stair", M+"Park/SM_Trashcan_01", M+"Park/SM_Old_Lamp_01", M+"Park/SM_Old_Lamp_02", M+"Park/SM_PilarLight_Black",
 M+"Furniture/SM_Fence_01", M+"Furniture/SM_Fence_02", M+"Furniture/SM_Fence_02_Pillar", M+"Furniture/SM_Flowerbed_01", M+"Furniture/SM_Gaz_Ballone_02", M+"Furniture/SM_Canistre",
 M+"Trees/SM_Birch_02", M+"Trees/SM_Maple_04", M+"Trees/SM_Maple_06", M+"Trees/SM_Grass_Field_02", M+"Trees/SM_Grass_04",
 M+"Veshicles/SM_Luaz_01", M+"Veshicles/SM_Luaz_01_Wheel", M+"Veshicles/SM_Luaz_01_Door_L", M+"Veshicles/SM_Luaz_01_Door_R",
 "/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight1", "/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight2", "/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight3", "/Game/PostSovietWorld/Blueprint/BP_Luaz", "/Game/PostSovietWorld/Blueprint/BP_Playgruond_01", "/Game/PostSovietWorld/Blueprint/BP_Playgruond_02", "/Game/PostSovietWorld/Blueprint/Environment/BP_Bench"]
def dims_of(a):
    return str(a.get_tag_value("Dimensions")).lower().split("x")[:2]
def f(p):
    for ext in (".uasset", ".umap"):
        x = ROOT + p.replace("/Game/", "") + ext
        if os.path.exists(x): return x
seen = set(); st = list(roots)
while st:
    x = st.pop()
    if x in seen or not x.startswith("/Game/"): continue
    seen.add(x); st += [str(d) for d in (AR.get_dependencies(x, opt) or [])]
before = sum(os.path.getsize(f(x)) for x in seen if f(x))
missing = [x for x in seen if not f(x)]
DO = os.environ.get("DVOR_DO_RESIZE", "0") == "1"
log = []
if DO:
    for p in sorted(seen):
        for a in AR.get_assets_by_package_name(p):
            if str(a.asset_class_path.asset_name) != "Texture2D": continue
            try:
                w = max(int(v) for v in dims_of(a))
            except Exception:
                w = 99999
            t = None
            target0 = 1024 if ("normal" in p.lower()) and ("Building" not in p) else 2048
            if w <= target0: continue
            t = EAL.load_asset(p)
            dims = str(a.get_tag_value("Dimensions"))
            target = 1024 if ("normal" in p.lower() or "_n" == p.lower()[-2:]) and ("Building" not in p) else 2048
            r1 = TA.resize_texture_source(t, target)
            r2 = TA.convert_to8bit_texture_source(t, False)
            log.append([p, dims, target, str(r1), str(r2)])
            EAL.save_loaded_asset(t, False)
after = sum(os.path.getsize(f(x)) for x in seen if f(x))
json.dump({"n": len(seen), "before_mb": round(before / 1048576, 1), "after_mb": round(after / 1048576, 1), "missing": missing, "files": sorted(f(x) for x in seen if f(x)), "resize": log}, open(os.path.join(OUT, "sel.json"), "w"), indent=0)
unreal.log("DVOR_ sel n=%d before=%.0fMB after=%.0fMB missing=%d resized=%d" % (len(seen), before / 1048576, after / 1048576, len(missing), len(log)))
unreal.SystemLibrary.quit_editor()


