# Stage 37b: list Freesound search results that carry the CC0 licence (page parsing, nothing is downloaded here).
# Usage: python s37b_fs_search.py [-p pages] "car alarm" "cat purr" ...
# Prints: id | user | duration | downloads | licence | title | description start
import html
import re
import sys
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) audio-fetch-script/1.0'


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def parse(page):
    rows = []
    parts = page.split('<div class="bw-search__result"')
    for part in parts[1:]:
        def attr(name):
            m = re.search(r'data-%s="([^"]*)"' % name, part)
            return html.unescape(m.group(1)) if m else ''
        lic = re.search(r'title="License: ([^"]*)"', part)
        desc = re.search(r'class="[^"]*bw-search__result-description[^"]*"[^>]*>(.*?)</div>', part, re.S)
        if not desc:
            desc = re.search(r'<div class="v-spacing-top-1[^"]*"[^>]*>(.*?)</div>', part, re.S)
        d = re.sub(r'<[^>]+>', ' ', desc.group(1)) if desc else ''
        d = re.sub(r'\s+', ' ', html.unescape(d)).strip()
        rows.append({'id': attr('sound-id'), 'user': attr('username'), 'title': attr('title'), 'dur': attr('duration'),
                     'dl': attr('num-downloads'), 'lic': lic.group(1) if lic else '?', 'mp3': attr('mp3'), 'desc': d})
    return rows


args = sys.argv[1:]
pages = 1
if args and args[0] == '-p':
    pages = int(args[1])
    args = args[2:]
for term in args:
    print('=== ' + term)
    for pg in range(1, pages + 1):
        q = urllib.parse.urlencode({'q': term, 'f': 'license:"Creative Commons 0"', 's': 'Automatic by relevance', 'page': pg})
        try:
            rows = parse(fetch('https://freesound.org/search/?' + q))
        except Exception as e:
            print('  error: %s' % e)
            break
        if not rows:
            break
        for r in rows:
            try:
                dur = '%.1f' % float(r['dur'])
            except ValueError:
                dur = '?'
            line = '  %s | %s | %ss | dl %s | %s | %s | %s' % (r['id'], r['user'], dur, r['dl'], r['lic'], r['title'], r['desc'][:150])
            print(line)
