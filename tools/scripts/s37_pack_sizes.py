# Stage 37: how much each wanted pack prop would add to the project (its own closure, minus what is already there).
import os, re, sys
SRC = r'D:\asset\SovietWorldMegaPack\Content'
DST = r'E:\dvor2007\Dvor2007\Content'
PAT = re.compile(rb'/Game/PostSovietWorld/[A-Za-z0-9_/\-]+')
def file_of(pkg, root): return os.path.join(root, pkg[len('/Game/'):].replace('/', os.sep) + '.uasset')
def closure(root):
    todo, seen = [root], set()
    while todo:
        p = todo.pop()
        if p in seen: continue
        seen.add(p)
        src = file_of(p, SRC)
        if not os.path.exists(src): continue
        for m in set(PAT.findall(open(src, 'rb').read())):
            q = m.decode()
            if q not in seen and os.path.exists(file_of(q, SRC)): todo.append(q)
    return [p for p in seen if os.path.exists(file_of(p, SRC)) and not os.path.exists(file_of(p, DST))]
rows = []
for w in sys.argv[1:]:
    c = closure('/Game/PostSovietWorld/Meshes/' + w)
    rows.append((sum(os.path.getsize(file_of(p, SRC)) for p in c) / 1048576.0, w, len(c)))
for mb, w, n in sorted(rows): print('%8.1f MB %3d files  %s' % (mb, n, w))
