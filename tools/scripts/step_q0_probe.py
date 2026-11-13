import unreal, json, os, time
OUT = os.environ["DVOR_OUT"]
EAL = unreal.EditorAssetLibrary
M = "/Game/PostSovietWorld/Meshes/"
names = ["Furniture/SM_Bench_01", "Park/SM_Bench_02", "Furniture/SM_Playground_Basket", "Furniture/SM_Playground_Slide", "Furniture/SM_Sandbox",
 "Furniture/SM_Teeterboard", "Furniture/SM_Teeterboard_B", "Furniture/SM_Vertical_Stair", "Park/SM_Trashcan_01", "Park/SM_Old_Lamp_01", "Park/SM_Old_Lamp_02", "Park/SM_PilarLight_Black",
 "Furniture/SM_Fence_01", "Furniture/SM_Fence_02", "Furniture/SM_Fence_02_Pillar", "Furniture/SM_Flowerbed_01", "Furniture/SM_Gaz_Ballone_02", "Furniture/SM_Canistre",
 "Trees/SM_Birch_02", "Trees/SM_Maple_04", "Trees/SM_Maple_06", "Trees/SM_Grass_Field_02", "Trees/SM_Grass_04",
 "Veshicles/SM_Luaz_01", "Veshicles/SM_Luaz_01_Wheel", "Veshicles/SM_Luaz_01_Door_L", "Veshicles/SM_Luaz_01_Door_R"]
res = {}
for n in names:
    t = time.time()
    m = EAL.load_asset(M + n)
    if m is None:
        res[n] = None; continue
    bb = m.get_bounding_box()
    mats = []
    for sm in m.static_materials:
        mi = sm.material_interface
        tex = []
        try:
            if isinstance(mi, unreal.MaterialInstance):
                tex = ["%s=%s" % (p.parameter_info.name, p.parameter_value.get_name() if p.parameter_value else None) for p in mi.texture_parameter_values]
        except Exception as e:
            tex = [str(e)]
        mats.append([mi.get_path_name() if mi else None, tex])
    try:
        nan = m.get_editor_property("nanite_settings").enabled
    except Exception:
        nan = None
    res[n] = {"min": [bb.min.x, bb.min.y, bb.min.z], "max": [bb.max.x, bb.max.y, bb.max.z], "mats": mats, "nanite": nan, "sec": round(time.time() - t, 1),
              "lods": m.get_num_lods()}
    unreal.log("DVOR_ mesh %s %.1fs" % (n, time.time() - t))
bps = {}
for i in (1, 2, 3):
    p = "/Game/PostSovietWorld/Blueprint/Light/BP_StreetLight%d" % i
    bp = EAL.load_asset(p)
    if bp is None: continue
    cls = unreal.EditorAssetLibrary.load_blueprint_class(p)
    w = unreal.EditorLevelLibrary.get_editor_world()
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, unreal.Vector(0, 0, -50000), unreal.Rotator())
    comps = []
    for c in a.get_components_by_class(unreal.SceneComponent):
        d = {"cls": c.get_class().get_name(), "name": c.get_name(), "rel": [c.relative_location.x, c.relative_location.y, c.relative_location.z]}
        if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh:
            d["mesh"] = c.static_mesh.get_path_name()
            bb = c.static_mesh.get_bounding_box(); d["bb"] = [bb.min.z, bb.max.z, bb.max.x - bb.min.x, bb.max.y - bb.min.y]
        if isinstance(c, unreal.LightComponent):
            d["int"] = c.intensity; d["col"] = [c.light_color.r, c.light_color.g, c.light_color.b]
            d["temp"] = c.get_editor_property("temperature"); d["usetemp"] = c.get_editor_property("use_temperature")
            d["units"] = str(c.get_editor_property("intensity_units")) if hasattr(c, "intensity_units") else None
            d["att"] = c.get_editor_property("attenuation_radius")
        comps.append(d)
    bps[p] = comps
    a.destroy_actor()
json.dump({"meshes": res, "bps": bps}, open(os.path.join(OUT, "packmeshes_dvor.json"), "w"), indent=1)
unreal.log("DVOR_ probe done")
unreal.SystemLibrary.quit_editor()
