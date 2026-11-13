# Stage 30d (MCP): cut texture waste without visible loss.
#  1) podyezd decals (graffiti, grime, leaks): 2048 -> 1024 max (a ~1 m decal keeps ~1 px per mm); posters untouched
#  2) Megascans autumn foliage atlases (tree leaf patches, ground leaf scatter): 4096 -> 2048 max
#  3) non-power-of-two world textures: stretch to power of two, so they stream and get mips (fixes shimmering too)
# Set S30_TEX_DRY = True in the shared globals to only list what would change.
import unreal, json
EA = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()
DRY = bool(globals().get('S30_TEX_DRY'))
pow2 = lambda n: n > 0 and (n & (n - 1)) == 0
flt = unreal.ARFilter(package_paths=['/Game'], recursive_paths=True, class_paths=[unreal.TopLevelAssetPath('/Script/Engine', 'Texture2D')])
assets = AR.get_assets(flt)
def dims(a):
    d = a.get_tag_value('Dimensions')
    try: return [int(float(x)) for x in d.split('x')[:2]]
    except Exception: return [0, 0]
MAT_CLASSES = ('Material', 'MaterialInstanceConstant', 'MaterialFunction', 'MaterialInstanceDynamic')
def used_by_materials_only(path):
    refs = [str(r) for r in EA.find_package_referencers_for_asset(path, False)]
    if not refs: return False, refs
    for r in refs:
        ad = EA.find_asset_data(r)
        cls = str(ad.asset_class_path.asset_name) if ad and ad.is_valid() else '?'
        if cls not in MAT_CLASSES: return False, refs
    return True, refs
out = {'decals': [], 'foliage': [], 'npot': [], 'npot_skipped': []}
def apply(path, **props):
    if DRY: return
    t = EA.load_asset(path); t.modify()
    for k, v in props.items(): t.set_editor_property(k, v)
    EA.save_loaded_asset(t, False)
for a in assets:
    p = str(a.package_name); w, h = dims(a); grp = a.get_tag_value('LODGroup') or ''
    if p.startswith('/Game/Dvor2007/Decals/Podyezd/') and max(w, h) > 1024:   # posters stay full size: they are read up close
        out['decals'].append(p); apply(p, max_texture_size=1024)
    elif '/Megascans/Autumn/' in p and max(w, h) > 2048 and any(k in p for k in ('Leaf', 'Leaves', 'Scatter')):
        out['foliage'].append(p); apply(p, max_texture_size=2048)
    if w and h and not (pow2(w) and pow2(h)) and 'UI' not in grp:
        ok, refs = used_by_materials_only(p)
        if ok:
            out['npot'].append((p, w, h)); apply(p, power_of_two_mode=unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO)
        else:
            out['npot_skipped'].append((p, w, h, refs[:3]))
out['counts'] = {k: len(v) for k, v in out.items()}
print('S30_TEX_FIX', json.dumps(out['counts']))
result = out
