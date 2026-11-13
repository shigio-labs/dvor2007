import unreal, json, os
OUT = os.environ["DVOR_OUT"]
AR = unreal.AssetRegistryHelpers.get_asset_registry()
ROOT = "D:/dvor2007_work/swmp_proj/Content/"
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
have = set(l.strip().replace("\\", "/").rsplit(".", 1)[0] for l in open("D:/dvor2007_work/logs/swmp_migrated_files.txt", encoding="utf-8-sig") if l.strip())
def f(p):
    for ext in (".uasset", ".umap"):
        x = ROOT + p.replace("/Game/", "") + ext
        if os.path.exists(x): return x
res = {}
for bpn in ["BP_Luaz_01", "BP_Luaz", "BP_Playground_A", "BP_Playgruond_01", "BP_Playgruond_02", "BP_Teeter", "BP_Park_Auto", "Environment/BP_Bench", "BP_Karusel_02", "BP_Karusel_03", "Light/BP_Pillar"]:
    p = "/Game/PostSovietWorld/Blueprint/" + bpn
    seen = set(); st = [p]
    while st:
        x = st.pop()
        if x in seen or not x.startswith("/Game/"): continue
        seen.add(x); st += [str(d) for d in (AR.get_dependencies(x, opt) or [])]
    new = [x for x in seen if x.replace("/Game/", "") not in have]
    mb = sum(os.path.getsize(f(x)) for x in new if f(x)) / 1048576
    comps = []
    try:
        cls = unreal.EditorAssetLibrary.load_blueprint_class(p)
        a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator())
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            if c.static_mesh:
                bb = unreal.SystemLibrary.get_component_bounds(c)
                comps.append([c.static_mesh.get_name(), [round(v) for v in (c.get_world_location().x, c.get_world_location().y, c.get_world_location().z)], [round(v) for v in (bb[1].x, bb[1].y, bb[1].z)]])
        o, e = a.get_actor_bounds(False)
        ext = [round(e.x), round(e.y), round(e.z), round(o.x), round(o.y), round(o.z)]
        a.destroy_actor()
    except Exception as ex:
        ext = str(ex)
    res[bpn] = {"new_files": len(new), "new_mb": round(mb, 1), "ext": ext, "comps": comps, "new": sorted(new)}
json.dump(res, open(os.path.join(OUT, "bps.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
