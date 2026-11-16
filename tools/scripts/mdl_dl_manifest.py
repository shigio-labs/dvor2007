# Model sourcing (2026-11-16): lists what has been downloaded (Megascans GLB files from Fab, Poly Haven glTF sets),
# renders the previews that are missing (Blender, the same light for all) and writes models\dl\manifest.json.
#   python -I mdl_dl_manifest.py [--norender]
import glob, io, json, os, re, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'D:\dvor2007_work\models'
MSDIR = r'D:\dvor2007_work\megascans'
BL = r'D:\tools\blender-4.2.23-windows-x64\blender.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
NOR = '--norender' in sys.argv
# per-model camera: flat things are looked at from above, long things from further round
OPT = {'historic_bazaar_rug_fabric_old_02': {'el': 38}, 'wrinkled_tarp': {'el': 30}, 'modular_chainlink_fence': {'az': [20, 200]}, 'mounted_fluorescent_lights': {'el': -18, 'az': [35, 215]}}


def slug(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')


batch = []
for f in glob.glob(os.path.join(ROOT, 'api', 'ms_batch*.json')):
    batch += json.load(io.open(f, encoding='utf-8'))
by_slug = {slug(b['name']): b for b in batch}
PH = json.load(io.open(os.path.join(ROOT, 'api', 'polyhaven_models.json'), encoding='utf-8'))
items = []
for f in sorted(glob.glob(os.path.join(MSDIR, '*_high.glb'))):
    base = os.path.basename(f)
    stem = re.sub(r'_[a-z0-9]+_high\.glb$', '', base)
    # Quixel glues some words in file names ("abandonedfactory"): compare without the underscores
    b = by_slug.get(stem) or next((v for k, v in by_slug.items() if k.replace('_', '') == stem.replace('_', '')), None)
    items.append({'src': 'ms', 'id': b['uid'] if b else None, 'name': b['name'] if b else stem, 'slug': stem, 'file': f, 'files': [[base, os.path.getsize(f)]],
                  'bytes': os.path.getsize(f), 'license': 'Fab Standard License (Megascans, бесплатно)', 'author': 'Quixel Megascans',
                  'url': ('https://www.fab.com/listings/' + b['uid']) if b else ''})
for d in sorted(glob.glob(os.path.join(ROOT, 'dl', 'ph', '*'))):
    aid = os.path.basename(d)
    g = glob.glob(os.path.join(d, '*.gltf'))
    if not g:
        continue
    total = 0
    n = 0
    for r, _ds, fs in os.walk(d):
        for x in fs:
            total += os.path.getsize(os.path.join(r, x))
            n += 1
    meta = PH.get(aid) or {}
    items.append({'src': 'ph', 'id': aid, 'name': meta.get('name') or aid, 'slug': slug(aid), 'file': g[0], 'files': [[os.path.basename(g[0]) + ' + %d файлов' % (n - 1), total]], 'bytes': total,
                  'license': 'CC0', 'author': ', '.join((meta.get('authors') or {}).keys()), 'url': 'https://polyhaven.com/a/' + aid})

for it in items:
    out = os.path.join(ROOT, 'render', it['src'])
    os.makedirs(out, exist_ok=True)
    pre = os.path.join(out, it['slug'])
    if not NOR and not os.path.exists(pre + '_clay.png'):
        opt = dict(OPT.get(it['slug'], {}))
        r = subprocess.run([BL, '-b', '--python', os.path.join(HERE, 'mdl_render.py'), '--', it['file'], pre, json.dumps(opt)], capture_output=True, text=True, errors='replace')
        ok = 'MDLR ok' in (r.stdout or '')
        print('render', it['slug'], 'ok' if ok else 'FAILED')
        if not ok:
            print((r.stdout or '')[-600:])
    if os.path.exists(pre + '_a.png') and (not os.path.exists(pre + '_sheet.jpg') or os.path.getmtime(pre + '_sheet.jpg') < os.path.getmtime(pre + '_a.png')):
        subprocess.run([sys.executable, '-I', os.path.join(HERE, 'mdl_compose.py'), pre, pre + '_sheet.jpg', '1800'], capture_output=True)
    if os.path.exists(pre + '.json'):
        st = json.load(io.open(pre + '.json', encoding='utf-8'))
        it.update({'tris': st['tris'], 'max_px': st['max_px'], 'normal_map': st['normal_map'], 'rough_map': st['rough_map'], 'size_m': st['size'], 'materials': st['materials']})
    it['render'] = pre if os.path.exists(pre + '_sheet.jpg') else None
json.dump(items, io.open(os.path.join(ROOT, 'dl', 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('items', len(items), 'rendered', sum(1 for i in items if i['render']), 'MB', round(sum(i['bytes'] for i in items) / 1048576.0))
