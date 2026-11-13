import unreal
EA=unreal.EditorAssetLibrary
m=EA.load_asset('/Game/PostSovietWorld/Meshes/Buildings/SM_WindowWide01_Glass')
if not m:
 es=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);m=next(a for a in es.get_all_level_actors() if a.get_actor_label()=='S29_ClearWindow60').static_mesh_component.static_mesh
ex=unreal.AssetExportTask();ex.object=m;ex.filename='D:/dvor2007_work/auto/s29/generated/window_source.fbx';ex.automated=True;ex.prompt=False;ex.replace_identical=True;ex.exporter=unreal.StaticMeshExporterFBX();print(unreal.Exporter.run_asset_export_task(ex))
