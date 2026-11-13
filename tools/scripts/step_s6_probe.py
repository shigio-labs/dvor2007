import unreal, json, os
OUT = os.environ["DVOR_OUT"]; EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
r = {"hist": {}, "near": []}
def hist(path):
    m = EAL.load_asset(path); d = m.get_static_mesh_description(0); n = d.get_vertex_count()
    pts = [d.get_vertex_position(unreal.VertexID(i)) for i in range(n)]
    out = {"n": n}
    for ax in "xyz":
        vs = sorted(getattr(p, ax) for p in pts); lo, hi = vs[0], vs[-1]; bins = [0] * 8
        for v in vs: bins[min(7, int((v - lo) / max(1e-3, hi - lo) * 8))] += 1
        out[ax] = [round(lo, 1), round(hi, 1), bins]
    return out
for p in ["gas_stove/Object_6", "kitchen_cabinet/Object_4", "soviet_table/Stol_Stol_0", "mailboxes/defaultMaterial", "radiator/Object_10"]:
    try: r["hist"][p] = hist("/Game/Dvor2007/ThirdParty/Stage7/" + p)
    except Exception as e: r["hist"][p] = str(e)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
for a in EAS.get_all_level_actors():
    o, e = a.get_actor_bounds(False)
    if 380 < o.x < 700 and -4560 < o.y < -4300 and o.z < 450 and e.x < 400:
        r["near"].append([a.get_actor_label(), a.get_class().get_name(), a.get_level().get_outer().get_name(), [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)]])
    if isinstance(a, unreal.DvorDoor):
        r.setdefault("doors", []).append([a.get_actor_label(), a.get_level().get_outer().get_name(), str(a.get_actor_location()), str(a.get_actor_rotation()), str(a.get_editor_property("leaf_size")), a.get_editor_property("open_angle")])
json.dump(r, open(os.path.join(OUT, "p2.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
