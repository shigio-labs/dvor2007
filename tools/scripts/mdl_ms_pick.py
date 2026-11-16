# Picks groups out of the saved Megascans list (models\api\megascans_3d.json) by regular expressions on the title and
# fetches their small previews.   python -I mdl_ms_pick.py <groups.json>   -> models\api\ms\<key>.json
# groups.json: {"<key>": ["regex", ...], ...}
import io, json, os, re, sys, time, urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
API = r'D:\dvor2007_work\models\api'
TH = os.path.join(API, 'fab_thumbs')
os.makedirs(os.path.join(API, 'ms'), exist_ok=True)
os.makedirs(TH, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'}
ALL = json.load(io.open(os.path.join(API, 'megascans_3d.json'), encoding='utf-8'))
groups = json.load(io.open(sys.argv[1], encoding='utf-8'))
for key, pats in groups.items():
    res = []
    seen = set()
    for p in pats:
        rx = re.compile(p, re.I)
        for x in sorted(ALL, key=lambda z: z['name']):
            if x['uid'] in seen or not rx.search(x['name']):
                continue
            seen.add(x['uid'])
            res.append({'uid': x['uid'], 'name': x['name'], 'author': 'Quixel Megascans', 'url': 'https://www.fab.com/listings/' + x['uid'], 'license': 'Fab Standard', 'cc': False,
                        'formats': x.get('formats') or {}, 'megascans': True, 'thumb': x.get('thumb'), 'category': x.get('category'), 'tags': x.get('tags')})
    for r in res:
        tp = os.path.join(TH, r['uid'] + '.jpg')
        if r['thumb'] and not os.path.exists(tp):
            try:
                with urllib.request.urlopen(urllib.request.Request(r['thumb'], headers=UA), timeout=40) as f:
                    open(tp, 'wb').write(f.read())
            except Exception:
                pass
            time.sleep(0.05)
    json.dump(res, io.open(os.path.join(API, 'ms', key + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%-12s %d' % (key, len(res)), flush=True)
