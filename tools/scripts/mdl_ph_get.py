# Downloads Poly Haven models (CC0, no account) as glTF with their pictures.
#   python -I mdl_ph_get.py <res> <id> [<id> ...]      res = 1k | 2k | 4k | 8k
#   -> D:\dvor2007_work\models\dl\ph\<id>\<id>_<res>.gltf (+ .bin, textures\...) ; prints the size of what was taken
import io, json, os, sys, time, urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'D:\dvor2007_work\models\dl\ph'
UA = {'User-Agent': 'asset-survey/1.0'}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception:
            time.sleep(3)
    return None


res = sys.argv[1]
for aid in sys.argv[2:]:
    raw = get('https://api.polyhaven.com/files/' + aid)
    if not raw:
        print(aid, 'no answer')
        continue
    j = json.loads(raw.decode('utf-8'))
    g = (j.get('gltf') or {})
    r = res if res in g else (sorted(g.keys(), key=lambda k: int(k[:-1]))[-1] if g else None)
    if not r:
        print(aid, 'no gltf')
        continue
    node = g[r]['gltf']
    out = os.path.join(ROOT, aid)
    os.makedirs(out, exist_ok=True)
    total = 0
    files = [(os.path.basename(node['url']), node['url'], node.get('size', 0))]
    for rel, inc in (node.get('include') or {}).items():
        files.append((rel, inc['url'], inc.get('size', 0)))
    ok = True
    for rel, url, size in files:
        p = os.path.join(out, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if not (os.path.exists(p) and os.path.getsize(p) == size and size > 0):
            data = get(url)
            if data is None:
                ok = False
                print(aid, 'failed', rel)
                continue
            open(p, 'wb').write(data)
        total += os.path.getsize(p)
    print('%-32s %s  %d files  %.1f MB  %s' % (aid, r, len(files), total / 1048576.0, 'ok' if ok else 'INCOMPLETE'), flush=True)
