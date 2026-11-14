# Stage 37 (editor, through MCP): import the synthesised sounds and the HUD icon atlas, pick up the copied pack props.
#   /Game/Dvor2007/Audio/S37/S37_*       sound waves (loops flagged from the generator's report)
#   /Game/Dvor2007/UI/T_DvorHudAtlas     HUD icons (UI group, never streamed)
import json, os, unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': [], 'sounds': 0, 'loops': 0}

def imp(src, dest, name):
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(dest + '/' + name)
    if not a: res['errors'].append('import ' + name)
    return a

SRC = r'D:\dvor2007_work\gen\s37_audio\out'
LOOPS = set('S37_' + n for n in 'PhoneBuzz TvWall ClockTick FridgeHum TapDrip MusicWindow RadioKitchen Football RainOut RainIn CarAlarm Transformer LampBuzz CarLoop HoodTick'.split())
only = globals().get('S37_ONLY_SOUNDS')
for fn in sorted(os.listdir(SRC)):
    if not fn.endswith('.wav'): continue
    name = fn[:-4]
    if only and name not in only: continue
    a = imp(os.path.join(SRC, fn).replace('\\', '/'), '/Game/Dvor2007/Audio/S37', name)
    if not a: continue
    loop = name in LOOPS
    a.set_editor_property('looping', loop)
    EA.save_loaded_asset(a, False)
    res['sounds'] += 1; res['loops'] += 1 if loop else 0

if not globals().get('S37_SKIP_ATLAS'):
    tex = imp('D:/dvor2007_work/gen/s37_hud/T_DvorHudAtlas.png', '/Game/Dvor2007/UI', 'T_DvorHudAtlas')
    if tex:
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        tex.set_editor_property('never_stream', True)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        EA.save_loaded_asset(tex, False)
        res['atlas'] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]

# the pack props copied on disk while the editor runs
ar = unreal.AssetRegistryHelpers.get_asset_registry()
ar.scan_paths_synchronous(['/Game/PostSovietWorld'], True)
meshes = {}
for p in ('Building/SM_Transformator_01', 'Furniture/SM_Payphone', 'Furniture/SM_Payphone_Door', 'Furniture/SM_Glassfull', 'Furniture/SM_Brick', 'Furniture/SM_Cocriete_Fence',
          'Furniture/SM_Cocriete_Fence_Pillar_01', 'Embankment/SM_Chain_01', 'RWStation/SM_RW_El_Box', 'RWStation/SM_RW_Toolbox', 'RWStation/SM_RW_Jack_Screw',
          'RWStation/SM_RW_Wrench_01', 'RWStation/SM_RW_Wrench_02', 'RWStation/SM_RW_Lamp_01'):
    a = unreal.load_asset('/Game/PostSovietWorld/Meshes/' + p)
    if not a: res['errors'].append('mesh ' + p); continue
    b = a.get_bounds()
    meshes[p.split('/')[-1]] = [round(b.origin.x), round(b.origin.y), round(b.origin.z), round(b.box_extent.x), round(b.box_extent.y), round(b.box_extent.z)]
res['meshes'] = meshes
print('S37_IMPORT', res)
result = res
