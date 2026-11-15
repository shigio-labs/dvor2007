# Stage 40: hit reactions were amplified too much - a heavy frontal hit twisted the chest a quarter turn over legs that
# stood still. The reactions go on nearly as recorded, and the pelvis takes less of them.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, ''' const FDvorMove* M=nullptr;float Gain=1.25f;''', ''' const FDvorMove* M=nullptr;float Gain=1.15f;''')
s = sub(s, ''' else if(Along>.4f&&Moves->HitBack.IsValid()){M=&Moves->HitBack;Gain=1.4f;}''', ''' else if(Along>.4f&&Moves->HitBack.IsValid()){M=&Moves->HitBack;Gain=1.2f;}''')
s = sub(s, '''M=&Moves->HitHeavy[Rng.RandRange(0,Moves->HitHeavy.Num()-1)];Gain=1.4f;}''', '''M=&Moves->HitHeavy[Rng.RandRange(0,Moves->HitHeavy.Num()-1)];Gain=1.f;}''')
s = sub(s, '''{M=&Moves->HitHead;Gain=1.6f;}''', '''{M=&Moves->HitHead;Gain=1.4f;}''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorBlendAnim.cpp', encoding='utf-8').read()
s = sub(s, '''    Out.Pose[X].SetRotation((FQuat::Slerp(FQuat::Identity,Delta,G*.6f)*Out.Pose[X].GetRotation()).GetNormalized());''',
        '''    Out.Pose[X].SetRotation((FQuat::Slerp(FQuat::Identity,Delta,G*.4f)*Out.Pose[X].GetRotation()).GetNormalized());''')
io.open(B + 'DvorBlendAnim.cpp', 'w', encoding='utf-8', newline='').write(s)
print('gain ok')
