# Stage 43: the list of downloaded models that are IN THE GAME (taken from the table of the model switch), with authors,
# licences and links - the credits that CC-BY asks for, and the "sources and licences" list of the stage report.
#   python -I mdl_credits.py     -> E:\dvor2007\CREDITS_MODELS.md  and  D:\dvor2007_work\auto\mdl_credits.json
import io, json, re, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
TABLE = r'E:\dvor2007\Dvor2007\Config\DvorModels.json'
SF = json.load(io.open(r'D:\dvor2007_work\models\dl\sf_manifest.json', encoding='utf-8'))
LIB = json.load(io.open(r'D:\dvor2007_work\models\dl\manifest.json', encoding='utf-8'))
SPEC = json.load(io.open(r'D:\dvor2007_work\models\prep_spec.json', encoding='utf-8'))
t = json.load(io.open(TABLE, encoding='utf-8'))

used = set()
for e in t.get('place', []) + t.get('alias', []):
    used.add(re.search(r'/Models43/([^/]+)/', e['mesh']).group(1))
for e in t.get('remesh', []):
    for m in e['meshes']:
        used.add(re.search(r'/Models43/([^/]+)/', m).group(1))

src_of = {it['key']: it['src'].replace('/', '\\').lower() for it in SPEC['items']}
by_file = {}
for x in SF:
    by_file[x['file'].replace('/', '\\').lower()] = ('Sketchfab', x['name'], x['author'], x['license'], x['url'])
for x in LIB:
    lib = 'Quixel Megascans (Fab)' if x['src'] == 'ms' else 'Poly Haven'
    lic = 'Fab Standard License' if x['src'] == 'ms' else 'CC0'
    files = [x['file']] if x.get('file') else []
    by_file[x['file'].replace('/', '\\').lower()] = (lib, x['name'], x['author'], lic, x['url'])
rows = []
miss = []
for k in sorted(used):
    s = src_of.get(k, '')
    hit = by_file.get(s)
    if hit is None:      # Poly Haven sets are folders: match by the folder of the source file
        for f, v in by_file.items():
            if s and (s.startswith(f.rsplit('\\', 1)[0] + '\\') or f.startswith(s.rsplit('\\', 1)[0] + '\\')):
                hit = v
                break
    if hit is None:
        miss.append(k)
        continue
    rows.append((k,) + hit)
rows.sort(key=lambda r: (r[1], r[2].lower()))
out = ['# Модели из свободных библиотек, которые стоят в игре', '',
       'Список составляется программой `tools/scripts/mdl_credits.py` по таблице `Dvor2007/Config/DvorModels.json`: здесь только то, что действительно используется.',
       'Модели с лицензией CC-BY требуют указания автора — эти строки должны попасть в титры игры.', '',
       '| Модель | Автор | Откуда | Лицензия | Ссылка |', '|---|---|---|---|---|']
for k, lib, name, author, lic, url in rows:
    out.append('| %s | %s | %s | %s | %s |' % (name.replace('|', '/'), author, lib, lic, url))
out += ['', 'Изменения относительно оригиналов: приведение к размеру игры, упрощение самых тяжёлых сеток, разделение наборов на отдельные предметы, единый материал с откликом на дождь.', '']
io.open(r'E:\dvor2007\CREDITS_MODELS.md', 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
json.dump([dict(key=k, library=lib, name=name, author=author, license=lic, url=url) for k, lib, name, author, lic, url in rows],
          io.open(r'D:\dvor2007_work\auto\mdl_credits.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('in the game: %d models (%d Sketchfab CC-BY, %d Megascans, %d Poly Haven); not matched: %s' % (
    len(rows), sum(1 for r in rows if r[1] == 'Sketchfab'), sum(1 for r in rows if r[1].startswith('Quixel')), sum(1 for r in rows if r[1] == 'Poly Haven'), miss))
