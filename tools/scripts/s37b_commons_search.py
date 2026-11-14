# Stage 37b: look for free recordings on Wikimedia Commons (API only, nothing is downloaded here).
# Usage: python s37b_commons_search.py "car alarm" "cat purring" ...
# Prints: title | licence | duration | size | mime | original url
import json
import sys
import urllib.parse
import urllib.request

API = 'https://commons.wikimedia.org/w/api.php'
UA = 'audio-fetch-script/1.0 (python-urllib)'


def get(params):
    url = API + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode('utf-8'))


def search(term, limit=40):
    d = get({'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': term + ' filetype:audio',
             'gsrnamespace': 6, 'gsrlimit': limit, 'prop': 'imageinfo',
             'iiprop': 'url|size|mime|extmetadata', 'iiextmetadatafilter': 'LicenseShortName|License|Artist|UsageTerms|AttributionRequired'})
    pages = (d.get('query') or {}).get('pages') or {}
    rows = []
    for p in pages.values():
        ii = (p.get('imageinfo') or [{}])[0]
        em = ii.get('extmetadata') or {}
        lic = (em.get('LicenseShortName') or {}).get('value', '?')
        rows.append((p.get('index', 999), p.get('title', ''), lic, ii.get('duration'), ii.get('size'), ii.get('mime'), ii.get('url')))
    rows.sort()
    return rows


out = {}
for term in sys.argv[1:]:
    rows = search(term)
    out[term] = rows
    print('=== %s: %d' % (term, len(rows)))
    for r in rows:
        print('  %s | %s | %s | %s | %s' % (r[1], r[2], r[4], r[5], r[6]))
