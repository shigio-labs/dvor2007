# Scan trial (editor python through MCP): import the prepared scan pictures into /Game/Dvor2007/Scans.
#   megascans\ready\<Key>\T_Scan_<Key>_D.png    base colour (sRGB)
#   megascans\ready\<Key>\T_Scan_<Key>_N.png    normal map; the scans use the OpenGL green (found by scan_prep.py), Unreal
#                                               wants the other one, so the green channel is flipped at import
#   megascans\ready\<Key>\T_Scan_<Key>_ORD.png  R = ambient occlusion, G = roughness, B = height (plain numbers)
#   megascans\ready\Macro\T_Scan_Macro.png      own cloud picture for large-scale variation
# Idempotent: existing textures are re-imported in place (never deleted).
import os, json
import unreal

EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = r'D:\dvor2007_work\megascans\ready'
DST = '/Game/Dvor2007/Scans'
KEYS = ['Wallpaper', 'WoodFloor', 'Plaster', 'FloorTiles', 'ConcreteWall', 'Asphalt',
        'Ceiling', 'DecorWallpaper', 'Linoleum', 'Leaves']        # the second line: the second wave
# DVOR_SCAN_KEYS=Ceiling,Mud limits the import to those. The editor without a window cannot replace a picture that
# already exists, so there only new keys are imported.
KEYS = [k for k in os.environ.get('DVOR_SCAN_KEYS', '').split(',') if k] or KEYS
res = {'errors': [], 'textures': {}}
prep = json.load(open(os.path.join(SRC, 'scan_prep.json'), encoding='utf-8'))


def imp(path, dest):
    name = os.path.splitext(os.path.basename(path))[0]
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    AT.import_asset_tasks([t])
    a = unreal.load_asset(dest + '/' + name)
    if a is None:
        res['errors'].append('import failed: ' + path)
    return a


def setup(tex, kind, flip_green=False):
    TC = unreal.TextureCompressionSettings
    TG = unreal.TextureGroup
    if kind == 'D':
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
        tex.set_editor_property('lod_group', TG.TEXTUREGROUP_WORLD)
    elif kind == 'N':
        tex.set_editor_property('srgb', False)
        tex.set_editor_property('compression_settings', TC.TC_NORMALMAP)
        tex.set_editor_property('lod_group', TG.TEXTUREGROUP_WORLD_NORMAL_MAP)
        tex.set_editor_property('flip_green_channel', bool(flip_green))
    elif kind == 'ORD':
        tex.set_editor_property('srgb', False)
        tex.set_editor_property('compression_settings', TC.TC_MASKS)
        tex.set_editor_property('lod_group', TG.TEXTUREGROUP_WORLD)
    elif kind == 'M':
        tex.set_editor_property('srgb', False)
        tex.set_editor_property('compression_settings', TC.TC_GRAYSCALE)
        tex.set_editor_property('lod_group', TG.TEXTUREGROUP_WORLD)
    try:
        tex.set_editor_property('virtual_texture_streaming', False)
    except Exception:
        pass
    EA.save_loaded_asset(tex, False)
    return {'size': [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()], 'srgb': bool(tex.get_editor_property('srgb')),
            'compression': str(tex.get_editor_property('compression_settings')).split('.')[-1].split(':')[0],
            'flip_green': bool(tex.get_editor_property('flip_green_channel'))}


if not EA.does_directory_exist(DST):
    EA.make_directory(DST)
for k in KEYS:
    flip = prep.get(k, {}).get('normal_convention') == 'opengl'
    for kind in ('D', 'N', 'ORD'):
        p = os.path.join(SRC, k, 'T_Scan_%s_%s.png' % (k, kind))
        if not os.path.isfile(p):
            res['errors'].append('no file ' + p)
            continue
        tex = imp(p, DST + '/' + k)
        if tex:
            res['textures']['T_Scan_%s_%s' % (k, kind)] = setup(tex, kind, flip)
if not EA.does_asset_exist(DST + '/T_Scan_Macro'):
    tex = imp(os.path.join(SRC, 'Macro', 'T_Scan_Macro.png'), DST)
    if tex:
        res['textures']['T_Scan_Macro'] = setup(tex, 'M')
print('SCAN_IMPORT', json.dumps(res))
result = res
