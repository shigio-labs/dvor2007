# Model sourcing (2026-11-16): which of the picked Sketchfab models are ALSO on Fab as free listings of the same author
# (Fab took over the CC-BY models of Sketchfab) - those can be downloaded through the author's Fab sign-in.
#   python -I mdl_fab_match.py   -> models\api\fab_match.json  {sketchfab uid: {fab uid, title, seller, license, formats}}
import glob, io, json, os, re, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
API = r'D:\dvor2007_work\models\api'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36', 'accept': 'application/json'}
P = json.load(io.open(os.path.join(HERE, 'mdl_picks.json'), encoding='utf-8'))
SF = {}
for f in glob.glob(os.path.join(API, 'sf', '*.json')):
    for r in json.load(io.open(f, encoding='utf-8')):
        SF.setdefault(r['uid'], r)
OUTP = os.path.join(API, 'fab_match.json')
out = json.load(io.open(OUTP, encoding='utf-8')) if os.path.exists(OUTP) else {}


def norm(s):
    return re.sub(r'[^a-z0-9а-я]+', '', (s or '').lower())


def find_sf(name, uid=None):
    if uid and uid in SF:
        return SF[uid]
    low = name.lower()
    for test in (lambda n: n == low, lambda n: n.startswith(low), lambda n: low in n):
        m = [r for r in SF.values() if test((r['name'] or '').lower())]
        if m:
            return sorted(m, key=lambda r: -r['likes'])[0]
    return None


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            time.sleep(10 if getattr(e, 'code', None) in (429, 403) else 2)
    return {}


extra = [a for a in sys.argv[1:]]
todo = []
for g in P['groups']:
    for it in g['items']:
        for c in it['c']:
            if c[0] == 'sf':
                r = find_sf(c[1], c[2] if len(c) > 2 else None)
                if r:
                    todo.append(r)
for uid in extra:
    if uid in SF:
        todo.append(SF[uid])
hit = 0
for r in todo:
    if r['uid'] in out:
        hit += 1 if out[r['uid']] else 0
        continue
    j = get('https://www.fab.com/i/listings/search?' + urllib.parse.urlencode({'q': r['name'], 'is_free': '1', 'listing_types': '3d-model', 'sort_by': '-relevance', 'count': '24'}))
    best = None
    for m in j.get('results') or []:
        seller = (m.get('user') or {}).get('sellerName') or ''
        if norm(m.get('title')) == norm(r['name']) and (norm(seller) == norm(r['author']) or norm(seller) in norm(r['author']) or norm(r['author']) in norm(seller)):
            fm = {}
            for f in m.get('assetFormats') or []:
                code = (f.get('assetFormatType') or {}).get('code')
                rng = f.get('fileSizesRange') or {}
                fm[code] = [round((rng.get('lower') or 0) / 1048576.0, 1), round((rng.get('upper') or 0) / 1048576.0, 1)]
            best = {'fab': m['uid'], 'title': m.get('title'), 'seller': seller, 'license': '/'.join(l.get('name') or '' for l in (m.get('licenses') or [])), 'formats': fm}
            break
    out[r['uid']] = best
    if best:
        hit += 1
    print('%-44s %-22s -> %s' % ((r['name'] or '')[:44], (r['author'] or '')[:22], ('FAB ' + best['license'] + ' ' + best['fab'][:8]) if best else '-'), flush=True)
    time.sleep(0.5)
    json.dump(out, io.open(OUTP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(out, io.open(OUTP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('picked on Sketchfab', len(todo), 'found on Fab', hit)
