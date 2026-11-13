# Stage 8 outdoor mood: gloomier autumn day with local light pools. Absolute values (re-runnable), before/after logged. Indoor exposure zones untouched.
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
P = json.loads(os.environ.get("DVOR_S8L", "{}"))
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
from dvor import materials as M
res = {"log": []}
def log(s): res["log"].append(s)
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if isinstance(a, unreal.PostProcessVolume) and lab == "PPV_Global":
        st = a.settings; b0 = st.auto_exposure_bias
        st.set_editor_property("override_auto_exposure_bias", True); st.set_editor_property("auto_exposure_bias", P.get("bias", -0.65))
        a.modify(); a.set_editor_property("settings", st); log("PPV_Global bias %.2f -> %.2f" % (b0, P.get("bias", -0.65)))
    elif lab == "LGT_Sun":
        c = a.get_component_by_class(unreal.DirectionalLightComponent); i0 = c.intensity; a.modify(); c.set_intensity(P.get("sun", 1.5)); log("sun %.2f -> %.2f" % (i0, P.get("sun", 1.5)))
    elif lab == "LGT_SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent); i0 = c.intensity; a.modify(); c.set_intensity(P.get("sky", 0.7)); log("sky %.2f -> %.2f" % (i0, P.get("sky", 0.7)))
    elif isinstance(a, unreal.ExponentialHeightFog):
        c = a.component; d0 = c.fog_density; a.modify(); c.set_fog_density(P.get("fog", 0.045)); log("fog %s %.4f -> %.4f" % (lab, d0, P.get("fog", 0.045)))
    elif "_EntranceLamp" in lab and lab.endswith("_LGT"):
        c = a.get_component_by_class(unreal.SpotLightComponent); i0 = c.intensity; a.modify()
        c.set_intensity(P.get("entr", 700.0)); c.set_attenuation_radius(P.get("entr_att", 1100.0)); c.set_temperature(2900.0)
        c.set_editor_property("outer_cone_angle", 62.0); c.set_editor_property("inner_cone_angle", 20.0)
        log("%s %.0f -> %.0f cd" % (lab, i0, P.get("entr", 700.0)))
try: M.set_mpc_default("WindowGlow", P.get("glow", 0.1)); log("WindowGlow -> %s" % P.get("glow", 0.1))
except Exception as e: log("mpc fail %s" % e)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(os.path.join(OUT, "s8_light.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
