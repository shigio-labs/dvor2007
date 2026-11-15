# Realism trial (read-only): what the light and the air of the game are made of now.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\look_survey.py -Mark LOOK_
#   -> D:\dvor2007_work\auto\look_survey.json : the sky, the fog, the sun / moon, the post-process volumes and every lamp
#      of all loaded levels with the numbers that decide the look.
import json
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {'fog': [], 'sky': [], 'sun': [], 'atmo': [], 'clouds': [], 'pp': [], 'lamps': [], 'other': {}}


def lvl_of(a):
    try:
        return a.get_outer().get_outer().get_name()
    except Exception:
        return '?'


def col(c):
    try:
        return [round(c.r, 3), round(c.g, 3), round(c.b, 3)]
    except Exception:
        return str(c)


def props(obj, names):
    d = {}
    for n in names:
        try:
            v = obj.get_editor_property(n)
        except Exception:
            continue
        if isinstance(v, (unreal.LinearColor, unreal.Color)):
            v = col(v)
        elif isinstance(v, (int, float, bool, str)):
            v = round(v, 4) if isinstance(v, float) else v
        else:
            v = str(v)
        d[n] = v
    return d


def where(a):
    l = a.get_actor_location()
    r = a.get_actor_rotation()
    return {'label': a.get_actor_label(), 'level': lvl_of(a), 'loc': [round(l.x), round(l.y), round(l.z)], 'rot': [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)],
            'hidden': bool(a.is_hidden_ed())}


PP_KEYS = ['auto_exposure_method', 'auto_exposure_bias', 'auto_exposure_min_brightness', 'auto_exposure_max_brightness', 'bloom_intensity', 'bloom_threshold',
           'film_grain_intensity', 'vignette_intensity', 'scene_fringe_intensity', 'color_saturation', 'color_contrast', 'color_gamma', 'color_gain', 'color_offset',
           'white_temp', 'white_tint', 'film_slope', 'film_toe', 'film_shoulder', 'ambient_occlusion_intensity', 'lumen_scene_lighting_quality',
           'lumen_final_gather_quality', 'dynamic_global_illumination_method', 'reflection_method', 'motion_blur_amount', 'lens_flare_intensity',
           'depth_of_field_fstop', 'local_exposure_highlight_contrast_scale', 'local_exposure_shadow_contrast_scale']
kinds = {}
for a in EAS.get_all_level_actors():
    cn = a.get_class().get_name()
    kinds[cn] = kinds.get(cn, 0) + 1
    if isinstance(a, unreal.ExponentialHeightFog):
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        d = where(a)
        d.update(props(c, ['fog_density', 'fog_height_falloff', 'fog_inscattering_luminance', 'fog_inscattering_color', 'fog_max_opacity', 'start_distance', 'fog_cutoff_distance',
                           'directional_inscattering_exponent', 'directional_inscattering_start_distance', 'directional_inscattering_luminance', 'directional_inscattering_color',
                           'volumetric_fog', 'volumetric_fog_scattering_distribution', 'volumetric_fog_albedo', 'volumetric_fog_emissive', 'volumetric_fog_extinction_scale',
                           'volumetric_fog_distance', 'volumetric_fog_start_distance', 'volumetric_fog_near_fade_in_distance', 'volumetric_fog_static_lighting_scattering_intensity',
                           'sky_atmosphere_ambient_contribution_color_scale', 'second_fog_data', 'visible']))
        out['fog'].append(d)
    elif isinstance(a, unreal.SkyLight):
        c = a.get_component_by_class(unreal.SkyLightComponent)
        d = where(a)
        d.update(props(c, ['intensity', 'light_color', 'real_time_capture', 'source_type', 'cubemap', 'lower_hemisphere_is_black', 'lower_hemisphere_color', 'cast_shadows',
                           'volumetric_scattering_intensity', 'indirect_lighting_intensity', 'visible', 'mobility']))
        out['sky'].append(d)
    elif isinstance(a, unreal.DirectionalLight):
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        d = where(a)
        d.update(props(c, ['intensity', 'light_color', 'temperature', 'use_temperature', 'cast_shadows', 'atmosphere_sun_light', 'atmosphere_sun_light_index',
                           'volumetric_scattering_intensity', 'indirect_lighting_intensity', 'light_source_angle', 'visible', 'mobility', 'cast_cloud_shadows']))
        out['sun'].append(d)
    elif cn == 'SkyAtmosphere':
        c = a.get_component_by_class(unreal.SkyAtmosphereComponent)
        d = where(a)
        d.update(props(c, ['rayleigh_scattering_scale', 'mie_scattering_scale', 'mie_absorption_scale', 'mie_anisotropy', 'multi_scattering_factor', 'sky_luminance_factor',
                           'aerial_pespective_view_distance_scale', 'height_fog_contribution', 'visible']))
        out['atmo'].append(d)
    elif cn == 'VolumetricCloud':
        out['clouds'].append(where(a))
    elif isinstance(a, unreal.PostProcessVolume):
        d = where(a)
        d.update(props(a, ['unbound', 'enabled', 'priority', 'blend_weight', 'blend_radius']))
        s = a.get_editor_property('settings')
        on = {}
        for k in PP_KEYS:
            try:
                if s.get_editor_property('override_' + k):
                    v = s.get_editor_property(k)
                    on[k] = col(v) if isinstance(v, (unreal.LinearColor, unreal.Vector4)) else (round(v, 4) if isinstance(v, float) else str(v))
            except Exception:
                pass
        d['settings_on'] = on
        try:
            d['blendables'] = [str(b.object.get_name()) + ':' + str(round(b.weight, 2)) for b in s.get_editor_property('weighted_blendables').array]
        except Exception as e:
            d['blendables'] = 'n/a ' + str(e)[:60]
        out['pp'].append(d)
    else:
        for c in a.get_components_by_class(unreal.LocalLightComponent):
            d = where(a)
            d['comp'] = c.get_class().get_name()
            d.update(props(c, ['intensity', 'intensity_units', 'light_color', 'temperature', 'use_temperature', 'attenuation_radius', 'source_radius', 'cast_shadows',
                               'volumetric_scattering_intensity', 'indirect_lighting_intensity', 'outer_cone_angle', 'inner_cone_angle', 'visible', 'mobility',
                               'use_inverse_squared_falloff', 'specular_scale']))
            out['lamps'].append(d)
out['other'] = {k: v for k, v in sorted(kinds.items(), key=lambda kv: -kv[1])[:40]}
json.dump(out, open(r'D:\dvor2007_work\auto\look_survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
unreal.log('LOOK_ fog=%d sky=%d sun=%d atmo=%d clouds=%d pp=%d lamps=%d' % (len(out['fog']), len(out['sky']), len(out['sun']), len(out['atmo']), len(out['clouds']), len(out['pp']), len(out['lamps'])))
