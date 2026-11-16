# Stage 42 (read-only), part 2: which skeleton each human mesh uses and which animations fit it.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s42_inventory2.py -Mark S42I_
import unreal

AR = unreal.AssetRegistryHelpers.get_asset_registry()


def log(s):
    unreal.log('S42I_ ' + s)


skel_of = {}
for d in AR.get_assets_by_path('/Game', recursive=True):
    cls = str(d.asset_class_path.asset_name)
    if cls != 'SkeletalMesh':
        continue
    n = str(d.asset_name)
    if any(k in n.lower() for k in ('bear', 'cat', 'hare', 'skunk', 'fox', 'hyena', 'raccoon', 'dog', 'kickleg', 'arms')):
        continue
    sk = d.get_asset()
    s = sk.get_editor_property('skeleton')
    b = sk.get_bounds()
    log('mesh %s skeleton=%s height=%.0f path=%s' % (n, s.get_name() if s else None, b.box_extent.z * 2, str(d.package_name)))
    if s:
        skel_of.setdefault(s.get_path_name(), []).append(n)

by_skel = {}
for d in AR.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'AnimSequence'), True):
    pkg = str(d.package_name)
    if '/Furries/' in pkg or '/Anim/Lib/' in pkg:
        continue
    sk = d.get_tag_value('Skeleton')
    by_skel.setdefault(str(sk), []).append(str(d.asset_name))
for k, v in by_skel.items():
    log('skeleton %s anims %d: %s' % (k.split('.')[-1].strip("'"), len(v), ', '.join(sorted(v))[:1500]))
