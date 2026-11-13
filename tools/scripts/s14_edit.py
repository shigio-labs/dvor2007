import sys, io
def load(p):
    return open(p, encoding='utf-8-sig', newline='').read().replace('\r\n', '\n')
def save(p, t):
    open(p, 'w', encoding='utf-8-sig', newline='\n').write(t)
def rep(p, a, b, count=1):
    t = load(p)
    n = t.count(a)
    if n != count:
        raise SystemExit(f'ERROR {p}: expected {count} got {n} for: {a[:80]!r}')
    save(p, t.replace(a, b))
def append(p, s):
    save(p, load(p) + s)
