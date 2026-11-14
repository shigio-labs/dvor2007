# Stage 37: asset thumbnails + bounds for a list of assets (read-only). The list comes from s37_thumbs.json.
import os, json, base64, unreal
OUT = r'D:\dvor2007_work\auto\s37_thumbs'
os.makedirs(OUT, exist_ok=True)
req = json.load(open(r'D:\dvor2007_work\scripts\s37_thumbs.json', encoding='utf-8'))
res = {}
for path in req:
    try:
        a = unreal.load_asset(path)
        if not a:
            res[path] = 'missing'; continue
        info = {'cls': a.get_class().get_name()}
        if isinstance(a, unreal.StaticMesh):
            b = a.get_bounds()
            info['origin'] = [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)]
            info['extent'] = [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)]
            info['mats'] = [m.material_interface.get_name() if m.material_interface else None for m in a.static_materials]
        elif isinstance(a, unreal.SkeletalMesh):
            b = a.get_bounds()
            info['origin'] = [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)]
            info['extent'] = [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)]
        r = unreal.ToolsetRegistry.execute_tool('EditorToolset.EditorAppToolset', 'CaptureAssetImage', json.dumps({'assetPath': path}))
        if r.is_complete and not r.error:
            rv = json.loads(r.value)['returnValue']
            img = rv.get('image', rv)
            p = os.path.join(OUT, path.split('/')[-1].split('.')[0] + '.png')
            with open(p, 'wb') as f:
                f.write(base64.b64decode(img['data']))
            info['png'] = p
        else:
            info['thumb_err'] = str(r.error)[:200]
        res[path] = info
    except Exception as ex:
        res[path] = 'err ' + repr(ex)[:200]
result = res
print('S37_THUMBS', len(res))
