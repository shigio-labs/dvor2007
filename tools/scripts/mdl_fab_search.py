# Model sourcing (2026-11-16): searches the public Fab catalogue for FREE 3D models (Megascans scans, CC-BY models that came
# over from Sketchfab, free packs) and saves their small preview pictures for choosing by eye. Read-only: no sign-in, no
# downloads of models.
#   python -I mdl_fab_search.py <targets.json> [key ...]
# -> D:\dvor2007_work\models\api\fab\<key>.json, thumbs in D:\dvor2007_work\models\api\fab_thumbs
import io, json, os, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
API = 'https://www.fab.com/i/listings/search'
OUT = r'D:\dvor2007_work\models\api\fab'
TH = r'D:\dvor2007_work\models\api\fab_thumbs'
os.makedirs(OUT, exist_ok=True)
os.makedirs(TH, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36', 'accept': 'application/json'}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except Exception as e:
            code = getattr(e, 'code', None)
            time.sleep(10 if code in (429, 403) else 2)
    return None


def search(q, count=24):
    p = {'q': q, 'is_free': '1', 'listing_types': '3d-model', 'sort_by': '-relevance', 'count': str(count)}
    raw = get(API + '?' + urllib.parse.urlencode(p))
    if not raw:
        return []
    try:
        return json.loads(raw.decode('utf-8')).get('results', [])
    except Exception:
        return []


def thumb(m, want=640):
    best = None
    for t in m.get('thumbnails') or []:
        for im in t.get('images') or []:
            w = im.get('width') or 0
            if best is None or abs(w - want) < abs((best.get('width') or 0) - want):
                best = im
        if best:
            break
    return best.get('url') if best else None


def main():
    targets = json.load(io.open(sys.argv[1], encoding='utf-8'))
    keys = sys.argv[2:] or list(targets)
    for key in keys:
        t = targets[key]
        seen = {}
        order = 0
        for q in t['q']:
            for m in search(q):
                uid = m.get('uid')
                if not uid or uid in seen:
                    continue
                lic = [l.get('name') for l in (m.get('licenses') or [])]
                price = (m.get('startingPrice') or {}).get('price')
                if price not in (0, 0.0, None):
                    continue
                fm = {}
                for f in m.get('assetFormats') or []:
                    code = (f.get('assetFormatType') or {}).get('code')
                    rng = f.get('fileSizesRange') or {}
                    fm[code] = [round((rng.get('lower') or 0) / 1048576.0, 1), round((rng.get('upper') or 0) / 1048576.0, 1)]
                seller = (m.get('user') or {}).get('sellerName')
                rt = m.get('ratings') or {}
                order += 1
                seen[uid] = {'uid': uid, 'name': m.get('title'), 'author': seller, 'url': 'https://www.fab.com/listings/' + uid, 'license': '/'.join(x for x in lic if x),
                             'cc': any(l.get('isCc') for l in (m.get('licenses') or [])), 'formats': fm, 'rating': rt.get('averageRating'), 'rated': rt.get('total') or 0,
                             'category': (m.get('category') or {}).get('path'), 'tags': [x.get('name') for x in (m.get('tags') or [])][:10], 'q': q, 'order': order,
                             'megascans': seller == 'Quixel Megascans', 'thumb': thumb(m), 'published': (m.get('publishedAt') or '')[:10]}
            time.sleep(0.4)
        # other authors first (the whole Megascans list is taken separately), in the order the catalogue gave them
        res = sorted(seen.values(), key=lambda x: (1 if x['megascans'] else 0, x['order']))[:t.get('keep_fab', 40)]
        for r in res:
            p = os.path.join(TH, r['uid'] + '.jpg')
            if r['thumb'] and not os.path.exists(p):
                raw = get(r['thumb'])
                if raw:
                    open(p, 'wb').write(raw)
        json.dump(res, io.open(os.path.join(OUT, key + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('%-16s %3d found, kept %2d, megascans %d, cc %d' % (key, len(seen), len(res), sum(1 for r in res if r['megascans']), sum(1 for r in res if r['cc'])), flush=True)


main()
