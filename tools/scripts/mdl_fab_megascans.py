# Model sourcing (2026-11-16): the whole list of free Megascans 3D models on Fab (title, category, tags, preview address).
# Read-only catalogue paging, no sign-in.   python -I mdl_fab_megascans.py   -> models\api\megascans_3d.json
import io, json, os, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
API = 'https://www.fab.com/i/listings/search'
OUT = r'D:\dvor2007_work\models\api\megascans_3d.json'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36', 'accept': 'application/json'}


def get(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            code = getattr(e, 'code', None)
            time.sleep(12 if code in (429, 403) else 3)
    return None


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


items = {}
url = API + '?' + urllib.parse.urlencode({'seller': 'Quixel Megascans', 'is_free': '1', 'listing_types': '3d-model', 'sort_by': '-createdAt', 'count': '100'})
page = 0
while url and page < 400:
    raw = get(url)
    if not raw:
        print('stopped: no answer at page', page)
        break
    j = json.loads(raw.decode('utf-8'))
    for m in j.get('results') or []:
        if (m.get('user') or {}).get('sellerName') != 'Quixel Megascans':
            continue
        fm = {}
        for f in m.get('assetFormats') or []:
            code = (f.get('assetFormatType') or {}).get('code')
            rng = f.get('fileSizesRange') or {}
            fm[code] = [round((rng.get('lower') or 0) / 1048576.0, 1), round((rng.get('upper') or 0) / 1048576.0, 1)]
        items[m['uid']] = {'uid': m['uid'], 'name': m.get('title'), 'category': (m.get('category') or {}).get('path'), 'tags': [x.get('name') for x in (m.get('tags') or [])],
                           'license': '/'.join(l.get('name') or '' for l in (m.get('licenses') or [])), 'formats': fm, 'thumb': thumb(m)}
    url = j.get('next')
    page += 1
    if page % 10 == 0:
        print('page', page, 'items', len(items), flush=True)
        json.dump(list(items.values()), io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    time.sleep(0.5)
json.dump(list(items.values()), io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print('done: pages', page, 'items', len(items))
