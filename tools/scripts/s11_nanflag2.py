import unreal as U
src="/InterchangeAssets/gltf/M_Default"
b=U.EditorAssetLibrary.load_asset(src)
b.set_editor_property("used_with_nanite",False); U.MaterialEditingLibrary.recompile_material(b); U.EditorAssetLibrary.save_loaded_asset(b,False)
U.log("DVOR_NF engine M_Default reverted nanite=%s"%b.get_editor_property("used_with_nanite"))
dst="/Game/Dvor2007/Materials/S11/M_Dvor_GltfDefault_Nanite"
if not U.EditorAssetLibrary.does_asset_exist(dst): U.EditorAssetLibrary.duplicate_asset(src,dst)
d=U.EditorAssetLibrary.load_asset(dst); d.set_editor_property("used_with_nanite",True); U.MaterialEditingLibrary.recompile_material(d); U.EditorAssetLibrary.save_loaded_asset(d,False)
L=r"""/Game/Dvor2007/Materials/Instances/MI_Col_S7_BathDoorPaint
/Game/Dvor2007/ThirdParty/Stage7/kitchen_cabinet/scene/Materials/TT_checker_2048x2048_UV_GRID
/Game/Dvor2007/ThirdParty/Stage7/mailboxes/apartment_mailboxes/Materials/PostBox
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/Domofon
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/GlavnajaDvier
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/KnopkiDomofona
/Game/Dvor2007/ThirdParty/Stage7/radiator/scene/Materials/Material""".split()
for p in L:
    m=U.EditorAssetLibrary.load_asset(p)
    par=m.get_editor_property("parent")
    if par and par.get_path_name().startswith("/InterchangeAssets/gltf/M_Default"):
        U.MaterialEditingLibrary.set_material_instance_parent(m,d); U.EditorAssetLibrary.save_loaded_asset(m,False); U.log("DVOR_NF reparent %s"%p)
    else: U.log("DVOR_NF skip %s parent=%s base=%s"%(p, par.get_path_name() if par else None, m.get_base_material().get_path_name()))
U.SystemLibrary.quit_editor()
