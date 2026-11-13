import unreal as U, os
OUT=r"D:\dvor2007_work\s11\tex"; os.makedirs(OUT,exist_ok=True)
for n in ["T_Panel_515_W1_0","T_Panel_515_BD_0","T_Panel_515_BL_0","T_Panel_464_W2_0","T_Panel_P44_W1_0","T_Panel_515_ST_0"]:
    t=U.load_asset("/Game/Dvor2007/Textures/Generated/"+n)
    task=U.AssetExportTask(); task.object=t; task.filename=os.path.join(OUT,n+".png"); task.automated=True; task.prompt=False; task.replace_identical=True
    task.exporter=U.TextureExporterPNG()
    U.Exporter.run_asset_export_task(task)
U.log("DVOR_EXP done"); U.SystemLibrary.quit_editor()
