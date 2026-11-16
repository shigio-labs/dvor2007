# Model audit, part 2 (read-only): the pictures behind every material, taken from the asset registry (the commandlet does
# not compile materials, so "used textures" comes back empty for plain materials).
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\mdl_inventory2.py -Mark MDL2_
#   -> D:\dvor2007_work\auto\mdl_inventory_tex.json : {material path: [[texture path, width, height, compression, srgb], ...]}
import json
import unreal

AR = unreal.AssetRegistryHelpers.get_asset_registry()
d = json.load(open(r'D:\dvor2007_work\auto\mdl_inventory.json', encoding='utf-8'))
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False,
                                            include_soft_management_references=False, include_hard_management_references=False)
CLS = {}
TEX = {}


def cls_of(pkg):
    if pkg in CLS:
        return CLS[pkg]
    c = None
    try:
        ads = AR.get_assets_by_package_name(pkg)
        if ads:
            ad = ads[0]
            c = str(ad.asset_class_path.asset_name)
            if c.startswith('Texture'):
                dim = str(ad.get_tag_value('Dimensions') or '')
                w = h = 0
                if 'x' in dim:
                    try:
                        w, h = [int(x) for x in dim.split('x')[:2]]
                    except Exception:
                        pass
                TEX[pkg] = [pkg, w, h, str(ad.get_tag_value('CompressionSettings') or ''), str(ad.get_tag_value('SRGB') or '')]
    except Exception:
        pass
    CLS[pkg] = c
    return c


def deps(pkg):
    try:
        return [str(x) for x in (AR.get_dependencies(pkg, opt) or [])]
    except Exception:
        return []


out = {}
for mp in d['materials']:
    seen = set()
    texs = []
    front = [mp]
    for depth in range(4):
        nxt = []
        for p in front:
            for q in deps(p):
                if q in seen or q.startswith('/Script/'):
                    continue
                seen.add(q)
                c = cls_of(q)
                if c and c.startswith('Texture'):
                    texs.append(TEX[q])
                elif c in ('Material', 'MaterialInstanceConstant', 'MaterialFunction', 'MaterialFunctionMaterialLayer', 'MaterialFunctionMaterialLayerBlend'):
                    nxt.append(q)
        front = nxt
    out[mp] = texs
json.dump(out, open(r'D:\dvor2007_work\auto\mdl_inventory_tex.json', 'w', encoding='utf-8'), ensure_ascii=False)
unreal.log('MDL2_ materials %d, with pictures %d, textures %d' % (len(out), sum(1 for v in out.values() if v), len(TEX)))
