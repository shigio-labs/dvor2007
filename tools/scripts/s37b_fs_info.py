# Stage 37b: details of Freesound sounds by id (licence, author, description, format) and, with -d <dir>, download of the
# public high-quality preview (the original file needs a login). Each download goes to <dir>/fs_<id>.mp3 and a line is
# appended to <dir>/sources.tsv: id, author, title, licence, page url, preview url, bytes.
# Usage: python s37b_fs_info.py [-d dir] id id ...
import html
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) audio-fetch-script/1.0'


def fetch(url, binary=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        data = r.read()
        return (data if binary else data.decode('utf-8', 'replace')), r.geturl()


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


args = sys.argv[1:]
out = None
if args and args[0] == '-d':
    out = args[1]
    args = args[2:]
    os.makedirs(out, exist_ok=True)
for sid in args:
    try:
        page, url = fetch('https://freesound.org/s/%s/' % sid)
    except Exception as e:
        print('%s: error %s' % (sid, e))
        continue
    def attr(name):
        m = re.search(r'data-%s="([^"]*)"' % name, page)
        return html.unescape(m.group(1)) if m else ''
    lic = re.search(r'creativecommons\.org/(publicdomain/zero/[0-9.]+|licenses/[a-z-]+/[0-9.]+)', page)
    desc = re.search(r'id="soundDescriptionSection"[^>]*>(.*?)</div>', page, re.S)
    info = re.findall(r'<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', page, re.S)
    facts = '; '.join('%s %s' % (text(a), text(b)) for a, b in info)
    if not facts:
        m = re.search(r'bw-sound-page__information.*?</section>', page, re.S)
        facts = text(m.group(0))[:300] if m else ''
    title = attr('title')
    user = attr('username')
    mu = re.search(r'/people/([^/]+)/sounds/', url)
    if mu:
        user = mu.group(1)
    mp3 = attr('mp3').replace('-lq.mp3', '-hq.mp3')
    line = '%s | %s | %s | %ss | %s | %s\n    %s\n    %s' % (sid, user, title, attr('duration')[:6], lic.group(1) if lic else '?', facts,
                                                          text(desc.group(1))[:700] if desc else '', url)
    print(line)
    if out and mp3:
        if not lic or 'publicdomain/zero' not in lic.group(1):
            print('    NOT CC0 - skipped')
            continue
        data, _ = fetch(mp3, True)
        path = os.path.join(out, 'fs_%s.mp3' % sid)
        with open(path, 'wb') as f:
            f.write(data)
        with open(os.path.join(out, 'sources.tsv'), 'a', encoding='utf-8') as f:
            f.write('\t'.join([sid, user, title, 'CC0 1.0', url, mp3, str(len(data))]) + '\n')
        print('    saved %s (%d bytes)' % (path, len(data)))
