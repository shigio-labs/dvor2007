import unreal as U
d=U.EditorAssetLibrary.load_asset("/Game/Dvor2007/Materials/S11/M_Dvor_GltfDefault_Nanite")
src="/InterchangeAssets/gltf/MaterialInstances/MI_Default_Opaque_DS"; dst="/Game/Dvor2007/Materials/S11/MI_Dvor_GltfOpaqueDS_Nanite"
if not U.EditorAssetLibrary.does_asset_exist(dst): U.EditorAssetLibrary.duplicate_asset(src,dst)
mi=U.EditorAssetLibrary.load_asset(dst); U.MaterialEditingLibrary.set_material_instance_parent(mi,d); U.EditorAssetLibrary.save_loaded_asset(mi,False)
for p in r"""/Game/Dvor2007/ThirdParty/Stage7/kitchen_cabinet/scene/Materials/TT_checker_2048x2048_UV_GRID
/Game/Dvor2007/ThirdParty/Stage7/mailboxes/apartment_mailboxes/Materials/PostBox
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/Domofon
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/GlavnajaDvier
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/KnopkiDomofona
/Game/Dvor2007/ThirdParty/Stage7/radiator/scene/Materials/Material""".split():
    m=U.EditorAssetLibrary.load_asset(p); U.MaterialEditingLibrary.set_material_instance_parent(m,mi); U.EditorAssetLibrary.save_loaded_asset(m,False)
    U.log("DVOR_NF %s base=%s nanite=%s"%(p.split("/")[-1],m.get_base_material().get_path_name(),m.get_base_material().get_editor_property("used_with_nanite")))
U.SystemLibrary.quit_editor()
