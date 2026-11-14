# Stage 37: bring a few more props of the "Soviet World Mega Pack" into the project (same /Game/PostSovietWorld paths).
# Follows the package references found inside each .uasset (name table strings) and copies everything that is missing.
#   python s37_copy_pack.py            dry run: what would be copied and how big it is
#   python s37_copy_pack.py copy       copy
import os, re, shutil, sys
SRC = r'D:\asset\SovietWorldMegaPack\Content'
DST = r'E:\dvor2007\Dvor2007\Content'
WANT = '''Building/SM_Transformator_01
Furniture/SM_Payphone Furniture/SM_Payphone_Door Furniture/SM_Glassfull Furniture/SM_Brick
Furniture/SM_Cocriete_Fence Furniture/SM_Cocriete_Fence_Pillar_01
Embankment/SM_Chain_01
RWStation/SM_RW_El_Box RWStation/SM_RW_Toolbox RWStation/SM_RW_Jack_Screw RWStation/SM_RW_Wrench_01 RWStation/SM_RW_Wrench_02 RWStation/SM_RW_Lamp_01'''.split()
PAT = re.compile(rb'/Game/PostSovietWorld/[A-Za-z0-9_/\-]+')

def file_of(pkg, root):
    return os.path.join(root, pkg[len('/Game/'):].replace('/', os.sep) + '.uasset')

todo = ['/Game/PostSovietWorld/Meshes/' + w for w in WANT]
seen, copy, missing = set(), [], []
while todo:
    p = todo.pop()
    if p in seen: continue
    seen.add(p)
    src = file_of(p, SRC)
    if not os.path.exists(src):
        missing.append(p); continue
    if not os.path.exists(file_of(p, DST)):
        copy.append(p)
    data = open(src, 'rb').read()
    for m in set(PAT.findall(data)):
        q = m.decode()
        if q != p and q not in seen and os.path.exists(file_of(q, SRC)):
            todo.append(q)
total = sum(os.path.getsize(file_of(p, SRC)) for p in copy)
print('roots', len(WANT), 'closure', len(seen), 'to copy', len(copy), 'size MB %.1f' % (total / 1048576.0), 'unresolved', len(missing))
for p in missing[:20]: print('  unresolved', p)
kinds = {}
for p in copy:
    k = p.split('/')[3]; kinds[k] = kinds.get(k, 0) + 1
print('by folder', kinds)
big = sorted(copy, key=lambda p: -os.path.getsize(file_of(p, SRC)))[:8]
for p in big: print('  %6.1f MB %s' % (os.path.getsize(file_of(p, SRC)) / 1048576.0, p))
if len(sys.argv) > 1 and sys.argv[1] == 'copy':
    for p in copy:
        d = file_of(p, DST); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(file_of(p, SRC), d)
        for ext in ('.uexp', '.ubulk'):
            s2 = file_of(p, SRC)[:-7] + ext
            if os.path.exists(s2): shutil.copy2(s2, d[:-7] + ext)
    print('copied', len(copy))
    open(r'D:\dvor2007_work\auto\s37_pack_copied.txt', 'w').write('\n'.join(copy))
