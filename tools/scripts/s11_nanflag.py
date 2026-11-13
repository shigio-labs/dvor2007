import unreal as U
L=r"""/Game/Dvor2007/Materials/Instances/MI_Col_S7_BathDoorPaint
/Game/Dvor2007/Materials/S11/MI_S11_CarBottom
/Game/Dvor2007/Materials/S11/MI_S11_CarDetails
/Game/Dvor2007/Materials/S11/MI_S11_CarGlass
/Game/Dvor2007/Materials/S11/MI_S11_CarInterior
/Game/Dvor2007/Materials/S11/MI_S11_CarLens
/Game/Dvor2007/Materials/S11/MI_S11_Paint_Beige
/Game/Dvor2007/Materials/S11/MI_S11_Paint_Black
/Game/Dvor2007/Materials/S11/MI_S11_Paint_Cherry
/Game/Dvor2007/Materials/S11/MI_S11_Paint_DarkGreen
/Game/Dvor2007/Materials/S11/MI_S11_Paint_PaleBlue
/Game/Dvor2007/Materials/S11/MI_S11_Paint_White
/Game/Dvor2007/Materials/S11/MI_S11_Vaz2104_Body
/Game/Dvor2007/ThirdParty/Stage7/kitchen_cabinet/scene/Materials/TT_checker_2048x2048_UV_GRID
/Game/Dvor2007/ThirdParty/Stage7/mailboxes/apartment_mailboxes/Materials/PostBox
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/Domofon
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/GlavnajaDvier
/Game/Dvor2007/ThirdParty/Stage7/metal_door/metal_door/Materials/KnopkiDomofona
/Game/Dvor2007/ThirdParty/Stage7/radiator/scene/Materials/Material
/Game/Dvor2007/ThirdParty/vintage_electric_kettle/vintage_electric_kettle_glass
/Game/Dvor2007/ThirdParty/vintage_electric_kettle/vintage_electric_kettle""".split()
bases={}; mis=[]
for p in L:
    m=U.EditorAssetLibrary.load_asset(p)
    if m is None: U.log("DVOR_NF missing %s"%p); continue
    if isinstance(m,U.MaterialInstance): mis.append(m); b=m.get_base_material()
    else: b=m
    bases[b.get_path_name()]=b
for k,b in bases.items():
    had=b.get_editor_property("used_with_nanite")
    b.set_editor_property("used_with_nanite",True)
    U.MaterialEditingLibrary.recompile_material(b)
    U.EditorAssetLibrary.save_loaded_asset(b,False)
    U.log("DVOR_NF base %s had=%s now=%s"%(k,had,b.get_editor_property("used_with_nanite")))
for m in mis:
    U.MaterialEditingLibrary.update_material_instance(m); U.EditorAssetLibrary.save_loaded_asset(m,False)
U.log("DVOR_NF done bases=%d mis=%d"%(len(bases),len(mis)))
U.SystemLibrary.quit_editor()
