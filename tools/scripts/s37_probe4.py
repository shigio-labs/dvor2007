# Stage 37: read-only - static meshes available under a few folders (path, size) for the dressing scripts.
import unreal, json
ar = unreal.AssetRegistryHelpers.get_asset_registry()
res = {}
for root in ('/Game/Dvor2007/ThirdParty/plastic_crate_01', '/Game/Dvor2007/ThirdParty/Meshy/Room', '/Game/Dvor2007/ThirdParty/Meshy/Podyezd', '/Game/SovietMisc/Meshes', '/Game/SovietKitchen/Meshes/Objects',
             '/Game/Dvor2007/ThirdParty/Wave2', '/Game/Dvor2007/ThirdParty/cigarette_pack', '/Game/Dvor2007/ThirdParty/metal_trash_can', '/Game/Dvor2007/ThirdParty/modular_electricity_poles',
             '/Game/Dvor2007/ThirdParty/Megascans', '/Game/Dvor2007/ThirdParty/Products', '/Game/Dvor2007/Environment', '/Game/Dvor2007/Prologue29', '/Game/Dvor2007/Yard30', '/Game/Dvor2007/Decals',
             '/Game/Dvor2007/Materials/Decals', '/Game/Dvor2007/ThirdParty/prop_bus_shelter_ussr'):
    rows = []
    for d in ar.get_assets_by_path(root, recursive=True):
        cls = str(d.asset_class_path.asset_name)
        if cls == 'StaticMesh':
            a = d.get_asset(); b = a.get_bounds()
            rows.append('%s [%d %d %d]' % (str(d.package_name), round(b.box_extent.x * 2), round(b.box_extent.y * 2), round(b.box_extent.z * 2)))
        elif cls in ('Material', 'MaterialInstanceConstant') and ('ecal' in str(d.package_name) or 'Sign' in str(d.asset_name) or 'Notice' in str(d.asset_name) or 'raff' in str(d.asset_name)):
            rows.append('MAT ' + str(d.package_name))
    res[root] = rows
# decal materials anywhere in the project
dm = []
for d in ar.get_assets_by_path('/Game/Dvor2007', recursive=True):
    cls = str(d.asset_class_path.asset_name)
    n = str(d.asset_name)
    if cls in ('Material', 'MaterialInstanceConstant') and any(k in n.lower() for k in ('decal', 'graf', 'tag_', 'marker', 'chalk', 'notice', 'poster', 'litter', 'leak', 'grime', 'puddle', 'sign_')):
        dm.append(str(d.package_name))
res['decal_mats'] = sorted(dm)
json.dump(res, open(r'D:\dvor2007_work\auto\s37_probe4.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: len(v) for k, v in res.items()}
print('S37_PROBE4')
