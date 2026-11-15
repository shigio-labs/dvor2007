# Stage 40: a hit reaction is what the clip does against the pose it STARTS from. Measured against the pose it ends in,
# the mannequin's rifle reactions carried a constant quarter turn of the chest (they start bladed and end square), which
# showed as a twist over legs that stood still. Whatever stance change is left at the end fades with the move.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, '''  Slot.RefTime=FMath::Max(0.f,FMath::Min(M->End,M->SeqLength()-.01f));''', '''  Slot.RefTime=M->Start;   // a reaction is counted from the pose its clip starts in''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorMoves.h', encoding='utf-8').read()
s = sub(s, '''	bool bAdditive = false;             // reactions: only the change against the pose the clip ends in is added''',
        '''	bool bAdditive = false;             // reactions: only the change against the pose the clip starts in is added''')
io.open(B + 'DvorMoves.h', 'w', encoding='utf-8', newline='').write(s)
print('ref ok')
