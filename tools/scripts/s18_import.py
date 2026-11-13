# -*- coding: utf-8 -*-
"""Stage 18: import the user's posters / podyezd decals / ceiling-yellowing decal that were never imported,
and build material instances for them (posters: M_Dvor_Surface, decals: M_Dvor_Decal)."""
import os
import unreal

AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary


def _import(src, dst_path):
    name = os.path.splitext(os.path.basename(src))[0]
    if EAL.does_asset_exist(dst_path + '/' + name):
        return unreal.load_asset(dst_path + '/' + name), False
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = dst_path
    t.automated = True
    t.replace_existing = False
    t.save = False
    AT.import_asset_tasks([t])
    return unreal.load_asset(dst_path + '/' + name), True


def import_dir(src_dir, dst_path, pattern_ok):
    out = {}
    for fn in sorted(os.listdir(src_dir)):
        if not fn.lower().endswith('.png') or not pattern_ok(fn):
            continue
        tex, new = _import(os.path.join(src_dir, fn), dst_path)
        if tex is None:
            print('IMPORT FAILED', fn)
            continue
        if fn.endswith('_normal.png'):
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property('srgb', False)
            tex.set_editor_property('flip_green_channel', True)
        out[os.path.splitext(fn)[0]] = tex
        if new:
            print('imported', dst_path, fn)
    return out


def mi(name, folder, parent, tex=None, scal=None, vec=None):
    path = folder + '/' + name
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
    else:
        m = AT.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property('parent', unreal.load_asset(parent))
    for k, v in (tex or {}).items():
        MEL.set_material_instance_texture_parameter_value(m, k, v)
    for k, v in (scal or {}).items():
        MEL.set_material_instance_scalar_parameter_value(m, k, float(v))
    for k, v in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v))
    MEL.update_material_instance(m)
    return m


POSTERS = import_dir(r'D:\asset\decals\posters', '/Game/Dvor2007/Decals/Posters', lambda f: f.startswith('poster_'))
for t in POSTERS.values():
    # NPOT 1536x2048: stretch to 2048x2048 so it gets mips (no shimmering on the wall)
    t.set_editor_property('power_of_two_mode', unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO)
    t.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
DECALS = import_dir(r'D:\asset\decals\podyezd', '/Game/Dvor2007/Decals/Podyezd',
                    lambda f: not f.startswith('decals_sheet'))
ROOMDEC = import_dir(r'D:\asset\textures\room\decals', '/Game/Dvor2007/Textures/Room', lambda f: True)

SURF = '/Game/Dvor2007/Materials/Master/M_Dvor_Surface'
DEC = '/Game/Dvor2007/Materials/Master/M_Dvor_Decal'
POSTER_MI = {}
for n, t in POSTERS.items():
    POSTER_MI[n] = mi('MI_S18_' + n, '/Game/Dvor2007/Materials/S18', SURF, tex={'BaseTex': t},
                      scal={'RoughMin': 0.75, 'RoughMax': 0.9, 'Specular': 0.3, 'WetResponse': 0.0},
                      vec={'Tiling': (1, 1, 0, 0)})
DECAL_MI = {}
for n, t in DECALS.items():
    if n.endswith('_normal') or 'atlas' in n:
        continue
    rough = 0.6 if n.startswith('spray') else 0.9
    DECAL_MI[n] = mi('MI_S18_Dec_' + n, '/Game/Dvor2007/Materials/S18', DEC, tex={'DecalTex': t},
                     scal={'Opacity': 1.0, 'Roughness': rough})
for n, t in ROOMDEC.items():
    DECAL_MI[n] = mi('MI_S18_Dec_' + n, '/Game/Dvor2007/Materials/S18', DEC, tex={'DecalTex': t},
                     scal={'Opacity': 0.85, 'Roughness': 0.9})
print('posters', len(POSTERS), 'poster MIs', len(POSTER_MI), 'decals', len(DECALS), 'decal MIs', len(DECAL_MI))
result = {'posters': sorted(POSTER_MI), 'decals': sorted(DECAL_MI)}
