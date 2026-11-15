# Stage 40: the share of the clip's bend also holds for the neck and the head (the zombie scratch dived head first into the
# hero even with a straighter back), and the scratch takes less of it.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorBlendAnim.cpp', encoding='utf-8').read()
s = sub(s, '''   // the first three are the back: a move may take only a share of its bend
   T.SetRotation(FQuat::Slerp(T.GetRotation(),CB.GetComponentSpaceTransform(X).GetRotation(),W*UpperW[I]*(I<3?FMath::Clamp(A.Lean,0.f,1.f):1.f)).GetNormalized());''',
        '''   // the first five are the back, the neck and the head: a move may take only a share of their bend
   T.SetRotation(FQuat::Slerp(T.GetRotation(),CB.GetComponentSpaceTransform(X).GetRotation(),W*UpperW[I]*(I<5?FMath::Clamp(A.Lean,0.f,1.f):1.f)).GetNormalized());''')
io.open(B + 'DvorBlendAnim.cpp', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorMoves.cpp', encoding='utf-8').read()
s = sub(s, '''M.Lean = .45f;''', '''M.Lean = .3f;''')
io.open(B + 'DvorMoves.cpp', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorMoves.h', encoding='utf-8').read()
s = sub(s, '''	float Lean = 1.f;                   // share of the clip's bend of the back (the arms and the head are always the clip)''',
        '''	float Lean = 1.f;                   // share of the clip's bend of the back, the neck and the head (the arms are always the clip)''')
io.open(B + 'DvorMoves.h', 'w', encoding='utf-8', newline='').write(s)
print('lean2 ok')
