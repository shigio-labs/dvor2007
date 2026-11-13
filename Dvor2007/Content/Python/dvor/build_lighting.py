# -*- coding: utf-8 -*-
"""Sky / sun / clouds / fog / post-process for L_Dvor2007_P + named presets.
Overcast autumn look: SkyAtmosphere + VolumetricCloud (dense, low) + ExponentialHeightFog with
volumetric fog, real-time SkyLight, weak diffuse sun, Lumen GI+reflections, muted LUT, grain."""
import unreal
from . import config as C
from . import core as K
from . import materials as M

PRESETS = {
    # sun pitch (deg, negative = above horizon), sun lux, skylight, fog density, EV100 range, window glow, wetness, streetlights
    "overcast_day": dict(sun_pitch=-28, sun_yaw=200, sun_lux=1.5, sky=0.7, fog=0.045, ev_min=-0.5, ev_max=8.0, exp_bias=-0.65,  # stage8 gloomier (s7: 2.2/1.0/0.035/-0.35)
                         glow=0.1, wet=0.85, street=0.0, cloud_cov=0.95),  # stage8 glow 0.1 (s7 0.07)
    "dusk_evening": dict(sun_pitch=-2, sun_yaw=245, sun_lux=0.6, sky=0.6, fog=0.05, ev_min=3.0, ev_max=6.0, exp_bias=0.3,
                         glow=1.0, wet=0.9, street=1.0, cloud_cov=0.9),
    "flat_evening": dict(sun_pitch=-1, sun_yaw=245, sun_lux=0.4, sky=0.45, fog=0.05, ev_min=1.0, ev_max=4.5, exp_bias=0.5,
                         glow=1.0, wet=0.9, street=1.0, cloud_cov=0.9),
}

def build(scene=None):
    s = scene or K.Scene("Lighting")
    s.clear()
    sun = K.light(s, "LGT_Sun", unreal.DirectionalLight, (0, 0, 5000), K.R(pitch=-28, yaw=200), intensity=2.2, temperature=6800, folder="Sky")
    if sun is not None:
        c = K.comp_of(sun, unreal.DirectionalLightComponent)
        for k, v in (("atmosphere_sun_light", True), ("cast_cloud_shadows", True), ("light_source_angle", 1.5), ("atmosphere_sun_disk_color_scale", unreal.LinearColor(0, 0, 0, 1))):  # stage7: no giant sun disk (was 6.0)
            try:
                c.set_editor_property(k, v)
            except Exception as e:
                K.warn("sun prop %s: %s" % (k, e))
    sky = K.light(s, "LGT_SkyLight", unreal.SkyLight, (0, 0, 4000), folder="Sky")
    if sky is not None:
        sc = K.comp_of(sky, unreal.SkyLightComponent)
        try:
            sc.set_real_time_capture(True)
            sc.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
            sc.set_intensity(1.0)
        except Exception as e:
            K.warn("skylight: %s" % e)
    atm = K.actor_sub().spawn_actor_from_class(unreal.SkyAtmosphere, K.V(0, 0, 0), K.R())
    s.finish_actor(atm, "SKY_Atmosphere", "Sky")
    try:
        ac = K.comp_of(atm, unreal.SkyAtmosphereComponent)
        ac.set_mie_scattering_scale(0.012); ac.set_mie_anisotropy(0.6)
        ac.set_editor_property("height_fog_contribution", 1.0)
    except Exception as e:
        K.warn("atmosphere: %s" % e)
    cl = K.actor_sub().spawn_actor_from_class(unreal.VolumetricCloud, K.V(0, 0, 0), K.R())
    s.finish_actor(cl, "SKY_VolumetricCloud", "Sky")
    try:
        vc = K.comp_of(cl, unreal.VolumetricCloudComponent)
        vc.set_layer_bottom_altitude(0.8)   # km - low overcast deck
        vc.set_layer_height(3.5)
        # engine default cloud material; a dense overcast MI is optional (see Docs/README_RU.md, раздел «Картинка»)
        m = K.resolve("sky.cloud_material")
        if m is not None:
            vc.set_material(m)
    except Exception as e:
        K.warn("clouds: %s" % e)
    fog = K.actor_sub().spawn_actor_from_class(unreal.ExponentialHeightFog, K.V(0, 0, -100), K.R())
    s.finish_actor(fog, "SKY_HeightFog", "Sky")
    try:
        fc = K.comp_of(fog, unreal.ExponentialHeightFogComponent)
        fc.set_fog_density(0.035); fc.set_fog_height_falloff(0.18)
        fc.set_fog_inscattering_color(K.lc(0.42, 0.46, 0.5))
        fc.set_volumetric_fog(True); fc.set_volumetric_fog_extinction_scale(1.4)
        fc.set_volumetric_fog_albedo(unreal.Color(r=200, g=205, b=210, a=255))
        fc.set_start_distance(500.0)
    except Exception as e:
        K.warn("fog: %s" % e)
    ppv = K.actor_sub().spawn_actor_from_class(unreal.PostProcessVolume, K.V(0, 0, 0), K.R())
    s.finish_actor(ppv, "PPV_Global", "Sky")
    _post(ppv)
    apply_preset("overcast_day")
    return s

def _post(ppv):
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    def ov(name, value):
        try:
            st.set_editor_property("override_" + name, True)
        except Exception:
            pass
        try:
            st.set_editor_property(name, value)
        except Exception as e:
            K.warn("pp %s: %s" % (name, e))
    ov("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.LUMEN)
    ov("reflection_method", unreal.ReflectionMethod.LUMEN)
    ov("lumen_scene_lighting_quality", 2.0)
    ov("lumen_scene_detail", 2.0)
    ov("lumen_final_gather_quality", 2.0)
    ov("lumen_reflection_quality", 2.0)
    ov("lumen_max_roughness_to_trace_reflections", 0.45)
    ov("lumen_max_reflection_bounces", 2)
    ov("lumen_front_layer_translucency_reflections", True)
    ov("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
    ov("auto_exposure_speed_up", 2.0); ov("auto_exposure_speed_down", 1.0)
    ov("color_saturation", unreal.Vector4(0.82, 0.82, 0.82, 1.0))
    ov("color_contrast", unreal.Vector4(1.04, 1.04, 1.04, 1.0))
    ov("color_gain_shadows", unreal.Vector4(0.96, 1.0, 1.04, 1.0))      # cool shadows
    ov("color_gain_highlights", unreal.Vector4(1.03, 1.0, 0.96, 1.0))   # warm highlights
    ov("white_temp", 6200.0)
    ov("bloom_intensity", 0.35)
    ov("vignette_intensity", 0.35)
    ov("film_grain_intensity", 0.18)
    ov("motion_blur_amount", 0.25)
    lut = M.tex("T_LUT_Dvor_Muted")
    if lut is not None:
        ov("color_grading_lut", lut); ov("color_grading_intensity", 0.6)
    ov("ambient_occlusion_intensity", 0.55)
    ppv.set_editor_property("settings", st)

def _find(label):
    for a in K.actor_sub().get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None

def apply_preset(name):
    p = PRESETS[name]
    sun = _find("LGT_Sun")
    if sun:
        sun.set_actor_rotation(K.R(pitch=p["sun_pitch"], yaw=p["sun_yaw"]), False)
        K.comp_of(sun, unreal.LightComponent).set_intensity(p["sun_lux"])
    sky = _find("LGT_SkyLight")
    if sky:
        K.comp_of(sky, unreal.SkyLightComponent).set_intensity(p["sky"])   # v3: SkyLightComponent is not a LightComponent
    fog = _find("SKY_HeightFog")
    if fog:
        K.comp_of(fog, unreal.ExponentialHeightFogComponent).set_fog_density(p["fog"])
    ppv = _find("PPV_Global")
    if ppv:
        st = ppv.get_editor_property("settings")
        for k, v in (("auto_exposure_min_brightness", p["ev_min"]), ("auto_exposure_max_brightness", p["ev_max"]), ("auto_exposure_bias", p["exp_bias"])):
            try:
                st.set_editor_property("override_" + k, True); st.set_editor_property(k, v)
            except Exception as e:
                K.warn("preset %s: %s" % (k, e))
        ppv.set_editor_property("settings", st)
    for a in K.actor_sub().get_all_level_actors():
        if unreal.Name("STREETLIGHT") in a.tags:
            lc_ = K.comp_of(a, unreal.LightComponent)
            if lc_:
                lc_.set_intensity(6000.0 * p["street"])
    try:
        M.set_mpc_default("WindowGlow", p["glow"]); M.set_mpc_default("Wetness", p["wet"])
    except Exception as e:
        K.warn("mpc preset: %s" % e)
    K.log("preset applied: " + name)
