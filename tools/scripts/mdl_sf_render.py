# Renders the previews of the Sketchfab downloads (the same light and camera as for the other sources) and writes the
# measured numbers back into models\dl\sf_manifest.json.   python -I mdl_sf_render.py [key ...]
import io, json, os, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'D:\dvor2007_work\models'
BL = r'D:\tools\blender-4.2.23-windows-x64\blender.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
mp = os.path.join(ROOT, 'dl', 'sf_manifest.json')
man = json.load(io.open(mp, encoding='utf-8'))
only = sys.argv[1:]
out = os.path.join(ROOT, 'render', 'sf')
os.makedirs(out, exist_ok=True)
for m in man:
    if only and m['key'] not in only:
        continue
    pre = os.path.join(out, m['key'])
    if not os.path.exists(pre + '_clay.png'):
        r = subprocess.run([BL, '-b', '--python', os.path.join(HERE, 'mdl_render.py'), '--', m['file'], pre, json.dumps({'samples': 64})], capture_output=True, text=True, errors='replace')
        ok = 'MDLR ok' in (r.stdout or '')
        print('render', m['key'], 'ok' if ok else 'FAILED', flush=True)
        if not ok:
            print((r.stdout or '')[-500:], flush=True)
    if os.path.exists(pre + '_a.png') and not os.path.exists(pre + '_sheet.jpg'):
        subprocess.run([sys.executable, '-I', os.path.join(HERE, 'mdl_compose.py'), pre, pre + '_sheet.jpg', '1800'], capture_output=True)
    if os.path.exists(pre + '.json'):
        st = json.load(io.open(pre + '.json', encoding='utf-8'))
        m.update({'tris': st['tris'], 'max_px': st['max_px'], 'normal_map': st['normal_map'], 'rough_map': st['rough_map'], 'size_m': st['size'], 'materials': st['materials'], 'objects': st['objects']})
    json.dump(man, io.open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('done', sum(1 for m in man if m.get('tris')))
