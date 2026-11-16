# Model sourcing (2026-11-16): searches the public Sketchfab catalogue for downloadable models with a licence that allows
# a commercial game (CC0, CC-BY), keeps the detailed ones and saves their small preview pictures for choosing by eye.
# Nothing is downloaded but the catalogue answers and the preview pictures.
#   python -I mdl_sf_search.py <targets.json> [key ...]
# targets.json: {"<key>": {"q": ["words", ...], "min_faces": 3000, "max_faces": 600000, "min_tex": 2048}, ...}
# -> D:\dvor2007_work\models\api\sf\<key>.json (ranked candidates), thumbs in D:\dvor2007_work\models\api\sf_thumbs
import io, json, os, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
API = 'https://api.sketchfab.com/v3/search'
OUT = r'D:\dvor2007_work\models\api\sf'
TH = r'D:\dvor2007_work\models\api\sf_thumbs'
os.makedirs(OUT, exist_ok=True)
os.makedirs(TH, exist_ok=True)
UA = {'User-Agent': 'asset-survey/1.0'}
LIC = {'cc0': 'CC0', 'by': 'CC-BY'}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except Exception as e:
            code = getattr(e, 'code', None)
            time.sleep(8 if code == 429 else 2)
    return None


def search(q, lic, count=24):
    p = {'type': 'models', 'q': q, 'downloadable': 'true', 'license': lic, 'sort_by': '-likeCount', 'count': str(count)}
    raw = get(API + '?' + urllib.parse.urlencode(p))
    if not raw:
        return []
    try:
        return json.loads(raw.decode('utf-8')).get('results', [])
    except Exception:
        return []


def thumb(m, want=640):
    im = (m.get('thumbnails') or {}).get('images') or []
    if not im:
        return None
    im = sorted(im, key=lambda x: abs((x.get('width') or 0) - want))
    return im[0].get('url')


def main():
    targets = json.load(io.open(sys.argv[1], encoding='utf-8'))
    keys = sys.argv[2:] or list(targets)
    for key in keys:
        t = targets[key]
        lo, hi, mt = t.get('min_faces', 3000), t.get('max_faces', 600000), t.get('min_tex', 2048)
        seen = {}
        for q in t['q']:
            for lic in LIC:
                for m in search(q, lic):
                    uid = m['uid']
                    if uid in seen:
                        continue
                    ar = m.get('archives') or {}
                    g = ar.get('gltf') or ar.get('glb') or {}
                    faces = m.get('faceCount') or g.get('faceCount') or 0
                    tex = g.get('textureMaxResolution') or 0
                    if faces < lo or faces > hi or tex < mt:
                        continue
                    if m.get('animationCount') and not t.get('anim'):
                        pass
                    seen[uid] = {
                        'uid': uid, 'name': m.get('name'), 'author': (m.get('user') or {}).get('displayName') or (m.get('user') or {}).get('username'),
                        'author_url': (m.get('user') or {}).get('profileUrl'), 'url': m.get('viewerUrl'), 'embed': m.get('embedUrl'),
                        'license': LIC[lic], 'likes': m.get('likeCount') or 0, 'views': m.get('viewCount') or 0, 'faces': faces, 'verts': m.get('vertexCount') or 0,
                        'tex_px': tex, 'tex_n': g.get('textureCount') or 0, 'size_mb': round((g.get('size') or 0) / 1048576.0, 1),
                        'published': (m.get('publishedAt') or '')[:10], 'q': q, 'thumb': thumb(m), 'anim': m.get('animationCount') or 0,
                        'tags': [x.get('name') for x in (m.get('tags') or [])][:12],
                    }
                time.sleep(0.35)
        res = sorted(seen.values(), key=lambda x: -x['likes'])[:t.get('keep', 18)]
        for r in res:
            p = os.path.join(TH, r['uid'] + '.jpg')
            if r['thumb'] and not os.path.exists(p):
                raw = get(r['thumb'])
                if raw:
                    open(p, 'wb').write(raw)
        json.dump(res, io.open(os.path.join(OUT, key + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('%-16s %3d found, kept %2d; best: %s' % (key, len(seen), len(res), '; '.join('%s (%d)' % (r['name'][:28], r['likes']) for r in res[:3])))


main()
