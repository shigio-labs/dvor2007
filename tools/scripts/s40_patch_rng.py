# Stage 40: the choice of a strike, a reaction or a death draws from its own random stream, so the fight's own draws
# (slips, flanking, dismemberment) come out exactly as before.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorEnemy.h', encoding='utf-8').read()
if 'FRandomStream MoveRng;' not in s:
    s = sub(s, ''' float StepLeft=0.f,StepGone=0.f,GapMin=1e9f;int32 LastStrike=-1;''', ''' FRandomStream MoveRng;
 float StepLeft=0.f,StepGone=0.f,GapMin=1e9f;int32 LastStrike=-1;''')
io.open(B + 'DvorEnemy.h', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
a = s.index('// ---------------------------------------------------------------- stage 40: recorded strikes, reactions and deaths')
head, tail = s[:a], s[a:]
n = tail.count('Rng.')
assert n == 6, n
tail = tail.replace('Rng.', 'MoveRng.')
s = head + tail
s = sub(s, ''' Moves=FDvorMoves::Get(Body);
''', ''' Moves=FDvorMoves::Get(Body);
 MoveRng.Initialize(Seed*7919+int32(GetUniqueID()%1000));
''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
print('rng ok', n)
