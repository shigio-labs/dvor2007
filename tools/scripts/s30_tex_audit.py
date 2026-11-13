# Stage 30d (MCP, read-only): texture audit for the streaming pool.
# NPOT textures (cannot stream, often no mips), 4K textures by folder, decals, foliage, and who references the odd LUT.
import unreal, json, collections
AR = unreal.AssetRegistryHelpers.get_asset_registry()
EA = unreal.EditorAssetLibrary
flt = unreal.ARFilter(package_paths=['/Game'], recursive_paths=True, class_paths=[unreal.TopLevelAssetPath('/Script/Engine', 'Texture2D')])
assets = AR.get_assets(flt)
pow2 = lambda n: n > 0 and (n & (n - 1)) == 0
res = {'count': len(assets)}
npot = []; big = collections.Counter(); bigcount = collections.Counter(); sample_tags = None
for a in assets:
    dims = a.get_tag_value('Dimensions')
    if sample_tags is None:
        sample_tags = {}
        for t in ('Dimensions', 'Format', 'LODGroup', 'CompressionSettings', 'NeverStream', 'SRGB', 'VirtualTextureStreaming', 'MipGenSettings', 'PowerOfTwoMode'):
            sample_tags[t] = a.get_tag_value(t)
    if not dims or 'x' not in dims: continue
    try: w, h = [int(float(x)) for x in dims.split('x')[:2]]
    except Exception: continue
    path = str(a.package_name)
    grp = a.get_tag_value('LODGroup') or ''
    if not (pow2(w) and pow2(h)) and 'UI' not in grp:
        npot.append((path, w, h, grp, a.get_tag_value('NeverStream'), a.get_tag_value('VirtualTextureStreaming')))
    if max(w, h) >= 4096:
        key = '/'.join(path.split('/')[:5]); big[key] += 1; bigcount[key] += w * h
res['sample_tags'] = sample_tags
res['npot_count'] = len(npot)
res['npot'] = npot[:120]
res['k4_by_folder'] = [(k, v) for k, v in big.most_common(20)]
dec = [str(a.package_name) for a in assets if str(a.package_name).startswith('/Game/Dvor2007/Decals')]
res['decals'] = len(dec)
mega = [(str(a.package_name).split('/Megascans/')[-1], a.get_tag_value('Dimensions')) for a in assets if '/Megascans/' in str(a.package_name)]
res['megascans'] = mega
for p in ('/InterchangeAssets/Utilities/New_LUT', '/Engine/MapTemplates/Sky/DaylightAmbientCubemap', '/Engine/EditorMaterials/Dataflow/T_CheckerBoard'):
    try: res['refs ' + p.split('/')[-1]] = [str(x) for x in EA.find_package_referencers_for_asset(p, False)]
    except Exception as e: res['refs ' + p.split('/')[-1]] = 'err ' + str(e)
print('S30_TEX_AUDIT', json.dumps(res, ensure_ascii=False))
result = res
