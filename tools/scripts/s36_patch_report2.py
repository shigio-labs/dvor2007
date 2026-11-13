# Stage 36: wording fixes in the report section script (slip description, Russian plural of the check count).
import io


def sub(s, a, b, n=1):
    assert s.count(a) == n, (a[:70], s.count(a))
    return s.replace(a, b)


p = r'D:\dvor2007_work\scripts\s36_report_section.py'
s = io.open(p, encoding='utf-8').read()
if 'def plural(' not in s:
    s = sub(s, 'поскальзывается: едет дальше ногами вперёд и открывается для удара.',
            'поскальзывается: его несёт дальше, он машет руками и больше секунды открыт для удара.')
    s = sub(s, '<p>Всего %(total)d проверок, не прошло %(bad)d.</p>', '<p>Всего %(total)s, не прошло %(bad)d.</p>')
    s = sub(s, "'total': total_ok + total_bad, 'bad': total_bad}", "'total': plural(total_ok + total_bad), 'bad': total_bad}")
    s = sub(s, "total_ok = sum(v[0] for v in res.values()); total_bad = sum(v[1] for v in res.values())",
            "total_ok = sum(v[0] for v in res.values()); total_bad = sum(v[1] for v in res.values())\n\n\n"
            "def plural(n):\n"
            "    w = 'проверок'\n"
            "    if n % 10 == 1 and n % 100 != 11:\n"
            "        w = 'проверка'\n"
            "    elif n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):\n"
            "        w = 'проверки'\n"
            "    return '%d %s' % (n, w)\n")
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    print('patched')
else:
    print('already patched')
import ast
ast.parse(io.open(p, encoding='utf-8').read())
print('syntax ok')
