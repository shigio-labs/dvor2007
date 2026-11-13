# Parse a ListTextures dump from a game log: biggest textures, folders, 4K counts, non-streaming textures.
# python s30_tex_listtextures_report.py <log> [top]
import re, sys, collections
log = sys.argv[1]; top = int(sys.argv[2]) if len(sys.argv) > 2 else 40
rows = []; on = False
pat = re.compile(r'\](?:\[\s*\d+\])?(\d+)x(\d+) \((\d+) KB, (-?\d+)\), (\d+)x(\d+) \((\d+) KB\), (\w+), (\w+), (\S+), (\w+), (\w+), (\w+), (\d+), (\d+), (\w+)')
for line in open(log, encoding='utf-8', errors='replace'):
    if 'Listing all textures.' in line: on = True; rows = []; continue
    if on and 'Total size:' in line: on = False; continue
    if not on: continue
    m = pat.search(line)
    if not m: continue
    g = m.groups()
    rows.append(dict(maxw=int(g[0]), maxh=int(g[1]), maxkb=int(g[2]), bias=int(g[3]), w=int(g[4]), h=int(g[5]), kb=int(g[6]), fmt=g[7], grp=g[8],
                     name=g[9], streaming=g[10], vt=g[12], mips=int(g[14])))
print('textures', len(rows), 'in-mem MB %.0f' % (sum(r['kb'] for r in rows) / 1024), 'max MB %.0f' % (sum(r['maxkb'] for r in rows) / 1024))
print('\nTOP in memory:')
for r in sorted(rows, key=lambda r: -r['kb'])[:top]:
    print('%6.1f MB  %4dx%-4d (max %4d)  %-6s %-28s %s %s' % (r['kb'] / 1024, r['w'], r['h'], r['maxw'], r['fmt'], r['grp'].replace('TEXTUREGROUP_', ''), 'S' if r['streaming'] == 'YES' else 'NS', r['name'].split('.')[0]))
fold = collections.Counter(); foldmax = collections.Counter(); cnt = collections.Counter()
for r in rows:
    parts = r['name'].split('.')[0].split('/')
    key = '/'.join(parts[:5]) if len(parts) > 5 else '/'.join(parts[:-1])
    fold[key] += r['kb']; foldmax[key] += r['maxkb']; cnt[key] += 1
print('\nFOLDERS (in-mem MB / max MB / count):')
for k, v in fold.most_common(25):
    print('%7.1f %7.1f %4d  %s' % (v / 1024, foldmax[k] / 1024, cnt[k], k))
ns = [r for r in rows if r['streaming'] != 'YES']
print('\nnon-streaming: %d textures, %.0f MB in memory' % (len(ns), sum(r['kb'] for r in ns) / 1024))
for r in sorted(ns, key=lambda r: -r['kb'])[:15]:
    print('   %6.1f MB %4dx%-4d mips=%d %-6s %s' % (r['kb'] / 1024, r['w'], r['h'], r['mips'], r['fmt'], r['name'].split('.')[0]))
k4 = [r for r in rows if max(r['maxw'], r['maxh']) >= 4096]
print('\n4K+ textures: %d, %.0f MB in memory, %.0f MB at full size' % (len(k4), sum(r['kb'] for r in k4) / 1024, sum(r['maxkb'] for r in k4) / 1024))
