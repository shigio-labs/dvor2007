import unreal,json
exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
m=EA.load_asset('/Game/PostSovietWorld/Meshes/SM_WallWindowWide02');t=unreal.AssetExportTask();t.object=m;t.filename='D:/dvor2007_work/auto/s29/generated/wall_window_source.fbx';t.automated=True;t.prompt=False;t.exporter=unreal.StaticMeshExporterFBX();print('EXPORTED',unreal.Exporter.run_asset_export_task(t))
