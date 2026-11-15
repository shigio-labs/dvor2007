# Вторая волна сканов: читает auto\scan2_survey.json - самые большие поверхности по уровням и что у них за материал.
#   python -I scan2_survey_read.py [уровень] [сколько строк]
import json, sys
d = json.load(open(r'D:/dvor2007_work/auto/scan2_survey.json', encoding='utf-8'))
want = sys.argv[1] if len(sys.argv) > 1 else ''
top = int(sys.argv[2]) if len(sys.argv) > 2 else 40
rows = []
for k, m in d.items():
    if k == 'M_OvercastSky':
        continue
    a = m['levels'].get(want, 0.0) if want else m['area']
    if a <= 0:
        continue
    tex = m.get('tex') or {}
    res = max([v[1] for v in tex.values() if v] or [0])
    par = (m.get('parents') or [''])[0] or m['cls']
    rows.append((a, k, par, res, m['n'], m['kinds'], m['top'][0][2] if m['top'] else '', m.get('vec', {})))
rows.sort(reverse=True)
for a, k, par, res, n, kinds, lab, vec in rows[:top]:
    col = ''
    for name in ('Tint', 'Color', 'BaseColor', 'Albedo', 'Colour'):
        if name in vec:
            col = '%s=%s' % (name, vec[name])
            break
    print('%8.1f m2  %-40s <- %-24s tex %4d  n=%-3d %-34s e.g. %s %s' % (a, k[:40], par[:24], res, n, str(kinds)[:34], lab[:26], col))
