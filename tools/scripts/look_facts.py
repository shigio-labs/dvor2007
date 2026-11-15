# Realism trial: the sentences of the report that carry measured facts -> D:\dvor2007_work\auto\look_facts.json
# (read by look_report_section.py). The test paragraph is built from the newest regression output
# (D:\dvor2007_work\logs\regress_look_*.txt: one line per scenario, "name pass=N fail=M").
#   python -I look_facts.py
import io, os, re, sys, glob, json

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOGS = r'D:\dvor2007_work\logs'
AUTO = r'D:\dvor2007_work\auto'

reg = sorted(glob.glob(os.path.join(LOGS, 'regress_look_*.txt')), key=os.path.getmtime)
rows, notes = [], []
if reg:
    for line in io.open(reg[-1], encoding='utf-8-sig', errors='replace').read().splitlines():
        m = re.match(r'^(\w+)\s+pass=(\d+) fail=(\d+)', line)
        if m:
            rows.append((m.group(1), int(m.group(2)), int(m.group(3))))
        elif line.strip() and not line.startswith('out='):
            notes.append(line.strip())
def plural(n, one, few, many):
    """1 проверка, 2 проверки, 5 проверок."""
    k = n % 100
    if 11 <= k <= 14:
        return many
    return one if n % 10 == 1 else few if 2 <= n % 10 <= 4 else many


# a scenario run again (-Only) appears twice: the last line counts
last = {}
for name, p, f in rows:
    last[name] = (p, f)
scen, passed, failed = len(last), sum(p for p, f in last.values()), sum(f for p, f in last.values())
bad = [n for n, (p, f) in last.items() if f]
look = last.get('look')

test = ('В набор автотестов добавлен сценарий «look», %s: команда действительно меняет туман и свет неба уровня и возвращает построенные числа, '
        'фонари двора найдены, число вида меняется на ходу без пересборки, в комнате туман отступает и на улице возвращается. ') % (
            ('%d %s из %d' % (look[0], plural(look[0], 'проверка', 'проверки', 'проверок'), look[0] + look[1])) if look else 'нет данных')
if scen:
    test += 'Полная регрессия на итоговой сборке: %d %s, %d %s, не прошло %d%s.' % (scen, plural(scen, 'сценарий', 'сценария', 'сценариев'), passed + failed,
                                                                                plural(passed + failed, 'проверка', 'проверки', 'проверок'), failed, (' (' + ', '.join(bad) + ')') if bad else '')
else:
    test += 'Полная регрессия: нет данных.'

facts = {
    'SHORT_NUMBERS': 'По замеру кадр целиком стал в два–три раза светлее и попал в яркость ваших картинок, а туман из синего стал серым.',
    'SHORT_COST': 'На частоту кадров вид не влияет: разница в пределах погрешности замера, 83–86 кадров в секунду при 1600×900.',
    'NUM_NOTE': ('Было: туман 1,3–2,5 % яркости и синий, кадр целиком 1,5–2,5 %. Стало: туман 7–13 % и серый (синего больше, чем зелёного, на 2–16 %; у вас на 3–11 %), '
                 'кадр целиком 4,0–5,7 % — как на ваших картинках (4,2–5,7 %). Земля осталась темнее, чем у вас (1,3–3,9 % против 2,9–5,2 %): у вас это мокрая грязь, '
                 'в которой отражается небо, у нас тёмный асфальт. Предупреждение о числах: на середине работы кадры уже попадали в эти числа, а в полном размере '
                 'тумана видно не было — стены домов были ярче дымки, и она их не скрывала. Поэтому числа здесь служат проверкой, а решал я по кадрам в полном размере.'),
    'COST_NOTE': 'От запуска к запуску игра сама гуляет на несколько кадров в секунду, поэтому замер сделан внутри одного запуска. Разница меньше двух процентов в обе стороны.',
    'TEST_NOTE': test,
}
json.dump(facts, io.open(os.path.join(AUTO, 'look_facts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('regression file', os.path.basename(reg[-1]) if reg else None, 'scenarios', scen, 'checks', passed + failed, 'failed', failed, bad)
print(test)
for n in notes[:12]:
    print('   note:', n[:200])
