# -*- coding: utf-8 -*-
"""Stage 18 / lighting pass 1: overcast autumn dusk outside, incandescent 2007 flat inside."""
import unreal

LOG.clear()


def L(lbl):
    a = one(lbl)
    if not a:
        log('missing light', lbl)
    return a


def setl(lbl, intensity=None, temp=None, white=True, radius=None, shadows=None, vol=None, src_radius=None):
    a = L(lbl)
    if not a:
        return
    c = a.light_component
    if intensity is not None:
        c.set_editor_property('intensity', float(intensity))
    if temp is not None:
        c.set_editor_property('use_temperature', True)
        c.set_editor_property('temperature', float(temp))
    if white:
        c.set_editor_property('light_color', unreal.Color(255, 255, 255, 255))
    if radius is not None and hasattr(c, 'attenuation_radius'):
        c.set_editor_property('attenuation_radius', float(radius))
    if shadows is not None:
        c.set_editor_property('cast_shadows', bool(shadows))
    if vol is not None:
        c.set_editor_property('volumetric_scattering_intensity', float(vol))
    if src_radius is not None and hasattr(c, 'source_radius'):
        c.set_editor_property('source_radius', float(src_radius))


# ------------------------------------------------------------ sky / sun / fog
sun = L('LGT_Sun').light_component
L('LGT_Sun').set_actor_rotation(R(-7, -160, 0), False)
sun.set_editor_property('intensity', 0.9)
sun.set_editor_property('use_temperature', True)
sun.set_editor_property('temperature', 7600.0)
sun.set_editor_property('light_source_angle', 35.0)
sky = L('LGT_SkyLight').light_component
sky.set_editor_property('intensity', 1.1)
sky.set_editor_property('light_color', unreal.Color(225, 235, 255, 255))
fog = L('SKY_HeightFog').component
fog.set_editor_property('fog_density', 0.022)
fog.set_editor_property('fog_height_falloff', 0.16)
fog.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(0.11, 0.125, 0.15, 1.0))
fog.set_editor_property('volumetric_fog_albedo', unreal.Color(205, 210, 220, 255))
fog.set_editor_property('volumetric_fog_extinction_scale', 1.2)
fog.set_editor_property('start_distance', 300.0)

ppv = L('PPV_Global')
s = ppv.settings
s.set_editor_property('override_auto_exposure_min_brightness', True); s.set_editor_property('auto_exposure_min_brightness', -2.2)
s.set_editor_property('override_auto_exposure_max_brightness', True); s.set_editor_property('auto_exposure_max_brightness', 8.0)
s.set_editor_property('override_auto_exposure_bias', True); s.set_editor_property('auto_exposure_bias', -0.35)
s.set_editor_property('override_white_temp', True); s.set_editor_property('white_temp', 6500.0)
s.set_editor_property('override_color_saturation', True); s.set_editor_property('color_saturation', unreal.Vector4(0.82, 0.82, 0.82, 1.0))
s.set_editor_property('override_color_gain_shadows', True); s.set_editor_property('color_gain_shadows', unreal.Vector4(0.95, 0.99, 1.06, 1.0))
s.set_editor_property('override_vignette_intensity', True); s.set_editor_property('vignette_intensity', 0.4)
ppv.set_editor_property('settings', s)

# ------------------------------------------------------------ street: sodium on poles, incandescent over the doors
for n in ['StreetLight_0%d_LGT' % i for i in range(6)]:
    setl(n, intensity=650, temp=2050, white=False, radius=1600, vol=1.6)
for n in ['LampPost_0%d_LGT' % i for i in (6, 7, 8, 9)]:
    setl(n, intensity=1300, temp=2100, white=True, radius=2200, vol=1.5)
for n in ['Block_A_West_EntranceLamp%d_LGT' % i for i in range(4)] + ['Block_B_North_EntranceLamp0_LGT', 'Block_B_North_EntranceLamp1_LGT',
          'Block_C_East_EntranceLamp0_LGT', 'Block_C_East_EntranceLamp1_LGT', 'S9_Block_D_West_EntranceLamp0_LGT', 'S9_Block_D_West_EntranceLamp1_LGT']:
    setl(n, intensity=420, temp=2700, white=True, radius=1000, vol=1.3)

# ------------------------------------------------------------ podyezd: bare 60 W bulbs, lobby fluorescent tube
for n in ['Stair_N680_Light_LGT', 'Stair_N400_Light_LGT', 'Stair_N120_Light_LGT', 'Stair_F540_Light_LGT', 'Stair_F260_Light_LGT']:
    setl(n, intensity=170, temp=2700, white=True, radius=520)
setl('Lobby_Light_LGT', intensity=150, temp=2700, white=True, radius=700)
setl('S7_LobbyTube_LGT', intensity=110, temp=4600, white=True, radius=600)

# ------------------------------------------------------------ flat: incandescent, no double orange tint
setl('LGT_Ceiling_On', intensity=230, temp=2850, white=True, radius=650, src_radius=6)
setl('LGT_DeskLamp_Spot', intensity=150, temp=2700, white=True, radius=500)
setl('LGT_DeskLamp_Bounce', intensity=25, temp=2700, white=True, radius=300, shadows=False)
setl('LGT_CRT_Glow', intensity=14, temp=7500, white=True, radius=260, shadows=False)
setl('K_Ceiling_LGT', intensity=150, temp=2800, white=True, radius=650, src_radius=5)
setl('Hall_Light_LGT', intensity=110, temp=2700, white=True, radius=520)
setl('S9_Bath_Light', intensity=120, temp=3000, white=True, radius=500)

# corridor between hall, kitchen and bathroom had no light at all
corr = one('S18_Corridor_Light_LGT', 'L_Flat')
if corr is None:
    LES.set_current_level_by_name('L_Flat')
    corr = EAS.spawn_actor_from_class(unreal.PointLight, V(985, -5018, 925), R(0, 0, 0))
    corr.set_actor_label('S18_Corridor_Light_LGT')
    corr.set_folder_path('Flat/S18/Lights')
    sock = one('Hall_Light_Socket', 'L_Flat')
    if sock:
        s2 = EAS.spawn_actor_from_object(sock.static_mesh_component.static_mesh, V(985, -5018, 945 - 6), R(0, 0, 0))
        s2.set_actor_label('S18_Corridor_Light_Socket')
        s2.set_folder_path('Flat/S18/Lights')
        s2.static_mesh_component.set_editor_property('cast_shadow', False)
        o, e = bb(s2)
        s2.set_actor_location(V(985, -5018, s2.get_actor_location().z + (945 - (o.z + e.z))), False, False)
setl('S18_Corridor_Light_LGT', intensity=70, temp=2700, white=True, radius=450)

# white balance per zone: incandescent reads warm but not orange soup
for zn, wt in (('EXPO_Flat', 4700.0), ('EXPO_Stairwell', 5000.0)):
    z = one(zn)
    if z:
        pc = z.get_component_by_class(unreal.PostProcessComponent)
        st = pc.settings
        st.set_editor_property('override_white_temp', True); st.set_editor_property('white_temp', wt)
        pc.set_editor_property('settings', st)
        log('white balance', zn, wt)

# bathroom tiles: brighter, pale
for lbl in ('S9_Bath_WestTile', 'S9_Bath_EastTile', 'S9_Bath_BackTile'):
    a = one(lbl, 'L_Flat')
    if a:
        m = a.static_mesh_component.get_material(0)
        unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(m, 'Tint', unreal.LinearColor(1.35, 1.45, 1.55, 1))
        unreal.MaterialEditingLibrary.update_material_instance(m)
log('lighting pass 1 done')
result = {'log': LOG}
