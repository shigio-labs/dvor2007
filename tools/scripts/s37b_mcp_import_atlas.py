# Stage 37b (editor, through MCP): re-import the HUD icon atlas only (the stage 37 import script would also bring back
# the synthesised sounds that stage 37b replaced with recordings).
import unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
t = unreal.AssetImportTask()
t.filename = 'D:/dvor2007_work/gen/s37_hud/T_DvorHudAtlas.png'; t.destination_path = '/Game/Dvor2007/UI'; t.destination_name = 'T_DvorHudAtlas'
t.automated = True; t.replace_existing = True; t.save = True
AT.import_asset_tasks([t])
tex = EA.load_asset('/Game/Dvor2007/UI/T_DvorHudAtlas')
res = {}
if tex:
    tex.set_editor_property('srgb', True)
    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    tex.set_editor_property('never_stream', True)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    EA.save_loaded_asset(tex, False)
    res['atlas'] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
print('S37B_ATLAS', res)
result = res
