# Stage 40, last tuning after the first-person frames: the hook dived so low that only the fox's ears were in the hero's
# view (lighter crouch and bend); with the bend of the back under control the body may come a little nearer again.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorMoves.cpp', encoding='utf-8').read()
s = sub(s, '''		{ TEXT("hook"),     TEXT("Melee_Hook"),               TEXT("Melee_Hook_Rec"),   0.00f, 0.26f, 1.07f, .12f, 0.f, .50f, 80.f, false },''',
        '''		{ TEXT("hook"),     TEXT("Melee_Hook"),               TEXT("Melee_Hook_Rec"),   0.00f, 0.26f, 1.07f, .12f, 0.f, .35f, 80.f, false },''')
s = sub(s, '''			else if (FCString::Stricmp(R.Key, TEXT("hook")) == 0) M.Lean = .8f;''', '''			else if (FCString::Stricmp(R.Key, TEXT("hook")) == 0) M.Lean = .6f;''')
io.open(B + 'DvorMoves.cpp', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, '''FMath::Max(M->Reach+HeroR-6.f,HeroR+62.f)''', '''FMath::Max(M->Reach+HeroR-6.f,HeroR+52.f)''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
print('final ok')
