# Stage 37: query helper over the world survey (s37_world.json).
#   python s37_q.py level L_Flat            every actor of a level (compact)
#   python s37_q.py grep <regex> [level]    actors whose label/class/mesh/tags match
#   python s37_q.py near x y z r [level]    actors with bounds origin within r
#   python s37_q.py classes [level]
import json, re, sys
D = json.load(open(r'D:\dvor2007_work\auto\s37_world.json', encoding='utf-8'))
R = [r for r in D['rows'] if 'err' not in r]
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
def fmt(r):
    m = (r['m'] or '').split('.')[-1]
    return '%-34s %-22s %-13s p=%-20s yaw=%-5s e=%-16s %s %s%s' % (r['l'][:34], r['c'][:22], r['lv'][2:], ','.join(map(str, r['p'])), r['r'][1], ','.join(map(str, r['e'])), m[:38], ' '.join(r['t'])[:60], ' HIDDEN' if r['h'] else '')
a = sys.argv[1:]
if a[0] == 'level':
    for r in sorted((r for r in R if r['lv'] == a[1]), key=lambda r: (r['c'], r['l'])):
        print(fmt(r))
elif a[0] == 'grep':
    p = re.compile(a[1], re.I)
    for r in R:
        if len(a) > 2 and r['lv'] != a[2]: continue
        if p.search(r['l']) or p.search(r['c']) or p.search(r['m'] or '') or any(p.search(t) for t in r['t']):
            print(fmt(r))
elif a[0] == 'near':
    x, y, z, rad = map(float, a[1:5])
    out = []
    for r in R:
        if len(a) > 5 and r['lv'] != a[5]: continue
        d = ((r['o'][0] - x) ** 2 + (r['o'][1] - y) ** 2 + (r['o'][2] - z) ** 2) ** .5
        if d <= rad: out.append((d, r))
    for d, r in sorted(out, key=lambda t: t[0]):
        print('%5.0f %s' % (d, fmt(r)))
elif a[0] == 'classes':
    c = {}
    for r in R:
        if len(a) > 1 and r['lv'] != a[1]: continue
        c[r['c']] = c.get(r['c'], 0) + 1
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]): print('%5d %s' % (v, k))
elif a[0] == 'meshes':
    c = {}
    for r in R:
        if len(a) > 1 and r['lv'] != a[1]: continue
        if r['m']: c[r['m']] = c.get(r['m'], 0) + 1
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]): print('%5d %s' % (v, k))
