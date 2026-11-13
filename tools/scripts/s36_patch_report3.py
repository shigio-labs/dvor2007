# Stage 36: a note under the results table about the one run that was repeated (GPU hang), then nothing else.
import io


def sub(s, a, b, n=1):
    assert s.count(a) == n, (a[:70], s.count(a))
    return s.replace(a, b)


p = r'D:\dvor2007_work\scripts\s36_report_section.py'
s = io.open(p, encoding='utf-8').read()
if 'DXGI_ERROR_DEVICE_HUNG' not in s:
    s = sub(s, 'sec += """</table>\n',
            'sec += """</table>\n<p>Все сценарии запущены на последней сборке. «Ножевое добивание» пришлось запустить дважды: в первый раз видеокарта перестала отвечать ещё до начала драки (DXGI_ERROR_DEVICE_HUNG на штатном проходе освещения движка), повтор прошёл полностью. За день это единственный такой сбой.</p>\n')
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    print('patched')
else:
    print('already patched')
import ast
ast.parse(io.open(p, encoding='utf-8').read())
print('syntax ok')
