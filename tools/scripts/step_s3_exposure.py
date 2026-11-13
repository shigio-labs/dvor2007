# Stage 7a: exposure / light balance + oversized leaf decals (Grok Bot 2026-11-08). Re-runnable (sets absolute values).
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
P = json.loads(os.environ.get("DVOR_EXPO", "{}"))
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
from dvor import core as K, materials as M
res = {"log": []}
def log(s): res["log"].append(s); unreal.log("DVOR_S3 " + s)
OUT_BIAS = P.get("out_bias", -1.0); OUT_MIN = P.get("out_min", 0.0); OUT_MAX = P.get("out_max", 8.0)
IN_BIAS = P.get("in_bias", -0.5); IN_MIN = P.get("in_min", -1.5); IN_MAX = P.get("in_max", 5.0)
acts = EAS.get_all_level_actors()
lv = lambda a: a.get_level().get_outer().get_name() if a.get_level() else "?"
for a in acts:
    lab = a.get_actor_label()
    if isinstance(a, unreal.PostProcessVolume) and lab == "PPV_Global":
        st = a.settings
        for k, v in (("auto_exposure_bias", OUT_BIAS), ("auto_exposure_min_brightness", OUT_MIN), ("auto_exposure_max_brightness", OUT_MAX), ("bloom_intensity", 0.25)):
            st.set_editor_property("override_" + k, True); st.set_editor_property(k, v)
        a.modify(); a.set_editor_property("settings", st); log("PPV_Global bias=%s min=%s max=%s" % (OUT_BIAS, OUT_MIN, OUT_MAX))
    if lab == "LGT_Sun":
        c = a.get_component_by_class(unreal.DirectionalLightComponent); a.modify()
        for k, v in (("atmosphere_sun_disk_color_scale", unreal.LinearColor(0, 0, 0, 1)), ("light_source_angle", 1.5)):
            try: c.set_editor_property(k, v); log("sun %s set" % k)
            except Exception as e: log("sun %s FAIL %s" % (k, e))
    lc_ = a.get_component_by_class(unreal.LightComponent) if a.tags else None
    if lc_ is not None:
        if unreal.Name("STREETLIGHT_COLD") in a.tags:
            a.modify(); lc_.set_intensity(P.get("cold", 2000.0)); lc_.set_temperature(5600.0)
        elif unreal.Name("STREETLIGHT") in a.tags:
            a.modify(); lc_.set_intensity(P.get("warm", 3000.0))
    if lab.startswith("LeafDecal_") and isinstance(a, unreal.DecalActor):
        d = a.decal
        sz = d.decal_size
        if sz.y > 120:      # only once
            a.modify(); d.set_editor_property("decal_size", unreal.Vector(sz.x, max(30.0, sz.y * 0.22), max(30.0, sz.z * 0.22)))
            res["decals"] = res.get("decals", 0) + 1
try:
    M.set_mpc_default("WindowGlow", P.get("glow", 0.07)); log("WindowGlow %s" % P.get("glow", 0.07))
except Exception as e: log("mpc fail %s" % e)
M.color_mi("LampHead", (1, 0.85, 0.6), 0.3, self_illum=P.get("lamphead", 0.8))
M.color_mi("BulbGlow", (1.0, 0.82, 0.55), 0.3, wet=0, self_illum=P.get("bulb", 10.0))
# bounded interior exposure zones
zones = [("L_Flat", "EXPO_Flat", (390, 1190, -5140, -4480, 660, 965)), ("L_Courtyard", "EXPO_Stairwell", (388, 812, -5702, -4498, -20, 962))]
for lvn, lab, (x0, x1, y0, y1, z0, z1) in zones:
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == lab: EAS.destroy_actor(a)
    LES.set_current_level_by_name(lvn)
    z = EAS.spawn_actor_from_class(unreal.DvorExposureZone, unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), unreal.Rotator())
    z.set_actor_label(lab); z.set_folder_path("Dvor2007/Stage7/Exposure")
    z.set_editor_property("extent", unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
    for k, v in (("exposure_bias", IN_BIAS), ("ev_min", IN_MIN), ("ev_max", IN_MAX), ("priority", 1.0), ("blend_radius", 40.0)):
        z.set_editor_property(k, v)
    z.set_actor_location(z.get_actor_location(), False, False)
    log("zone %s in %s" % (lab, lvn))
res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(os.path.join(OUT, "s3.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()

