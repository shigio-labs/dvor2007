import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
r = {}
lvn = lambda a: a.get_level().get_outer().get_name()
for a in EAS.get_all_level_actors():
    l = a.get_actor_label()
    if l in ("Door_Apartment", "Poster", "Calendar", "Op_NeighbourDoor_N400") or l.startswith(("Op_Mail", "Stair_", "Lobby_Light", "Op_Baluster", "Op_Handrail", "Op_Rail")) or "Baluster" in l or "Handrail" in l:
        o, e = a.get_actor_bounds(False); d = {"lvl": lvn(a), "cls": a.get_class().get_name(), "b": [round(o.x - e.x, 1), round(o.x + e.x, 1), round(o.y - e.y, 1), round(o.y + e.y, 1), round(o.z - e.z, 1), round(o.z + e.z, 1)], "rot": str(a.get_actor_rotation()), "scale": str(a.get_actor_scale3d())}
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        if c and c.static_mesh: d["mesh"] = c.static_mesh.get_path_name(); d["mat"] = c.get_material(0).get_name() if c.get_material(0) else None
        if l == "Door_Apartment":
            d["comps"] = {}
            for cc in a.get_components_by_class(unreal.SceneComponent):
                ob, eb, _ = unreal.SystemLibrary.get_component_bounds(cc)
                d["comps"][cc.get_name()] = [cc.get_class().get_name(), str(cc.get_world_location()), [round(ob.x - eb.x, 1), round(ob.x + eb.x, 1), round(ob.y - eb.y, 1), round(ob.y + eb.y, 1), round(ob.z - eb.z, 1), round(ob.z + eb.z, 1)]]
            for p in ("leaf_size", "open_angle", "leaf_material", "handle_material"):
                try: d[p] = str(a.get_editor_property(p))
                except Exception as ex: d[p] = "ERR " + str(ex)
        r[l] = d
tex = [str(x) for x in unreal.EditorAssetLibrary.list_assets("/Game/Dvor2007/Textures", True, False) if "/T_Sign" in str(x) or "/T_Poster" in str(x) or "/T_Notice" in str(x)]
r["_tex"] = tex
json.dump(r, open(os.path.join(OUT, "s5probe.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
