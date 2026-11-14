# Stage 37b (editor, through MCP): import the sounds of D:\dvor2007_work\gen\s37b_audio\out into /Game/Dvor2007/Audio/S37
# (same names as the stage 37 stand-ins are replaced in place; loops are flagged from the generators' reports).
import json, os, unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = 'D:/dvor2007_work/gen/s37b_audio/out'
res = {'errors': [], 'sounds': 0, 'loops': 0, 'new': []}
loops = set()
for rep in ('_sources.json', '_synth.json'):
    p = SRC + '/' + rep
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        for name, r in (d.get('sounds') or {}).items():
            if r.get('loop'): loops.add(name)
only = globals().get('S37B_ONLY')
for fn in sorted(os.listdir(SRC)):
    if not fn.endswith('.wav'): continue
    name = fn[:-4]
    if only and name not in only: continue
    dest = '/Game/Dvor2007/Audio/S37'
    existed = EA.does_asset_exist(dest + '/' + name)
    t = unreal.AssetImportTask()
    t.filename = SRC + '/' + fn; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(dest + '/' + name)
    if not a:
        res['errors'].append('import ' + name); continue
    a.set_editor_property('looping', name in loops)
    EA.save_loaded_asset(a, False)
    res['sounds'] += 1; res['loops'] += 1 if name in loops else 0
    if not existed: res['new'].append(name)
print('S37B_AUDIO', res)
result = res
