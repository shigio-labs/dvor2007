# Stage 36: the sign of the «НЯ!» tasting table.
import unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': []}
t = unreal.AssetImportTask()
t.filename = 'D:/dvor2007_work/gen/stand/T_NyaStand_Sign.png'
t.destination_path = '/Game/Dvor2007/Props/Beer'
t.destination_name = 'T_NyaStand_Sign'
t.automated = True; t.replace_existing = True; t.save = True
AT.import_asset_tasks([t])
a = EA.load_asset('/Game/Dvor2007/Props/Beer/T_NyaStand_Sign')
if a:
    a.set_editor_property('srgb', True)
    EA.save_loaded_asset(a, False)
    res['size'] = [a.blueprint_get_size_x(), a.blueprint_get_size_y()]
else:
    res['errors'].append('import failed')
print('S36_STAND', res)
