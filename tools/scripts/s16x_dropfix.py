import unreal as U
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
m=EAL.load_asset("/Game/Dvor2007/FX/Blood/M_DvorBloodDrop")
m.set_editor_property("used_with_instanced_static_meshes",True)
MEL.recompile_material(m); EAL.save_asset("/Game/Dvor2007/FX/Blood/M_DvorBloodDrop")
U.log("DVOR_S16X dropfix ism=%s"%m.get_editor_property("used_with_instanced_static_meshes"))
