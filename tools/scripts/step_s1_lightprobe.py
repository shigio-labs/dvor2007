import unreal, json, os
OUT = os.environ["DVOR_OUT"]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {"lights": [], "ppv": [], "mpc": {}}
for a in EAS.get_all_level_actors():
    lv = a.get_level().get_outer().get_name() if a.get_level() else "?"
    for c in a.get_components_by_class(unreal.LightComponentBase):
        l = c.get_world_location()
        d = {"lv": lv, "a": a.get_actor_label(), "cls": c.get_class().get_name(), "loc": [round(l.x), round(l.y), round(l.z)], "int": round(c.intensity, 3),
             "vis": c.is_visible()}
        try: d["units"] = str(c.get_editor_property("intensity_units")).split(".")[-1]
        except Exception: pass
        try: d["temp"] = c.get_editor_property("temperature") if c.get_editor_property("use_temperature") else None
        except Exception: pass
        try: d["att"] = round(c.get_editor_property("attenuation_radius"))
        except Exception: pass
        if isinstance(c, unreal.DirectionalLightComponent):
            r = a.get_actor_rotation(); d["rot"] = [round(r.pitch, 1), round(r.yaw, 1)]
            for k in ("light_source_angle", "atmosphere_sun_light", "atmosphere_sun_disk_color_scale"):
                try: d[k] = str(c.get_editor_property(k))
                except Exception: pass
        res["lights"].append(d)
    if isinstance(a, unreal.PostProcessVolume):
        st = a.settings; o = {"lv": lv, "a": a.get_actor_label(), "unbound": a.unbound, "prio": a.priority}
        for k in ("auto_exposure_method", "auto_exposure_min_brightness", "auto_exposure_max_brightness", "auto_exposure_bias", "bloom_intensity", "color_grading_intensity", "auto_exposure_apply_physical_camera_exposure", "local_exposure_highlight_contrast_scale"):
            try: o[k] = [st.get_editor_property("override_" + k), str(st.get_editor_property(k))]
            except Exception as e: o[k] = str(e)[:60]
        res["ppv"].append(o)
mpc = unreal.EditorAssetLibrary.load_asset("/Game/Dvor2007/Materials/MPC_Dvor") or None
if mpc:
    for p in mpc.scalar_parameters: res["mpc"][str(p.parameter_name)] = p.default_value
json.dump(res, open(os.path.join(OUT, "light.json"), "w"), indent=0)
unreal.SystemLibrary.quit_editor()
